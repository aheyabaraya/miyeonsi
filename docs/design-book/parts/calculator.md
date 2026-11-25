# 계산기·예산 검사

## 한눈에

사건 시스템 설계(PR 3)가 정한 계산식과 80점 예산 검사를 Python 도구로 만들었다. 프로토타입 공통 사건 4개(3·5·7·10월)를 읽어 **대사 칸·에이전트 실행 수**를 세고(`count`), 플레이 방식 4가지 × 시작 호감 5묶음으로 10월 경계까지 따라가 **R1~R8**을 판정한다(`budget`). 게임 코드·시드·세이브는 바꾸지 않는다. 제작 순서의 첫 단계다(설계 병합 뒤: 계산기 → 말투 검사기 → 판 5 내보내기 …).

기준: 브랜치 `claude/calculator-e50929`, main `68160ee`. 근거: [formulas.md](docs/design/event-system/formulas.md) 3·4·5절, README 2.3·3·4·5절, prototype.md, F16·F21·F23·F25. 구현: Codex(Sol `gpt-6-sol`, 노력 medium) 2회 실행, Claude 검토.

```mermaid
flowchart LR
  subgraph IN["읽는 것 (모두 읽기만)"]
    M3["3월 사건<br/>first-month.event.json"]
    PX["5·7·10월 사건<br/>fixtures/prototype.events.json<br/>(events_prototype.csv에서 옮김)"]
    SEED["시드 규칙 행<br/>극 점수 · 감정 7 · 함정 44<br/>결론 · 이탈"]
    TYPE["유형 문서 7절<br/>ENFP · INFP · ISTP"]
    YEAR["year.json<br/>새얀 51사건 · 달력"]
  end
  M3 --> MODEL["model.py<br/>읽기·검증"]
  PX --> MODEL
  SEED --> RULES["rules.py<br/>점수 규칙 ①~⑤<br/>유일한 구현"]
  TYPE --> RULES
  MODEL --> COUNT["count.py<br/>대사 칸 · 실행 수"]
  MODEL --> SIM["simulate.py<br/>사건 안 경로 · 사건 사이 정책"]
  RULES --> SIM
  YEAR --> SIM
  SIM --> CONC["conclude.py<br/>결론 · 이탈 · 점검<br/>p2_core와 같은 결과"]
  SIM --> OPEN["open.py<br/>사다리 · 화해 · 등장 · 경계"]
  SIM --> BUD["budget.py<br/>R1~R8"]
  COUNT --> OUT1["count 보고"]
  BUD --> OUT2["budget 보고<br/>밴드별 PASS·FAIL·UNKNOWN"]
```

실행: 저장소 루트에서 `python3 -m db.tools.eventsys count`, `budget`, `validate`(`--json`이면 정렬된 JSON, 같은 입력이면 같은 바이트).

## 대사 칸·실행 수 (count)

formulas 3.1의 고정 기대값을 모두 재현한다. 값은 사건 데이터에서 세고, 작은 묶음 값(사다리 3층 × 2비트, 감정 수 = 시드 행 수, 기억 4, 이별 장면 2)만 따로 읽는다.

| 덩어리 | 칸 |
|---|---:|
| 공통 사건 반응 (비트 × 등장 64 × 3) | 192 |
| 공통 사건 본문 | 22 |
| 도입 첫마디 | 12 |
| 결론 줄 | 36 |
| A·B 사다리 | 48 |
| 화해 사건 | 12 |
| 경고 한마디 | 3 |
| 감정 한마디 | 21 |
| 기억 한마디 | 12 |
| 이별 장면 | 2 |
| **합계** | **360** |

| 값 | 결과 |
|---|---:|
| 비트 × 등장 히로인 | 64 (3월 16 · 5월 15 · 7월 15 · 10월 18) |
| 히로인 실행 | 79 (공통 64 + 사다리 12 + 화해 3) |
| 실행 합계 | 90 (+ 묶음 3 + 서술 8) |
| 비트 본문 초안까지 | 127 |
| 사건 하나 안 경로 | 3월 729 · 5월 243 · 7월 243 · 10월 729 |

3월 `+5면 다음 비트`는 마지막 결정 비트(b6)에 있어 경로 수를 줄이지 않는다. 그래서 729는 「결정 순서 수」이자 「실제 플레이 경로 수」다.

단계 맞춤(EV30) 뒤 값(반응 270, 전체 약 585)은 **아직 내지 않는다**. 비트마다 닿는 호감 단계가 필요한데 그것은 `ranges.py`(이번 범위 밖) 몫이다.

## 예산 검사 한 번 (budget)

```mermaid
flowchart TB
  START["시작: 대상 히로인 × 시작 호감 묶음<br/>0·10·20·30·40 (14쪽 궁합표에서 대표 플레이어 유형)"] --> CAL["year.json 달력을 날짜 순서로"]
  CAL --> LEG["새얀 본편 사건<br/>작가가 정한 점수 그대로"]
  CAL --> COM["공통 사건 4개를 정한 날짜에 끼움<br/>3/29 · 5/24 · 7/19 · 10/25"]
  CAL --> ACT["일정 칸: 정책이 대상 히로인에게 씀<br/>새얀 활동 / A·B 사다리 / 화해"]
  COM --> PRES["도입에서 등장 정하기<br/>prototype 4.3 + 점검 하한"]
  PRES --> SCORE["비트마다 정책이 선택<br/>등장한 히로인 모두 rules.py로 점수"]
  SCORE --> SETTLE["사건 끝: 결론 · 이탈 · 5·7월 점검"]
  SETTLE --> CAL
  LEG --> CAL
  ACT --> CAL
  CAL --> BND["10월 경계: 80 이상 ∧ 이탈·탈락 아님"]
  BND --> TWO{"정해지지 않은 값이 있나?"}
  TWO -->|"있음"| BOUND["두 번 돌림: 비관(−5·기억 없음) / 낙관(+5·기억 있음)<br/>비관에서 통과 → PASS, 낙관에서도 실패 → FAIL, 그 밖 UNKNOWN"]
  TWO -->|"없음"| VERD["PASS · FAIL"]
```

정책(formulas 4.1): `opt` 최적, `letter` MBTI 글자대로, `min` 최소, `slip1` 글자대로 + 관계 품질 −5 한 번(삐짐 → 화해).

### 결과 (main `68160ee` 기준, 2026-11-25)

| 검사 | 0 | 10 | 20 | 30 | 40 | 전체 |
|---|---|---|---|---|---|---|
| R1 도달 (새얀 `letter` 10월 80) | PASS | UNKNOWN* | UNKNOWN* | PASS | PASS | UNKNOWN* |
| R2 함정 상한 | PASS | PASS | PASS | PASS | PASS | **PASS** |
| R3 너무 이른 80 | — | — | — | — | — | UNKNOWN (EV10 미정) |
| R4 이탈 안전 | PASS | UNKNOWN* | UNKNOWN* | UNKNOWN* | PASS | UNKNOWN* |
| R5 이탈 가능 | PASS | UNKNOWN* | UNKNOWN* | PASS | PASS | UNKNOWN* |
| R6 사다리 도달 | PASS | UNKNOWN* | UNKNOWN* | UNKNOWN* | PASS | UNKNOWN* |
| R7 누구에게나 길 | PASS | PASS | PASS | PASS | PASS | **PASS** |
| R8 점검 통과 | PASS | UNKNOWN* | UNKNOWN* | UNKNOWN* | PASS | UNKNOWN* |

\* 「UNKNOWN」의 대부분은 정해지지 않은 값 때문이 아니다. **그 시작 호감 묶음을 주는 플레이어 유형이 궁합표에 없어서** 판정할 대상이 없는 것이다(새얀·루아는 10·20 묶음이 없고, 나츠는 30 묶음이 없다). 지금 도구는 이것을 「해당 없음」으로 따로 표시하지 않고 UNKNOWN에 섞는다(아래 「검토할 것」 3).

비관·낙관 두 번이 거의 모든 칸에서 같은 값을 냈다. 미정 값 6비트(5월 b2·b4, 7월 b2·b4, 10월 b4·b5)는 지금 판정을 바꾸지 않는다.

### 계산기가 찾은 것

| 발견 | 숫자 | 뜻 |
|---|---|---|
| 새얀이 너무 일찍 80 | `opt`: 시작 30·40 → **3/29**(3월 공통 사건), 시작 0 → **5/24** | 3월 예시 사건이 새얀에게 6비트 모두 +5 기회를 준다. EV16(사건당 1~2개)을 아직 적용하지 않은 탓이다. prototype.md 5절의 경고와 같다. EV10을 정하면 R3이 판정된다 |
| 루아·나츠도 3월에 80 | 시작 40 → 3/29 | 등장한 히로인 모두가 같은 선택으로 점수를 받는 구조(확장, F25) 때문에 A·B도 빨리 오른다 |
| 나츠는 `min`으로 이탈하지 않고 탈락 | 시작 10·20: 5월 점검에서 `cut`(탈락)이 먼저 | 이탈 규칙(나쁨 연속 2)이 작동하기 전에 점검이 빼낸다. R5 「이탈 가능」을 「이탈 또는 탈락」으로 볼지 정해야 한다 |
| 함정 상한 | 비트당 1, 사건·히로인당 1, 10월 전 히로인당 1(5월 b4 미정까지 넣으면 2) | 상한 2 이내 |

## 점수 규칙은 한 곳

`rules.py`만 선택 하나의 점수를 계산한다(README 2.3 ①~⑤). 극 점수·감정 이동·허용 점수는 시드(`rule_pole_affection`, `emotion`), 함정은 `type_trap`, 꼬리표는 유형 문서 7.1·7.3, 질투 하한 40은 `first-month.event.json`에서 읽는다. 다른 모듈은 `rules.score`를 부른다. 정해지지 않은 값만 비관·낙관 값으로 채운 뒤 다시 `rules.score`에 넘긴다.

사건 끝 처리(`conclude.py`)는 런타임 `p2_core.py`와 같은 결과를 내는지 시험이 직접 비교한다: 결론(Δ 합, 0~100 자르기 전 값), 나쁨 연속 → 이탈, 좋음이면 연속 지움, 20 이상 → 0이면 이탈, 5·7월 점검 탈락·유력.

## 이번에 바뀐 점

- 새 장. 새 도구 `db/tools/eventsys/`(모듈 7개 + CLI)와 시험 6파일(36건). `db/tests` 전체 172건 통과.
- 5·7·10월 설계 사건을 `db/tools/eventsys/fixtures/prototype.events.json`에 옮겼다(설계 후보, `developmentOnly`). 출처는 `events_prototype.csv`와 prototype.md 2절뿐이고, 표가 정하지 않은 값은 `null`로 남겼다. 배역은 prototype.md의 임시값(새얀 cast.01 ENFP, A 루아 cast.04 INFP, B 나츠 cast.08 ISTP).
- 게임 코드·시드·`year.json`·세이브 변경 없음. 플레이어에게 보이는 변화 없음.
- 제작 지도: `db-flow.json`의 계산기 노드를 고치고(출력이 `count`·`budget` 보고), `db-must-check.md`에 계산기 행과 남은 일을 더했다.

## 검토할 것

1. **EV10**: 「너무 이른 80」 기준 달. 지금 새얀은 최적 플레이로 3월(시작 30·40) 또는 5월(시작 0)에 80이 된다. 기준 달이 정해져야 R3이 PASS·FAIL로 바뀐다.
2. **EV16 적용**: 3월 사건에서 새얀 +5 기회를 6비트 → 1~2비트로 줄일지(prototype.md 2절 방침). 줄이면 first-month 데이터를 고치고 계산기를 다시 돌린다.
3. **「해당 없음」 묶음**: 궁합표에 없는 시작 묶음(새얀 10·20, 나츠 30)은 판정에서 빼고 「해당 없음」으로 따로 보일지. 추천: 예(그러면 R1·R5는 PASS가 된다). 다음 Codex 실행에서 고친다.
4. **R5 읽는 법**: `min` 플레이에서 이탈 대신 점검 탈락이 먼저 오는 경우를 통과로 볼지.

## 문서

- [계산식과 계산기 설계](docs/design/event-system/formulas.md)
- [프로토타입 범위](docs/design/event-system/prototype.md)
- [위키: 예산 검사](docs/wiki/rules/budget-check.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md) · [요구사항](docs/specs/REQUIREMENTS.md) · [아키텍처](docs/ARCHITECTURE.md)
- 코드: [rules.py](db/tools/eventsys/rules.py), [budget.py](db/tools/eventsys/budget.py), [count.py](db/tools/eventsys/count.py)
