# 판 5 내보내기·게임 연결

## 한눈에

제작 DB 내보내기 하나(`python3 db/tools/yeardb.py export`)가 게임 콘텐츠 파일을 모두 쓴다. 새로 **구조 파일 `story.json`**(대사 없음)과 **글 표 `text.ko.json`**(열쇠 → 기준 문장 + 해요체·반말 변형), 개발판에만 **집필 메모 `story.notes.json`**을 쓴다. 게임은 「같은 결과 시험」을 통과한 판 5 두 파일을 읽는다. 플레이어에게 보이는 것은 바뀌지 않는다. 기존 세이브는 자동으로 옮겨진다.

기준: 브랜치 `claude/format5-export-50085d`, main `50397e6`. 근거: [런타임·세이브 계약](docs/design/runtime-save-contract/README.md) 18절(RC20~RC23), 17절(F20 말투 수준), F22, F35, F39~F43. 구현: Codex Sol(`gpt-6-sol`, medium). 실행·시험: Codex Luna(`gpt-6-luna`, medium).

```mermaid
flowchart LR
  SEED[(시드 · 정본<br/>db/seed)] --> EXP["yeardb export<br/>내보내기 하나"]
  VP["말투 프로필<br/>db/voice/profiles"] --> EXP
  EXP --> YEAR["year.json<br/>지금 형식 · 남김"]
  EXP --> BUN["annual-bundle.json<br/>같은 실행에서 다시 만듦"]
  YEAR --> CAT4[(지금 카탈로그<br/>year.json + 묶음)]
  BUN --> CAT4
  CAT4 --> CONV["format5.py<br/>노드 그래프 그대로 옮김"]
  CONV --> STORY["story.json<br/>구조만"]
  CONV --> TEXT["text.ko.json<br/>글 표"]
  CONV -.개발판만.-> NOTES["story.notes.json<br/>게임은 안 읽음"]
  STORY --> LOAD["content_loader<br/>빠진·안 쓴 열쇠 검사"]
  TEXT --> LOAD
  LOAD --> CAT5[(판 5 카탈로그)]
  CAT4 --> GATE{같은 결과 시험}
  CAT5 --> GATE
  GATE -->|같음| GAME["게임(script.rpy)<br/>판 5를 읽음"]
```

## 내보내기 하나가 쓰는 파일

한 번 실행이 모든 파일을 계산한 뒤에만 쓴다. 하나라도 실패하면 아무 파일도 바꾸지 않고 1로 끝난다. Unity 협업(#37)의 「저장 → 검사 → 맞춤」 고리도 이 명령을 부른다.

| 파일 | 게임이 읽나 | 내용 | 채널 |
|---|---|---|---|
| `game/data/story.json` | 예(본편) | `format: 5`. 사건 = 펼친 노드 그래프, 모든 글은 `…Key`. 배역 `relation`·`speechTiers` | 모두 |
| `game/data/text.ko.json` | 예(본편) | `format: 1`. 열쇠 → `base`, `baseTier`, `variants`(해요체·반말) | 모두 |
| `game/data/story.notes.json` | 아니오 | 사건의 설명 칸(D): 목적·비트 계약·연출 계약 등 | 개발만 |
| `game/data/year.json` | 개발용만(루아 슬라이스·모듈 검토) | 지금 형식. 배역에 `relation`·`speechTiers`가 더해짐 | 모두 |
| `game/data/narrative/annual-bundle.json` | 아니오(내보내기 재료·시험) | `year.json`에서 펼친 사건 틀. 같은 실행에서 다시 만들어 낡을 수 없음 | 모두 |
| actor JSON ×4 | 예 | 지금과 같음 | 모두 |

- `yeardb.py check`: 위 파일이 모두 시드 내보내기와 바이트까지 같은지 본다(쓰지 않음).
- `yeardb.py export --list`: 쓸 파일 목록만 찍는다.

## 글 열쇠

```mermaid
flowchart LR
  N["대화 노드"] --> Q{DB text_key가 있나<br/>event_line 등}
  Q -->|예| K1["그 열쇠 그대로<br/>p3.saeyan.meet.line.001"]
  Q -->|아니오| K2["line.노드 ID"]
  K1 --> V["baseTier: 시드 base_tier<br/>variants: 시드 line_variant"]
  P["선택 노드"] --> K3["prompt.노드 ID"]
  O["선택지"] --> K4["option.선택지 ID"]
  C["배역·말하는 사람·날짜·사건"] --> K5["cast.ID.name · speaker.ID.name<br/>calendar.ID.title · event.ID.title"]
```

- 두 노드가 같은 열쇠를 쓰면 기준 문장이 같아야 한다(같으면 한 번만 적는다, 다르면 내보내기 실패).
- 지금 시드의 `base_tier`·`line_variant`는 비어 있다. 판이 들어오면 같은 열쇠에 붙는다(대사 생성 단계).

## 말투 수준: 게임과 말투 검사기가 같은 값을 읽는다

말투 프로필(전체 → 유형 → 배역 덮어쓰기)과 시드 `cast.relation`이 한 출처다. 내보내기가 그것을 게임의 `speechTiers` 모양으로 바꿔 `story.json`과 `year.json` 배역에 넣는다. 말투 검사기 `tier_for`는 같은 프로필을 읽는다. 둘이 같은 답을 내는지 시험이 히로인 × 단계 × 달마다 본다.

| 히로인 | 관계 (시드) | 반말로 넘어가는 조건 | 애교 | 근거 |
|---|---|---|---|---|
| 새얀 `cast.01` ENFP | 동기 | 첫 만남 뒤 호감 0부터 | 80 | F35, F39 |
| 루아 `cast.04` INFP | 선배 | 첫 만남 뒤, 호감 40 이상, 2024-05-01부터 | 80 | F41, F42, F43 |
| 나츠 `cast.08` ISTP | **비어 있음** | 동기 기본값으로 계산: 첫 만남 뒤 호감 20 이상 | 80 | F41(기본 동기), 검사기 `RELATION` |

| 프로필 칸 | 게임 칸 |
|---|---|
| `rules[관계].casual.minStage` | `casual.minAffection` |
| `rules[관계].casual.minMonth` (`2024-05`) | `casual.notBefore` (`2024-05-01`) |
| `firstMeeting.until = introduced` | `afterIntroduced: true` |
| `rules[관계].casual.outsideClass` | `politeInClass` |
| `cute.minStage` (80) | `close.minAffection` |

말투 수준 기록 플래그 `tier.casual`·`tier.close`를 시드 관계 플래그에 등록했다(게임이 켜고, 콘텐츠는 쓰지 못함).

## 같은 결과 시험과 전환

```mermaid
flowchart TD
  A["year.json + 묶음 → 지금 카탈로그"] --> CMP
  B["내보낸 story.json + text.ko.json → 판 5 카탈로그"] --> CMP
  CMP{"비교"} --> N1["노드마다 종류·다음·조건·효과·선택지·글·말하는 사람"]
  CMP --> N2["사건 시작점"]
  CMP --> N3["ID 목록 · 규칙 지문<br/>(구조 지문만 다름)"]
  CMP --> N4["증인 경로 해피·조기 종료<br/>명령과 상태가 같음"]
  CMP --> N5["옛 빌드 세이브 → 판 5: migrated"]
  CMP --> N6["책장 회상이 판 5 그래프로 열림"]
  N1 & N2 & N3 & N4 & N5 & N6 --> OK["통과 → script.rpy가 판 5를 읽음"]
```

## 세이브

```mermaid
flowchart LR
  OLD["main 세이브<br/>구조 149614a0…"] --> PREP{불러오기 준비}
  PREP -->|ID 모두 남음 · 규칙 지문 같음<br/>새 플래그 tier.* 추가뿐| MIG["자동으로 옮김<br/>이전 줄 없음"]
  MIG --> RUN["다음 명령에서<br/>말투 수준 플래그를 올림"]
```

- 새 구조 지문: 새얀 `96e5b67e…`, 루아 개발 슬라이스 `39166ae7…`. main의 새얀 `fc91d2b5…`(그 앞 `149614a0…`는 기존 이전 줄을 거쳐)와 루아 `34438494…`에서 추가형 자동 이전. 새 이전 줄 없음.
- 세이브 판(6)은 그대로다. 바뀐 것은 콘텐츠 파일 모양이다.

## 확인

러너: Codex Luna(`gpt-6-luna`, medium, 실행 `eb3fce2f`, 커밋 `8c72afd`)로 첫 회 → Codex 사용 한도(21:06까지)로 막힌 뒤 **Founder 허가로 Haiku 하위 에이전트**(runner: Haiku subagent)가 커밋 `8e54115`(+ 마지막 `format5_ready` 고침)에서 실행. 명령마다 종료 코드 기록.
- `python3 -m unittest discover -s db/tests` — 234건 OK(건너뜀 1). 첫 회 21건 실패(마이그레이션 시험 자료에 말투 플래그 없음, 합성·phase-1 런타임에 판 5 재료 없음) → 고친 뒤 OK
- `yeardb.py check` — 9파일 바이트 일치(`WARN A101` 31·`A102` 15·`F168` 4는 기존 경고) · `export --list` 9줄 · `test_format5_export` 4건 OK
- `migrate.py --check` OK(판 13) · `eventsys ranges --check` OK(76줄) · `voice scene-report --check` OK(진짜 말투 실패 0) · `eventsys validate` OK · 설계도 JSON 2개 OK
- 인벤토리 검사(읽기만): main 새얀 `fc91d2b5…`·`149614a0…` → 새 새얀 `96e5b67e…` 추가형, main 루아 `34438494…` → 새 루아 `39166ae7…` 추가형
- `build_annual_module.py --check` OK · `save_compat.py check` OK(인벤토리 9, 출시 2, 옛 판 4 2, 이전 줄 5)
- 런타임 시험: `test_format5` 19 · `test_save_contract` 40 · `test_event_flow` 29 · `test_speech_tiers` 10 · `test_scene_fill_flow` 4 · phase3 `test_presentation` 25 · `test_year_paths` 11 · `test_annual_continuity` 3 · phase7 `test_all_event_modules` 16 · `test_approved_player_paths` 1 · phase8 `test_pr12_ui_contract` 6 · `test_casanova_eye` 12 · `test_name_colors` 3 — 모두 OK
- Ren'Py 8.5.3(SDK, 한 번에 하나, 직접 실행): lint 오류 없음(본편 판 5 카탈로그가 Ren'Py Python에서 컴파일됨). 3/29 걷기 PASS(단언 13): 판 5 상태로 3/29 달력에서 시작해 실제 화면 클릭으로 새얀 사건 + 장면 채우기 3월 8사건(`m03.entry`~`m03.end`)을 지나 밤 요약까지(선택지 7번 클릭, 대사는 화면 진행). 저녁 일정 「혼자 쉬기」 두 번만 처리기 명령으로 넘김(클릭이 시험 도구에서 잡히지 않음). 화면 2장: 3월 선택지 화면(정보 띠 「맑음 · 15:40 · 경영학관」이 글 표에서), 3/29 밤 요약(새얀·루아·나츠). 3/29 밤 상태: 나츠 `introduced`, 새얀·나츠 `tier.casual`, 구조 지문 `96e5b67e…`. 증거 `renpy/phase3-year-runtime/evidence/format5/`. 걷기 시작 상태(명령 61개)는 엔진 밖에서 같은 `p2_core`로 만들었다. 걷기 스크립트를 고치느라 4번 다시 돌렸다(시험 도구 쪽 문제, 게임 오류 없음).
- 시험이 다시 쓰는 기존 증거 파일 3개(`PHASE3_LEGAL_PATHS.*`, `phase7/approved-player-paths.json`)는 되돌렸다(이 PR과 무관).
- 안 함: 옛 세이브 Ren'Py 실기 불러오기·새 세이브 왕복, 10월까지 걷기, 전체 Ren'Py 시험 묶음, `local_verify.sh` 한 번에 전체, Windows·패키지 빌드.

![3월 선택지 화면 · 정보 띠는 글 표에서](renpy/phase3-year-runtime/evidence/format5/f5-m03-choice.png)

![3/29 밤 요약](renpy/phase3-year-runtime/evidence/format5/f5-night-0329.png)

## 이번에 바뀐 점

- 새 장. 내보내기 하나(`yeardb.py export`)가 판 5 파일까지 쓰고, 게임 본편이 판 5를 읽는다.
- 발견해서 고침: PR 6 시험 변환기는 정보 띠 `sceneInfo`를 버렸고 같은 결과 시험이 사건 칸을 비교하지 않았다. 이제 사건의 S·T 칸을 모두 옮기고 모두 비교한다.
- `year.json` 배역에도 `relation`·`speechTiers`가 들어간다(같은 값).

## 검토할 것

1. 나츠 말투 수준을 관계가 정해질 때까지 동기 기본값(첫 만남 뒤 20)으로 계산해도 되나? 지금은 변형이 없어 화면 변화는 없다. 추천: 예.
2. 옛 생성기(`compile_year.py`, `build_annual_module.py` 독립 실행)와 게임 폴더의 `annual-bundle.json`을 지금 지울까, 루아가 본편에 들어갈 때(RC23)까지 둘까? 추천: 루아 때까지 둠.

## 결정 (커맨더 번호 필요)

- 게임 콘텐츠 파일의 공식 입구는 `yeardb.py export` 하나(모두 아니면 없음). 다른 도구는 이 명령을 부른다.
- 배역 `relation`·`speechTiers`는 말투 프로필 + 시드 관계에서, `year.json`·`story.json` 둘 다에. 관계가 비면 검사기 기본값(동기).
- 판 5 사건은 그래프가 대체하는 칸 말고 S·T 칸을 모두 옮기고 화면 글은 글 표로. 같은 결과 시험이 사건 칸을 모두 비교.
- `year.json`은 개발용 루아 슬라이스·모듈 검토·변환 재료로 남기고, 본편은 판 5만.
- 말투 수준 플래그 두 행은 마이그레이션 없이 시드 값으로. 플래그 없는 옛 시드는 말투 자료·판 5를 내보내지 않는다.
- 판 5 전환에 새 세이브 이전 줄 없음.

## 문서

- [설계 정본: 런타임·세이브 계약](docs/design/runtime-save-contract/README.md) 18절
- [위키: 판 5 콘텐츠 형식](docs/wiki/data/content-format-5.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md) · [요구사항](docs/specs/REQUIREMENTS.md) · [아키텍처](docs/ARCHITECTURE.md) · [DB 아키텍처](docs/DB_ARCHITECTURE.md)
- 코드: [format5.py](db/tools/yeardb/format5.py), [content_loader.py](renpy/phase3-year-runtime/game/content_loader.py), [같은 결과 시험](renpy/phase3-year-runtime/tests/phase9/test_format5.py)
