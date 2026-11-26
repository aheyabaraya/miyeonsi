# 후속 정리: 나츠 첫 만남 · 카사노바의 눈 · 단계 비트 · 범위 열쇠

## 한눈에

Founder가 2026-11-26에 요청한 네 가지를 한 PR로 정리했다. 판 5 내보내기·게임 연결 전에 길을 치우는 일이다.

1. **나츠를 만난 것이 게임에 기록된다.** 시드에 나츠(`cast.08`)의 `introduced` 효과가 없어서 카사노바의 눈이 나츠를 끝내 열지 않았다. 3/29 3월 공통 사건(개강총회 날) 마무리 장면이 끝날 때 켜지게 했다. 인물 상세도 밤 요약·수첩과 같이 **호감 숫자·막대·호감 단계 이름·MBTI**를 다 보인다.
2. **대사 묶음 도구(`agentq`)가 단계 범위 줄을 바른 열쇠로 찾는다:** `game_event_id` × `game_beat_id` × `game_cast_id`.
3. **단계 비트 4개의 `stage_split`이 1이다**(계산기 `stageBeat`에서 옮김). 0으로 남으면 `ranges --check`가 실패한다.
4. 계산기 `ranges`와 말투 `scene-report`를 다시 돌렸다. 콘텐츠 할 일 수는 그대로다(루아 35 · 나츠 6).

기준: 브랜치 `claude/followups-58d978`, main `70b25f2`. 구현: Claude(작은 변경). 시험·검사 실행: Codex Luna(`gpt-6-luna`, medium). Ren'Py: lint 한 번, 화면 세 장.

```mermaid
flowchart LR
  subgraph SEED["시드 (seed-scenes)"]
    SC["scenes.json 등장<br/>3월: 새얀·루아·나츠"] --> SS["scene_seed.py"]
    PRE["앞 사건 효과<br/>3/8 p3.saeyan.meet<br/>새얀·루아 introduced"] --> SS
    FX["계산기 stageBeat<br/>3월 b5·5월 b5·7월 b5·10월 b6"] --> SS
    SS --> EF["effect 10117<br/>m03.end 끝 → 나츠 introduced"]
    SS --> TB["template_beat.stage_split = 1<br/>(4개)"]
  end
  EF --> EX["yeardb.py export<br/>year.json onComplete"]
  TB --> W168["내보내기 WARN F168<br/>단계별 반응 아직 없음"]
  TB --> RC["ranges --check<br/>0이면 E_STAGE_SPLIT"]
  EX --> EYE["카사노바의 눈<br/>나츠 열림"]
  EX --> CP["점검·이탈도 나츠를 봄"]
  EX --> MIG["세이브 이전 줄<br/>149614a0 → fc91d2b5<br/>flagBackfill"]
  RNG["stage_ranges.jsonl"] -->|game_event_id · game_beat_id · game_cast_id| AQ["agentq packet · review"]
```

## 1. 나츠 첫 만남과 카사노바의 눈

### 어디가 첫 만남인가

| 히로인 | 첫 만남 사건 | `introduced`가 켜지는 때 | 근거 |
|---|---|---|---|
| 새얀 `cast.01` | 3/8 「신발이 나온 하늘」 `p3.saeyan.meet` | 그 사건 끝 (원래 있음) | 시드 effect 9 |
| 루아 `cast.04` | 같은 사건 (PR 8, F25) | 그 사건 끝 (원래 있음) | 시드 effect 156 |
| 나츠 `cast.08` | 3/29 3월 공통 사건 「개강총회 날」 | **마무리 장면 `p3.common.m03.end` 끝 (이번에 더함)** | `scenes.json`: 「@b는 첫 만남」, F39 「첫 만남은 사건이 끝날 때」 |

마무리 장면에 단 이유: 장면 채우기는 사건 하나를 장면 8개(도입 · b1~b6 · 마무리)로 나눠 게임 사건 8개로 넣었다. F39는 「첫 만남 사건이 **끝날 때**까지 해요체」이고, 런타임 말투 수준도 `introduced`를 읽는다. 도입 끝에 켜면 b1부터 말투 규칙이 바뀌어 F39와 어긋난다. 그래서 사건 전체가 끝나는 마무리 장면에서 켠다. 말투 검사기의 첫 만남 판단(설계 사건 단위)과도 같다.

**정하는 방법(손으로 적지 않음):** `seed-scenes`가 사건 4개를 달력 순으로 보고, 그 사건에 등장하는 히로인 중 앞 시드 사건이 아직 `introduced`를 켜지 않은 사람에게 마무리 완료 효과를 단다. 지금은 나츠 한 명이 3월에 걸린다. 새 효과 ID는 맨 뒤(10117)라 앞 ID는 그대로다.

```mermaid
flowchart LR
  S([새 회차]) --> P["프롤로그 끝<br/>naingi_introduced"]
  P --> M8["3/8 신발이 나온 하늘 끝<br/>새얀·루아 introduced"]
  M8 --> E["3/29 도입 · b1~b6<br/>나츠: 아직 잠김 · 해요체"]
  E --> END["3/29 마무리 끝<br/>나츠 introduced"]
  END --> N["그날 밤 요약부터<br/>세 사람 모두 보임"]
  END --> CK["5월 점검(20 미만 탈락)<br/>7월 점검 · 이탈 규칙도 나츠를 봄"]
```

### 플레이어에게 보이는 것

| 화면 | 전 | 후 |
|---|---|---|
| 밤 요약 (3/29 밤부터) | 나츠: 「카사노바의 눈: 아직 보이지 않음 · 아직 인사하지 않음」 | 나츠: 호감 숫자 / 100 + 막대, 호감 단계 이름, MBTI ISTP |
| 수첩 | 같음 | 같음 |
| 인물 상세 (10월 「자세히 보기」) | 숫자와 MBTI만 | **숫자 + 막대 + 단계 이름 + MBTI** (세 사람 모두) |
| 밤 요약·수첩 줄 모양 | 단계 이름과 MBTI가 두 줄 | **한 줄**(「40–59점 · 살짝 웃음 · MBTI ISTP」). 세 사람이 다 열리면 밤 요약 틀 아래로 버튼이 넘쳐서(화면으로 확인) 줄였다. 보이는 정보는 같다 |

화면 (실제 Ren'Py 8.5.3, 3/29 밤 상태: 엔진 밖에서 같은 `p2_core` 명령 145개로 만든 상태를 불러와 `narrative_loop`로 들어감. 그 회차의 호감은 새얀 20 · 루아 40 · 나츠 45. 찍은 방법 [qa_followups.rpy.txt](renpy/phase3-year-runtime/evidence/followups-casanova-natsu/qa_followups.rpy.txt)):

- [밤 요약 3/29](renpy/phase3-year-runtime/evidence/followups-casanova-natsu/fu-night-0329.png)
- [수첩 3/29](renpy/phase3-year-runtime/evidence/followups-casanova-natsu/fu-journal-0329.png) — 왼쪽 목록은 스크롤된다. 첫 화면에는 나츠의 이름과 호감 숫자까지 보이고 막대·단계·MBTI는 스크롤 아래(스크롤한 화면은 찍지 못함)
- [인물 상세 · 나츠](renpy/phase3-year-runtime/evidence/followups-casanova-natsu/fu-detail-natsu-0329.png) — 실제로는 10월 후보 화면에서 열린다. 화면 확인용으로 3/29 상태를 넣어 직접 띄웠다.
- [제안 표시 · 관계 한 줄](renpy/phase3-year-runtime/evidence/followups-casanova-natsu/fu-detail-natsu-proposal.png) — 아래 「제안」. 게임에는 넣지 않았다.

### 함께 바뀌는 규칙 (보이지 않는 변화)

`introduced`는 카사노바의 눈만 여는 것이 아니다. 런타임에서 이 플래그를 읽는 곳:

| 규칙 | 전(나츠 introduced 없음) | 후 |
|---|---|---|
| 점검(5월 20 미만 · 7월 40 미만 탈락, 7월 60 이상 후보) | 나츠는 건너뜀 → 절대 탈락 안 함 | 나츠도 판정 |
| 이탈(20에 닿은 뒤 0이면 떠남) | 건너뜀 | 판정 |
| 후보 화면 이유 | 늘 「아직 인사하지 않음」 | 호감·탈락 기준 |
| 안내 줄(활동 상한) | 나츠 줄 없음 | 나츠 줄 나옴 |

계산기 `simulate`는 이미 나츠를 만난 것으로 세고 있었다(5월 점검 탈락 `cut`). 이번 변경으로 게임과 계산기가 같아진다.

### 세이브

구조 지문이 바뀐다(사건 완료 효과 추가 = S 필드). `save_compat.py snapshot`으로 새 구조 `fc91d2b5…`를 적고 이전 줄 하나를 더했다.

```mermaid
flowchart LR
  R1["출시 0.6.1 새얀<br/>bd270f7d"] --> A["22f92ba4<br/>(루아 추가)"]
  A --> B["149614a0<br/>(장면 채우기, 나츠 추가)"]
  B -->|"이번: flagBackfill"| C["fc91d2b5<br/>(나츠 introduced)"]
  L["출시 0.6.1 루아 조각<br/>75b1555d"] --> LL["34438494<br/>(그대로)"]
```

| 옛 세이브 | 불러오면 |
|---|---|
| 3/29 마무리(`p3.common.m03.end`)를 이미 마친 세이브 | 나츠 `introduced`를 켠다(`flagBackfill`). 점수·지난 점검·탈락·결론은 다시 돌리지 않는다 |
| 3/29 전 · 3월 사건 중간 세이브 | 그대로 열리고, 마무리가 끝날 때 켜진다 |
| 장면 채우기 전 구조에서 이미 3/29를 지난 세이브 | 그 회차는 3월 장면을 안 봤다(옛 이전 줄 「지난 날은 다시 틀지 않음」). 만나지 않았으므로 켜지 않는다 |
| 루아 조각 세이브 | 구조 변화 없음 |

`flagBackfill`은 이전 줄의 새 칸이다(런타임·세이브 계약 4.2): `{scope, gameCastID, flag, value, whenCompletedEvent}`. 그 사건이 완료 목록에 있으면 플래그 하나만 켠다.

### 새얀·루아 확인

장면 채우기 뒤 세 사람이 함께 나와도 새얀·루아는 3/8 끝에서 열리고(3/29 도입 때 이미 보임), 3/29 마무리 뒤 세 사람 모두 숫자·단계·MBTI(ENFP · INFP · ISTP)가 맞는지 실제 명령으로 시험했다(`test_casanova_eye_opens_for_natsu_after_march_wrap_up`). 밤 요약 틀에 세 줄이 다 들어가는지는 화면으로 봤다.

### 제안 (구현하지 않음)

**배역 관계 한 줄:** 시드 `cast.relation`에 새얀 「동기」, 루아 「선배」가 있다(나츠는 비어 있음, EV38). 인물 상세나 수첩에 「관계: 선배」를 한 줄 보이면 말투가 왜 해요체인지 플레이어가 알 수 있다. 다만 지금 `year.json`에 관계를 내보내지 않으므로(판 5 내보내기 범위) 이번에는 넣지 않았다. [제안 표시](renpy/phase3-year-runtime/evidence/followups-casanova-natsu/fu-detail-natsu-proposal.png)는 실제 화면 위에 점선 상자로 그린 그림이다. 새 규칙은 없다.

## 2. agentq 범위 열쇠

| | 전 | 후 |
|---|---|---|
| 찾는 열쇠 | (`event_id`, `beat_id`, `game_cast_id`) — 범위 파일에서는 설계 사건·장면 ID라 시드 ID로는 못 찾음 → P015 | (`game_event_id`, `game_beat_id`, `game_cast_id`) — 시드 ID |
| 시험 | 고정 자료가 시드 ID를 `event_id`에 넣어 잘못된 열쇠로도 통과 | 고정 자료를 실제 범위 파일 모양으로. 실제 모양 줄은 찾고, 옛 모양 줄은 못 찾음(P015) |

## 3. 단계 비트 `stage_split`

```mermaid
flowchart LR
  FX["계산기 fixture<br/>stageBeat: true"] --> SS["seed-scenes"]
  SS --> TB["template_beat.stage_split = 1"]
  TB --> RC{"ranges --check"}
  FX --> RC
  RC -->|같음| OK["통과"]
  RC -->|다름 · 0으로 남음| FAIL["E_STAGE_SPLIT 실패"]
  TB --> EXP{"yeardb 내보내기 F168"}
  EXP -->|반응이 모두 단계 없음| WARN["WARN F168<br/>콘텐츠 할 일"]
  EXP -->|일부만 단계 · 사이 단계 빠짐| ERR["ERROR F168 (그대로)"]
```

- 값의 출처: 사건 설계(EV30·EV31: 사건마다 단계 비트 하나)는 계산기 비트 데이터의 `stageBeat`에 있다(3월 b5 · 5월 b5 · 7월 b5 · 10월 b6). 장면 채우기 `scenes.json`의 `choiceAxis.stageBeat`도 같다. `seed-scenes`가 이 값을 옮기지 않고 0을 쓰던 것을 고쳤다.
- **F168과 부딪힘:** 내보내기 검사 F168은 단계 비트의 반응 줄에 단계가 하나라도 비면 오류였다. 단계별 반응 판은 대사 생성 단계에서 쓰므로 지금 줄은 모두 단계 없음이다. 그래서 「모두 단계 없음」은 오류 대신 `WARN F168`(콘텐츠 할 일)로 바꿨다. 섞여 있거나 사이 단계가 빠진 경우는 그대로 오류다. → 검토할 것 2.
- 게임에는 `stage_split`이 나가지 않는다(`year.json` 변화 없음). 세이브 영향 없음.

## 4. 다시 돌린 보고

| 보고 | 전 (main `70b25f2`) | 후 |
|---|---|---|
| `ranges` | 76줄, 「시드 stage_split이 다름: 4개」 | 76줄, 「다름: 없음」. CSV 바뀜 없음 |
| `scene-report` 말투 실패 | 0 | 0 |
| 콘텐츠 할 일 (판 필요) | 루아 35 · 나츠 6 | **같음** (루아 35 · 나츠 6) |
| 나츠 첫 만남 근거 | 「⚠ 시드에 `introduced` 효과 없음, 첫 등장 사건으로 봄」 | 경고 없음(시드 효과로 찾음). 같은 사건(3/29)이라 판정은 그대로 |
| 보고 입력 해시 | `8f08e11584e9` | `193ed8f016cc` (시드가 바뀌어서) |
| 내보내기 경고 | — | `WARN F168` 4줄(단계 비트 4개의 단계별 반응 아직 없음) |

## 확인

- Codex Luna(`gpt-6-luna`, medium, `bin/loom-agent`, 경로 확인 실행 `ea450085`), 커밋 `499bb3a`에서 실행 `c580b5e1`(앞 커밋 `9e70a11`에서 `3488b3a9`도 모두 통과):
  - `python3 -m unittest discover -s db/tests` — 230건 OK(건너뜀 1)
  - `eventsys ranges --check` OK(76줄) · `voice scene-report --check` OK(진짜 말투 실패 0) · `yeardb.py check` 바이트 일치(`WARN F168` 4줄) · `eventsys validate`·`scenes`·`migrate.py --check` OK · 설계도 JSON 2개 OK
  - `scripts/save_compat.py check` OK(구조 7, 출시 2, 이전 줄 5)
  - `tests/phase8/test_casanova_eye.py` 12 · `test_pr12_ui_contract.py` 6 · `tests/phase9/test_scene_fill_flow.py` 4 · `test_speech_tiers.py` 10 · `test_save_contract.py` 40 — 모두 OK
- Ren'Py 8.5.3(SDK, 한 번에 하나): 최종 `screens.rpy`로 lint 오류 없음. 화면 캡처 `followups_capture` PASS(단언 4) — 밤 요약·수첩·인물 상세(나츠) 세 장 + 제안 그림 1장, `renpy/phase3-year-runtime/evidence/followups-casanova-natsu/`. 3/29 밤 상태는 엔진 밖에서 같은 `p2_core` 명령 145개로 만들어 불러왔다(엔진 안에서 3/29까지 걷지 않음). 첫 시도는 테스트 고리(`native_common.rpy`)를 빠뜨려 화면이 진행되지 않아 4분 30초 뒤 직접 멈췄다(원인 확인 후 다시 실행).
- 안 함: 전체 Ren'Py 시험 묶음, `local_verify.sh` 전체, 10월까지 실제로 걸어 인물 상세 열기, 수첩 스크롤한 화면.

## 결정 (커맨더가 F 번호를 붙일 것)

- **(a)** 장면 채우기 사건에 처음 나오는 히로인은, 앞 사건이 `introduced`를 켜지 않았으면 그 사건 **마무리 장면이 끝날 때** `introduced`가 켜진다(나츠 3/29). F39 경계와 같다.
- **(b)** 이전 줄 `flagBackfill`: 새로 더한 완료 효과의 플래그는 그 사건을 이미 마친 세이브에서 불러올 때 켠다. 지난 점검·결론은 다시 판정하지 않는다.
- **(c)** 단계 비트의 반응이 모두 단계 없음이면 F168은 오류가 아니라 경고(콘텐츠 할 일). 일부만 단계가 있거나 사이 단계가 빠지면 오류.
- **(d)** 시드 `stage_split`은 계산기 `stageBeat`가 정본이고 `ranges --check`가 지킨다(`E_STAGE_SPLIT`).
- **(e)** 인물 상세도 밤 요약·수첩과 같은 네 가지(숫자·막대·단계 이름·MBTI)를 보인다.

## 검토할 것

1. 나츠의 `introduced`를 3/29 **마무리 끝**에 켜는 것이 맞나? (도입 끝이면 그날 장면 안에서도 눈이 열리지만, 말투 규칙 F39와 어긋난다.)
2. F168 「모두 단계 없음 = 경고」로 둘까, 아니면 단계 반응을 쓰기 전까지 `stage_split`을 0으로 두고 계산기만 단계 비트를 알게 할까? (이번 PR은 앞의 안)
3. 옛 세이브에서 이미 5월 점검을 지난 경우 나츠를 다시 판정하지 않는다(다음 점검부터). 이대로 둘까?
4. 제안: 인물 상세·수첩에 배역 관계(선배·동기) 한 줄을 보일까? 보이면 판 5 내보내기에서 `casts[].relation`을 같이 낸다.

## 이번에 바뀐 점

- 코드: `scene_seed.py`(첫 만남 효과·`stage_split`), `yeardb/core.py`(F168 경고), `ranges.py`(`E_STAGE_SPLIT`), `agentq/packet.py`(열쇠), `save_contract.py`(`flagBackfill`), `screens.rpy`(인물 상세 막대·단계, 밤 요약·수첩 단계+MBTI 한 줄).
- 데이터: 시드 `effect`(+1), `template_beat`(4줄 0 → 1), `year.json`(효과 1), `annual-bundle.json`(입력 해시), `save_migrations.json`(이전 줄 1), `save_structures/fc91d2b5….json`, 말투 보고 2개(입력 해시·경고 문구).
- 시험: `test_eventsys_ranges` 3건, `test_agentq_packet` 1건, `test_save_contract` 1건, `test_scene_fill_flow` 1건 추가, `test_casanova_eye` 1건 강화. 고정 자료 `agentq_fixture.write_stage_ranges`를 실제 범위 파일 모양으로.

## 문서

- [카사노바의 눈 설계](docs/design/CASANOVA_EYE.md) 「2026-11-26 후속」 · [위키](docs/wiki/rules/casanova-eye.md)
- [런타임·세이브 계약](docs/design/runtime-save-contract/README.md) 4.2 `flagBackfill`
- [계산식](docs/design/event-system/formulas.md) 5.2½ `stage_split` 줄
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md) · [요구사항](docs/specs/REQUIREMENTS.md) · [아키텍처](docs/ARCHITECTURE.md) 「후속 정리」
- [카사노바의 눈 장](docs/design-book/parts/casanova.md) · [단계 범위 장](docs/design-book/parts/stage-ranges.md)
