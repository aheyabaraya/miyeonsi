# 생성 틀 저장 기초와 결정적 검사 (생성 틀 PR 2)

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#frame-storage
설계서: [docs/design/generation-frame/README.md](docs/design/generation-frame/README.md) 5.1·5.2·9·11·12·17절(PR 순서 2)
결정: F150, F152, F153, F157, F158 · 앞 장: [relation-table](relation-table.md) · [model-context](model-context.md)

## 한눈에

카드와 변형 줄이 **들어갈 자리와 검사**를 먼저 만든다. 모델은 부르지 않는다. 카드 글을 쓰는 단계는 PR 3, 줄을 쓰는 단계는 PR 4다.

1. **시드 카드 표**(마이그레이션 016, 시드 판 16 → 17): 승인된 사건 카드 `event_card`와 선택지 카드 `option_card`. 처음엔 비어 있다. 내보내지 않는다.
2. **카드 대기열과 승격**: agent DB `card_candidate`에 초안이 쌓이고, 사람이 승인하면 `card promote` job 하나만 시드에 쓴다.
3. **카드 검사**: 카드의 감정이 규칙 꼬리표와 같은지(option_card.v2, F173; v1 초안은 편함/부담이 규칙 점수 방향과 맞는지), 선택 앞 히로인 말(`leadIn`)이 발화 계획과 같은지, 사건 카드 해시에 묶였는지, 카드가 낡지 않았는지.
4. **줄 칸 키**: agent DB 판 4. 칸 = (단위 종류, 사건, 비트, 자리, 배역) + 변형 키. 본문 줄·도입 첫마디·한마디 종류를 더했다.
5. **계산기**: 사건 입구에서 히로인이 앞 사건에서 들고 올 수 있는 결론·끝 감정(`carryIn`)과, 변형 축별 줄 칸 수.

```mermaid
flowchart TB
  CALC["계산기 eventsys reach<br/>닿는 감정 · 결론 · 끝 감정"] --> DET["cards.deterministic(사건)<br/>carryIn · 관계 이름 · 점수 칸"]
  SCN["앞 사건 끝 장면<br/>scenegen.previous_event"] --> DET
  DET --> DRAFT["카드 초안 (PR 3 모델, 지금은 파일)<br/>card add"]
  DRAFT --> Q[("agent DB card_candidate<br/>check_status ok · hold · fail")]
  Q --> CHK{"카드 검사<br/>계약 · 방향 · leadIn · 해시 · 낡음"}
  CHK -- "fail" --> FIX(["사람: 새 판 card add --revision-of"])
  CHK -- "ok · hold" --> DEC(["사람 결정 card decide"])
  DEC --> JOB["card promote job<br/>사본 검사 → 백업 → 교체 → 대기열 커밋"]
  JOB --> SEED[("시드 event_card · option_card<br/>판 17 · 정본")]
  SEED --> YCHK["yeardb check<br/>카드 다시 검사"]
  SEED -. "읽지 않음" .-> EXP["yeardb export<br/>게임 파일 · 세이브 지문 그대로"]
```

## 카드 저장과 승격

```mermaid
flowchart LR
  P["pending"] -- "card decide approve<br/>(검사 fail이면 거절)" --> A["approved"]
  P -- "reject" --> R["rejected"]
  A -- "같은 칸 새 판 승인" --> S["superseded"]
  A -- "사건 카드가 바뀜 · 다시 검사 fail" --> ST["stale"]
  P -- "사건 카드가 바뀜" --> ST
  A -- "card promote --write-seed" --> SEEDED["시드 행 + promoted_job"]
```

| 곳 | 무엇 | 규칙 |
|---|---|---|
| 시드 `event_card` | 사건 하나에 하나. `contract` `event_card.v1`, `body_json`(비트 목록·`carryIn`·진행·목적·감각·히로인별 상태와 바람·발화 계획), 뼈대·장면·원고 해시 열, `provenance_json` | `event_id` → `event`. 내보내지 않음 |
| 시드 `option_card` | 선택 비트 하나에 하나, 등장 히로인 모두. `body_json`(`leadIn`·선택지마다 플레이어 행동·`fit`·히로인별 묻는 것·이유와 읽기 전용 점수 · 감정 칸; v1은 편함/부담), `event_card_hash` | (`event_id`, `beat_id`) → `choice`, `event_id` → `event_card`. 내보내지 않음 |
| agent DB `card_candidate` | 초안·사람 고침 판(`revision_of`)·검사 결과·결정·승격 job | 승인은 검사 fail이 아닐 때만. 선택지 카드는 승인된 사건 카드와 같은 해시일 때만. (종류, 사건, 비트)마다 승인 하나 |
| `card promote` | 승인되고 아직 시드에 없는 카드 → 시드 두 파일 | 미리 보기가 기본. 사본 시드로 `yeardb` 검사 → `approval_job`(`card_promote`) → 대기열 커밋과 함께 끝. 멈추면 `recover`가 이전 바이트로. 저장소 시드는 `MIYEONSI_SEED_AUTHORITY=db-seed`일 때만 |

- **카드 해시**: `provenance`·`status`를 뺀 카드의 정규 JSON sha256. 대기열과 시드에서 같다. 선택지 카드는 이 값으로 사건 카드에 묶인다.
- 사건 카드 새 판을 승인하면 옛 사건 카드에 묶인 선택지 카드는 `stale`이 되고, 승격 때 시드에서도 빠진다(시드에 묶이지 않은 카드가 남지 않게).

## 카드 검사

| 코드 | 무엇을 막나 | 정도 | 어디서 |
|---|---|---|---|
| C001 · C002 | 칸이 없거나 남음, 값 목록 밖(결론·감정·단계·`fit`, v1 초안의 `feel`) | fail | 대기열 · `yeardb check` |
| C003 | 선택지 카드의 사건 카드 해시·비트·선택·선택지 ID가 사건 카드와 다름 | fail | 둘 다 |
| C004 | `leadIn`이 그 비트의 히로인 본문 차례(발화 계획)와 다름 | fail | 둘 다 |
| C005 | v2: 히로인별 `emotion`·`reachableEmotions`가 값 목록(7감정 + `none`) 안. v1 초안: 편함/부담 ↔ 규칙 점수(comfortable +5 · neutral 0 · burden −5, 기억 선택지는 comfortable·neutral) | fail | 둘 다 |
| C006 | 점수 초점이 닫은 칸(그 비트는 다른 히로인 차례)인데 neutral이 아님 | fail | 둘 다 |
| C007 | `fit`이 ok가 아님(tangled · off_scene) → 이유 필수, 그 선택지의 줄은 멈춤 | hold(승인은 됨) | 둘 다 |
| C008 | 카드 문장에 MBTI 유형 글자나 점수 말(「ENFP라서」, 「+5니까」, 「점수」) | fail | 둘 다 |
| C009 · C010 | 차례 ID(`<비트>.t10`, `<비트>.talk1.a`)·말할 자리·순서, 히로인 목록 | fail | 둘 다 |
| C011 | 뼈대·장면·원고가 카드를 만든 뒤 바뀜(낡은 카드) | 대기열 fail, `yeardb check`는 뼈대만 경고 | 대기열 · `yeardb check` |
| C012 | 결정적 칸이 지금 계산과 다름: 앞 사건 끝 장면, 히로인별 `carryIn`, 비트마다 관계 이름, `ruleDelta`·`closedByFocus`·`reachableGiven` | fail | 대기열 |

7월 b3 선택지 b(「우리끼리 조용한 데 갈까?」)에서 루아·나츠는 점수 초점이 닫아 0이므로 neutral이어야 하고, 새얀은 −5라 burden이어야 한다. 이 선택지가 `tangled`로 걸리는 것은 PR 3에서 모델이 쓴 카드로 본다.

## 줄 칸 키 (agent DB 판 4)

```mermaid
flowchart LR
  V3[("판 3 candidate<br/>(사건, 비트, 선택지, 배역, 단계)")] -->|"열 때 한 번<br/>.v3.bak 백업 · 행·ID 그대로"| V4[("판 4 candidate<br/>unit_kind · event · beat · slot_id · cast · variant_key")]
  V4 --> K["variant_key<br/>'' · stage=40 · given=0 · stage=40|given=0"]
  K --> M["stage 열 = 키의 stage (CHECK)"]
```

| 단위 종류 | 자리 `slot_id` | 배역 | 꼭 있어야 할 것 |
|---|---|---|---|
| `reaction` | 선택지 ID | 히로인 | 비트·선택지·흐름·반응 종류·점수 칸 |
| `beat_line` (새) | 차례 ID | 히로인 | 비트 |
| `entry_line` (새) | `entry` | 히로인 | 사건 |
| `conclusion` | `good`·`same`·`bad` | 히로인 | 사건 |
| `narration` · `option_text` | 차례 ID · 선택지 ID | 없음 | 비트 |
| `aside` (새) | 한마디 ID | 히로인 | 사건 없어도 됨 |

- 변형 키 등록부 v1: `stage`(0·20·40·60·80) → `given`(−5·0·5). 순서·값·중복이 틀리면 거절. 기본 줄은 `''`. 말투 판은 키 밖(줄 안의 `polite`·`casual`).
- 승인 하나는 칸(변형 키 포함)마다다. 같은 반응 칸의 `given=0` 변형은 기본 줄과 따로 승인된다.
- 옛 checkout이 같은 대기열에 `slot_id` 없이 반응을 넣어도 트리거가 선택지 ID로 채운다.

## 계산기: carryIn과 축별 칸 수

```mermaid
flowchart LR
  E5["앞 사건(5월)<br/>입구 호감 범위"] --> R["reach.event_reach<br/>모든 선택지 · 등장 조합 · 흐름 자리<br/>기억 켬/끔 · 미정 양끝"]
  R --> CI["7월 입구 행 carry_in<br/>앞 사건 · 거기 있었나<br/>닿는 결론 · 끝 감정"]
  R --> EM["비트마다 켜져 들어올 수 있는 감정"]
  EM --> F["option_facts<br/>ruleDelta · closedByFocus · reachableGiven"]
  F --> CNT["count axis_cells<br/>기본 + given + stage + 둘 다"]
```

| 사건 | 기본 | + given | + stage | + 둘 다 | 합 |
|---|---|---|---|---|---|
| 3월 개강총회 | 48 | 13 | 18 | 4 | 83 |
| 5월 축제 | 45 | 7 | 36 | 8 | 96 |
| 7월 여름 | 45 | 4 | 27 | 9 | 85 |
| 10월 시험 | 54 | 10 | 18 | 4 | 86 |
| 모아 첫 만남 | 6 | 0 | 0 | 0 | 6 |
| 모두 | 198 | 34 | 99 | 25 | 356 |

- 반응 칸만 센다(선택 비트 × 선택지 × 그 비트에 선 히로인). `given`은 감정만 닿게 하는 값이고 칸마다 최대 하나다(F150). `stage`는 단계 비트에서 닿는 단계 수만큼이다.
- 7월 입구: 세 히로인 모두 앞 사건은 5월 축제, 5월에 없었을 수도 있음, 결론은 좋음·보통·나쁨 모두 닿음. 끝 감정은 새얀 없음·질투, 루아 없음·설렘·질투·감동·삐짐, 나츠 없음·설렘·질투.
- 모아 첫 만남은 앞 사건이 없고, 모든 비트가 「처음 보는 사이」다(F151, PR 1 검토).
- 닿는 값은 계산기의 넓힘 안에서 닿는 것이다. 실제 플레이에서 닿는 집합은 더 작을 수 있다.

## 확인한 것

| 무엇 | 결과 |
|---|---|
| `python3 db/tools/migrate.py` (실제 시드) | `MIGRATED 16 -> 17 steps=016`, 보고 `check: passed`, `outputChange: false`, 내보낸 파일 해시가 PR 1 보고와 같음 |
| 카드가 찬 시드(7월 사건 카드 1 + 선택지 카드 2) | `yeardb check` 통과, 내보내는 파일 전부 바이트 같음, 세이브 `fingerprints`·`rules_fingerprint` 같음 |
| 실제 `agent.db` 사본에서 판 3 → 4 | 약 2초, 후보 259행·ID·내용 그대로, 다른 표 행 수(실행 100·검토 334·읽기 182·결정 17·그래프 238…) 그대로, 외래 키 문제 0 |
| `db/tests/test_generation_frame_storage.py` | 25개 통과 |
| 카드 CLI(사본 대기열·사본 시드) | `card add`(7월 사건 카드 ok, b3 b를 tangled로 둔 선택지 카드 hold) → `decide` → `check` → `promote --write-seed` → `check --seed` OK |

## 알아야 할 것

- **플레이어에게 보이는 변화 없음.** 게임 파일·세이브 무관. 협업 사이트도 바뀌지 않는다(카드 블록은 PR 7).
- **시드 판 17.** 다음 마이그레이션(`event_line.variant_key`)은 017(17 → 18), PR 6.
- **agent DB 판 4.** 이 PR의 코드로 `agent.db`를 처음 열면 `candidate`를 다시 만든다(`.v3.bak` 백업). 실제 대기열은 이 PR에서 열지 않았다. PR 3이 처음 열기 전에 따로 백업한다.
- **설계서보다 더한 것**: `card_candidate.review_status`에 `superseded`(새 판 승인으로 물러난 승인 카드, `stale`과 구별), 검사 상태 `hold`(`fit`이 ok가 아닌 선택지가 있어도 카드 승인은 되고 그 선택지 줄만 멈춤), `candidate`의 반응 전용 칸(흐름·반응 종류·점수 칸)도 반응이 아닌 종류는 비울 수 있게 한 것(PR 4가 또 다시 만들지 않게 같은 다시 만들기에서).
- **`leadIn`의 정의**: 그 비트의 발화 계획 중 히로인 본문 차례(`<비트>.t<키>`, 말할 사람이 서술자가 아님). 대화 선택 답 차례(`talk`)는 선택 뒤라 넣지 않았다.
- **`carryIn`의 「앞 사건」**은 그 히로인이 있을 수 있는 앞 공통 사건이다. 사이의 활동·사다리 결과는 넣지 않았다.
- 계산기 범위 행(`build/eventsys/stage_ranges.jsonl`, git 밖)에 칸 하나가 늘었다. 로컬 파일이 있으면 `python3 -m db.tools.eventsys ranges`로 다시 만든다(안 하면 `ranges --check`가 낡았다고 실패). 패킷은 이 칸을 읽지 않아 입력 해시가 그대로다.

## 이번에 바뀐 점

- 처음 판(2026-11-30).

## 검토할 것

1. 검사 상태 `hold`: `fit`이 ok가 아닌 선택지가 있어도 카드는 승인하고 그 선택지 줄만 멈추는 방식이 괜찮은지.
2. `card_candidate`의 `superseded` 상태 추가.
3. `leadIn`에서 대화 선택 답 차례를 뺀 것.

## 문서

- [설계서](docs/design/generation-frame/README.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md)
- [요구사항](docs/specs/REQUIREMENTS.md)
- [아키텍처](docs/ARCHITECTURE.md)
- [DB 아키텍처](docs/DB_ARCHITECTURE.md)
- [카드 계약 검사](db/tools/yeardb/cards.py)
- [카드 대기열·승격](db/tools/agentq/cards.py)
- [계산기 reach](db/tools/eventsys/reach.py)
- [마이그레이션 016](db/migrations/016_card_tables.py)
- [제작 지도](docs/design-book/db-graph.html)
