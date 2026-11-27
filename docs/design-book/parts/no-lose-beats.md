# 지는 선택만 남은 비트 없애기 · 선택으로 정해지는 등장

## 한눈에

Founder 플레이 점검(2026-11-27, `main` `14e8ff7`, Haiku 녹화 걷기): 3월 공통 사건 b1~b4에서 모든 히로인에게 0·−5만 남아, 첫 선택지만 고르면 세 히로인 모두 「나쁨」으로 끝났다(나츠는 첫 만남에서). Founder: 「여기서 막지는 말아라 ;;; 저러면 안돼. 이거 다 고쳐놓으세용」. 그리고 b6에서 「루아와 둘만 남았다」인데 화면에 아무도 없었다.

고친 것 두 가지:

1. **모든 비트에 이기는 선택지가 있다.** 계산기에 R11을 더했다: 비트마다 그 비트에 선 히로인 누군가에게 +인 선택지가 하나 이상. 이른 80은 비트를 막지 않고 **한 비트는 한 히로인 쪽**으로 나눠서 맞춘다(F83의 배분). R1~R11 모두 통과.
2. **b6에 같이 걸은 사람이 선다.** 장면의 `@focus`(b5에서 같이 걷기로 한 사람)를 내보내기가 「b5에서 고른 선택지 → 히로인」 표로 풀고, 게임이 고른 선택지로 등장 히로인을 정한다. 못 푸는 등장 역할은 내보내기가 멈춘다.

```mermaid
flowchart LR
  FIX["계산기 자료<br/>prototype.events.json<br/>capSlots: 비트마다 한쪽"] --> ST["score-table"]
  ST --> R11{"R11<br/>비트마다 누군가 +?"}
  R11 -->|"아니면 FAIL"| FIX
  ST --> SEED["seed-scenes"] --> EXP["yeardb export·check"]
  SC["scenes.json<br/>m03.b6 present = @focus"] --> SEED
  EXP -->|"activeCastByChoice<br/>b5 선택지 → 히로인"| GAME["게임 b6<br/>고른 선택지로 등장"]
  EXP -->|"못 풀면 멈춤<br/>(예외 파일에 이유가 있을 때만 통과)"| STOP["export 실패"]
```

## 1. R11: 지는 선택만 남은 비트 없음

규칙(`db/tools/eventsys/budget.py` `lose_only`): 점수표(감정 없는 중립 상태, `capSlots`·함정 적용)에서 비트마다 그 비트에 선 히로인 누군가에게 +인 선택지가 있어야 한다. 앞선 선택에 기대는 선택지는 **모든 경우에 +일 때만** 센다.

| 경우 | 세는 법 | 왜 |
|---|---|---|
| 보통 선택지 | 그 히로인 점수 > 0 | — |
| 기억 선택지(「기억이 있으면 +5」) | 그 비트에 막힌 자리(`capSlots`)가 하나도 없을 때만 | 걷기·공연 기억은 셋 중 누구 것일 수도 있다. 한 자리라도 막히면 그 사람과 걸은 플레이어는 0·0·−5만 본다(5월 b2가 그랬다) |
| `@d` 선택지(흐르는 쪽 히로인) | 두 후보(루아·나츠)가 모두 +일 때만 | 누가 흐르는 쪽인지는 실행 중에 정해진다 |
| `@focus` 비트(b6) | 초점 후보마다 따로 + | 누구와 걸었든 그 사람에게 이기는 선택지가 있어야 한다 |

main 데이터에서 R11은 **FAIL**이다: 3월 b1·b2·b3·b4, 5월 b2·b4, 7월 b2. 바꾼 데이터에서 **PASS**.

세지 않는 것: 실행 중 감정(삐짐은 달랠 때까지 +를 막음)과 등장 변화(10월에 걸은 사람이 없을 때). R11은 설계 데이터의 정적 검사다.

## 2. 비트별 점수 자리 (기본안 A)

`capSlots` = 그 비트에서 +가 0으로 바뀌는 자리. 표는 **+를 받을 수 있는 히로인**이다(−는 그대로 남는다).

| 비트 | main (#48 뒤) | 이번 (기본안 A) | 선택지 |
|---|---|---|---|
| 3월 b1 (새얀만 있음, 함정) | 없음 | 새얀 | 조용히 곁에 있기 +5 (함정 표) |
| 3월 b2 | 없음 | 나츠 | P (첫 만남) |
| 3월 b3 | 없음 | 루아 | F |
| 3월 b4 | 없음 | 나츠 | S |
| 3월 b5 (같이 걷기) | 셋 | 셋 | 그대로 |
| 3월 b6 (권유, 걸은 사람) | 걸은 사람 | 걸은 사람 | 그대로 |
| 5월 b1 | 나츠 | 나츠 | 그대로 |
| 5월 b2 (기억) | 새얀 | 셋 (기억 있는 사람) | 막힌 자리 없음 |
| 5월 b3 | 루아·나츠 | 루아 | F |
| 5월 b4 (함정) | 없음 | 루아 | 뒤에서 돕기 |
| 5월 b5 (마음) | 새얀·나츠 | 흐르는 쪽(루아 또는 나츠) | 새얀 몫은 b2 하나 |
| 7월 b1 | 셋 | 나츠 | — |
| 7월 b2 (기억) | 루아·나츠 | 셋 (기억 있는 사람) | 막힌 자리 없음 |
| 7월 b3 | 셋 | 새얀 | — |
| 7월 b4 (새얀 함정) | 루아·나츠 | 루아 | — |
| 7월 b5 | 루아·나츠 | 나츠 | — |
| 10월 b1~b6 | | 그대로 | |

새얀 +5 기회: 3월 **3**(b1·b5·b6) · 5월 **1**(b2 기억) · 7월 2(b2 기억·b3) · 10월 2 = 합 8(main과 같은 합).

```mermaid
flowchart LR
  subgraph M3["3월 3/29"]
    A1["b1 새얀"] --> A2["b2 나츠"] --> A3["b3 루아"] --> A4["b4 나츠"] --> A5["b5 셋 중 한 명과 걷기"] --> A6["b6 걸은 사람"]
  end
  subgraph M5["5월 5/24"]
    B1["b1 나츠"] --> B2["b2 기억 (셋)"] --> B3["b3 루아"] --> B4["b4 루아"] --> B5["b5 흐르는 쪽"]
  end
  subgraph M7["7월 7/19"]
    C1["b1 나츠"] --> C2["b2 기억 (셋)"] --> C3["b3 새얀"] --> C4["b4 루아"] --> C5["b5 나츠"]
  end
  M3 --> M5 --> M7
```

### 계산기 결과 (기본안 A, `eventsys budget`)

| 검사 | main | 이번 |
|---|---|---|
| R1~R10 | 통과 | **통과** (R3 시작 0·10 측정, 20~40 정보) |
| R11 | (없음, 지금 규칙으로 FAIL) | **PASS** |
| 첫 80 · 시작 0 (opt / letter) | 새얀 9/20·9/20 · 루아 10/25·9/20 · 나츠 9/20·9/20 | 새얀 9/20·9/20 · 루아 **9/20**·9/20 · 나츠 9/20·9/20 |
| 첫 80 · 나츠 시작 10 | 9/20 | 9/20 |
| 앞서 출발(20~40, 정보) | 5/24~7/19 | 5/24~7/19 (루아 30·40은 7/19·6/21 → 5/24) |
| 5·7·10월 호감 · letter 시작 0 | 새얀 40·65·95 · 루아 35·65·100 · 나츠 35·65·100 | 새얀 35·60·90 · 루아 55·70·100 · 나츠 45·65·100 |
| R10 앞쪽 비율 · 시작 0 | 새얀 0.55 · 루아 0.364 · 나츠 0.364 | 새얀 0.55 · 루아 0.522 · 나츠 0.455 (한도 0.6) |
| R10 간격(일) | 새얀 21/21/35/28/28/35/28/35 · 루아 21/21/35/28/28/63/35 · 나츠 21/35/28/28/63/35 | 같음 |

### EV16과 충돌: Founder가 고를 것

3월 b1에는 새얀만 있다. b1에 이기는 선택지를 두면 새얀 +5 기회가 3월에 3개가 된다. 「사건마다 정확히 2개」(EV16, 커맨더 2026-11-27)와 「지는 선택만 남은 비트 없음」을 함께 지키는 배치는 계산기로 찾지 못했다. 세 안의 숫자(같은 루아·나츠 배분 위):

| 안 | 새얀 +5 기회 (3·5·7·10월) | 바꾸는 것 | 계산기 |
|---|---|---|---|
| **A (구현함)** | 3·1·2·2 = 8 | EV16을 「한 해 합 8, 3월은 함정·걷기·권유 3」으로(옛 EV16 추천 `decisions.csv`: 「3월은 함정·걷기·권유 3」) | R1~R11 통과. 새얀 첫 80 시작 0 9/20 |
| B | 2·2·2·2 = 8 | EV16 그대로. 대신 b5에서 새얀과 걸어도 0(b6 권유에서만 +5) | R3·R9·R10·R11 통과, **R4 모름**: `slip1`(한 번 실수)에서 새얀 3월 결론이 「나쁨」 → 화해 값이 미정이라 비관에서 이탈 |
| C | 3·2·2·2 = 9 | 3월만 3 | **R3 실패**: 새얀 opt 시작 0 첫 80 **8/23** (창 9/8 전) |

b1 대신 b5·b6 쪽을 막는 배치는 R11에서 떨어진다(b6은 초점 후보마다 이기는 선택지가 필요하다).

## 3. 선택으로 정해지는 등장 (`@focus`)

```mermaid
flowchart LR
  SJ["scenes.json<br/>m03.b6 present: [@focus]"] --> SS["seed-scenes<br/>template_beat.extra_json.presentRoles<br/>focus_from_beat_id = p3.common.m03.b5<br/>(계산기 틀 derivedSlots.@focus.fromBeat)"]
  SS --> RES["yeardb resolve_present_roles<br/>b5 선택지 favors_slot → event_slot_candidate"]
  RES --> OUT["beats[].activeCastByChoice<br/>b5.choice.a → 새얀<br/>b5.choice.b → 루아<br/>b5.choice.c → 나츠"]
  OUT --> RT["p2_core.current_node<br/>state.choicesMade에서 고름"]
  RES -->|"풀 수 없음"| CHK["check_present_roles<br/>pending_rule_exceptions.json<br/>present_roles_unresolved (이유 필수)"]
```

- 화면 코드에는 캐스트 ID가 없다. 비트 메타(판 5 `beats[]`) 하나로 정한다.
- 내보내기 검사: 장면의 `present` 역할이 슬롯 캐스트로도, 런타임 역할로도 풀리지 않으면 `yeardb export`·`check`가 멈춘다. 일부러 미루는 것은 `db/pending_rule_exceptions.json`의 `present_roles_unresolved`에 `{beatID, role, reason}`으로만 둘 수 있고, 다시 풀리면 그 줄이 남은 것도 실패다(지금 비어 있음).
- 30장면 전수: 슬롯이 아닌 역할은 `m03.b6`의 `@focus` 하나. 마무리 4장면은 `present`가 비어 있다(나인기 밤 정리, 의도).

## 이번에 바뀐 점

- 계산기 R11 추가(`budget.lose_only`, CLI 표에 한 줄). main 데이터에서 실패, 새 데이터에서 통과.
- `capSlots`: 위 2절 표. 3월 b1~b4, 5월 b2~b5, 7월 b1~b5. 10월은 그대로. 같은 길(계산기 자료 → `score-table` → `seed-scenes` → `yeardb export`)로 게임 효과가 바뀜.
- 설계도 [`#f16-runtime`](docs/design-book/parts/f16-runtime.md) EV16 표, [`#affection-cap`](docs/design-book/parts/affection-cap.md) 데이터 표를 지금 값으로 고침.
- 시드 `template_beat`: `m03.b6`에 `presentRoles`·`focus_from_beat_id`. 판 5 `beats[]`에 `activeCastByChoice`(T). `p2_core.current_node`가 읽음.
- 세이브: 새얀 구조 지문 `c9e00f82…` → `78114070…`. ID 인벤토리가 같아 `c9e00f82` 세이브는 추가형으로 열린다(새 이전 줄 없음). F16 합치기 이전 줄(`96e5b67e…`)의 도착을 `78114070…`으로 옮겼다(#48과 같은 방식). `save_compat check` 통과. 루아 슬라이스 `b279f8d0…` 그대로. 세이브 판 6 그대로.
- 같이 다시 만든 것: 새얀 검수 증인(`MBTI_BUDGET_calc.py` → `MBTI_BUDGET.json`, 공통 +5 선택이 3월 b1·b5·b6, 5월 b2, 7월 b2로 바뀜. 20개 모두 첫 80 9/20), 단계 범위 CSV(`ranges`), 말투 장면 보고(진짜 실패 0, 콘텐츠 할 일 루아 35·나츠 6 그대로), phase6 연간 묶음 시험 자료의 원본 해시.

## 확인

러너: 구현은 이 세션(Claude), Python 시험은 Haiku 하위 에이전트. 계산기 실험은 이 세션의 일회 실행.

- `eventsys budget`: R1~R11 통과. main 데이터에 새 R11을 돌리면 FAIL(3월 b1~b4, 5월 b2·b4, 7월 b2).
- `python3 -m unittest discover -s db/tests` 287건 OK(건너뜀 1) · `yeardb.py check` 바이트 일치 · `migrate.py --check` OK(판 14) · `score-table --check`·`ranges --check`(76줄)·`voice scene-report --check` OK · `save_compat.py check` OK(인벤토리 12) · `build_annual_module.py --check` OK.
- 런타임: phase9 `test_scene_fill_flow`(7, 새 b6 등장 시험 포함)·`test_format5`(19)·`test_event_flow`(29)·`test_save_contract`(40)·`test_event_merge`(5) · phase3 `test_year_paths`(11)·`test_annual_continuity`(3) · phase7 `test_all_event_modules`(16)·`test_approved_player_paths`(1) · phase8 `test_pr12_ui_contract`(6)·`test_casanova_eye`(12) — 모두 OK. phase5 `test_annual_module`은 알려진 1건(`test_other_events_still_legacy`, 55 ≠ 51, main에서도 같음)만 실패.
- Ren'Py 8.5.3 lint 오류 없음. 3월 걷기 한 번(3/29 상태 → b1 조용히 · b2 P · b3 F · b4 S · b5 루아와 걷기 · b6 도서관 → 밤 요약), 단언 14개 통과, 거절 0. 끝 호감 새얀 30 · 루아 55 · 나츠 25, 결론 루아·나츠 「좋음」, 새얀 「같음」. 화면: [b1](renpy/phase3-year-runtime/evidence/no-lose-beats/nlb-m03-b1-choice.jpg) · [b5](renpy/phase3-year-runtime/evidence/no-lose-beats/nlb-m03-b5-choice.jpg) · [b6 대사(루아가 섬)](renpy/phase3-year-runtime/evidence/no-lose-beats/nlb-m03-b6-line.jpg) · [b6 선택](renpy/phase3-year-runtime/evidence/no-lose-beats/nlb-m03-b6-choice.jpg) · [마무리](renpy/phase3-year-runtime/evidence/no-lose-beats/nlb-m03-end.jpg) · [밤 요약](renpy/phase3-year-runtime/evidence/no-lose-beats/nlb-night-0329.jpg).
- 걷기 방식: F16 걷기 스크립트를 다시 썼다. 이번 실행에서는 엔진 시험의 합성 클릭이 들쭉날쭉해(같은 클릭이 한 번은 되고 다음엔 안 됨, 다른 세션의 Ren'Py 창도 열려 있었음) 설정 화면은 3/29 상태 주입으로 건너뛰고, 선택은 버튼과 같은 핵심 명령(`commit_captured(command_for(...))`)으로 보냈다. 대사 넘기기와 화면 그림은 실제 엔진 화면이다.
- 안 한 것: 전체 Ren'Py 시험, phase3 `test_presentation`·`tests/shell/test_shell_frame`(main에서 15건씩 실패하는 알려진 문제), 5·7·10월 화면 걷기.

## 검토할 것

1. EV16 충돌: 안 A(구현함) · B · C 중 하나(2절 표).
2. 루아·나츠를 비트마다 한쪽으로 나눈 배치(2절). 3월 b2를 나츠(첫 만남)에 준 것.
3. 5월 b5 새얀 몫을 뺐다(안 A에서 5월 새얀 기회는 b2 기억 하나). 공연 비트에서 새얀을 골라도 0이다.

## 문서
- [계산기 formulas](docs/design/event-system/formulas.md) 4.2·4.3절
- [위키: 호감 속도](docs/wiki/rules/affection-cap.md), [위키: 예산 검사](docs/wiki/rules/budget-check.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md) FS-NLB, [요구사항](docs/specs/REQUIREMENTS.md) FR-NLB, [아키텍처](docs/ARCHITECTURE.md)
- [계산기 자료](db/tools/eventsys/fixtures/prototype.events.json), [장면](docs/design/scene-fill/scenes.json), [예외 파일](db/pending_rule_exceptions.json)
