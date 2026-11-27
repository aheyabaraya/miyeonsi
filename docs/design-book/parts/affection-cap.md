# 호감 상한 (F83)

## 한눈에

너무 이른 80을 막는다(Founder 2026-11-27, F83 = EV10 결정). 히로인 호감은 **그 히로인을 처음 만난 날로부터 6개월**이 지나야 75를 넘을 수 있고, **늦어도 2024-09-20**에는 풀린다. 등장 사건 수로 세지 않는다. 막혀 있는 동안 받은 점수도 사건 결론에는 그대로 센다(호감만 75에서 멈춤).

기준: 브랜치 `claude/f83-affection-cap`(F16 런타임 #47 위). 근거: 마스터 플랜 F83, [사건 시스템](docs/design/event-system/README.md) 4·5절, [계산기 formulas](docs/design/event-system/formulas.md) 4절, [런타임·세이브 계약](docs/design/runtime-save-contract/README.md) 22절. 구현: Claude(하위 에이전트) + 검토. 시험: Haiku 하위 에이전트.

```mermaid
flowchart LR
  MET["처음 만난 날<br/>introduced가 켜진 날 → metOn"] --> REL["풀리는 날<br/>= min(만난 날 + 6개월, 9/20)"]
  RULE["규칙 한 곳<br/>game/affection_cap.py<br/>값 75 · 6개월 · 9/20 (시드 rule_affection_cap)"] --> REL
  REL --> GAME["게임 p2_core<br/>호감 변화 = 0 ~ 상한 사이로 자름<br/>결론 합은 준 점수 그대로"]
  REL --> CALC["계산기 rules.py → simulate<br/>같은 함수"]
  GAME --> HINT["밤 요약<br/>「지금은 시간이 더 필요해 보인다」"]
  CALC --> CHK["R3 이른 80 없음 · R9 히로인마다 80 도달<br/>10월 사건 히로인마다 +5 자리"]
```

## 규칙

| 무엇 | 값 | 어디 |
|---|---|---|
| 상한 | 75 | 시드 `rule_affection_cap.cap_value` → `rules.affectionCap.value` |
| 기간 | 처음 만난 날 + 6개월(달력, 말일은 그 달 끝으로) | `months` |
| 늦어도 | 2024-09-20 | `release_by` |
| 처음 만난 날 | 관계 플래그 `introduced`가 켜진 게임 날짜. 세이브 `relationships[히로인].metOn` | 런타임이 기록 |
| 이미 75 위 | 낮추지 않는다(상한 = max(75, 지금 값)) | `upper_bound` |
| 결론 | 막힌 동안의 점수도 결론 합에 센다(RC8 그대로) | `occurrence.track.deltaSum` |

풀리는 날(지금 달력): 새얀·루아 3/8 만남 → 2024-09-08, 나츠 3/29 만남 → 2024-09-20(9/20 한도). 9/8 다음 달력 날이 9/20이라 셋 모두 9/20부터 75를 넘는다.

## 계산기 전후

| 검사 | 전(#47) | 뒤 |
|---|---|---|
| R1·R2·R4~R8 | 통과 | 통과 |
| R3 너무 이른 80 | 모름(EV10 미정) | **통과**(풀리는 날 전 80 없음) |
| R9 히로인마다 80 도달(새) | — | **통과** |
| 10월 사건 히로인마다 +5 자리(새) | — | **통과**(새얀 b4·b6, 루아·나츠 b1~b6) |

| 첫 80 (opt) | 시작 0 | 10 | 20 | 30 | 40 |
|---|---|---|---|---|---|
| 새얀 전 → 뒤 | 6/21 → **9/20** | — | — | 4/19 → **9/20** | 3/29 → **9/20** |
| 루아 전 → 뒤 | 5/24 → **10/25** | — | — | 3/29 → **10/25** | 3/29 → **10/25** |
| 나츠 전 → 뒤 | 5/24 → **10/25** | 5/24 → **10/25** | 5/24 → **10/25** | — | 3/29 → **10/25** |

「—」은 그 시작 호감을 주는 플레이어 MBTI가 없음. 분석 기대값(새얀 9/20, 루아·나츠 10/25)과 같다. R8: 5·7월 호감은 75에서 멈추고 10월에 100까지 간다.

## 세이브

```mermaid
flowchart LR
  OLD["세이브 판 6<br/>metOn 없음"] --> CONV["판 7로 바꿈<br/>만난 히로인마다 metOn =<br/>introduced를 켠 사건의 날짜"]
  CONV --> MIG["구조 1b49f6ac… → f4d90b86…<br/>mapped · rulesPolicy applyForward"]
  MIG --> OK["열림. 이미 받은 호감은 그대로"]
```

- 세이브 판 6 → 7(`_convert_v6`): 만난 히로인마다 `introduced`를 켠 사건(완료 효과)의 가장 이른 완료 날짜, 없으면 그 히로인 기록이 있는 가장 이른 사건 날짜, 없으면 지금 날짜.
- 규칙이 더해져 구조 지문이 바뀐다(새얀 `f4d90b86…`). 루아 개발 슬라이스는 상한을 빼고 만들어 `39166ae7…` 그대로.
- 이미 75를 넘은 옛 세이브의 호감은 낮추지 않는다(지난 결과 다시 판정 안 함).

## 화면

밤 요약의 히로인 줄 아래, 상한에 막힌 히로인(호감 75 이상이고 풀리는 날 전)에게만 작은 줄 하나: 「지금은 시간이 더 필요해 보인다」. 그 줄의 기존 글자 크기·색을 쓴다(새 색·글꼴 없음, `screens.rpy` 2줄). UI 정리 PR #45와 겹치는 파일이라 병합 순서에 따라 한 번 맞춘다.

## 확인

러너: Haiku 하위 에이전트, 구현은 Claude 하위 에이전트(Founder 「코덱스 말고 바로」). 커밋 `fc67078`.
- `python3 -m unittest discover -s db/tests` — 273건 OK(건너뜀 1)
- `yeardb.py check` 9파일 바이트 일치 · `migrate.py --check` OK(판 15) · `score-table --check`·`ranges --check`(76줄) OK · `build_annual_module.py --check` OK · `save_compat.py check` OK(인벤토리 11, 이전 줄 8) · `eventsys validate` VALID
- 런타임: phase3 `test_year_paths`·`test_annual_continuity`(3) · phase7 `test_all_event_modules`(16)·`test_approved_player_paths`(1) · phase8 `test_pr12_ui_contract`(6)·`test_casanova_eye`(12)·`test_name_colors`(3) · phase9 `test_save_contract`·`test_event_flow`(29)·`test_speech_tiers`(10)·`test_format5`(19)·`test_scene_fill_flow`(6)·`test_event_merge`(5)·`test_affection_cap`(16) · `test_format5_export`(4) — 모두 OK
- 기존 문제(main `df2e682`에서도 같음, 이 PR과 무관): phase3 `test_presentation` 15건, `tests/shell/test_shell_frame` 15건
- 옛 세이브 `tests/phase9/f16-main-saves` 5개: 3/29 밤·10/24 밤 → `metOn` 새얀·루아 2024-03-08, 나츠 2024-03-29로 열림, 사건 안 세이브는 #47과 같은 처리
- Ren'Py 8.5.3 lint 오류 없음. 밤 요약 한 줄의 실제 화면은 보지 않음
- `budget` 전후: `.work/miyeonsi-f16/f83-budget-before.txt` · `f83-budget-after.txt`

## 이번에 바뀐 점

- 새: `game/affection_cap.py`(규칙 하나), 시드 표 `rule_affection_cap`(판 15, 마이그레이션 014), 세이브 판 7(`metOn`), 계산기 R9·10월 +5 검사, R3 판정, 밤 요약 한 줄.
- 바뀜: `p2_core`(호감 변화에 상한, `introduced`가 켜질 때 `metOn`), `save_contract`, `lua_loader`, `rules.py`·`simulate.py`·`budget.py`·`ranges.py`(범위 위 끝도 상한), 범위 CSV, 게임 파일 다시 내보냄.

## 검토할 것

1. 옛 새얀 1년 증인 경로(`MBTI_BUDGET.json`, 상한 전에 만든 일정)는 8/23에 80에 닿게 짜여 있다. 그 경로 시험(`test_year_paths`)은 상한을 뺀 카탈로그로 돌린다. 증인 일정을 F83에 맞게 다시 짤지.
2. 밤 요약 문구 「지금은 시간이 더 필요해 보인다」.
3. 만난 날을 모르는(만나기 전 점수를 받은) 히로인은 9/20까지 상한(3월 사건의 나츠).

## 문서

- [런타임·세이브 계약](docs/design/runtime-save-contract/README.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md)
- [요구사항](docs/specs/REQUIREMENTS.md)
- [아키텍처](docs/ARCHITECTURE.md)
- [DB 아키텍처](docs/DB_ARCHITECTURE.md)
- [위키: 호감 상한](docs/wiki/rules/affection-cap.md)
- [F16 런타임 장](docs/design-book/parts/f16-runtime.md)
