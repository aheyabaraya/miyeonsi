# F16 사건 런타임

## 한눈에

프로토타입 공통 사건 4개(3·5·7·10월)가 게임에서 **사건 하나 = 도입 → 비트 → 마무리**로 돈다. 장면 채우기(#29)는 런타임이 사건 하나에 결정 하나만 받았기 때문에 장면 30개를 각각 필수 사건으로 쪼개고, 달 결론을 묶음 조건(`groupOutcome`)으로 따로 셌다. 이 우회를 없앴다. 이제 사건이 끝날 때 히로인마다 그 사건에서 받은 점수 합이 결론(좋음·보통·나쁨)이 되고, 그 결론이 설계대로 **결론 플래그·이탈·점검(탈락·유력)·다음 사건 등장**을 정한다(F16, Founder 2026-11-26 「f16 우회하지 않게」).

기준: 브랜치 `claude/f16-multibeat-1d4a0b`, main `df2e682`. 근거: [사건 시스템](docs/design/event-system/README.md) 2~5절·9.1·11.3, [prototype.md](docs/design/event-system/prototype.md) 4.3, [checkpoints.csv](docs/design/event-system/data/checkpoints.csv), [런타임·세이브 계약](docs/design/runtime-save-contract/README.md) 4·15·18·21절. 구현: Codex Sol(`gpt-6-sol`, medium) + 검토 고침(Claude). 실행·시험: Haiku 하위 에이전트. Codex 사용 한도 뒤 Founder 지시(2026-11-27)로 남은 일은 Claude가 직접 했다.

```mermaid
flowchart LR
  subgraph OLD["전: 장면 하나 = 게임 사건 하나 (우회)"]
    o1["m03.entry"] --> o2["m03.b1"] --> o3["…"] --> o4["m03.b6"] --> o5["m03.end<br/>groupOutcome 묶음 합"]
  end
  subgraph NEW["지금: 사건 하나 (F16)"]
    n0["p3.common.m03<br/>도입: 등장 정하기"] --> n1["비트 b1~b6<br/>결정 1개씩"] --> n2["마무리<br/>결론 한 줄씩"] --> n3["사건 끝<br/>결론 · 이탈 · 점검"]
  end
  OLD -.세이브 이전 eventMerge.-> NEW
  n3 --> NX["다음 사건 등장<br/>탈락·이탈 빠짐"]
```

## 사건 하나가 도는 법

```mermaid
flowchart TD
  IN["사건 시작"] --> PR["등장 정하기 (한 번)<br/>3월 셋 모두 · 5월 20 · 7월 40 · 10월 75 이상<br/>루아·나츠: 둘 다 40 이상이면 둘, 아니면 높은 한 명"]
  PR --> REC["시작 기록<br/>등장한 히로인마다 시작 호감 · 합 0"]
  REC --> B["비트 본문<br/>등장한 사람 줄만 보임"]
  B --> C{"결정 (선택지 3)"}
  C --> R["반응 + 점수<br/>등장한 히로인만 · 합에 더함"]
  R -->|"다음 비트"| B
  R -->|"마지막 비트"| W["마무리<br/>나인기 결론 한 줄 × 등장 히로인<br/>조건 eventOutcome(이 사건 합)"]
  W --> END{"사건 끝"}
  END --> F1["결론 플래그<br/>concl.사건.good / .bad"]
  END --> F2["이탈<br/>나쁨 2번 연속 · 20 뒤 0"]
  END --> F3["점검<br/>5월 20 미만 탈락<br/>7월 40 미만 탈락 · 60 이상 유력"]
  END --> F4["첫 만남 introduced<br/>(3월 나츠)"]
  END --> F5["등장 표시 지움"]
```

| 무엇 | 게임에서 | 근거 |
|---|---|---|
| 사건 | `p3.common.m03`·`m05`·`m07`·`m10` 네 개. 달력 날짜는 그대로(3/29·5/24·7/19·10/24) | F16, 사건 시스템 2.1 |
| 비트 | 장면 하나 = 비트 하나. ID는 옛 장면 사건 ID(`p3.common.m03.b1` …, 도입 `….entry`, 마무리 `….end`) | 11.3 C8 「ID 안정」 |
| 선택·대사 ID | 그대로(`p3.common.m03.b1.decision`, `….choice.a`, `….line.001`). 그래서 대화 기록·고른 선택 기록이 옛 세이브와 맞는다 | 11.3 |
| 비트마다 화면 | 배경·정보 띠(날씨·시각·장소)·소리·영상·서 있는 히로인이 비트 단위로 바뀐다 | 장면 채우기 |
| 결론 | 히로인마다 그 사건 점수 합(0/100 자르기 전): +5 이상 좋음, −5 이하 나쁨 | F16, RC8, 시드 `rule_event_outcome` |
| 이탈·점검 | 런타임 15절 규칙 그대로. **51개 새얀 사건에도 켜진다**(계산기와 같은 모델) | F16, F27, 5.1 |
| 등장 | 계산기 `open.presence`와 같은 규칙을 시드 조건으로. 등장 안 한 히로인은 대사·점수·결론 줄·그 사람을 고르는 선택지가 빠진다 | prototype.md 4.3, checkpoints.csv |

## 등장과 내용 가리기

등장은 사건 도입에서 한 번 정하고 사건 끝까지 고정한다(런타임 `present`). 장면 채우기 대사는 셋이 모두 있다고 쓰였으므로, 내보낼 때 아래 세 가지를 시드 조건으로 붙였다(시드 생성기 `seed-scenes`가 만듦, 한 길).

| 가린 것 | 조건 | 수 |
|---|---|---:|
| 그 히로인에게 가는 점수·플래그 효과 | `when present(그 히로인)` | 104 |
| 그 히로인이 말하는 줄, 나인기 결론 줄, 이름 토큰이 든 서술·플레이어 줄 | 줄 조건 `present(그 히로인)` | 298 |
| 그 히로인을 고르는 선택지(`favors`) | `requires present(그 히로인)` | 4 |

- 선택지 4개: 3월 b5 a(새얀)·b(루아), 5월 b5 a, 10월 b6 a. 3월 b5 c(나츠)는 조건 없이 둔다: 나츠는 이 사건이 첫 만남이라 런타임이 그를 탈락·이탈시켰을 수 없다(이탈·점검은 만난 히로인만 본다). 그래서 모든 선택에 조건 없는 선택지가 하나 이상 남는다.
- 사다리 사건이 게임에 아직 없으므로 등장 순위의 「사다리 칸 수」는 모두 0으로 본다(계산기와 같음).

## 데이터 길

```mermaid
flowchart LR
  L["대사 원고<br/>lines/*.json"] --> SS["seed-scenes"]
  ST["점수 표<br/>score-table.json<br/>(계산기에서 생성)"] --> SS
  CP["checkpoints.csv"] --> SS
  SS --> TB["template_beat<br/>+ scene_id · extra_json"]
  SS --> EL["event_line<br/>+ beat_id (DB-01)"]
  SS --> PRS["event_presence_rule<br/>event_slot_candidate"]
  SS --> CK["relationship_checkpoint"]
  TB & EL & PRS & CK --> EXP["yeardb export"]
  EXP --> Y["year.json<br/>사건 beatChain · rules.eventOutcome · rules.dropout"]
  Y --> F5["story.json 판 5<br/>beats[]: 배경·정보 띠·소리·영상·서 있는 사람<br/>노드마다 beat"]
  F5 --> RT["런타임 p2_core<br/>beat_meta: 비트 값, 없으면 사건 값"]
  RT --> UI["정보 띠 · 배경 · 소리 · 영상"]
```

- 시드 판 13 → 14(마이그레이션 `013_f16_multibeat.py`): `event_line.beat_id`, `template_beat.scene_id`·`extra_json`, 조건 `groupOutcome` → `eventOutcome`, 런타임 플래그 6개 `runtime_ready`.
- 내보내기 검사 F166(「비트가 여럿이면 실패」)을 없앴다. `outcomeGroups`도 없앴다.
- `year.json`의 옛 사건(비트 하나)은 바이트 그대로다. 여러 비트 사건만 `beatChain`(구조 칸)을 갖는다.

## 세이브

구조가 바뀌었다(사건 30개 → 4개). 새 이전 줄 하나(`96e5b67e…` → `1b49f6ac…`, `mapped`, `rulesPolicy: applyForward`)에 새 칸 **`eventMerge`**(새 사건 → 옛 장면 사건 목록, 순서대로)를 두었다.

```mermaid
flowchart TD
  S["main 빌드 세이브"] --> Q{"합쳐진 사건과의 관계"}
  Q -->|"그날을 다 지남<br/>(밤·다음 날 이후)"| M["옛 장면 기록 8개 → 완료 사건 하나<br/>시작 = 첫 장면 시작 · 합 = 장면 합 · 끝 = 마지막 끝<br/>결론 = 비움(다시 판정 안 함)"]
  Q -->|"그 사건 안, 아직 아무것도 안 고름<br/>(도입 또는 b1 선택 전)"| R["사건 처음부터 (RC2)<br/>옛 장면 기록 지우고 새로 들어감<br/>등장·시작 기록 새로, 효과 두 번 없음"]
  Q -->|"그 사건 안, 이미 고름"| P["옮기지 않음 (RC2)<br/>같은 회차 최근 정상 세이브를 엶 (RC27)<br/>원본은 그대로"]
  Q -->|"그 사건 전"| N["그대로 (구조 지문만 새로)"]
  M --> OK["열림"]
  R --> OK
  N --> OK
```

- 지난 판정은 다시 하지 않는다(F49·RC3): 옮긴 세이브의 지난 달에는 결론·이탈·점검 플래그를 채우지 않는다. 다음 사건부터 새 규칙이 돈다.
- 그날의 필수 사건 칸 위치(`mandatoryIndex`, 복귀 지점)는 칸이 줄어든 만큼 다시 맞춘다.
- 이전 사슬: 옛 빌드 `bd270f7d…` → `22f92ba4…` → `149614a0…` → `fc91d2b5…` → `96e5b67e…`(추가형, 이번에 줄로 적음) → `1b49f6ac…`.
- 검토에서 잡은 결함: ① 판 5 게임 파일에서 3월 사건 108노드가 모두 도입 배경이었다(연간 묶음이 노드를 다시 만들며 비트를 잃음) → 같은 ID 노드는 비트 화면 값을 유지, 게임 카탈로그 시험 추가. ② 그날 밤 세이브를 「사건 안」으로 봐 옮기지 않았다(밤에도 커서가 마지막 장면을 가리킴) → 진행 중인 발생 기록만 「안」으로, 커서를 합친 사건 완료 노드로. 루아 개발 슬라이스 구조 `39166ae7…`는 그대로(슬라이스는 F16 규칙·플래그를 빼고 만든다).

## 10월 날짜

설계 날짜는 10/25(시험 사건 앞)이지만 **10/24에 둔다.** 10/24 달력 날을 없애면 그날 저장한 세이브의 「다녀간 날짜」가 사라지는데, 세이브 계약이 이를 금한다(`_rename` calendar: 다녀간 날짜 삭제 거절). 장면도 10/24 오후에 시작해 10/25 아침에 끝나므로 날짜 표시는 장면 정보대로 나온다.

## EV16: 새얀 +5 기회 사건당 2개

커맨더 지시(2026-11-27): 공통 사건마다 새얀 +5 기회는 **2개**(1개면 계산기 R4가 흔들림). 계산기 데이터 → 점수 규칙 → 점수 표 → 시드 순으로 넣었다. 점수 표 `score-table.json`은 이제 계산기 명령(`eventsys score-table`)이 만들고 `--check`로 지킨다(EV16 전 파일을 바이트까지 다시 만들어 확인함).

> **지금 값(2026-11-27 플레이 점검·PR #50 검토 뒤, [`#no-lose-beats`](docs/design-book/parts/no-lose-beats.md)):** 3월 b1~b4를 모두 막아 지는 선택만 남은 것을 Founder가 거절했다(「여기서 막지는 말아라」). 지금은 `capSlots` 대신 규칙 하나(`rules.plan`)가 정하고, 새얀 +5 기회는 사건 정책 `pacing.mainChances` 3·1·2·2(합 8, 안 A, Founder 승인)다. 아래 표는 이 장을 처음 쓸 때(#47) 값이다.

| 사건 | 새얀 +5가 남은 비트 (#47) | 새얀 최대 0으로 막은 비트(`capSlots: @main`) (#47) | 지금 새얀 +5 비트 |
|---|---|---|---|
| 3월 | b5 같이 걷기 · b6 데이트 권유 | b1(함정 비트, −5 쪽은 남음) · b2 · b3 · b4 | b1 · b5 · b6 |
| 5월 | b2 기억(3월 걷기) · b5 ★공연 | b1 · b3 · b4 | b2 |
| 7월 | b4 새얀 공모전 · b5 ★귀갓길 | b1 · b2 · b3 | b2 · b3 |
| 10월 | b4 기억 · b6 ★아침 | b1 · b2 · b3 · b5 | b4 · b6 (그대로) |

규칙 한 줄(`rules.score`): 그 비트의 그 자리 점수가 0보다 크면 0으로(관계 품질 세트, 최대 0). 루아·나츠 점수는 그대로.

| 계산기 `budget` | EV16 전 (main) | EV16 뒤 |
|---|---|---|
| R1·R2·R4~R8 | 통과 | 통과 |
| R3 | 모름(EV10 미정) | 모름(EV10 미정) |
| 새얀 첫 80 · 시작 0 (opt) | 5/24 | **6/21** |
| 새얀 첫 80 · 시작 30 | 3/29 | **4/19** |
| 새얀 첫 80 · 시작 40 | 3/29 | 3/29 (3/29 전 본편 사건 몫, EV10 영역) |
| 새얀 글자 플레이 5·7·10월 호감 · 시작 0 | 85 · 100 · 100 | 60 · 75 · 100 |
| 새얀 글자 플레이 5·7·10월 호감 · 시작 30 | 100 · 100 · 100 | 90 · 95 · 100 |

## 나츠 관계 = 동기

시드 `cast.08` 관계를 `peer`(동기, EV38)로 정해 내보냈다. 지금까지 관계가 비어 검사기 기본값(동기)으로 계산했으므로 말투 수준 규칙은 같다. 범위 다시 계산(`ranges --check` 통과, 76줄)과 말투 장면 보고를 다시 돌렸다: 콘텐츠 할 일 루아 35 · 나츠 6 → **그대로**, 진짜 말투 실패 0.

## 확인

러너: Haiku 하위 에이전트(Founder 지시 2026-11-27 「코덱스 말고 바로」. Codex Sol 1·2회차 구현 뒤 사용 한도). 커밋 `a28f8bc`, 명령마다 종료 코드 기록.
- `python3 -m unittest discover -s db/tests` — 262건 OK(건너뜀 1)
- `yeardb.py check` — 9파일 바이트 일치 · `migrate.py --check` OK(판 14) · `eventsys score-table --check`·`ranges --check`(76줄) OK · `build_annual_module.py --check` OK · `save_compat.py check` OK(인벤토리 10, 출시 2, 옛 판 4 2, 이전 줄 7)
- 런타임: phase3 `test_year_paths`(11)·`test_annual_continuity`(3) · phase7 `test_all_event_modules`(16)·`test_approved_player_paths`(1) · phase8 `test_pr12_ui_contract`(6)·`test_casanova_eye`(12)·`test_name_colors`(3) · phase9 `test_save_contract`(40)·`test_event_flow`(29)·`test_speech_tiers`(10)·`test_format5`(19)·`test_scene_fill_flow`(6)·`test_event_merge`(5) · `test_format5_export`(4) — 모두 OK
- phase3 `test_presentation` 25건 중 15건 오류는 **main(`df2e682`)에서도 같다**(`FakeRenpy`에 `music` 없음, #37 소리 뒤). 이 PR과 무관해 고치지 않음
- main 빌드 세이브 5개(3월 도입·b1 선택 전·b2·3/29 밤·10/24 밤)는 main 체크아웃에서 실제 명령으로 만들었다(`tests/phase9/make_f16_main_saves.py`)
- Ren'Py 8.5.3(SDK, 한 번에 하나): lint 오류 없음. 3/29 걷기 PASS(단언 12): 판 5 게임으로 3/29 달력에서 새얀 사건 → 3월 사건 하나(도입 → b1~b6 → 마무리) → 밤 요약, 선택지는 화면 클릭(b5는 루아와 걷기). 화면 4장 `renpy/phase3-year-runtime/evidence/f16/`: b1 선택(정보 띠 「15:40 · 경영학관」, 강의실, 새얀만), b5 선택(「18:50 · 정문 앞」, 노을, 셋), 마무리(「22:30 · 기숙사 방」, 나인기), 밤 요약. 끝 상태: `completedEvents`에 `p3.common.m03` 하나, `concl.p3.common.m03.*` 켜짐, 나츠 `introduced`, 구조 지문 `1b49f6ac…`. 저녁 일정 「혼자 쉬기」 두 번은 처리기 명령(앞 판과 같음)
- 시험이 다시 쓰는 기존 증거 파일(`PHASE3_LEGAL_PATHS.*`, `phase7/approved-player-paths.json`)은 되돌렸다
- 안 함: 5·7·10월 Ren'Py 걷기, 옛 세이브의 Ren'Py 실기 불러오기·새 세이브 왕복, 전체 Ren'Py 시험 묶음, `local_verify.sh` 한 번에 전체, Windows·패키지 빌드

화면: [b1 선택](renpy/phase3-year-runtime/evidence/f16/f16-m03-b1-choice.jpg) · [b5 선택](renpy/phase3-year-runtime/evidence/f16/f16-m03-b5-choice.jpg) · [마무리](renpy/phase3-year-runtime/evidence/f16/f16-m03-end.jpg) · [밤 요약](renpy/phase3-year-runtime/evidence/f16/f16-night-0329.jpg)

## 이번에 바뀐 점

- 런타임: 옛 `year.json` 경로가 비트 사슬(`beatChain`)을 노드로 펼침. 판 5 비트가 서 있는 사람을 가짐. `groupOutcome`·`group_outcome`·`outcomeGroups`와 「묶음 사건은 결론 규칙 건너뜀」 줄 삭제. 화면 보조 `beat_meta`·`beat_marker`(정보 띠·영상·소리가 비트 값).
- 내보내기: F166 삭제, `beatChain`, `rules.eventOutcome`·`rules.dropout`, 사건 `conclusion`·`checkpoint`·`presence`.
- 시드: 판 14, 공통 사건 30 → 4, 비트 30, 등장 규칙·후보·점검 행, 결론 플래그 8개, 조건 행(등장 짝 규칙 포함).
- 세이브: `eventMerge` 이전, 새 구조 `1b49f6ac…`.
- 계산기: `score-table` 명령, `capSlots`, EV16.
- 2026-11-27 플레이 점검·PR #50 검토 뒤: EV16 표에 지금 새얀 +5 비트 칸을 더함(자리 목록 대신 규칙, 계산기 R11·R12). 자세히 [`#no-lose-beats`](docs/design-book/parts/no-lose-beats.md).
- 다른 읽는 곳: `ranges.py`(게임 사건·비트 ID), 협업 사이트 ID 도우미, `agentq` 범위 찾기, 말투 장면 보고, 장면 미리보기(개발용).
- `script.rpy`(공유 파일)는 최소로: 소리·컷인 함수가 비트를 받고, 비트가 바뀔 때 부름(`play_event_audio`·`play_event_cutin`·이야기 고리 세 곳). `motion.rpy`는 정보 띠·영상 두 함수. `screens.rpy`·스타일은 건드리지 않음.

## 검토할 것

1. **이탈·점검이 새얀 본편 51사건에도 켜진다.** 계산기는 이미 이렇게 셌다. 새얀 활동에서 나쁨이 두 번 이어지면 새얀이 이탈하고, 루트 히로인이 모두 떠나면 공통 조기 종료다. 그대로 둘지.
2. **10월 사건 등장 하한 75가 새얀에게도 걸린다**(계산기 `open.presence`대로). prototype.md 4.3은 「새얀은 언제나 등장」이라고 적었다. 새얀 70인 플레이어는 10월 사건에서 새얀을 보지 못한다. 계산기를 따를지, 새얀만 예외로 둘지.
3. 3월 EV16 비트: b5·b6을 남기고 b1(함정)~b4를 막았다. 함정 비트 b1을 남기고 b6을 막는 안도 있다(b6은 같이 걸은 사람에게만 가는 비트).
4. 사건 안에서 이미 고른 main 빌드 세이브는 옮기지 않고 같은 회차 최근 정상 세이브를 연다(RC2). 그날 밤 세이브가 없으면 그 앞 세이브까지 돌아간다.
5. 등장하지 않은 히로인 이름이 든 서술 줄도 숨긴다(셋이 함께 나오는 줄 하나에 한 명이라도 없으면 그 줄이 빠짐). 흐름이 어색한 곳은 대사 생성 단계에서 고친다.

## 문서

- [사건 시스템 README](docs/design/event-system/README.md)
- [런타임·세이브 계약](docs/design/runtime-save-contract/README.md)
- [장면 채우기 README](docs/design/scene-fill/README.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md)
- [요구사항](docs/specs/REQUIREMENTS.md)
- [아키텍처](docs/ARCHITECTURE.md)
- [DB 아키텍처](docs/DB_ARCHITECTURE.md)
- [위키: 세이브 이전](docs/wiki/rules/save-migration.md)
- [위키: 사건 결론](docs/wiki/rules/event-outcome.md)
