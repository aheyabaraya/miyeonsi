# 프로토타입 마무리 · 건너뛴 비트 뒤 대사 · 조기 종료 예외 길

## 한눈에

Founder 지시(2026-11-27): 최소 프로토타입을 빨리 마무리한다. 두 가지를 했다.

1. **건너뛴 비트 뒤 대사:** #50이 건너뛸 수 있게 한 비트를 뒷 대사가 전제하던 곳 7줄과, 해금일이 가을로 옮겨진 새얀 활동(a06)의 첫 줄을 고쳤다. 줄 ID는 그대로이고, 앞 비트가 보였든 건너뛰었든 같은 한 줄로 읽히게 낱말만 바꿨다(조건 줄 없음).
2. **조기 종료 예외 길(짧은 결말):** 루트 히로인(지금은 새얀)이 모두 떠나면 그 자리에서 한 해를 마친다(RC12, 그대로). 이때 남은 히로인 중 호감 80 이상인 사람이 있으면 공통 조기 종료 대신 그 히로인의 「짧은 결말」 사건(도입 → 결정 비트 2개 → 마무리)으로 간다. 80 미만이면 지금처럼 공통 조기 종료다.

```mermaid
flowchart TD
  E["사건 끝<br/>결론 · 이탈 · 점검"] --> D{"루트 히로인이<br/>모두 이탈·탈락?"}
  D -->|아니오| B{"10월 경계 사건?"}
  B -->|예| BD["후보 화면"]
  B -->|아니오| R["다음 일정"]
  D -->|예| Q{"남은 히로인 중<br/>만남 ∧ 이탈·탈락 아님 ∧ 호감 ≥ 80"}
  Q -->|있음| QE["짧은 결말<br/>가장 높은 호감 · 같으면 엔딩 표 순서(루아 → 나츠)"]
  Q -->|없음| EC["공통 조기 종료 (그대로)"]
  QE --> END["엔딩 화면 「루아 · 짧은 결말」"]
  EC --> END2["엔딩 화면 「이른 작별」"]
```

## 1. 건너뛴 비트 뒤 대사

| 곳 | 전 | 지금 | 왜 두 경우 다 맞나 |
|---|---|---|---|
| 5월 b4 루아 | 엽서는 젖으면 안 되니까, 비닐부터 씌울게. | **부스에 내놓은** 엽서는 젖으면 안 되니까, 비닐부터 씌울게. | b1 진열을 못 봤어도 부스에 엽서가 있다는 것을 이 줄이 알려 준다 |
| 5월 b5 서술 | 철수를 마친 사람들이 운동장 무대 앞으로 모였다. | **비 예보에 부스를 일찍 접은** 사람들이 운동장 무대 앞으로 모였다. | b4(철수)를 건너뛰어도 예보와 철수가 이 줄 안에 있다 |
| 5월 마무리 주인공 | 바람에, 비에, 하루가 엄청 길었어. | **종일 바람 불더니 이제 비까지 오네.** 하루가 엄청 길었어. | 바람은 도입에서, 비는 바로 앞 나인기 줄(「예보대로 비 온다」)에서 온다. 새얀 혼자여서 b4를 건너뛰어도 맞다 |
| 7월 b4 서술 | 정문 거리를 빠져나와 도서관 2층 열람실로 왔다. | **더위를 피해** 도서관 2층 열람실로 **들어왔다.** | b3(정문 거리)를 전제하지 않는다 |
| 7월 b5 서술 | 도서관이 문을 닫은 뒤 정문 거리에서 늦은 저녁을 먹고 나오자, 소나기가 쏟아졌다. | **해가 진 뒤** 정문 거리에서 늦은 저녁을 먹고 나오자, 소나기가 쏟아졌다. | b4(도서관)를 전제하지 않는다 |
| 7월 마무리 나인기 | 왔냐. 우산 꼴 보니까 비 제대로 맞았네. | 왔냐. 우산 꼴 보니까 **오는 길에** 비 제대로 맞았네. | (더 찾은 곳) b5 소나기를 건너뛰어도 돌아오는 길의 비로 읽힌다 |
| 10월 b4 서술 | 자정 직전, 바람을 쐬러 도서관 앞 계단에 나왔다. | 자정 직전, **밤늦게까지 이어진 공부를 멈추고** 도서관 앞 계단으로 나왔다. | 루아·나츠가 둘 다 없으면 b1~b3(스터디룸 흐름)이 모두 빠지고 도입(오후 3시) 다음이 이 비트다. 이 줄이 그 사이를 잇는다 |

- 10월 b2·b3은 b1과 같은 히로인(루아·나츠)에게 열리므로 b2·b3이 보이면 b1도 보인다. 둘 다 없을 때는 b1~b3이 함께 빠지고, 이어지는 b4 첫 줄을 고쳤다.
- 고친 곳: 원고 `docs/design/scene-fill/lines/*.json` → `seed-scenes` → `yeardb export`. 줄 ID는 같다(문장 지문만 바뀜).

```mermaid
flowchart LR
  subgraph M5["5월 · 새얀 혼자"]
    a1["도입<br/>바람"] --> a2["b2 기억"] --> a3["마무리<br/>나인기: 예보대로 비 온다<br/>나: 종일 바람 불더니 이제 비까지 오네"]
  end
  subgraph M10["10월 · 루아·나츠 없음"]
    c1["도입 15:00<br/>스터디룸 앞"] -.b1~b3 건너뜀.-> c4["b4 자정 직전<br/>밤늦게까지 이어진 공부를 멈추고"] --> c6["b6 시험 날 아침"]
  end
```

## 2. 새얀 활동의 계절 (F98 해금일)

F98(#48)이 새얀 활동 해금일을 옮겼다(a01 4/19 … a11·a12 1/17). 활동 12개의 본문·선택지·반응을 모두 읽었다. 활동은 해금일부터 1/17까지 열려 있으므로 원고는 처음부터 계절을 단정하지 않게 쓰였다. 어긋난 곳은 하나다.

| 활동 | 해금일 | 어긋남 | 고침 |
|---|---|---|---|
| a06 「철수 뒤 남은 간식」 | 10/25 (초안 5/24 축제 날) | 첫 줄이 축제 부스 철수처럼 읽힘 | `p3.saeyan.a06.line.001`: 「둘이서만 잠깐 열었던 작은 사진 자리를 거두었다」. 축제가 아니라 둘이 연 작은 사진 자리의 정리가 된다. 제목·나머지 줄은 그대로 |

나머지(a01 물에 비친 잎, a03 우산, a04 마른 잎, a08 잎 그림자 등)는 해금일~1/17 어느 날에도 맞는다.

## 3. 조기 종료 예외 길

| 무엇 | 정한 것 | 이유 |
|---|---|---|
| 언제 보나 | **루트 히로인이 모두 떠나는 그 순간 한 번**(사건 끝 RC12 자리, 이별 장면 대기열 뒤 포함) | 「조기 결정 마무리는 그대로」. 그 뒤에는 이어지는 해가 없다 |
| 80 미만이면 | **공통 조기 종료(그대로)** | 루아·나츠에게는 해의 나머지 콘텐츠(루트·사건)가 없고, 해를 이으면 떠난 새얀의 본편 사건이 계속 돈다. RC12(그 자리에서 마무리)를 지킨다 |
| 누가 되나 | 루트 없는 히로인 중 만남(`introduced`) ∧ 이탈·탈락 아님 ∧ 호감 ≥ `rules.quickEnding.minAffection`(80) | 80 = 10월 후보 문턱과 같은 값 |
| 같으면 | 호감이 높은 사람, 같으면 **엔딩 표 순서**(시드 `ending.sort_order`: 루아 → 나츠) | 데이터 순서 하나. 등장 자리 순서(`@a` → `@b`)와 같다 |
| 경계와 순서 | 「모두 떠남」 검사를 10월 경계(후보 화면)보다 **먼저** 본다 | 시험 사건에서 떠나도 빈 후보 화면 대신 그 자리에서 마친다(RC12) |
| 이유 값 | 짧은 결말과 조기 종료 모두 `all_departed` | 새 이유 값 없음 |

```mermaid
flowchart LR
  QJ["quick-endings.json<br/>원고(Claude 초안)"] --> QS["seed-quick-endings"]
  QS --> T["시드 ending(kind quick)<br/>event(type ending) · template_beat<br/>event_line · choice · choice_option"]
  RQ["시드 rule_quick_ending<br/>min_affection 80"] --> EXP
  T --> EXP["yeardb export<br/>rules.quickEnding · endings[]"]
  EXP --> RT["p2_core._after_completion<br/>_quick_ending_id"]
  T --> CALC["계산기 conclude.close_year<br/>budget R13"]
  RQ --> CALC
```

- 런타임 코드에 캐스트 ID가 없다. 후보는 종류 `quick` 엔딩 행에서 온다. 계산기(`conclude.close_year`)와 런타임(`_quick_ending_id`)이 같은 시드 행과 규칙을 읽는다(같은 결과 시험).
- 루아 개발 슬라이스는 규칙과 짧은 결말 사건을 빼고 만든다(F16 흐름이 없는 슬라이스, 구조 그대로).

### 언제 일어날 수 있나

PR #51(F85, 새얀 본편 51사건에도 이탈 켜짐)의 지적: 도서관 → 「내가 다 해 볼게」 두 선택이면 새얀이 **3/29**에 떠나 한 해가 끝난다. 이 날짜에는 남은 히로인이 80일 수 없으므로 공통 조기 종료가 그대로 나온다(예외 길과 같은 판정, 다른 결과). 길 세기 결과는 아래 「확인」.

## 4. 짧은 결말 사건

| 히로인 | 사건 | 엔딩 | 흐름 |
|---|---|---|---|
| 루아 `cast.04` | `p3.lua.ending.quick` 「책 사이의 쪽지」 | `draft.guest.04.quick` 「루아 · 짧은 결말」 | 도입(호숫가 벤치) → b1 쪽지(3) → b2 대답(3) → 마무리(기숙사, 나인기) |
| 나츠 `cast.08` | `p3.natsu.ending.quick` 「고친 것 하나」 | `draft.guest.08.quick` 「나츠 · 짧은 결말」 | 도입(자전거 거치대) → b1 자전거(3) → b2 대답(3) → 마무리(기숙사, 나인기) |

- 대사는 **Claude 초안(writer: Claude (prototype exception route), draft)**, 말투 프로필(루아 `cast.cast.04`, 나츠 `type.ISTP`)과 유형 문서를 따랐다. 별도 파이프라인 PR이 다시 만든다.
- 7월~1월 어느 때나 시작할 수 있어 계절·날짜를 단정하지 않는다(배경 `lake_evening`·`campus_day`·`dorm_evening`). 선택은 반응 대사만 바꾸고 점수가 없다(엔딩 안).
- 마지막 줄은 공통 조기 종료와 같은 방식으로 나인기의 미스터리가 남았음을 말한다.

## 5. 계산기 R13

`python3 -m db.tools.eventsys budget`: **R1~R13 모두 PASS**(R1~R12 수치는 이 PR 전과 같다. 「모두 떠남」 기록은 달력 실행을 멈추지 않는다).

| R13 | 뜻 | 결과 |
|---|---|---|
| 데이터 | 짧은 결말 배역은 루트가 없고, 배역당 하나, 규칙 행이 있다 | PASS |
| 시나리오 8개 | 새얀 이탈 뒤 루아/나츠: 85/60 → 루아 · 60/85 → 나츠 · 85/85 → 루아(엔딩 표 순서) · 85/90 → 나츠 · 70/60 → 공통 조기 종료 · 루아 85 탈락 → 공통 · 루아 85 이탈·나츠 82 → 나츠 · 만나지 않은 85 → 공통 | 8/8 |
| 닿음 | 짧은 결말 히로인마다 10/25까지 80에 닿는 달력 실행이 있다(R9 자료) | PASS |
| 같은 결과 | 계산기 `close_year`와 게임 `_quick_ending_id`가 같은 시나리오에 같은 엔딩(`test_eventsys_quick_ending`) | OK |

INFO — 계산기 달력 실행(정책 opt·letter·min·slip1 × 목표 히로인 3 × 시작 0~40 × 비관·낙관, 완료 80개)에서 새얀이 떠나는 실행과 그 갈래:

| 날짜 | 공통 조기 종료 | 루아 짧은 결말 | 나츠 짧은 결말 | 무엇 때문에 |
|---|---:|---:|---:|---|
| 3/29 | 20 | 0 | 0 | 정책 `min`(가장 낮은 선택): 3/8 도서관 → 3/29 「내가 다 해 볼게」(본편 나쁨 2번, F85) 또는 3월 사건 나쁨 |
| 5/24 | 19 | 0 | 5 | 루아·나츠를 쫓는 실행: 5월 점검에서 새얀 20 미만 → 탈락 → 모두 떠남. 나츠 시작 40 실행은 이미 80 이상 → 나츠 짧은 결말 |
| 7/19 | 1 | 12 | 5 | 7월 점검(새얀 40 미만) 또는 나쁨 2번. 루아·나츠가 80 이상이면 짧은 결말 |
| 합 | 40 | 12 | 10 | 62/80 실행에서 루트 히로인이 떠남. **7/19 전에 끝나는 실행 44개, 가장 이른 날 3/29** |

달력 실행은 「한 히로인만 쫓는 모형 플레이어」다. 루아·나츠를 쫓으면 새얀을 돌보지 않으므로 5/24 점검에서 새얀이 빠지고, 루트가 새얀뿐이라 한 해가 닫힌다. 7/19 전 조기 종료의 대부분(24/44)이 이 경우다.

### 3/29 조기 종료와 「첫 달 유예」 시험 (반영하지 않음)

PR #51 지적(3/8 도서관 → 3/29 「내가 다 해 볼게」로 3/29에 한 해가 닫힘)을 받아, 데이터·규칙으로 3/29 종료를 없애는 안을 계산기로 시험했다: **4/19 전의 나쁨 결론은 「나쁨 1번」(`trend.down1`)을 켜지 않는다.**

| | 3/29 종료 | 5/24 종료 | 7/19 전 종료 합 | R1~R13 |
|---|---:|---:|---:|---|
| 지금 | 20 | 24 | 44 | PASS |
| 첫 달 유예 | 2 | 42 | 44 | PASS |

| 3/29 길 세기(MBTI 16개 모두 같은 비율) | 3/29 종료 길 |
|---|---|
| 지금 | 2,438 / 11,666 (20.9%): 3/8 도서관 → 3/29 「내가 다 해 볼게」 2길(본편에서 바로), 나머지 2,436길은 본편에서 「나쁨 1번」이 켜진 뒤 3월 공통 사건에서 새얀 합 −5 이하(본편 쌍 3가지 × 812) |
| 첫 달 유예 | 시작 새얀 30인 MBTI(ENTJ 등)에서 14 / 13,122, 시작 0·40에서 0(「20을 찍은 뒤 0」 길만 남음) |

유예는 3/29 종료 길을 거의 없애지만(2,438 → 0~14길), 계산기 달력 실행에서는 3/29에 닫히던 실행이 5/24 점검에서 그대로 닫힌다(7/19 전 종료 합 44 그대로, 3/29에 남는 2개는 「20을 찍은 뒤 0」 길). 원인은 첫 달이 아니라 「루트가 새얀 하나뿐이고 점검이 새얀에게도 걸린다」는 구조이므로 이 PR에는 넣지 않았다(검토할 것 5·6). PR #51의 3/29 고정 시험은 그대로 맞다.

## 6. 세이브

- 새얀 구조 지문 `b30882ad…`(main) → **`b1a290f4…`**. 규칙(`rules.quickEnding`)이 구조라 추가형으로 열리지 않으므로 검토한 이전 줄 하나(`mapped`, `idMap {}`, `castChanges {}`, `rulesPolicy: applyForward`)를 더했다. ID는 지우거나 바꾸지 않았다. 옛 세이브의 관계·호감·커서·완료 기록은 그대로이고, 지난 판정은 다시 하지 않으며, 다음 사건 완료부터 새 규칙이 돈다. `b30882ad` 인벤토리는 남긴다.
- 루아 슬라이스 `b279f8d0…` 그대로(슬라이스는 규칙·짧은 결말 엔딩·사건을 빼고 만든다). 세이브 판 6 그대로.
- 대사 고침(7줄 + a06)은 문장(T)만 바뀐다. 줄 ID 그대로.
- `save_compat.py check`: 인벤토리 13, 출시 2, 옛 판 4 2, 이전 줄 8 — OK.
- 시드 판 14 → 15(마이그레이션 `014_quick_ending.py`, 빈 표 `rule_quick_ending`만 더함, 형식만). 세이브 판과 별개.

## 이번에 바뀐 점

- 원고: 장면 채우기 대사 7줄(5월 b4·b5·마무리, 7월 b4·b5·마무리, 10월 b4), 시드 새얀 활동 `p3.saeyan.a06.line.001`. 새 원고 `docs/design/quick-ending/quick-endings.json`(루아·나츠, 54줄).
- 시드·DB: 엔딩 종류 `quick`(CHECK 두 줄 교체, `UNIQUE (cast_id, kind)`), 규칙 표 `rule_quick_ending`, 판 15. 생성기 `eventsys/quick_seed.py`(`seed-quick-endings`). 내보내기 `rules.quickEnding`과 검사(규칙 없음·루트 배역·중복 배역·사건 불일치는 실패).
- 런타임: `p2_core._quick_ending_id`, `_after_completion`(모두 떠남을 경계보다 먼저), 컴파일 검사, `validate_state`(kind `quick` = 이유 `all_departed`, 루트 없음). 엔딩 제목 「<히로인> · 짧은 결말」(`screens.rpy`, `p2_presentation`). `lua_loader`가 짧은 결말을 뺀다. 이름 토큰 조사에 `에게서`(고정형)를 더했다(`name_tokens.py`·`yeardb/tokens.py`).
- 계산기: `conclude.close_year`·`all_departed`, 달력 실행 `allDeparted`, R13.
- 말투: `voice quick-report [--check]`, 보고 `docs/design/voice/reports/quick-ending-draft.*`. 장면 채우기 보고 다시 씀.
- 세이브: 위 6절.
- 시험: `db/tests/test_eventsys_quick_ending.py`, `tests/phase9/test_quick_ending.py`, 판 15·사건 수를 고정한 기존 시험 맞춤.
- 문서: 기능명세 FS-QUICK, 요구사항 FR-QUICK, 아키텍처·DB 아키텍처, 런타임·세이브 계약 24절, 위키 [짧은 결말](docs/wiki/rules/quick-ending.md), 제작 지도(흐름 노드 「짧은 결말 원고」, 다음으로·R13·말투 노드, 항상 확인할 것 두 줄).

## 확인

러너: 구현 Codex Sol(`gpt-6-sol`, medium, loom-agent run `d3ce8681`) + 검토·대사·문서·Ren'Py(Claude). Python 시험은 Codex Sol이 모듈 하나씩 돌렸고(아래), 마지막 대사 고침 뒤 4개 모듈을 이 세션이 다시 돌렸다.

- 생성: `seed-scenes` 0 · `seed-quick-endings` 0(다시 돌려도 같은 바이트) · `yeardb.py export` 0 · `build_annual_module.py` 0 / `--check` 0 · `save_compat.py snapshot` 0 / `check` 0 · `yeardb.py check` 0(9파일 바이트 일치) · `migrate.py --check` 0(판 15) · `score-table --check` 0 · `ranges --check` 0(76줄) · `budget` 0(R1~R13 PASS).
- 말투: `voice scene-report --check` 0(272줄, 진짜 실패 0, 경고 10) · `voice quick-report --check` 0(41줄: 통과 37, 경고 4 — 나츠 문장 수 `LEN_TOO_MANY_SENTENCES`, 실패 0).
- DB 시험(각 exit 0): `test_eventsys_quick_ending` 3 · `test_eventsys_budget` 24 · `test_eventsys_scenes` 5 · `test_f16_export` 13 · `test_f16_migrations` 5 · `test_migration_output` 3 · `test_f23_traps` 13 · `test_format5_export` 4 · `test_present_roles` 5 · `test_voice_check` 32.
- 런타임 시험(각 exit 0): phase9 `test_quick_ending` 4 · `test_event_flow` 29 · `test_scene_fill_flow` 9 · `test_save_contract` 40 · `test_format5` 19 · `test_event_merge` 5 · phase7 `test_all_event_modules` 16 · phase8 `test_pr12_ui_contract` 6.
- Ren'Py 8.5.3(SDK, 한 번에 하나, 끝나면 프로세스 종료): `lint --error-code` 0. 걷기 두 번(스크래치 사본, 플레이어 이름 「새내기」, `config.developer = False`, 선택은 버튼과 같은 핵심 명령, 대사 넘기기·화면은 실제 엔진). 하네스 `renpy/phase3-year-runtime/evidence/prototype-finish/*.txt`.
  - **걷기 1 · 7월 예외 PASS(단언 18):** 7/19 달력 상태 주입(새얀 45 · `trend.down1`, 루아 85, 나츠 60) → 새얀 본편 → 7월 사건(새얀에게 가장 낮은 선택) → 새얀 두 번째 나쁨으로 이탈 → 「루아 · 짧은 결말」(도입 → b1 → b2 → 마무리) → 엔딩 화면. 끝 상태: 엔딩 `draft.guest.04.quick`, 이유 `all_departed`, 새얀 20 · 루아 80 · 나츠 55. [7월 b3](renpy/phase3-year-runtime/evidence/prototype-finish/pf-m07-b3-choice.jpg) · [7월 마무리](renpy/phase3-year-runtime/evidence/prototype-finish/pf-m07-end.jpg) · [짧은 결말 도입](renpy/phase3-year-runtime/evidence/prototype-finish/pf-quick-lua-entry.jpg) · [b1](renpy/phase3-year-runtime/evidence/prototype-finish/pf-quick-lua-b1-choice.jpg) · [b2](renpy/phase3-year-runtime/evidence/prototype-finish/pf-quick-lua-b2-choice.jpg) · [마무리](renpy/phase3-year-runtime/evidence/prototype-finish/pf-quick-lua-end.jpg) · [엔딩 화면](renpy/phase3-year-runtime/evidence/prototype-finish/pf-quick-lua-result.jpg)
  - **걷기 2 · 새얀 혼자 5월 PASS(단언 11):** 5/24 상태(새얀 50, 루아·나츠 0) → 도입 → b2 → 마무리(고친 주인공 줄 「종일 바람 불더니 이제 비까지 오네. 하루가 엄청 길었어.」) → 밤. [b2](renpy/phase3-year-runtime/evidence/prototype-finish/pf-m05-b2-choice.jpg) · [마무리 첫 줄](renpy/phase3-year-runtime/evidence/prototype-finish/pf-m05-end.jpg) · [고친 줄](renpy/phase3-year-runtime/evidence/prototype-finish/pf-m05-end-player.jpg) · [밤](renpy/phase3-year-runtime/evidence/prototype-finish/pf-night-0524.jpg)
- 3/29 길 세기: 실제 런타임(`p2_core` 명령)으로 3/29 끝까지의 길을 모두 셌다(`evidence/prototype-finish/enum_march.py.txt`, 결과 `enum_march_all.jsonl`). 길 = 3/8 본편 선택 × 3/29 본편 선택 × 3/29 공통 사건의 모든 결정(앞 공통 사건의 선택 2갈래 포함). 활동은 루트 히로인을 추적하지 않아 모든 수에 같은 배수만 곱하므로 쉬기로 두었다. **플레이어 MBTI 16개 모두 11,666길 중 2,438길(20.9%)이 3/29에 공통 조기 종료.** 새 회차 → 7/19 전체 길 세기는 3/29 하루에서 상태 70만 개를 넘겨 이 PR에서 끝내지 못했다(7/19 전 수는 위 계산기 달력 실행 값).
- 안 함: 나츠 짧은 결말의 Ren'Py 걷기(Python 시험만), 7·10월의 다른 고친 줄 화면, 전체 시험 묶음, phase3 `test_presentation`·`tests/shell/test_shell_frame`·phase5 옛 수(다른 PR).

## 검토할 것

결정 제안(번호는 커맨더가 F로 매김):

1. 짧은 결말 판정은 **루트 히로인이 모두 떠나는 순간 한 번**. 80 미만이면 **공통 조기 종료(해를 잇지 않음)**.
2. 같은 호감이면 **엔딩 표 순서**(시드 `ending.sort_order`, 루아 → 나츠).
3. 「모두 떠남」을 **10월 루트 경계보다 먼저** 본다(시험 사건에서 떠나도 빈 후보 화면 없이 그 자리에서 마침, RC12).
4. 문턱 80은 규칙 행 `rule_quick_ending.min_affection`(10월 후보 문턱과 같은 값).
5. **루트 없는 히로인을 쫓는 플레이는 5/24에 끝나기 쉽다**(계산기 24/44): 5월 점검(20 미만 탈락)이 새얀에게도 걸리기 때문. 그대로 둘지, 아니면 (가) 루트 히로인은 점검 탈락 대신 「흔들림」만, (나) 루아·나츠에게 짧은 결말 문턱을 낮춤, (다) 루아·나츠 루트를 만듦 중 무엇으로 갈지.
6. 「첫 달 유예」(4/19 전 나쁨은 이탈에 세지 않음)는 3/29 종료 길을 2,438/11,666 → 0~14로, 계산기 3/29 종료 실행을 20 → 2로 줄이지만 그 실행들은 5/24에 닫힌다. 5번과 함께 정하자고 제안하고, 이 PR에는 넣지 않았다(PR #51의 3/29 고정 시험도 그대로).
7. 공통 조기 종료 대사는 「가을의 선택」·「시험 이야기」를 말하는데 3/29·5/24·7/19에도 나온다(이유 `all_departed` 판 대사가 없음). 이유별 첫 줄(`reasonVariantLines.all_departed`)을 더할지 — 콘텐츠 일, 이 PR에서는 고치지 않음.
8. 7월 b4는 새얀의 공모전 비트인데 루아에게 열린다(`rotate`). 새얀이 7월에 없으면(40 미만) 새얀 없는 새얀 공모전 장면이 된다 — 콘텐츠 할 일.
9. 짧은 결말 대사 54줄은 Claude 초안. 파이프라인 PR이 다시 만든다.

## 문서
- [위키: 짧은 결말](docs/wiki/rules/quick-ending.md), [위키: 점검과 이탈](docs/wiki/rules/checkpoint-dropout.md)
- [대사 원고](docs/design/quick-ending/quick-endings.json), [말투 보고](docs/design/voice/reports/quick-ending-draft.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md) FS-QUICK, [요구사항](docs/specs/REQUIREMENTS.md) FR-QUICK, [아키텍처](docs/ARCHITECTURE.md), [DB 아키텍처](docs/DB_ARCHITECTURE.md)
- [런타임·세이브 계약](docs/design/runtime-save-contract/README.md) 24절
