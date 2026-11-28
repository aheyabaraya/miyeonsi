# 지는 선택만 남은 비트 없애기 · 선택으로 정해지는 등장

## 한눈에

Founder 플레이 점검(2026-11-27, `main` `14e8ff7`, Haiku 녹화 걷기): 3월 공통 사건 b1~b4에서 모든 히로인에게 0·−5만 남아, 첫 선택지만 고르면 세 히로인 모두 「나쁨」으로 끝났다(나츠는 첫 만남에서). Founder: 「여기서 막지는 말아라 ;;; 저러면 안돼. 이거 다 고쳐놓으세용」. 그리고 b6에서 「루아와 둘만 남았다」인데 화면에 아무도 없었다.

고친 것 두 가지:

1. **보이는 비트마다 이기는 선택지가 있다.** 누가 +를 받는지는 비트마다 손으로 적은 자리 목록(`capSlots`)이 아니라 **규칙 하나**가 정한다(`db/tools/eventsys/rules.py` `plan`, PR #50 검토: 손 배치는 사건·비트 생성기와 최종 게임에 맞지 않음). 템플릿에는 정책만 있다: 비트 `scoreFocus`(`shared`/`rotate`), 사건 `pacing.mainChances`(EV16 안 A, Founder 승인). `rotate` 비트는 한 히로인 쪽으로 열리고, 그 히로인이 없으면 **비트를 건너뛴다**(선택·효과 없음). 계산기 R11(보이는 비트마다 누군가 +, 두 배정 × 모든 등장 결과)과 R12(사건마다 보이는 결정 비트 2개 이상)를 더했다.
2. **b6에 같이 걸은 사람이 선다.** 장면의 `@focus`(b5에서 같이 걷기로 한 사람)를 내보내기가 「b5에서 고른 선택지 → 히로인」 표로 풀고, 게임이 고른 선택지로 등장 히로인을 정한다. 못 푸는 등장 역할은 내보내기가 멈춘다.

```mermaid
flowchart LR
  TPL["템플릿 정책<br/>비트 scoreFocus · 사건 pacing.mainChances"] --> RULE["rules.plan (규칙 하나)<br/>배정 · 앞선 기회 수 · 첫 만남 · 9/20 창 · 새얀 몫"]
  RULE --> CALC["계산기<br/>R1~R12"]
  RULE --> ST["score-table"] --> SEED["seed-scenes<br/>효과 · showWhen 조건"] --> EXP["yeardb export<br/>beats[].showWhen"]
  EXP --> GAME["게임 p2_core._settle<br/>showWhen 거짓이면 다음 비트로"]
  SC["scenes.json<br/>m03.b6 present = @focus"] --> SEED
  EXP -->|"activeCastByChoice"| B6["게임 b6<br/>고른 선택지로 등장"]
```

## 1. 규칙: 누가 +를 받나 (`rules.plan`)

입력은 묶인 자리(후보 배정)와 상태 없는 값뿐이다. 계산기·점수표·`seed-scenes`가 모두 같은 함수를 부른다. 데이터에 자리 목록을 쓰면 계산기가 거절한다(`E_CAP_SLOTS`).

| 순서 | 규칙 |
|---|---|
| ① 정책 | 비트 `scoreFocus`: 기억·편들기(같이 걷기·공연)·`@focus` 비트는 `shared`(묶인 자리 모두), 나머지는 `rotate`(한 히로인) |
| ② 새얀 몫 | 사건 `pacing.mainChances`(3월 3 · 5월 1 · 7월 2 · 10월 2)를 기억 비트 → 새얀 혼자 선 비트 → 다른 공유 비트 순으로 쓴다. 남으면 새얀이 + 가능한 `rotate` 비트에 고르게 띄워서(같으면 앞 비트) |
| ③ 나머지 `rotate` 비트 | + 가능한 히로인 중: 그 해 앞선 기회가 가장 적은 사람 → 이 사건이 첫 만남인 사람 → 덜 최근에 고른 사람 → 자리 순서 |
| ④ 9/20 뒤 | 모든 히로인의 창이 열렸으므로 `rotate` 비트는 새얀 밖 모두에게 열림(10월) |
| ⑤ 건너뛰기 | 열린 히로인이 하나도 없는 비트는 건너뛴다: `rotate` 비트, 그리고 몫을 넘어 새얀에게 닫힌 공유 비트(5월 b5). 게임 조건 `showWhen`(열린 히로인 중 하나라도 등장)은 같은 규칙에서 만든다. 모두에게 열린 공유 비트(기억·같이 걷기·권유·아침)는 늘 보인다 |

원형 배정(새얀 `@main` ENFP, 루아 `@a` INFP, 나츠 `@b` ISTP) 결과. 표는 **+를 받을 수 있는 히로인**(−는 그대로):

| 비트 | main (#48 뒤) | 첫 PR 판(손 배치) | 지금(규칙) | 그 히로인이 없으면 |
|---|---|---|---|---|
| 3월 b1 (새얀만 있음, 함정) | 없음 | 새얀 | 새얀 | 건너뜀(3월은 셋 다 있음) |
| 3월 b2 | 없음 | 나츠 | 나츠 (첫 만남) | 건너뜀 |
| 3월 b3 | 없음 | 루아 | 루아 | 건너뜀 |
| 3월 b4 | 없음 | 나츠 | 나츠 | 건너뜀 |
| 3월 b5 같이 걷기 · b6 권유 | 셋 · 걸은 사람 | 같음 | 같음(공유) | — |
| 5월 b1 | 나츠 | 나츠 | **루아** | 건너뜀 |
| 5월 b2 (기억) | 새얀 | 셋 | 셋(공유) | — |
| 5월 b3 | 루아·나츠 | 루아 | **나츠** | 건너뜀 |
| 5월 b4 (함정) | 없음 | 루아 | 루아 | 건너뜀 |
| 5월 b5 (공연) | 새얀·나츠 | 흐르는 쪽 | 흐르는 쪽(공유, 새얀 몫 넘음) | 루아·나츠 둘 다 없으면 건너뜀 |
| 7월 b1 | 셋 | 나츠 | 나츠 | 건너뜀 |
| 7월 b2 (기억) | 루아·나츠 | 셋 | 셋(공유) | — |
| 7월 b3 | 셋 | 새얀 | 새얀 | 건너뜀 |
| 7월 b4 (새얀 함정) | 루아·나츠 | 루아 | 루아 | 건너뜀 |
| 7월 b5 | 루아·나츠 | 나츠 | 나츠 | 건너뜀 |
| 10월 b1·b2·b3·b5 | 루아·나츠 | 같음 | 루아·나츠 | 둘 다 없으면 건너뜀 |
| 10월 b4 (기억) · b6 (아침) | 셋 | 같음 | 셋(공유) | — |

손 배치와 다른 곳은 5월 b1↔b3 하나다(첫 80 날짜는 전체 등장에서 같음). `@a`·`@b`를 바꿔 묶으면 규칙이 캐스트를 따라간다(3월 b2는 여전히 나츠: 첫 만남).

```mermaid
flowchart LR
  subgraph M5["5월 · 새얀만 있을 때"]
    S1["b1 루아 → 건너뜀"] -.-> S2["b2 기억 (보임)"] --> S3["b3 나츠 → 건너뜀"] -.-> S4["b4 루아 → 건너뜀"] -.-> S5["b5 공연 → 건너뜀"] -.-> SE["마무리"]
  end
```

## 2. 계산기 검사

| 검사 | 뜻 | 결과 |
|---|---|---|
| R1~R10 | 그대로 | **모두 통과** (R3 시작 0·10 측정, 20~40 정보) |
| R11 | **실제로 보이는** 비트마다 그 비트에 선 누군가에게 +인 선택지. 원형 배정 + `@a`·`@b` 바꾼 배정 × 등장 결과(3월은 셋, 5·7·10월은 비지 않은 모든 부분집합), 184경우. 기억 선택지는 선 모두가 받을 수 있을 때만, `@d`는 선 흐르는 쪽 후보가 모두 +일 때만, `@focus`는 후보마다 | PASS |
| R12 | 같은 경우마다 사건이 결정 비트 **2개 이상** + 마무리를 보임. 단 새얀(`@main`)만 등장하면 **1개 이상**(Founder 2026-11-27, 안 나) | PASS (새얀 혼자: 5월 1개 b2 · 7월 2개 b2·b3 · 10월 2개 b4·b6) |

| 수치 | main | 첫 PR 판(손 배치) | 지금(규칙 + 건너뛰기 + 안 나) |
|---|---|---|---|
| 첫 80 · 시작 0 (opt / letter) | 새얀 9/20·9/20 · 루아 10/25·9/20 · 나츠 9/20·9/20 | 모두 9/20 | **모두 9/20** |
| 첫 80 · 나츠 시작 10 | 9/20 | 9/20 | 9/20 |
| 앞서 출발(20~40, 정보) | 5/24~7/19 | 5/24~7/19 | 5/24~7/19 |
| 5·7·10월 호감 · letter 시작 0 | 새얀 40·65·95 · 루아 35·65·100 · 나츠 35·65·100 | 새얀 35·60·90 · 루아 55·70·100 · 나츠 45·65·100 | 새얀 35·60·90 · 루아 55·70·100 · 나츠 45·65·100 |
| R10 앞쪽 비율 · 시작 0 | 0.55 · 0.364 · 0.364 | 0.55 · 0.522 · 0.455 | 0.55 · 0.522 · 0.455 (한도 0.6) |
| R10 간격(일) | | | 그대로(새얀 21/21/35/28/28/35/28/35 · 루아 21/21/35/28/28/63/35 · 나츠 21/35/28/28/63/35) |

### 새얀만 등장한 사건 (Founder 판단, 안 나)

새얀만 쫓는 플레이는 루아·나츠가 5월 문턱 아래로 빠져 5·7월에 새얀 혼자 선다. 보이는 비트를 2개로 맞추면 5월에 새얀 기회가 2개(b2 기억 + b5 공연)가 되어 첫 80이 8/23(창 9/8 전)이었다. Founder가 안 나를 골랐다(2026-11-27): 새얀만 등장한 사건은 보이는 결정 비트가 1개여도 된다. 5월 새얀 혼자는 도입 → b2 → 마무리(대사 10줄, 선택 1)이고, R3은 예외 없이 통과한다. (안 가 = 그 한 경우를 R3 예외로 두기, 쓰지 않음.)

계산기 달력 실행은 이제 기억 열쇠 `act.since.<달>`(그 공통 사건 뒤 히로인 자기 활동)을 게임 시드와 같이 켠다. 전에는 게임에서는 켜지고 계산기에서는 안 켜져 7월 b2 기억 보상을 계산기가 놓쳤다(공연 기억이 가려 주던 틈, 안 나에서 드러나 R8이 잠깐 실패).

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

- **(PR #50 검토 뒤) 손 배치 → 규칙:** 비트별 `capSlots`를 모두 지우고 `rules.plan` 규칙 하나로 바꿨다. 템플릿 계약에 정책 두 칸(비트 `scoreFocus`, 사건 `pacing.mainChances`)을 더했다: 계산기 자료(`first-month.event.json`·`prototype.events.json`), 시드(`template_beat.extra_json.scoreFocus`·`showWhenConditionID`, 사건 `extra_json.pacing`, 표 모양 변화 없음), 내보내기는 정책 칸을 빼고 비트 `showWhen` 조건만 낸다.
- **비트 건너뛰기:** `rotate` 비트는 열린 히로인이 없으면 건너뛴다. 게임은 `p2_core._settle`에서 비트의 `showWhen`(판 5 `beats[]`, 구조 S)을 읽어 다음 비트 첫 노드로 간다. 그 비트에서 이미 고른 선택이 있으면(옛 세이브) 그대로 둔다. 건너뛴 비트는 선택·효과·대화 기록이 없다. 계산기는 `rules.shown`으로 같은 규칙을 쓴다.
- **새얀에게 닫힌 공유 비트:** 몫을 넘어 새얀에게 닫힌 공유 비트(5월 b5)도 열린 히로인이 없으면 건너뛴다. 대체(다른 히로인이 없을 때만 + 주기)는 쓰지 않는다(Founder 안 나).
- 계산기 R11을 「보이는 비트」로, 두 배정 × 모든 등장 결과로 넓혔고 R12(보이는 결정 비트 2개 이상, 새얀만 등장하면 1개 이상)를 더했다.
- 계산기 달력 실행이 기억 열쇠 `act.since.<달>`을 게임 시드와 같이 켠다(`simulate.py`, `scene_seed.ACT_SINCE`).
- 세이브: 새얀 구조 지문 `c9e00f82…`(main) → `b30882ad…`(이 PR의 첫 판 `78114070…`은 출시 안 해서 바꿈). ID 인벤토리가 같아 main 세이브는 추가형으로 열리고, F16 합치기 이전 줄의 도착을 옮겼다. 루아 슬라이스 그대로, 세이브 판 6.
- 같이 다시 만든 것: 점수표, 시드, 게임 파일, 단계 범위 CSV, 말투 장면 보고(진짜 실패 0, 콘텐츠 할 일 그대로), 새얀 검수 증인(20개 그대로 첫 80 9/20. 생성기가 다른 히로인 부재 조건이 붙은 효과를 기회로 세지 않게 고침), phase6 묶음 해시.
- (첫 판) 계산기 R11, `@focus` 등장 풀기, 설계도 `#f16-runtime`·`#affection-cap` 표.

## 확인

러너: 구현은 이 세션(Claude), Python 시험은 Haiku 하위 에이전트. 계산기 실험은 이 세션의 일회 실행.

- `eventsys budget`: R1~R12 모두 통과. 첫 PR 판(손 배치)에서 main 데이터로 R11을 돌리면 FAIL(3월 b1~b4, 5월 b2·b4, 7월 b2). 규칙 판에서는 데이터에 자리 목록을 쓰면 계산기가 거절한다.
- Python 시험 결과: PR 본문 「확인」.
- Ren'Py 8.5.3 lint 오류 없음(마지막 게임 파일). 엔진 걷기(합성 클릭 대신 버튼과 같은 핵심 명령, 대사 넘기기·화면은 실제 엔진):
  - 3월(규칙 + 건너뛰기 판, 3월 비트는 안 나 전후 같음, 단언 22개 중): 3/29 상태 → b1 조용히 · b2 P · b3 F · b4 S · b5 루아와 걷기 · b6 도서관 → 밤. 끝 호감 새얀 30 · 루아 55 · 나츠 25, b6에 루아가 섬. [b1](renpy/phase3-year-runtime/evidence/no-lose-beats/nlb-m03-b1-choice.jpg) · [b5](renpy/phase3-year-runtime/evidence/no-lose-beats/nlb-m03-b5-choice.jpg) · [b6 대사](renpy/phase3-year-runtime/evidence/no-lose-beats/nlb-m03-b6-line.jpg) · [b6 선택](renpy/phase3-year-runtime/evidence/no-lose-beats/nlb-m03-b6-choice.jpg) · [마무리](renpy/phase3-year-runtime/evidence/no-lose-beats/nlb-m03-end.jpg) · [밤](renpy/phase3-year-runtime/evidence/no-lose-beats/nlb-night-0329.jpg)
  - 5월 새얀 혼자(안 나 판, 단언 9개 통과, 거절 0): 5/24 상태 주입(루아 10 · 나츠 0) → 도입 → b2 → 마무리 → 밤. b1·b3·b4·b5 건너뜀(선택 기록 없음). 새얀 50 → 55. [b2](renpy/phase3-year-runtime/evidence/no-lose-beats/nlb-m05-b2-choice.jpg) · [마무리](renpy/phase3-year-runtime/evidence/no-lose-beats/nlb-m05-end.jpg) · [밤](renpy/phase3-year-runtime/evidence/no-lose-beats/nlb-night-0524.jpg)
- 안 한 것: 전체 Ren'Py 시험, 7·10월 화면 걷기, phase3 `test_presentation`·`tests/shell/test_shell_frame`(main에서 15건씩 실패).

## 검토할 것

1. 건너뛰는 비트 뒤 대사가 앞 비트를 전제하는 곳(콘텐츠 할 일, 고쳐 쓰지 않음):
   - 5월 b4 「엽서는 젖으면 안 되니까」(b1 부스 진열 전제)
   - 5월 b5 「철수를 마친 사람들」(b4 철수 전제)
   - 5월 마무리 주인공 「바람에, 비에, 하루가 엄청 길었어」(b4 비 전제, 새얀 혼자일 때 b4 건너뜀)
   - 7월 b4 「정문 거리를 빠져나와」(b3 정문 거리 전제)
   - 7월 b5 「도서관이 문을 닫은 뒤」(b4 도서관 전제)
   - 10월 b2·b3 스터디룸 흐름(b1·b2 전제, 루아·나츠 둘 다 없을 때만)

## 문서
- [계산기 formulas](docs/design/event-system/formulas.md) 4.2·4.3·4.4절, [사건 시스템 README](docs/design/event-system/README.md) 2.1·2.3절
- [위키: 호감 속도](docs/wiki/rules/affection-cap.md), [위키: 예산 검사](docs/wiki/rules/budget-check.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md) FS-NLB, [요구사항](docs/specs/REQUIREMENTS.md) FR-NLB, [아키텍처](docs/ARCHITECTURE.md)
- [계산기 자료](db/tools/eventsys/fixtures/prototype.events.json), [장면](docs/design/scene-fill/scenes.json), [예외 파일](db/pending_rule_exceptions.json)
