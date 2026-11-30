# 자동 생성 파이프라인 · 대사와 장면

## 한눈에

> **현재 상태(2026-11-30):** 아래 흐름은 이 장을 쓸 때(#53)의 길이다(`review approve` → 승인 원본 `agent-approved.jsonl` → `seed-scenes`). 지금 기본 길은 사건 표 → 장면 패킷 v3 → 생성 `heroine_reaction.v5`(히로인 × 비트마다 초안 하나) → 형식·말투·점수 검사 → 자동 검토 `manuscript_gate.v3`(걸러내기만, −5는 Claude도, F127) → 읽기 `editor_reading.v7`(판마다 고친 줄 전체, 사이트의 제안 줄) → `gate export` → 협업 사이트 → `collab pull --accept-reviews` → `gate promote` → 원고 `lines/*.json` → `seed-scenes` → `yeardb export` → 게임이고, 줄 그래프(#66)가 생성부터 승격까지 감싼다. 줄 그래프 길에는 `review approve`(승인 원본) 단계가 없다. [줄 그래프 장](docs/design-book/parts/line-graph.md) · [원고 검토 관문 장](docs/design-book/parts/review-gate.md) · [제작 흐름](docs/design-book/parts/production.md)

Founder 목표(2026-11-27): 프로토타입은 「콘텐츠를 자동으로 만들 수 있는가」를 보는 것이다. 지금까지 공통 사건 4개의 장면과 350줄은 Claude 하위 작업이 지시를 받아 써서 시드 원고에 바로 넣었다. 이 장은 **우리 스크립트 + AI**가 같은 입력으로 만들고, 말투 규칙을 적용하고, 출력을 우리 스키마로 검사하고, 시드 → 내보내기 → 게임까지 가는 길을 한 줄로 이었다. 새 길은 만들지 않았다. 원래 있던 단계(`packet` → `loom-agent run` → `ingest` → `review`)를 이어 붙이고 빈 곳(페르소나, 규칙 점수, 장면 맥락, 승인 시드, 중단 복구, 실행기)을 채웠다.

```mermaid
flowchart LR
  subgraph IN["같은 입력 (이미 있던 것)"]
    SC["scenes.json<br/>상황·분위기·시간·장소·자리 역할"]
    TPL["계산기 템플릿<br/>비트·자리·선택·scoreFocus"]
    RULE["rules.py 점수 규칙 하나"]
    MBTI["MBTI 유형 문서<br/>→ 페르소나 요약 (해시 고정)"]
    VP["말투 프로필"]
    RG["eventsys ranges<br/>호감 단계·말투 수준"]
  end
  IN --> GEN["agentq generate / scene-gen<br/>패킷 → loom-agent(Grok) → 검사 → 대기열"]
  GEN --> REV["review approve<br/>(사람 승인)"]
  REV --> OVR["승인 대사 원본<br/>agent-approved.jsonl"]
  OVR --> SS["seed-scenes"] --> SEED["db/seed"] --> EXP["yeardb export"] --> GAME["story.json · text.ko.json"]
```

## 1. 대사 생성 흐름 (히로인 반응)

`python3 db/tools/agentq.py generate --event p3.common.m05 --cast cast.01 [--beats p3.common.m05.b3]`. 비트 × 히로인마다 한 번 돈다. 같은 입력(해시)이 이미 성공했으면 모델을 부르지 않는다(R3 캐시).

```mermaid
flowchart TB
  B["yeardb build · eventsys ranges<br/>(기본 경로일 때 새로 만듦)"] --> P
  P["패킷 v3 (장면 비트)<br/>v2 + sceneContext + castBinding<br/>선택지마다 ruleDelta·ruleTag"] -->|"input_hash<br/>(패킷·페르소나·말투·프롬프트·모델)"| C{"캐시?"}
  C -- 있음 --> Q
  C -- 없음 --> R["bin/loom-agent run<br/>grok · grok-4.6 · xhigh<br/>(등록부 binding 그대로)"]
  R --> F["형식 검사 F001~F021<br/>· 출력 스키마 v3, 해시·ID 일치<br/>· 말투 수준마다 한 줄<br/>· 페르소나 절 인용(#s1…#s11)<br/>· {slot:} 토큰 금지 (F021)"]
  F -->|실패| FX["실패 실행 기록<br/>후보 없음 · exit 2"]
  F --> V["말투 검사기<br/>db/tools/voice<br/>pass·warn·fail"]
  V --> S["점수 규칙 검사<br/>agent_rule → rules.py<br/>match·mismatch·no_rule<br/>꼬리표 ok·conflict"]
  S --> Q["agent.db 대기열<br/>pending 후보 3개"]
  Q --> A["review approve<br/>말투 fail·규칙 없음·꼬리표 충돌은 승인 불가"]
```

| 입력 칸 (패킷 v3) | 어디서 | 메모 |
|---|---|---|
| `situation`, `sceneContext.situationKo`·`moodKo`·`clock`·`weather`·`location`·`present[].role` | `scenes.json` (`eventsys scenes --block`과 같은 함수) | 장면 맥락 v1 계약 그대로([README 4절](docs/design/scene-fill/README.md)) |
| `sceneContext.earlierInEvent` | 같은 사건 앞 장면의 상황 글 | 플레이어가 고른 것은 넣지 않음(한 갈래) |
| `sceneContext.beatBody`·`choicePrompt`·`otherSpeakersByOption` | content.db(시드) 그 비트의 본문·선택 질문, 같은 선택지의 다른 화자 반응 | 반응이 앞뒤와 맞게. 대상 히로인의 기존 줄은 넣지 않음(새로 씀) |
| `sceneContext.modelContext` | 모델 맥락 묶음 그룹 `rules.editing`(`modelctx.block`) | **v6·v7 배치 전용, 기본 아님(2026-11-29 되돌림)**: 기본 `heroine_reaction.v5` 패킷에는 이 칸이 없다. 고치는 규칙 한 글(`editing-rules`, E1~E8)의 글과 sha256. 프롬프트는 −5 서운함·판마다 말투·낱말 고르기 규칙을 되풀이하지 않고 이 글을 가리킨다. 글이 바뀌면 입력 해시가 바뀐다 |
| `castBinding`, `present[].castID·name·roleMBTI` | 시드 `event_slot_candidate`, `speaker.name`, `cast.role_mbti` | 이름은 멤버 자산(이름)뿐. 성격은 넣지 않음 |
| `options[].ruleDelta`·`ruleTag` | `agent_rule` → `rules.score`(`score_table.cell`) | 장면 채우기 작가가 받았던 점수 표와 같은 값. 점수는 여전히 규칙이 정함 |
| `speechTiers`·`affectionStage`·`relation`·`month` | `eventsys ranges` | 말투 수준마다 한 줄 |
| 페르소나 | `db/personas/type.<MBTI>.persona.md` | 유형 문서에서 절 12개를 그대로 복사 + 앵커. 원본 sha256 고정(§5) |
| 말투 프로필 | `db/voice/profiles/*.voice.json` | 등록부 그대로 |

## 2. 장면 생성 흐름

`python3 db/tools/agentq.py scene-gen --event ev.2024-05.festival`. 사건 하나 = 모델 한 번. 모델은 **창작 칸만** 쓴다(제목, 흐름 근거, 장면마다 시각·날씨·빛·장소·자리 역할·상황·분위기·각색). 선택 축(`choiceAxis`)은 템플릿에서 스크립트가 붙인다(지금 25비트 전부 `scenes.json`과 같은 값으로 재현됨을 시험).

```mermaid
flowchart TB
  T["계산기 템플릿<br/>비트 순서·장소·자리·선택·scoreFocus·flow"] --> PK
  L["장소 등록부<br/>(scenes.json이 쓰는 9곳 · 기획서 쪽)"] --> PK
  PG["기획서 추출문<br/>그 쪽의 PAGE 글"] --> PK
  PV["앞 사건 마무리 상황"] --> PK
  PK["장면 패킷 v1<br/>+ 비트마다 choiceAxis (스크립트)"] --> RUN["loom-agent run<br/>grok-4.6 xhigh"]
  RUN --> D["형식 D002~D012<br/>장면 ID·순서 = 템플릿<br/>장소 = 등록부 · 비트 present = 자리<br/>상황 글은 {slot:} 토큰만"]
  D --> SCN["eventsys scenes S001~S009<br/>(초안을 끼운 scenes.json)"]
  SCN --> CAL["계산기 budget R1~R12"]
  CAL --> SQ["scene_candidate 대기열<br/>check pass / fail"]
  SQ --> SA["scenes approve ID --write-source<br/>scenes.json 교체(generatedBy) → seed-scenes(준비 사본) → 검사 → job"]
```

## 3. 승인 → 시드 (DB-03) · 중단 복구 (DB-06)

**한 행에 쓰는 쪽은 하나.** 공통 사건 4개(`p3.common.m03/m05/m07/m10`)의 행은 `seed-scenes`가 만든다. 그래서 `agentq`는 시드를 직접 쓰지 않고 **승인 대사 원본** `docs/design/scene-fill/lines/agent-approved.jsonl`(칸 = 사건 × 비트 × 선택지 × 히로인, 쓰는 쪽은 agentq 하나)에 쓰고, `seed-scenes`가 그것을 읽어 반응 줄을 만든다. 다시 만들어도 승인 대사가 남는다.

| 규칙 | 값 |
|---|---|
| 바꾸기 / 더하기 | 그 히로인의 원고 반응 첫 줄이 있으면 **바꾼다**(같은 줄 ID·순서·등장 조건·`beat_id`). 없으면 원고 반응 뒤에 **더한다**(원고 히로인 줄과 같은 등장 조건). 한 선택지에 말하는 히로인은 둘까지(EV35): 셋째가 되면 승인 거절 |
| 점수 | 쓰지 않는다(lines-only). 점수는 `seed-scenes`가 쓰는 규칙 값 그대로 |
| 말투 수준 | 패킷 첫 수준이 줄의 `base_tier`, 나머지는 `line_variant`. 감정 꼬리표는 `event_line.emotion_tag` |
| 출처 | 쓴 줄마다 `content_provenance`(후보·실행·입력 해시). `review verify`가 원본 ↔ 대기열 ↔ 시드를 맞춘다 |
| 같은 칸 새 승인 | 원본 행을 바꾸고, 앞 후보는 같은 트랜잭션에서 `superseded` |
| 안 되는 것 | 단계 비트의 단계별 반응(R012), `textByFocus` 선택지(3월 b6), 섞인 승인(R013), 시드에 이미 다른 승인이 있는 칸을 `--write-seed` 없이 승인(R016) |

```mermaid
sequenceDiagram
  participant R as review approve --write-seed
  participant S as 준비 사본(임시)
  participant J as approval_job (agent.db)
  participant G as git 파일(원본·시드)
  participant Q as 대기열
  R->>J: 열린 job 되돌리기(recover)
  R->>S: 원본 행 + seed-scenes + load_seed/check_rules
  S-->>R: 바뀔 파일 바이트
  R->>J: job started (이전 바이트 백업, 이전·이후 sha256)
  R->>G: 파일마다 원자 교체
  R->>J: files_written
  R->>Q: 승인 + job done (한 커밋)
  Note over R,Q: 중간에 죽으면 대기열은 안 바뀜.<br/>다음 실행(또는 review recover)이 이후 sha와 같은 파일만 이전 바이트로 되돌림.<br/>다른 바이트면 J002로 멈춤(손 복구)
```

DB-06을 **되돌리기**로 정한 이유: 대기열 커밋이 마지막 단계라, 끝나지 않은 job은 언제나 「대기열은 승인 안 함」이다. 이전 바이트로 되돌리면 파일과 대기열이 다시 맞는다. 이어 하기는 같은 계산을 다시 돌려야 하고 그 사이 원고가 바뀌었을 수 있다.

## 4. 기존 350줄 자동 검토

`python3 db/tools/agentq.py line-review` → [`docs/design/voice/reports/line-review.md`](docs/design/voice/reports/line-review.md). 사람 검토가 아니다. 두 축.

| 축 | 기준(이미 만든 것) | 누가 |
|---|---|---|
| 말투 수준 ↔ 단계 범위 | 말투 검사기(`voice scene-report`와 같은 줄), `eventsys ranges` 단계·말투 수준, 첫 만남 규칙 | 스크립트. 닿는 단계에서 높임·단계 코드 → 「안 맞음」, 판 변형 없음 → 「일부」 |
| 어조 ↔ 장면 분위기·사건 흐름 | 장면 상황·분위기·시간·장소·자리 역할(사건 순서 = 감정 흐름), 줄마다 규칙 점수·꼬리표·단계·말투 판정, 말투 프로필 | 모델(사건마다 한 번). 출력은 줄 ID·축·표시·이유만. 형식 L002~L010 검사 |

두 축 모두 걸린 줄을 「둘 다 안 맞음」으로 따로 보인다. 모델이 못 돈 사건은 「미실행」으로 적고 통과로 세지 않는다.

## 5. 페르소나 등록 · 규칙 점수

- **페르소나 요약** `db/personas/type.{ENFP,INFP,ISTP}.persona.md`: 유형 문서(`docs/research/mbti/types/*.md`, mbti 연구 소유, 고치지 않음)의 1·3·4·5·6·7.3·7.4·7.10·8·9·10·11절을 바이트 그대로 복사하고 제목에 `{#s<절>}`. 머리에 원본 경로·유형 문서 판·sha256. `agentq.py persona build|check`. 등록부 판 `type.v<문서 판>.d1`. 유형 문서가 바뀌면 `check`가 실패하고, 해시가 바뀌어 패킷 캐시도 다시 돈다.
- **규칙 점수 기본값**: `contracts.resolve_rule`이 환경 변수 없이 `eventsys/agent_rule.rule_delta`를 쓴다. 새 규칙이 아니라 `score_table.cell` → `rules.score`(+ `plan`·`may_gain`·`shown`)를 읽는다. 시드 효과 183칸과 모두 같다(시험). 기억 선택지는 실행 기억에 달려 있어 `None`(상태를 지어내지 않음).

## 6. 검사 코드 (새로)

| 코드 | 뜻 |
|---|---|
| F021 | 생성 대사에 `{slot:` 토큰 |
| G001 · G002 · G003 | 녹음 없음(`--canned`) · loom-agent가 실행 ID를 안 줌 · 영수증 없음 |
| P020 · P021 · P030 | 유형 문서 판·절 없음 · 장면이 scenes.json에 없음 · 모르는 설계 사건 |
| D002~D012 | 장면 초안 모양·판·해시·사건·장면 순서·키·시각·장소·등장·글·토큰 |
| L002~L010 | 검토 출력 모양·판·해시·사건·표시 모양·모르는 줄 ID·축/표시·이유 길이·겹침 |
| R012 · R013 · R016 · R020 | 단계별 반응 시드 칸 없음 · 섞인 승인 · 시드에 다른 승인 · 원본 행 키 |
| J001 · J002 · J900 | job 목록 못 읽음 · job 뒤 손으로 바뀐 파일 · 시험용 중단 |
| `ROUTE_ERROR` | 모델 경로 실패(예: 402). 다른 경로로 바꾸지 않는다 |

## 7. 실행 기록

2026-11-27, 이 워크트리(브랜치 `claude/generation-pipeline`). 경로는 HQ 기본 Grok: host `native-grok`, provider `grok`, 요청 모델 `grok-4.7`, 노력 `xhigh`, 보고된 모델 ID `grok-4.7-build`(`exact_model_match=false`: 별칭 요청, 실행 실패 아님). 대기열은 기본 `agent.db`(git 밖). 녹음은 `db/tests/fixtures/agentq_canned/<입력 해시>/`(시험이 오프라인 재생).

| 무엇 | 실행 ID | 걸린 시간 | 입력 해시 | 출력 sha256 | 결과 |
|---|---|---|---|---|---|
| 대사 · 5월 b3 · 새얀 cast.01 | `8b85c830-777b-4fa1-8e93-6de786067a6e` | 306초 | `497382616c82…` (페르소나 `persona.type.ENFP` `538f7d33…`, 말투 `voice.type.ENFP` `b4b5f7c8…`, 프롬프트 v4 `efff312f…`) | `35ac769b…` | 후보 1~3: 말투 pass, 점수 match(−5·0·0), 꼬리표 ok → 승인 |
| 대사 · 5월 b1 · 루아 cast.04 | `7217b2b9-6d0d-4898-ab34-59338039b6a3` | 311초 | `1788dc9c9184…` (페르소나 `persona.type.INFP` `3b05ad99…`, 말투 `voice.cast.cast.04` `a8dcffb0…`) | `ff212ebd…` | 후보 4~6: 해요체·반말 두 판, 말투 pass, 점수 match(−5·+5·0), 꼬리표 ok → 승인 |
| 장면 초안 · 5월 축제 전체 | `c50a4d7b-0620-4d6b-8ca9-cc30906084b4` | 896초 | `a82050f31657…` | `c56dc1a1…` | 형식 통과, S001~S009 문제 0, 계산기 R1~R12 PASS, `scene_candidate` 1 pending(승인 안 함. 미리 보기: scenes.json·event·template_beat 3파일) |
| 대사 검토 · 3월 | `35414772-8c62-4400-b33c-cfb073f7815e` | 544초 | `abfd6212ab95…` | `a2ccd883…` | 표시 2(아래) |
| 대사 검토 · 5·7·10월 | `8d36e096…`, `1c1b78f6…`, `dce947ac…` | 12~26초 | — | — | **402 Payment Required: Grok Build usage balance exhausted**. 다른 경로로 바꾸지 않음 → 보고에 「미실행」 |
| 같은 402 (재시도 전) | `3b30f2c3…`, `b2f7dbc9…`(확인용), `40b60c07…`, `029cf7af…`, `70e28fab…`, `e0d33c85…`, `430614de…` | 5~27초 | — | — | 잔액이 끊겼다 이어졌다 함. 같은 입력을 다시 돌려 성공한 것만 위에 |

**게임에 들어간 생성 대사**(승인 `review approve 1 2 3`·`4 5 6 --write-seed`, `MIYEONSI_SEED_AUTHORITY=db-seed`는 이 워크트리 명령에만; job `a081f78a…`·`fdadee81…` done; `review verify` OK; `seed-scenes` → `yeardb.py export` → `check` OK):

| 줄 ID | 누구 | 규칙 점수 | 바뀐 원고 → 생성 대사 |
|---|---|---|---|
| `p3.common.m05.b3.choice.a.line.002` | 새얀 | −5 (서운함) | 「그건 그런데, 장식은 그냥 두는 거야? 좀 아깝다.」 → 「아, 괜찮아. 고치는 동안 젤 색깔은 나중에 내가 할게.」 |
| `p3.common.m05.b3.choice.b.line.002` | 새얀 | 0 | 「맞아! 누가 밤새 오렸을지도 모르잖아. 테이프 어디 있지?」 → 「어, 응. 장식 옆에 비슷한 색 젤을 모아 둘게.」 |
| `p3.common.m05.b3.choice.c.line.001` | 새얀 | 0 | 「그래, 물어보고 와. 나는 젤 마저 주울게.」 → 「응, 알겠어. 이 젤 색은 내가 마저 맞춰 볼게.」 |
| `p3.common.m05.b1.choice.a.line.003` | 루아 | −5 | 해요체 기본 + 반말 판: 「가격별로 놓으면 문구가 뒤에 남네요. 저는 그게 조금 아쉬워요.」 / 「…남네. 나는 그게 조금 아쉬워.」 |
| `p3.common.m05.b1.choice.b.line.003` | 루아 | +5 (설렘) | 「엽서마다 다른 이야기가 붙는 거군요. 고르던 문구를 그 첫 줄로 두면 좋겠어요.」 / 반말 판 |
| `p3.common.m05.b1.choice.c.line.002` | 루아 | 0 | 「알겠어요. 뒷면 문구는 이어서 고를게요.」 / 반말 판 |

내보낸 곳: `text.ko.json`(`text/<줄 ID>/base`, 루아는 `variants.casual`도), `story.json`은 같은 줄 열쇠를 그대로 가리킴(구조 변화 없음), `year.json`·`annual-bundle.json` 같은 문장. 말투 보고(`scene-fill-draft`)는 승인 줄의 `base_tier`·`line_variant`를 읽게 고쳐 다시 씀: 실제 실패 0, 루아 콘텐츠 할 일 35 → 32.

**3월 자동 검토 표시 2**(모델, [보고](docs/design/voice/reports/line-review.md)): `p3.common.m03.b6.line.001` flow(같이 걸은 사람을 새얀으로 고정. 이 줄은 실제로는 새얀을 고른 때만 나오는 조건 줄이라 오판일 수 있음), `p3.common.m03.b6.choice.c.line.004` tone(실망 꼬리표인데 밝게 끝남). 말투 수준 ↔ 단계 범위: 안 맞음 0, 일부(판 없음) 41 → 승인 뒤 38.

**350줄 자동 검토, `grok-4.6`·`xhigh` (병합 뒤, Founder binding):** `line-review --canned db/tests/fixtures/agentq_canned --live-missing --record …` exit 0, 네 사건 모두 실행(보고 모델 `grok-4.6-build`).

| 사건 | 실행 ID | 걸린 시간 | 표시 |
|---|---|---|---|
| 3월 | `210fea91-3bf6-40f8-8e40-2513a03d3ca3` | 408초 | 4 |
| 5월 | `221ff1e6-4fb9-4bee-8d4c-e933ac656091` | 324초 | 2 |
| 7월 | `a632ea6c-65b4-42b9-99f9-b6be17e13297` | 379초 | 2 |
| 10월 | `ad76c3a5-dec0-43ce-8e17-876758750f96` | 438초 | 1 |

수: 350줄, 단계 안 맞음 0 · 일부 38, 분위기 안 맞음 2(`m03.b6.choice.c.line.004` 새얀 tone: 섭섭한 반응인데 밝게 닫음, `m10.b5.line.004` 서술 flow: 함께 공부한 직후인데 며칠째 혼자 공부했다고 함) · 약함 7 · 미실행 0 · 둘 다 안 맞음 0. 생성 대사 6줄은 표시 없음. 녹음만으로 다시 돌리면 보고가 바이트까지 같다. 위 표의 `grok-4.7` 3월 검토(`35414772…`)와 402 기록은 이전 실행 기록이다.

**main 병합 뒤(2026-11-27, `2812a39`, #51·#52):** 승인 대사 6줄의 원고 쪽 입력(장면·본문·다른 화자 반응·선택지 글)은 바뀌지 않았다. 다만 #52가 사건(짧은 결말)을 더해 단계 범위 입력 해시(`rangeInputHash`)가 `d0436a09…` → `430c8466…`로 바뀌어, 같은 비트의 패킷 해시가 바뀐다(새얀 b3 `497382…` → `fd15d35a…`, 4.7 binding 기준). 승인 줄은 그대로 시드에 남고 `review verify`는 OK, `review stale`은 「range」로 표시한다. 대사 녹음 재생 시험은 이 때문에 「건너뜀」(장면 초안 녹음은 그대로 재생). 실행 binding은 Founder 결정으로 `grok-4.6`·`xhigh`로 바꿨다. 위 실행은 `grok-4.7` 기록이다.

**오프라인 재생**: `python3 db/tests/test_generation_pipeline.py`의 `test_recorded_live_reaction_replays`·`test_recorded_live_scene_draft_replays`가 녹음을 같은 검사로 다시 돌린다(입력이 바뀌면 건너뜀 표시).

## 이번에 바뀐 점

- 2026-11-28 [원고 검토 관문](docs/design-book/parts/review-gate.md): 승인 원본은 끝 상태가 아니다. 생성 대사는 자동 검토 → 사람 결정(CLI·협업) → `gate promote`로 **원고**에 올라가고, 그 칸은 승인 원본에서 지워진다. 패킷은 관계 원본(`db/voice/relations.json`)의 관계·기본 판을 싣고(프롬프트 `heroine_reaction.v5`), 5월 루아 기본 판은 반말(F42). `--route`로 Grok·Claude 경로를 고를 수 있고 기본 binding은 그대로.

- 처음 만든 장. 공통 사건 대사·장면을 스크립트 + 모델로 만들고 검사·승인·시드·내보내기까지 잇는다.
- `agent_registry.json`: 페르소나 3개 등록, 실행 binding을 Founder 결정대로 `grok-4.6`·`xhigh`로(첫 시연 실행은 `grok-4.7`, 영수증은 기록으로 남김).
- 패킷 v3(장면 비트만, 다른 비트는 v2 그대로), 프롬프트 `heroine_reaction.v4`·`scene_draft.v1`·`line_review.v1`.
- `seed-scenes`가 승인 대사 원본을 읽는다. `line_variant`·`content_provenance`의 공통 사건 행도 `seed-scenes`가 쓴다.
- `agent.db`에 `approval_job`·`scene_candidate` 표(더하기만, 후보 표·`user_version` 그대로).
- 말투 보고(`voice scene-report`)가 승인 줄의 `base_tier`·`line_variant`를 읽는다(원고 `registers`는 원고 줄에만).
- 게임에 보이는 것: 5월 b3 새얀 반응 3줄, 5월 b1 루아 반응 3줄(해요체·반말 두 판)이 모델 생성 대사로 바뀜. 점수·구조·세이브 영향 없음.

## 검토할 것

Founder 답(2026-11-27): 승인 대사는 지금은 승인 원본 파일에 두고 다음에 원고 검토 관문을 넣는다 · 점수를 아는 생성 · 장면 생성은 나중에 highlight LangGraph에 붙이므로 `scene-gen`·`scene_candidate`·`scenes approve`를 훅으로 남김 · 관계(말투 수준)는 다음 PR에서 모든 히로인에게 미리 정함 · DB-06 되돌리기 유지 · binding `grok-4.6`·`xhigh`. 남은 질문: 없음.

## 문서

- [기능명세](docs/specs/FUNCTIONAL_SPEC.md)
- [요구사항](docs/specs/REQUIREMENTS.md)
- [아키텍처](docs/ARCHITECTURE.md)
- [DB 아키텍처](docs/DB_ARCHITECTURE.md)
- [ingest 명세](db/INGEST_SPEC.md)
- [대사 자동 검토 보고](docs/design/voice/reports/line-review.md)
