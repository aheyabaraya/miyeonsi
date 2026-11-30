# 원고 검토 관문 · 관계 원본 · 협업 검토 · 다중 모델 시험

## 한눈에

> **2026-11-29 갱신(줄 그래프 PR):** 자동 검토 프롬프트가 `manuscript_gate.v3`다: 같은 패킷에 축 `mood`·`flow`·`speech`·`natural`(말로 자연스러운가)과, 점수 계급(+5·0·−5)마다 다른 기준을 갖는 `tone`을 둔다(−5는 감정을 이름으로 말하지 않고 반응으로 보여야 한다). v2(자연스러움 축 하나)는 그대로 저장만 되고 상태 계산에서는 빠진다. 검토는 걸러내기만 한다(fail은 한 번 다시 쓰고 점수 3 이하는 사람 확인); 초안 셋을 점수로 고르는 것은 `--drafts N` 선택이다. 검토 점수가 3 이하(−5는 두 경로 중 낮은 쪽)이면 자동 상태가 `needs_human`(사이트 「사람 확인」)이고, 이는 기계 거절이 아니며 사람의 결정(통과·고쳐서 통과·거절)이 해소다. 자동 상태는 현재 프롬프트의 검토만 본다(옛 v1 검토는 저장만). 자세히는 [line-graph](docs/design-book/parts/line-graph.md).

Founder 결정(2026-11-27): **AI 결과 → 검토 노드 → 통과하면 원고로 올린다.** 승인 원본(`agent-approved.jsonl`)은 이제 끝 상태가 아니다. 생성 대사는 자동 검토(모델 하나, 기존 대사 검토 기준)를 거치고, 사람이 CLI나 **협업 사이트**에서 통과·거절·고쳐서 통과를 고르면, 통과한 후보가 **원고**(`docs/design/scene-fill/lines/*.json`, 작가 원본)의 그 히로인 반응 줄 자리에 들어간다. 시드는 원고만으로 만들어진다. 모든 단계는 같은 **관계 원본**(`db/voice/relations.json`: 히로인마다 관계와 말투 수준 시간표)을 읽는다.

```mermaid
flowchart LR
  REL["관계 원본<br/>db/voice/relations.json<br/>동기·선배 · 첫 만남 · 달마다 기본 판"]
  GEN["생성<br/>agentq generate<br/>패킷 v3 + 관계 블록"] --> CHK["형식 F001~F021<br/>말투 검사기<br/>점수 규칙"]
  CHK --> Q["대기열<br/>pending"]
  Q --> AR["자동 검토 노드<br/>gate review<br/>모델 1회/사건"]
  AR --> HD{"사람 결정<br/>CLI gate decide<br/>또는 협업 사이트"}
  HD -- 거절 --> X["rejected"]
  HD -- "통과 · 고쳐서 통과" --> PR["승격 job<br/>gate promote<br/>(DB-06)"]
  PR --> MS["원고<br/>lines/*.json<br/>generated 블록"]
  MS --> SS["seed-scenes"] --> SEED["db/seed"] --> EXP["export → 게임"]
  REL -.-> GEN
  REL -.-> CHK
  REL -.-> AR
```

## 1. 전체 흐름 (검토 노드 · 협업 단계 · 되돌리기 자리)

```mermaid
flowchart TB
  subgraph DEV["개발자 로컬 (코드·규칙·키는 여기만)"]
    G["generate (registry binding grok-4.6 xhigh)"] --> I["ingest: 형식 · 말투 · 규칙"]
    I --> Q[("agent.db candidate<br/>pending / approved")]
    Q --> R["gate review<br/>검토 패킷 = 대사 검토 패킷 + candidates"]
    R --> GR[("gate_review<br/>모델 판정·점수·표시·영수증")]
    GR --> D1["gate decide (CLI)"]
    GR --> EXQ["gate export → review-queue.json"]
    D1 --> GD[("gate_decision")]
    GD --> P["gate promote --write-manuscript<br/>MIYEONSI_SEED_AUTHORITY=db-seed"]
    P --> J["approval_job manuscript_promote<br/>이전 바이트 백업 → 원자 교체 → 대기열 커밋"]
    J --> M["원고 lines/*.json<br/>+ 승인 원본에서 그 칸 삭제<br/>+ seed 다시 만듦"]
    J -. "중단" .-> RB["review recover<br/>이후 sha 파일만 이전 바이트로"]
    M -. "되돌리기" .-> RV["gate revert --write-manuscript<br/>바꾸기 전 줄로"]
    PULL["collab pull --accept-reviews"] --> GD
  end
  subgraph PUB["공개 사이트 (로그인 없음)"]
    S["원고 검토 화면<br/>후보 · 지금 원고 · 선택지 · 규칙 점수·감정<br/>관계·말투 · 자동 검토"] --> SD["통과 / 거절 / 고쳐서 통과"]
  end
  EXQ --> S
  SD --> CH[("Supabase collab_changes<br/>op = review.decision")]
  CH --> PULL
```

자동 상태(`auto_status`) = 모델 판정 통과 **그리고** 말투 검사기 fail 아님 **그리고** 감정 꼬리표 ok. 자동 상태가 fail이면 사람 통과만으로는 승격하지 않는다(`--over-auto`로 이유를 남겨야 함). 고쳐서 통과는 고친 판을 말투 검사기로 다시 보고, 모델 판정은 그대로 쓴다.

## 2. 관계 원본

| 배역 | 관계 | 첫 만남 (끝나기 전 해요체만, F39) | 3월 | 5월 | 7·10월 | 근거 |
|---|---|---|---|---|---|---|
| 새얀 `cast.01` ENFP | 동기 | `p3.saeyan.meet` (3/8) | 반말 | 반말 | 반말 | EV38, F35(호감 0부터 반말), F41 |
| 루아 `cast.04` INFP | **선배** | `p3.saeyan.meet` (3/8) | 해요체 | **반말 기본 + 해요체 판** | 반말 | EV38, F41, F42(5월부터 호감 40 반말), F43 |
| 나츠 `cast.08` ISTP | 동기 | `p3.common.m03` (3월 사건 끝) | 해요체(첫 만남) | 반말 기본 + 해요체 판 | 반말 | F72, F91, F20(동기 20), F39 |

- **한 곳에 적고, 모두 거기서 읽는다.** 패킷(`sceneContext.relation`, `speechTiers` 첫째 = 기본 판), 말투 검사기 문맥(`relation`, `beforeFirstMeeting`), 장면·짧은 결말 말투 보고, 계산기 `ranges`(관계), 검토 패킷, 협업 사이트. 호감 문턱 숫자는 여전히 말투 프로필에 있다(한 곳).
- `python3 -m db.tools.voice relations --check`가 시드 `cast.relation`, 시드 첫 만남, 프로필 달 조건, 원고 `registers`가 이 파일과 같은지 본다. 다르면 실패.
- **5월 루아 기본 판을 고쳤다.** 시드는 선배, 원고(`registers`)는 반말인데, 생성 패킷은 `['polite','casual']` 고정 순서라 첫째인 해요체가 기본 판(`base_tier`)이 됐다. F42 원문은 「5월 루아 대사 중 호감 40 미만에서도 나올 수 있는 줄의 **해요체 판은 생성 단계가 채운다**」다. 곧 원고의 기본은 반말이고 해요체가 채울 판이다. 관계 원본이 5월 루아 기본 판을 반말로 적고, 패킷이 그 판을 첫째로 둔다(`['casual','polite']`). 이미 승인 원본에 있는 5월 루아 3줄(후보 4~6)은 해요체가 기본으로 들어가 있다. 이 줄들은 원고 검토 관문에서 승격될 때 원고 `registers`(반말)를 기본으로, 해요체를 판으로 옮겨 적는다. 
- 새 배역 자리: `futureCast`에 필요한 칸과 방법을 적었다. 관계 원본에 없는 배역은 패킷이 P022로 멈춘다(추측하지 않음).

## 3. 원고에 들어간 생성 대사 (한 행에 쓰는 쪽은 하나)

```json
{"speaker": "lua", "text": "<원고 registers 판 문장>",
 "generated": {"tiers": {"polite": "<다른 판>"}, "emotionTag": "flutter",
   "candidateID": 5, "runID": "…", "inputHash": "…", "approvedAt": "…",
   "generatedBy": "grok/grok-4.6/xhigh", "reviewedBy": "claude/claude-opus-5-5/xhigh run …",
   "reviewVerdict": "pass", "reviewScore": 4, "decision": "pass", "decidedBy": "…",
   "decisionSource": "collab", "decidedAt": "…", "replaced": {"speaker": "lua", "text": "<바꾸기 전 원고>"}}}
```

| 자리 | 쓰는 쪽 | 읽는 쪽 | 규칙 |
|---|---|---|---|
| 원고 작가 줄 `{speaker,text[,voiceOff]}` | 사람(직접 편집 · `collab apply-changeset`) | seed-scenes, 말투 보고, 협업 사이트 | 그대로 |
| 원고 생성 줄 `{speaker,text,generated}` | **`agentq gate promote` / `gate revert`만** | seed-scenes(기본 판 = 원고 `registers`, 다른 판 = `line_variant`, 꼬리표, `content_provenance`) | 협업 `apply-changeset`은 이 줄을 바꾸면 `PROMOTED_LINE`으로 거절. 사이트에는 잠김으로 보임 |
| 승인 원본 `agent-approved.jsonl` | `review approve --write-seed`(넣기), `gate promote`(그 칸 빼기) | seed-scenes | **한 칸은 승인 원본이나 원고 중 한쪽에만.** 둘 다면 seed-scenes 실패, `review verify`는 `slot_twice` |

같은 자리: 그 히로인의 그 선택지 **첫 반응**을 바꾼다(같은 줄 ID·순서·등장 조건·`beat_id`). 없으면 반응 끝에 더한다(말하는 히로인 둘까지, EV35). `review verify`가 원고 생성 줄 ↔ 대기열(승인 상태, 실행·입력 해시, 줄·꼬리표) ↔ 결정(`promoted_job`) ↔ 시드 출처를 맞춘다.

```mermaid
sequenceDiagram
  participant P as gate promote --write-manuscript
  participant S as 준비 사본(임시)
  participant J as approval_job manuscript_promote
  participant F as git 파일(원고·승인 원본·시드)
  participant Q as 대기열(agent.db)
  P->>J: 열린 job 되돌리기 · review verify 깨끗한지
  P->>S: 원고 줄 바꿈 + 승인 원본 그 칸 삭제 + seed-scenes(lines_dir=사본) + load_seed/check_rules
  S-->>P: 바뀔 파일 바이트
  P->>J: started (이전 바이트 백업, 전후 sha256)
  P->>F: 원자 교체
  P->>Q: 후보 approved(같은 칸 앞 승인은 superseded), 결정 promoted_job, job done (한 커밋)
  Note over P,Q: 중간에 죽으면 대기열은 그대로.<br/>review recover가 이후 sha와 같은 파일만 이전 바이트로.
```

## 4. 협업 사이트 검토 화면

- 개발자: `python3 db/tools/agentq.py gate export --out <tmp>/review-queue.json` → `python3 -m db.tools.collab site --out <tmp>/site --review-queue <tmp>/review-queue.json` → `collab guard`. `deploy.sh`도 같은 순서(배포는 커맨더가 병합 뒤).
- 화면: 머리의 「원고 검토 (n)」. 후보마다 장·장면·선택지, 선택지 문장, **규칙 점수(±5·0)와 감정**, 관계·말투(기본 판, 판 목록), 지금 원고 줄, 후보 판마다 문장, 자동 검토(경로, 통과/안 됨, 점수 1~5, 메모, 표시). 버튼: 통과 · 거절 · 고쳐서 통과(판마다 고칠 칸) · 메모.
- 보내기: `collab_changes`에 새 종류 `review.decision` 한 줄(후보마다), 묶음은 검토 결정만. `new_value = {candidateID, gateKey, decision, lines?, note?}`. 새 마이그레이션 `20261128000000_review_decision.sql`이 연산 목록과 모양 검사를 넓힌다(익명 권한 그대로: 넣기·읽기).
- 가져오기: `collab pull`은 검토 결정을 **보여 주기만** 하고 `new`로 둔다. `collab pull --accept-reviews`(그리고 `MIYEONSI_SEED_AUTHORITY=db-seed`)일 때만 결정 기록 → 승격 job. `gateKey`(후보·검토한 줄·검토 실행)가 지금과 다르면 G060 낡은 결정으로 거절.
- 공개 범위: `site.json`에 `review` 칸이 생겼다(검토 후보 문장·지금 원고 줄·규칙 점수와 감정·관계·검토 메모). 규칙 표·축·프로필·코드는 여전히 없다. `collab guard` 통과(36파일).

## 5. 검토 모델 비교 · 다중 모델 생성 시험

같은 세 패킷(5월 b3 새얀, 5월 b1 루아, 3월 b4 나츠)을 다섯 생성 경로로 만들고, 같은 형식·말투·규칙 검사와 두 검토 경로를 돌렸다. 녹음은 `db/tests/fixtures/agentq_canned_trial/`, 보고는 `agentq.py trial --canned …`가 다시 만든다. 시험 후보는 승인·승격하지 않았다.

- [다중 모델 생성 시험 보고](docs/design/voice/reports/generation-trial.md)
- [검토 모델 비교 보고](docs/design/voice/reports/reviewer-comparison.md)

**생성 경로** (모두 노력 `xhigh`, 2026-11-28 실행. 자동 통과 = 검토 모델 통과 + 말투 fail 아님 + 꼬리표 ok)

| 생성 경로 | 형식 통과 | 후보 | 말투 pass·warn·fail | 규칙 점수·꼬리표 | Opus 검토 자동 통과 · 평균 | Grok 4.6 검토 자동 통과 · 평균 | 걸린 시간 합 | 비용 |
|---|---:|---:|---|---|---|---|---:|---:|
| Grok `grok-4.6` (기본) | 3/3 | 9 | 7·1·1 | 9/9 · 9/9 | 7/9 · 3.56 | 7/9 · 3.56 | 384초 | 안 보임 |
| Grok `grok-4.7` | 2/3 | 6 | 6·0·0 | 6/6 · 6/6 | 6/6 · 3.67 | 6/6 · 4.50 | 774초 | 안 보임 |
| Claude `claude-opus-5-5` | 2/3 | 6 | 6·0·0 | 6/6 · 6/6 | 6/6 · 4.17 | 4/6 · 3.33 | 76초 | $0.65 |
| Claude `claude-sonnet-5-5` | 2/3 | 6 | 5·0·1 | 6/6 · 6/6 | 5/6 · 4.33 | 5/6 · 4.00 | 103초 | $0.38 |
| Claude `claude-haiku-5-5` | 3/3 | 9 | 7·1·1 | 9/9 · 9/9 | 7/9 · 3.44 | 7/9 · 3.22 | 131초 | $0.03 |

- 형식 실패 3: `grok-4.7` 5월 b3 새얀(F019, 판 이름이 패킷과 다름), Opus 3월 b4 나츠(F019, `lines`를 문자열 배열로), Sonnet 3월 b4 나츠(F005, 단계 비트가 아닌데 단계별 반응을 만듦). 형식 실패는 후보가 없어 관문에 가지 않는다.
- 5월 루아는 모든 경로가 반말 기본 + 해요체 판으로 썼다(관계 원본 반영). 3월 나츠는 첫 만남 전이라 해요체만.
- 「−5 서운함」을 수긍·밝게 처리한 새얀 줄(b3 a)이 경로를 가리지 않고 가장 자주 걸렸다(말투 fail은 ASCII 말줄임표·느낌표).

**검토 경로** (같은 검토 패킷·프롬프트·파서, 큐 여섯: 생성 경로 다섯 + 지금 시드에 있는 승인 6줄 사본)

| 검토 경로 | 실행 | 후보 | 모델 통과 | 자동 통과 | 평균 점수 | 실행당 시간 | 비용 합 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Claude `claude-opus-5-5` xhigh (`claude -p`) | 9 | 42 | 40/42 | 37/42 | 3.81 | 55초 | $2.96 |
| Grok `grok-4.6` xhigh (`loom-agent`) | 9 | 42 | 35/42 | 35/42 | 3.76 | 183초 | 안 보임 |

- 판정 일치 37/42, 점수 차 평균 0.48. 판정이 갈린 5건은 모두 −5 반응(새얀 b3 a 4건, 루아 b1 a 1건)이다: 「−5인데 수긍하거나 밝게 넘기는 반응」을 Opus는 약함(통과), Grok은 안 맞음(실패)으로 봤다. Grok이 규칙 점수 축에 더 엄하다. 점수 차가 2인 통과 1건(grok-4.7 나츠 b4 b)은 Grok이 더 높게 봤다.
- 자기 계열 편향의 낌새: Opus는 Opus 생성 6/6 통과, Grok은 같은 줄 4/6. Grok 4.6은 Grok 4.7 생성에 평균 4.50(Opus 3.67). 표본이 작아 결론은 아니다.
- 지금 시드에 있는 승인 6줄(후보 1~6): 두 검토 경로 모두 통과. 새얀 b3 a(−5)만 둘 다 「서운함이 약함」(3점).

## 6. 검사 코드 (새로)

| 코드 | 뜻 |
|---|---|
| P022 | 관계 원본에 그 배역·달이 없음 |
| L011 | 검토 판정 모양·범위(1~5)·「misfit 표시 ⇔ fail」 불일치·후보 빠짐 |
| G020 · G021 · G022 | 장면 채우기 사건 아님 · 원고에 장면/선택지 없음 · 원고 폴더 없음 |
| G030~G035 | 결정 종류 · 상태 · 자동 검토 없음 · 고칠 판 · 고친 판 말투 fail · 검토가 다른 줄 |
| G040~G045 | 통과 결정 없음 · 이미 승격 · 자동 검토 fail(`--over-auto` 필요) · 승인 조건 · 원고 판 없음 · 같은 칸 둘 |
| G050 · G051 | 되돌릴 승격 없음 · 원고 자리가 그 후보가 아님 |
| G060~G062 | 협업 결정 낡음 · 협업 결정 모양 · 협업 결정 승격 실패 |
| `PROMOTED_LINE` | 협업 반영이 원고 생성 줄을 바꾸려 함 |

## 이번에 바뀐 점

- 처음 만든 장. 생성 파이프라인(#53)의 끝을 승인 원본에서 **원고**로 옮기고, 그 앞에 자동 검토 노드와 사람 결정(CLI·협업)을 넣었다.
- 관계 원본 `db/voice/relations.json`과 `db/tools/voice/relations.py`. 패킷 프롬프트 `heroine_reaction.v5`(관계 블록). 검토 프롬프트 `manuscript_gate.v1`.
- 모델 경로 `--route provider:model:effort`(Grok은 `loom-agent`, Claude는 `claude -p`). 등록부 기본 binding은 그대로 `grok-4.6`·`xhigh`.
- `agent.db` 표 `gate_review`·`gate_decision`(더하기만), `approval_job.kind`에 `manuscript_promote`(CHECK 넓힘, 행 보존).
- 협업: 원고 생성 줄 잠금, 사이트 「원고 검토」 화면, 변경 종류 `review.decision`, `collab pull --accept-reviews`.
- 곁가지 고침: `review edit`가 말투 검사기에 프로필 본문을 넘기지 않아 늘 `CTX_PROFILE_MISMATCH`로 fail하던 것.
- 게임에 보이는 것: 없음(이 PR은 원고·시드·게임 자료를 바꾸지 않음. 짧은 결말 말투 보고의 관계 출처 한 줄만 바뀜).

## 검토할 것

PR 본문 「제안하는 결정」 참고: 검토 경로 기본값, 자동 fail일 때 사람 통과 허용(`--over-auto`), 승인 원본의 남은 6줄 처리, 공개 사이트에서 결정 받기(로그인 없음), 원고 생성 줄 편집 규칙, 나츠 기본 판 확정.

## 문서

- [기능명세](docs/specs/FUNCTIONAL_SPEC.md)
- [요구사항](docs/specs/REQUIREMENTS.md)
- [아키텍처](docs/ARCHITECTURE.md)
- [DB 아키텍처](docs/DB_ARCHITECTURE.md)
- [관계 원본](db/voice/relations.json)
- [위키: 원고 검토 관문](docs/wiki/data/review-gate.md)
- [생성 파이프라인 장](docs/design-book/parts/generation-pipeline.md) · [협업 사이트 장](docs/design-book/parts/collab-tool.md)
