# 단계 범위

## 한눈에

계산기에 `ranges.py`를 더했다. 프로토타입 공통 사건 4개에서 **히로인이 말하는 장면(도입과 비트) × 히로인**마다, 그 장면의 선택 직전에 그 히로인의 호감이 **어디부터 어디까지일 수 있는지**와 그때 걸리는 얼굴 단계(0·20·40·60·80)를 낸다. 말투 검사기는 이제 달별 어림표 대신 이 범위로 해요체·반말 판을 검사한다(Founder 결정 F43). 게임 코드·시드·`year.json`·세이브는 바꾸지 않는다.

기준: 브랜치 `claude/stage-ranges-247463`, main `e2de51a`. 근거: [formulas.md](docs/design/event-system/formulas.md) 5.2½, [stage-matching.md](docs/design/event-system/stage-matching.md) 2·8절, F16·F18·F21·F26~F28·F39~F43. 구현: Claude. 실행·시험: Codex Luna(`gpt-6-luna`, medium).

```mermaid
flowchart LR
  subgraph IN["읽는 것 (모두 읽기만)"]
    EV["공통 사건 4개 비트<br/>first-month · prototype fixture"]
    AFF["14쪽 궁합표<br/>히로인마다 시작 호감 0~40"]
    CP["점검·등장 하한<br/>5월 20 · 7월 40 · 10월 75"]
    YEAR["year.json 달력<br/>본편 사건 · 일정 칸"]
    SC["장면 ID<br/>scenes.json · 시드 sourceIDs"]
  end
  AFF --> HI["위 끝: opt 달력 실행<br/>가장 높은 시작 · 낙관"]
  AFF --> LO["아래 끝: min 달력 실행<br/>가장 낮은 시작 · 비관"]
  YEAR --> HI
  YEAR --> LO
  EV --> HI
  EV --> LO
  HI --> ENT["사건 시작 범위"]
  LO --> FL["등장 하한으로 올림"]
  CP --> FL
  FL --> ENT
  ENT --> BEAT["비트마다 rules.score<br/>가장 작은·큰 점수를 더함<br/>0~100 자름"]
  EV --> BEAT
  SC --> ROW["줄: 장면 × 히로인<br/>최소·최대 · 단계 · 칸 · 말투 수준"]
  BEAT --> ROW
  ROW --> JL["build/eventsys/stage_ranges.jsonl"]
  ROW --> CSV["data/stage_ranges_prototype.csv"]
  ROW -->|ranges.rows| VC["말투 검사기 (PR #31)"]
  JL --> AQ["agentq 묶음 (대사 생성)"]
```

실행: 저장소 루트에서 `python3 -m db.tools.eventsys ranges`(두 파일을 씀), `ranges --check`(최신인지만 봄), `ranges --json`(화면에만).

## 범위를 구하는 법

1년 경로를 펼치지 않는다. 계산기가 이미 가진 달력 실행(`budget`과 같은 실행)을 히로인마다 두 번만 돌린다.

| 끝 | 어떻게 | 왜 |
|---|---|---|
| 사건 시작 위 끝 | 그 히로인 대상 `opt` 정책, 궁합표에서 그 히로인의 **가장 높은** 시작 호감, 미정 값 낙관 | 본편 사건·일정 칸·사다리·화해·앞 공통 사건이 모두 실제 규칙대로 들어간 최고값 |
| 사건 시작 아래 끝 | `min` 정책, **가장 낮은** 시작 호감, 비관. 그 달 등장 하한보다 낮으면 하한으로 | 하한 아래면 그 사건에 나오지 않는다(F18) |
| 사건 안 | 비트마다 `rules.score`가 그 히로인에게 줄 수 있는 가장 작은·큰 점수(선택지 3개 × 켜져 있을 수 있는 감정 × 기억 있음·없음 × D 초점)를 더함. 3월 b6(초점 비트)은 초점이 아닐 수도 있어 0도 넣음 | 점수 규칙은 `rules.py` 한 곳 |

이 범위는 **겉 범위**다. 닿는 값은 다 들어 있고, 감정·기억 조합을 모두 허용해 실제로는 닿지 않는 끝값이 조금 섞일 수 있다. 그래서 말투·단계 변형이 빠지는 쪽으로는 틀리지 않는다.

## 결과 (2026-11-26, main `ecec9ef` 병합 뒤)

```mermaid
flowchart LR
  subgraph M3["3월 개강총회 (하한 0)"]
    S3["새얀 0~60 → b6 0~85"]
    L3["루아 0~65 → b6 0~85"]
    N3["나츠 0~40 → b6 0~60"]
  end
  subgraph M5["5월 축제 (하한 20)"]
    A5["도입 20~100 (나츠 ~95)<br/>→ b5 0~100"]
  end
  subgraph M7["7월 계절학기 (하한 40)"]
    A7["도입 40~100<br/>→ b5 20~100"]
  end
  subgraph M10["10월 시험 (하한 75)"]
    A10["도입 75~100<br/>→ b6 50~100"]
  end
  M3 --> M5 --> M7 --> M10
```

| 사건 | 걸리는 단계 (도입 → 마지막 비트) | 단계 수 |
|---|---|---|
| 3월 | 새얀·루아 0~60 → 0~80, 나츠 0~40 → 0~60 | 3~5 |
| 5월 | 셋 다 20~80 → 0~80 | 4~5 |
| 7월 | 셋 다 40~80 → 20~80 | 3~4 |
| 10월 | 셋 다 60~80 → 40~80 | 2~3 |

- 76줄(3월 19 · 5월 18 · 7월 18 · 10월 21). 줄마다 칸 수 합은 [CSV](docs/design/event-system/data/stage_ranges_prototype.csv)의 `cells`.
- **아래 끝은 비트마다 5씩 내려간다.** 매 비트 그 히로인에게 −5가 되는 선택지(반대 극·함정·감정 이동)가 있어서다. 그래서 같은 사건 안에서도 뒤 비트일수록 단계가 많다. 예: 5월은 도입이 하한 20이지만 b5 직전에는 0일 수 있다.
- **위 끝은 5월에 이미 100이다(새얀·루아, 나츠 95).** 시작 40 플레이어가 그 히로인만 챙기면 그렇게 된다. 계산기가 찾은 「이른 80」(F26 알려진 항목, EV16 적용 전)과 같은 원인이다. EV16·EV10이 정해져 비트 값이 바뀌면 `ranges`를 다시 돌리면 된다.
- 3월 새얀 값(0~60 → 0~85)은 stage-matching 2절의 손 계산과 같다. 5월부터는 그 표(4비트판)보다 넓다.

## 말투 수준: 어느 장면에서 해요체와 반말이 둘 다 나오나

관계가 비어 있으면 「해요체·반말 둘 다」다(formulas 5.2½). main(#31·#32 병합 뒤)의 시드 관계는 **새얀 동기(F35, ENFP는 0부터 반말) · 루아 선배(F41·F42: 2024-05부터, 호감 40 이상이면 반말) · 나츠 비어 있음**이다. 범위 파일은 새얀·루아를 말투 검사기 규칙(`tier_for`, 첫 만남까지 해요체 F39)으로 정하고, 나츠는 「둘 다」로 낸다. 말투 검사기는 비어 있는 관계를 동기로 보므로, 아래 나츠 칸은 동기로 넣어 돌린 값이다(임시 사본에서 확인, 저장소에는 안 넣음).

```mermaid
flowchart LR
  subgraph SY["새얀 · 동기"]
    SY1["3·5·7·10월 모든 장면<br/>반말만"]
  end
  subgraph LU["루아 · 선배"]
    LU3["3월: 해요체만<br/>(5월 전)"] --> LU5["5월 도입·b1~b5<br/>둘 다 (20 단계는 해요체)"]
    LU5 --> LU7a["7월 도입·b1<br/>반말만 (40 이상)"]
    LU7a --> LU7b["7월 b2~b5<br/>둘 다 (아래 끝 20)"]
    LU7b --> LU10["10월 모든 장면<br/>반말만"]
  end
  subgraph NA["나츠 · 동기(가정)"]
    NA3["3월: 해요체만<br/>(첫 만남 사건)"] --> NA5a["5월 도입·b1<br/>반말만 (20 이상)"]
    NA5a --> NA5b["5월 b2~b5<br/>둘 다 (아래 끝 15~0)"]
    NA5b --> NA7["7·10월<br/>반말만"]
  end
```

| 히로인 | 해요체·반말이 둘 다 닿는 장면 (판 두 개가 필요) | 하나만 닿는 장면 |
|---|---|---|
| 새얀 (동기) | 없음 | 26장면 모두 반말 |
| 루아 (선배) | **10장면**: 5월 도입·b1·b2·b3·b4·b5, 7월 b2·b3·b4·b5 | 3월 6장면 해요체 · 7월 도입·b1과 10월 7장면, 9장면 반말 |
| 나츠 (동기 가정) | **4장면**: 5월 b2·b3·b4·b5 | 3월 6장면 해요체 · 그 밖 15장면 반말 |

- 둘 다 닿는 이유는 모두 **아래 끝**이다. 루아는 5월 도입 하한이 20(< 40)이고, 7월은 비트마다 −5 선택이 이어지면 b2부터 40 아래로 내려간다. 나츠는 5월 b2부터 20 아래로 내려간다.
- 이 장면들의 지금 초안은 판 하나뿐이다. 말투 검사기는 F43대로 이것을 「콘텐츠 할 일: 판 필요」로 내고(그 사본의 보고: 루아 35줄·나츠 6줄), 실패로 세지 않는다. 판을 쓰는 일은 대사 생성 단계다.
- 나츠 관계가 정해지면(EV38) 시드 `cast.relation`을 넣고 `ranges`를 다시 돌린다. 지금 시드로는 나츠 줄이 「둘 다」로 나간다.

### 말투 검사 보고가 어떻게 바뀌었나

이 브랜치에서 `ranges`를 만든 뒤 `python3 -m db.tools.voice scene-report`를 다시 돌렸다(보고 `docs/design/voice/reports/scene-fill-draft.*`).

| | main (범위 파일 없음) | 이 PR |
|---|---|---|
| 히로인 줄의 단계 근거 | 어림 193줄 (새얀 91 · 루아 77 · 나츠 25) | **계산 193줄** |
| 진짜 말투 실패 | 0 | 0 |
| 콘텐츠 할 일 (판 필요) | 20줄: 루아 5월 도입·b1~b5 | **41줄**: 루아 35(5월 도입·b1~b5 + 7월 b2~b5), 나츠 6(5월 b2~b5) |

늘어난 21줄은 위 표의 「둘 다」 장면과 정확히 같다: 7월 b2부터 루아의 아래 끝이 40 밑으로, 5월 b2부터 나츠의 아래 끝이 20 밑으로 내려가서 해요체 판이 필요해진 줄이다.

**`build/` 파일에 기대지 않는다:** 말투 검사기는 범위를 `db.tools.eventsys.ranges.rows()`로 실행 안에서 계산해 쓴다(jsonl과 같은 줄). 그래서 `build/`가 없는 새 사본에서도 `scene-report --check`가 바로 통과하고, 오래된 jsonl이 남아 있어도 보고는 바뀌지 않는다. 보고 JSON의 `stageRangesInputHash`가 범위 입력을 고정해, 사건·문턱·달력·관계가 바뀌면 `--check`가 낡은 보고로 잡는다.

## 열쇠와 다른 도구

| 칸 | 값 | 쓰는 곳 |
|---|---|---|
| `event_id`, `beat_id` | 설계 사건 ID + 장면 채우기 장면 ID(`m05.b3`, 도입은 `ev.2024-05.festival.entry`) | 말투 검사기가 이 열쇠로 찾는다 |
| `game_event_id`, `game_beat_id` | 시드·게임 ID(`p3.common.m05.b3`, `…b3.b0`) | `agentq` 묶음은 지금 시드 ID로 찾는다 → 이 칸으로 찾게 바꿀 일이 남음 |
| `relation` | 시드 `cast.relation` 그대로 | `agentq`는 `cast.relation`과 다르면 멈춘다(P016) |
| `speech_tiers` | 관계가 비면 둘 다. 있으면 말투 검사기 `tier_for` | `agentq` 묶음, 대사 생성 |
| `input_hash` | 입력 전체 sha256(대사 글은 빼서 문장만 고치면 그대로) | 「오래됨」 판정 |

## 함께 고친 것: 공통 사건을 두 번 세던 문제

장면 채우기(#29)가 공통 사건 4개를 장면마다 게임 사건(`p3.common.m03.b1` 등)으로 `year.json`에 넣은 뒤로, 계산기 달력 실행은 같은 비트를 **두 번** 셌다: 설계 데이터로 한 번(`common`), `year.json` 사본으로 한 번(본편 사건처럼 점수 + 사건 끝 처리). 이번에 사본을 건너뛰게 했다(`scene_seed.owned_event`).

| | main(두 번 셈) | 이번 PR |
|---|---|---|
| 새얀 `opt` 첫 80, 시작 0 | 3/29 | **5/24** (계산기 장에 적힌 값과 같음) |
| 나츠 `min`, 시작 10·20 | 이탈(`dropped`) | **5월 점검 탈락(`cut`)** (계산기 장·F27 설명과 같음) |
| R1~R8 판정 | PASS 7 · R3 UNKNOWN | 같음 |

장면 채우기 때 시험 기대값을 `dropped`로 바꾸며 「F28 값 때문」이라고 적었던 것을 `cut`으로 되돌리고 이유를 적었다.

## 이번에 바뀐 점

- 새 장. 새 모듈 `db/tools/eventsys/ranges.py`, CLI `ranges [--check|--json]`, 시험 `db/tests/test_eventsys_ranges.py`.
- `simulate.run_between_events`에 사건 시작 관찰 고리(`observe`)를 더하고, 장면 채우기 게임 사본을 건너뛴다.
- `data/stage_ranges_prototype.csv`를 손 계산(A·B, 4비트판)에서 계산기 출력으로 바꿨다.
- 게임 코드·시드·`year.json`·세이브 변경 없음. 플레이어에게 보이는 변화 없음.

## 결정 (커맨더 번호 F44~F47)

- **F44** 한 줄 = 히로인이 말하는 장면 × 히로인(도입 장면 포함, 칸 1. 마무리 제외). 열쇠는 설계 사건 ID + 장면 채우기 장면 ID, 시드 ID는 `game_event_id`·`game_beat_id`.
- **F45** 계산법: 사건 시작은 달력 실행(`opt`·가장 높은 시작 / `min`·가장 낮은 시작 + 등장 하한), 사건 안은 비트마다 `rules.score` 최소·최대. 겉 범위.
- **F46** 말투 수준: 관계가 비면 둘 다, 있으면 말투 검사기 `tier_for`. 계산기에 말투 규칙 사본 없음.
- **F47** 계산기 달력 실행은 장면 채우기 게임 사본을 건너뛰고 설계 데이터로 한 번만 센다.

## 남은 일

1. `agentq` 묶음은 아직 범위 줄을 시드 ID(사건, 틀 비트)로 찾아 못 찾는다(P015) → `game_event_id`·`game_beat_id`로 찾게 바꾼다(대사 생성 단계 전).
2. 시드 `template_beat.stage_split`이 단계 비트 4개(3월 b5·5월 b5·7월 b5·10월 b6)도 0이다(`seed-scenes`가 옮기지 않음). 범위 파일은 계산기 비트 데이터의 `stageBeat`를 따른다.
3. 위 끝이 5월에 100(새얀·루아): EV16·EV10이 정해지면 `ranges`를 다시 돌린다.

## 문서

- [계산식과 계산기 설계](docs/design/event-system/formulas.md) 5.2½
- [호감 단계 맞춤](docs/design/event-system/stage-matching.md) 2·8절
- [위키: 단계 범위](docs/wiki/rules/stage-ranges.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md) · [요구사항](docs/specs/REQUIREMENTS.md) · [아키텍처](docs/ARCHITECTURE.md)
- 코드: [ranges.py](db/tools/eventsys/ranges.py), [simulate.py](db/tools/eventsys/simulate.py)
- 출력: [stage_ranges_prototype.csv](docs/design/event-system/data/stage_ranges_prototype.csv)
