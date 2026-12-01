# 기능 상태

Domain: runtime
Type: spec
Status: runtime-derived
Audience: internal
Last reviewed: 2026-11-22
Code baseline: `shell/saeyan-playable-demo` `000d25f1957ae335edec49a3d6f30973381cba17`

> 2026-11-24: `main`은 이제 `ddde144`이고 PR10·11·12가 들어 있다. 아래 표는 여전히 `000d25f` 기준이며, PR10–12 차이는 맨 아래 절들에 있다. 표 전체를 `ddde144`로 다시 대조하지는 않았다.

이 파일은 2026-11-22에 그 커밋의 트리를 읽고 적었다. 규칙의 정본은 [DECISIONS.md](../DECISIONS.md)다. 연간 계약 문장은 [CAPABILITIES_AND_SAVES.md](../../renpy/phase3-year-runtime/docs/CAPABILITIES_AND_SAVES.md), 연간 모듈 설명은 [phase7 ARCHITECTURE.ko.md](../../renpy/phase3-year-runtime/docs/phase7/ARCHITECTURE.ko.md), 껍데기 계약은 [SHELL_FRAME.md](../../renpy/phase3-year-runtime/docs/SHELL_FRAME.md)다. 아래 표는 그 문서를 다시 쓰지 않고, 코드가 지금 어느 상태인지만 표시한다.

## 기준 커밋

게임 코드 기준은 `000d25f`다. 그 커밋은 자리표시 목록 `e9dff13` 위에 타이틀 입구를 올린다. 2026-11-22에 `main`의 문서 이력(PR #7 병합 `140ce52` 포함)을 이 브랜치에 병합했다. 그 병합은 `game/p2_core.py`, `game/data/year.json`, `game/narrative_loader.py`를 고르지 않았다. 연간 reducer는 그 이전 `main`과 이 커밋이 같다. 타이틀 입구, 껍데기 51칸, 고운 글꼴, 플레이테스트는 `000d25f`에 있다. 이 트리는 출시본이 아니다.

| 위치 | 커밋 | 들어 있는 것 |
|---|---|---|
| 병합 전 `main` | `03c84c044ef27263f7351b72698655a47262267a`, 그 뒤 PR #7 `140ce52` | 병합된 PR #1–#4, 문서 커밋 `60af4f2`, `ec8d256`, `ee4304e`, `03c84c0`, 같은 PR 문서 규칙. 연간 51사건 런타임은 PR #3으로 여기 있다 |
| 공통 조상 | `59bf69c38843795b9b3fa770bcfaefa85d5b270c` | PR #4 병합. 데모 브랜치와 그 `main`이 여기서 갈라졌다 |
| PR #5 | `e9dff1323af4a84ff43ca1d930f7687531e10531` | 자리표시 에피소드 51칸. 이 트리가 포함한다 |
| PR #6 게임 커밋 | `000d25f` | `e9dff13` 위에 데모 입구 커밋 하나 |

`docs/handoff/2026-11-21-shell-closeout.md`, `docs/handoff/2026-11-21-shell-frame-session.md`, `docs/handoff/2026-11-22-playable-demo-session.md`는 그 main 병합으로 이 트리에 들어왔다. `docs/plans/2026-11-22-saeyan-playable-demo.md`는 양쪽 본문을 유지하고, 검증 기록은 데모 브랜치 쪽을 남겼다.

커밋 하나만의 파일 목록은 `git diff e9dff13 000d25f`다. 거기에는 `screens.rpy`, `script.rpy`, `shell_frame.py`, `shell_screens.rpy`, `p4_composition.py`, `year_playtest.rpy`, 고운 글꼴, `SHELL_FRAME.md`, 데모 계획 문서가 있다.

## 상태 단어

- **구현됨:** 이 커밋에서 그 동작의 코드가 닫혀 있다.
- **부분:** 코드가 있으나 한 명·개발 후보·미승인 각색이거나, 받은 사람 입구와 개발 검수 문이 나뉘어 있다.
- **미구현:** 그 동작을 수행하는 코드가 이 커밋에 없다.

`main`에 이미 있는 동작과, 이 브랜치에만 있는 동작을 표의 「있는 곳」에 적는다.

## PR #7이 적은 경로

PR #7은 `140ce52`로 main에 병합됐다. 이 문서는 그 규칙 문장을 `AGENTS.md`, `docs/PROJECT_GOVERNANCE.md`, `docs/decisions/DECISION_LOG.md`, `.github/pull_request_template.md`, `.agents/skills/game-project-maintenance/SKILL.md`에 다시 넣지 않는다. 이 main 병합으로 그 규칙 문장과 이 명세 파일이 같은 트리에 있다.

| PR #7 경로 | 이 브랜치 |
|---|---|
| `docs/specs/FUNCTIONAL_SPEC.md` | 이 파일. 경로를 바꾸지 않았다 |
| `docs/specs/REQUIREMENTS.md` | 같은 폴더에 둔 추적표 |
| `docs/ARCHITECTURE.md` | 2026-10-10 설계 초안은 유지하고, 맨 아래 「2026-11-22 코드 기준 구현 흐름」에 그림을 붙였다 |
| `docs/ARCHITECTURE_FLOW.md` | 만들지 않았다. 흐름도는 `docs/ARCHITECTURE.md` 한 곳이다. PR #7의 「있으면 포함한다」는 이 파일이 없으므로 경로가 늘지 않는다 |

경로 이름은 PR #7이 적은 그대로다. `docs/ARCHITECTURE_FLOW.md`는 이 트리에도 없다.

## 기능

### 입구와 루트

| 기능 | 상태 | 있는 곳 | 코드 |
|---|---|---|---|
| 타이틀 `새얀 1년`이 새얀 카탈로그로 `start` | 구현됨 | `000d25f`의 `screens.rpy`. 연간 런타임과 그 버튼 구성이 이 트리에서 만난다 | `game/screens.rpy` `main_menu`의 `start_game`, `route_catalogs.rpy` `activate_route` |
| 이어하기, 기록 불러오기, 설정, 범위·제작, 종료 | 구현됨 | 연간 UI는 `main`에 있고, 타이틀 구성은 `000d25f` diff에 포함 | `script.rpy` `continue_year`, `load_native` |
| 이야기 선택: 새얀 연간 / 루아 3날짜 4사건 | 부분 | 선택 화면은 연간 쪽. 루아 본편 승격은 없다 | `route_catalogs.rpy`. 사건 `p7.lua.arrival`, `p7.lua.reunion`, `p7.lua.boundary`, `p7.lua.reading` |
| 개발 검수 문 뒤의 모듈 검토, QA 책장, 자리표시 껍데기 | 구현됨 | `000d25f` 배치. 받은 사람 타이틀 화면 블록에는 그 버튼이 없다 | `screens.rpy` `developer_access` |
| 히로인 16명의 방, 퀘스트, 인벤토리 | 미구현 | 기획 16–17쪽. 데모 계획이 이번 범위에서 빼 두었다 | 해당 화면 없음 |

받은 사람 경로는 `label start` → `player_setup` → `narrative_loop`다 (`script.rpy`). 자리표시 메인 룸은 `label shell_entry`이고 `개발 검수`에서만 연다 (`shell_screens.rpy`).

### 달력과 사건

| 기능 | 상태 | 있는 곳 | 코드 |
|---|---|---|---|
| 14날짜, 2024-02-23부터 2025-02-14, 사건 51, 선택 101 | 구현됨 | `main` (PR #3) 사건 51. 2026-11-22 세 질문 조각이 Q2 분기를 나눠 선택이 101 | `game/data/year.json`. 첫 사건 `p3.common.prologue`, 끝 사건 `p3.common.ending.early_close` |
| 하루 루프: 달력 → 필수 사건 → 활동/휴식 → 밤 → 다음 날짜 | 구현됨 | `main` | `p2_core.execute`의 `calendar`, `story`, `agenda`, `night` |
| 활동 예산 2, 마지막 날 0 | 부분 | `main`. 동작은 있고 날짜·예산 승인은 없다 | `year.json` `rules.activityBudget`. 결정 ID는 ADAPT-TIME, D04, D05 |
| 루트 하나 `route.01` / `cast.01` 새얀 | 부분 | `main`. 16루트는 없다 | `year.json` `routes`, `casts` |
| 자리표시 질문 51칸 | 부분 | `e9dff13`, 그 위 `000d25f`. 개발 검수 껍데기. 연간 원고가 아니다 | `game/data/shell/saeyan-shell-table.json` `shell.ep.01` |

디스크의 `year.json`은 `candidateComparison`이 `gt`이고 `productionRuleApproval` 세 키가 `pending`이다. 플레이가 읽는 값은 `narrative_loader.build_annual_catalog`가 번들의 `approvedRules`를 적용한 뒤의 80 `gte`와 `approved-narrow-B`다. 이 구분은 [DECISIONS.md](../DECISIONS.md) 첫머리와 같다.

### 선택과 효과

| 기능 | 상태 | 있는 곳 | 코드 |
|---|---|---|---|
| 화면은 선택 ID만 반환하고 `execute`가 한 묶음으로 확정 | 구현됨 | `main`. 브랜치의 `screens.rpy`도 `apply_effect`를 호출하지 않는다 | `script.rpy` `prepare_choices`, `commit_captured` |
| 같은 토큰 재시도는 `AlreadyApplied`, 다른 payload는 `DecisionPayloadConflict` | 구현됨 | `main` | `p2_core.execute` |
| Q2 `p3.saeyan.project` 선택·점수는 Q1 `p3.saeyan.meet`에 따라 갈린다. 호감은 -5/0/+5만 | 구현됨 | 2026-11-22 세 질문 조각. 9쌍. 자리표시 질문은 연간에 없음 | `year.json` `requires.choiceMade`. 검사 `tests/shell/test_shell_frame.py` `Q1Q2MatrixTests` |
| 효과 종류 `affection`, `bond`, `flag`, `clue` | 구현됨 | `main` | `p2_core._effect_valid` |
| 조건 종류 `all`, `any`, `not`, `flag`, `affectionAtLeast`, `bondAtLeast`, `clue`, `completedEvent`, `choiceMade`, `endingReason`, `personality`, `routeLocked` | 구현됨 | `main` | `p2_core.evaluate`, `_condition_valid` |
| 임의 Python 효과 | 미구현 | 컴파일러가 `Unknown effect`로 거절 | `p2_core._effect_valid` |

### 호감, 유대, 10월

| 기능 | 상태 | 있는 곳 | 코드 |
|---|---|---|---|
| 호감 변화는 -5, 0, 5만. 0 아래와 100 위는 잘림 | 구현됨 | `main`. 껍데기 점수도 같은 `apply_effect` | `p2_core.apply_effect`. 껍데기는 `shell_frame.apply_choice` |
| 궁합표 256칸, 행은 플레이어, 열은 상대 | 구현됨 | `main`의 로더 적용 후 | `narrative_rules.affinity`, `approved-rules.json` |
| 10월 후보 80 이상. 79 밖, 80과 81 안 | 구현됨 | `main` | `p2_core.query_route_candidates`. 경계 `p3.boundary.exam.completed`는 `p3.common.exam` 다음 |
| 유대 변화는 -10, -5, 0, 5, 10만 | 부분 | `main`. 증가 규칙 승인은 없다 | `bondDeltas`. 결정 ID ADAPT-BOND, D09 |
| 껍데기 답에 나인기 유대 칸 | 미구현 | `shell_frame._reject_bond_fields`가 그 칸을 거절 | [SHELL_FRAME.md](../../renpy/phase3-year-runtime/docs/SHELL_FRAME.md) |
| 80을 넘는 순간 엔딩, 호감 100만으로 히든, 80 이상 세 명 상한 | 미구현 | 결정 문서가 바뀌기 전에는 넣지 않은 문장 | [FRAME_STATUS.md](../FRAME_STATUS.md) 「Chat lines」 |

### 엔딩

| 기능 | 상태 | 있는 곳 | 코드 |
|---|---|---|---|
| 해피 = 호감 100이고 정체 공개. 히든 = 호감 100, 유대 100, 정체 미공개. 그 밖은 배드 | 구현됨 | `main` | `p2_core.resolve_ending` |
| 후보가 없거나 거절하면 공통 조기 종료 | 구현됨 | `main` | `execute`의 `decline`, `commonCloseEndingID` |
| 엔딩 사건과 결과 화면, 회상은 저장된 snapshot만 읽음 | 구현됨 | `main` | `ending_result`, `narrative_replay.py`, `get_ending_replay` |
| 정식 엔딩 완료 | 미구현 | `officialEndingsComplete`는 0, `official`은 false, `productionActivated`는 false | `year.json` `manifest`. 로더가 생산 활성화를 막는다 |

### 저장과 호환

| 기능 | 상태 | 있는 곳 | 코드 |
|---|---|---|---|
| 세이브 호환·사건 흐름·말투 수준·판 5 읽기 | 구현됨. 본편은 판 5를 읽음(2026-11-26) | `claude/runtime-contract-ee66ec`, `claude/format5-export-50085d` | 아래 「런타임·세이브 · PR 6」 절과 「판 5 내보내기·게임 연결」 절이 정본 |
| 수동 6, 자동 3(`auto-night`, `auto-ending`, `auto-lua-complete`), 퀵 4. 자동 칸은 저장 버튼 대상이 아님 | 부분 | `main`. 칸은 있고 저장 정책 승인은 없다 | `reading_ux.rpy` `reading_save_slots`. 결정 ID D06 |
| 불러오기 실패 시 복구 슬롯 | 구현됨 | `main` | `script.rpy` `recover_failed_load` |
| 껍데기 칸 `shell-saeyan-1`은 연간 칸과 분리 | 구현됨 | 칸 이름은 PR #4부터. 51칸 목록과 재개 조건의 현재 코드는 `e9dff13`과 `000d25f` | `shell_frame.SHELL_SLOT`, `year_save_resumes_year` |
| 데모 저장을 완성판이 이어 받음 | 미구현 | 결정이 열려 있다 | [DECISIONS.md](../DECISIONS.md) 「아직 정하지 않은 사항」 |

버전 문자열은 `0.6.1-private-development`, 저장 폴더는 `MiyeonsiSaeyanYear-050-private-development`다 (`options.rpy`). 폴더 이름은 첫 공개 빌드 전에 한 번만 정하고 그 뒤 바꾸지 않는다(Founder RC4). `buildID`는 `miyeonsi-annual-0.5.0-private`다 (`p2_core.VERSIONS`, `year.json` 라벨). 앱 버전 문자열과 카탈로그 buildID는 다른 축이며 둘 다 세이브를 거절하지 않는다.

### 빌드와 테스트

| 기능 | 상태 | 코드 |
|---|---|---|
| PC 묶음 스크립트. SDK 경로가 있어야 하고, 업로드·서명은 하지 않음. 선행 검사는 `compile_year.py`, `test_presentation.py`, `test_year_paths.py`뿐 | 부분 | `scripts/build_pc.sh` 6–10행. 이 문서 작업에서 그 스크립트는 실행하지 않음. 아래 표의 나머지 스위트는 스크립트 밖 |
| 배포 분류에서 테스트, 세이브, `content.json`, `mvp_core.py` 제외 | 구현됨 | `options.rpy` `build.classify` |
| Python 단위 테스트 | 부분 | 아래 재실행. 해시 고정 두 건이 이 트리에서 실패 |
| Ren'Py 실기 클릭, Windows/macOS 서명, Steam | 미구현 | 이 환경에 SDK 실행을 넣지 않음. `productionActivated`는 false |

`content.json`의 `playable`은 로더가 읽지 않는다. `cast.01`은 그 파일에서 false, `cast.04`는 true이고, 실행 카탈로그는 새얀 연간과 루아 슬라이스다.

## 이 환경에서 다시 돌린 Python 테스트

2026-11-22. Linux, Python 3.12.3. 작업 디렉터리 `renpy/phase3-year-runtime`. 각 파일을 `python3 tests/...`로 실행했다. Ren'Py SDK는 켜지 않았다. `tests/phase3/test_year_paths.py`가 갱신한 `evidence/PHASE3_LEGAL_PATHS.json`은 테스트 산출물이라 문서 커밋에 넣지 않고 되돌렸다.

| 파일 | 결과 |
|---|---|
| `tests/shell/test_shell_frame.py` | 10건 OK. 호감 30→35 한 번, 재시도 `AlreadyApplied`, 저장 커서 `p3.saeyan.meet.choice.lake.line.001`, 80 관문, 엔딩 순서 happy hidden bad, Q1→Q2 합법 쌍 9 |
| `tests/phase4/test_situational.py` | 6건 중 1건 실패. `test_reducer_and_story_unchanged`가 `game/data/narrative/annual-bundle.json` 해시를 `evidence/phase6/phase5-preservation-baseline.json`과 비교한다. 그 JSON은 `main`과 이 브랜치 diff에 없다 |
| `tests/phase5/test_modular_graph.py` | 25건 OK |
| `tests/phase5/test_annual_module.py` | 11건 OK |
| `tests/phase8/independent_reading_review.py` | 7건 중 1건 실패. `test_gameplay_sources_unchanged`가 `game/p4_composition.py` 해시를 `evidence/phase8-independent/baseline-hashes.json`과 비교한다. 그 파일은 `000d25f`가 고친 파일이다. 같은 날 `main` `03c84c0`에서 다시 돌리면 첫 불일치는 `game/script.rpy`다. 메서드는 양쪽 모두 실패한다 |
| `tests/phase3/test_presentation.py` | 24건 OK |
| `tests/phase7/test_lua_slice.py` | 9건 OK |
| `tests/phase7/test_all_event_modules.py` | 16건 OK. 51사건, 101선택, 79/80/81, 엔딩 8칸 |
| `tests/phase7/test_approved_player_paths.py` | 1건 OK. 승인 프로필 16행이 해피까지 |
| `tests/phase3/test_year_paths.py` | 11건 OK. 보고 `freshStartCompletedTerminalPaths` 70, `legalChoiceSuffixesCompleted` 129, 서로 다른 선택 101, `status` PASS |

이 결과는 Python 검사다. 창을 눌러 51사건을 끝까지 걷는 플레이는 이 환경에서 하지 않았다. Mac에서의 SDK 클릭 기록은 [데모 계획](../plans/2026-11-22-saeyan-playable-demo.md) 맨 아래이고, 그 기록은 이 클라우드 실행이 아니다.

2026-11-22 Darwin arm64에서 세 질문 조각을 `year.json`에 넣은 뒤 같은 디렉터리에서 다시 돌렸다. `test_shell_frame.py` 10건, `test_year_paths.py` 11건(선택 101, 접미사 129), `test_all_event_modules.py` 16건, `test_annual_module.py` 11건, `test_presentation.py` 24건. `compile_year.py`는 실행하지 않았다. SDK `test year_play`는 아래 [세 질문 계획](../plans/2026-11-22-year-three-question-playable.md) 부록에 있다.

main을 이 브랜치에 병합하기 전에 같은 디렉터리에서 다시 돌렸다. `main` `03c84c0`의 shell은 10건 OK, phase4는 위와 같은 `annual-bundle.json` 해시 실패, phase8은 `game/script.rpy` 해시 실패, phase5 모듈·연간·독립 프로브, phase3 presentation·year paths, `compile_year.py`는 통과했다. 게임 파일이 `000d25f`인 `b493b9c`에서는 shell 8건 OK, phase4는 같은 해시 실패, phase8은 첫 불일치가 `game/p4_composition.py`였다. 새로 실패한 테스트 메서드는 없었다. `test_year_paths.py`와 연간 프로브가 쓴 evidence JSON은 되돌렸다.

## 2026-11-22 PR #10 data regeneration fix

The frozen Phase3 draft is preserved unchanged. The reviewed Q2 choice matrix and Q3 memory lines live in `renpy/phase3-saeyan-year/data/saeyan-year-v2-overlay.json`. `scripts/compile_year.py` applies this exact, versioned overlay to produce `game/data/year.json`; `scripts/build_annual_module.py` then produces `game/data/narrative/annual-bundle.json`. Both generators support `--check` to fail on stale output without modifying game data. `scripts/build_pc.sh` regenerates both in order before tests and packaging.

No game rules, save schema, or approved ending policy change. The historical draft SHA remains locked. The overlay only changes `p3.saeyan.project.choice` and `p3.saeyan.showing.lines`. A full engine click-to-ending is not established by this authoring repair.

## PR #11 planned build-time regression coverage

`scripts/build_pc.sh` now invokes the 51-event continuity suite plus the phase7 all-event and approved-MBTI-path suites after compilation and before Ren'Py lint/distribution. The new suite is Python reducer-based and checks Q1/Q2 histories, Q3 memory lines, 14-day endings, and source/reference integrity. It was authored and inspected through the GitHub connector; no command execution of the new suite or native GUI completion was available in this tool session. Current PR is draft pending execution evidence.

## PR #12 · Campus VN UI (2026-11-23)

The PC Ren'Py `game/screens.rpy` presentation has been redesigned with a campus-romance, navy/ivory UI. The main menu foregrounds start/continue/load, with the developer entry only under `config.developer`. The setup screen maintains player name/16 MBTI and a guarded QA-advanced fold. The narrative say window retains Ren'Py `window/who/what` IDs and the scroll viewport, while the choice panel preserves disabled choices, key debounce, numbered keys, and actor safe area. The pause and ending result screens use the same visual language; the ending-result HUD no longer explains numeric end conditions. Existing save/load/gallery, reading preferences, content and reducer remain unmodified. No new sprites, reference-game artwork, translations, AI conversation, or web build is introduced.

Source contract test: `tests/phase8/test_pr12_ui_contract.py` is in `build_pc.sh`. **Status:** code added via GitHub; test and Ren'Py lint are not executed in this connector session. The UI screenshot and actual keyboard/mouse click-through remain a separate acceptance gate.

## PR12 local verification entrypoint · 2026-11-23

The existing source-driven UI changes remain in `game/screens.rpy`. The new `scripts/local_verify.sh` runs **non-mutating generator checks**, phase3/7 reducer tests, and the PR12 UI source-contract test; optional `--lint`/`--launch` requests native Ren'Py. This script is present but has **not** been executed in this connected GitHub session. See `docs/handoff/2026-11-23-pr12-local-handoff.md` for actual GUI and save/restore acceptance steps.

## 말투 설계 · PR 4 · 브랜치 `claude/voice-rules-da9141`

한 줄 요약: 히로인 대사가 그 히로인 배역 MBTI의 말투에 맞는지 제작 단계에서 규칙으로 판정하는 **설계**다. 게임 실행에는 들어가지 않는다. 검사기 코드는 설계 PR이 모두 병합된 뒤 제작 단계에서 만든다(F24). 정본 설계서: [docs/design/voice/README.md](../design/voice/README.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-VOICE-01 | 말투 프로필 `miyeonsi.voice_profile.v1`: MBTI 유형마다 JSON 하나, 공통 → 유형 → 배역 → 호감 단계 → 감정 꼬리표 순 덮어쓰기 | 구현됨(제작 3단계) | README 3절, `voice/profiles/type.<MBTI>.voice.json` 예정 | F7·F11·F14·F15 |
| FS-VOICE-02 | 한 줄 검사 `check_line`: 문장 분리 → 종결어미 → 높임 수준 → 문장부호·이모티콘 → 길이 → 호칭 → 금지 표현 → 통과/경고/실패 | 구현됨(제작 3단계) | README 2·4절, `tools/voice/voice_check.py` 예정 | F7 |
| FS-VOICE-03 | 말투 수준 변형 검사 `check_variants`: 해요체·반말 변형이 닿는 수준마다 있고 핵심 내용이 같은지 | 구현됨(제작 3단계) | README 3.7·3.8 | F20·F22 |
| FS-VOICE-04 | 애교 꾸밈: 호감 80 이상 반말 대사의 선택 꾸밈, 금지 자리만 검사 | 구현됨(제작 3단계) | README 3.9 | F22 |
| FS-VOICE-05 | 한마디(감정·기억·단계·감정 이동) 검사 기본값 | 구현됨(제작 3단계, 한마디 대사 없음) | README 3.5·3.6 | F16·F19·F21 |
| FS-VOICE-06 | 호감 단계 검사: 단계 비트는 단계 하나, 그 밖은 닿는 단계 전부에서 맞아야 함 | 구현됨(제작 3단계) | README 3.4 | F16·F21 T-A |
| FS-VOICE-07 | 이름 토큰 `{cast:…\|조사}`·`{player}`·`{addr:player}` 이해, 호칭은 관계로 | 구현됨(제작 3단계) | README 9.1 | 변경 관리 C2 |
| FS-VOICE-08 | 배치 검사 `check_batch`: 어미 쏠림·느낌표·장난 흉내 비율 | 구현됨(제작 3단계) | README 4.4 | F7 |
| FS-VOICE-09 | 판·해시 `profile_fingerprint`를 오래된 칸 찾기(R1)에 넘김 | 구현됨(함수. R1 연결은 db 쪽) | README 9.2 | 변경 관리 R1 |
| FS-VOICE-10 | 음성 자산의 「문장이 바뀌면 음성 낡음」 칸 | 미구현(설계) | README 9.3 | 변경 관리 C1 |
| FS-VOICE-11 | 유형 말투 문서 틀(조사 근거/초안 표시) | 문서 있음 · ENFP·INFP·ISTP 초안(제작 3단계) | [types/TEMPLATE.md](../design/voice/types/TEMPLATE.md) | F14 |
| FS-VOICE-12 | 플레이어 선택지·대사 문체 | 초안 | [player.md](../design/voice/player.md) | 기획서 12·15쪽 |

### 동작 흐름
1. 히로인 에이전트가 반응 초안(JSON)을 낸다. 각 대사에 `LineContext`(배역 MBTI, 상대, 관계, 달, 호감 단계 목록, 감정 꼬리표, 대사 종류, 말투 수준)가 붙는다.
2. `ingest.py`가 배역 MBTI로 프로필을 골라 `check_line`·`check_variants`를 부른다(설계도 `#voice` 「검사 순서」 그래프).
3. 호감 단계 목록의 단계마다 덮어쓴 프로필로 검사하고 가장 나쁜 판정을 낸다.
4. 실행 하나의 결과 묶음에 `check_batch`를 돌린다.
5. fail은 대기 테이블에 `rejected`, warn·pass는 사람 검토로 간다. 판정과 프로필 해시를 같이 저장한다.

### 경계와 예외
- 검사기는 글자를 고치지 않고 판정만 한다. 같은 입력·같은 프로필 해시·같은 검사기 판이면 같은 결과다(무작위·네트워크 없음).
- `check_line`은 예외를 던지지 않는다. 입력 오류는 `CTX_*`·`TEXT_*` 사유 코드로 돌려준다. 프로필 파일 오류만 `VoiceProfileError`.
- 규칙 통과는 「그 히로인다움」의 보증이 아니다. 사람 검토가 남는다(README 7절).
- 세이브와 무관하다. 말투 변형은 문장 지문만 바꾼다.

### 확인한 것
- 2026-11-25 일회용 시제품(저장소 밖)으로 어미 분류를 시험했다. 새얀 대사 무작위 50문장의 종결어미 분류가 손 대조와 50/50 일치. 다른 말투로 바꾼 15문장 중 14 fail, 1 warn.
- 그때 쓴 새얀 프로필은 F14로 폐기했다(대본에서 뽑은 값이라). 지금 설계 기준의 검사기 실행은 **안 함**. ENFP 말투 문서도 **안 씀**(유형 문서 승인 뒤 제작 단계).

## 성격 연구 · PR 2 · 내용 기준 커밋 `1d4e531`

한 줄 요약: 히로인의 성격을 배역 MBTI의 유형 문서 하나에서 정하고, 그 문서의 표가 "이 선택에 어떤 감정으로 반응하나"와 "이 유형에게만 예상 밖인 함정 값"을 제작 도구와 검사기에 넘긴다. 게임 코드·`year.json`·세이브는 바꾸지 않는다(설계 PR).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-MBTI-01 | 판단 틀: 극 태그 규칙(맞음 +5·반대 −5·유지 0), 극 의미는 Big Five, 인지기능은 결 메모 | 구현됨(문서) | `docs/research/mbti/01-framework.md`, `03-reaction-rule-design.md` | 기획서 14·15쪽, F1 |
| FS-MBTI-02 | 유형 문서 16개: 성격·연애·극적 장면·좋아함/싫어함·교차 주의·규칙 대응표·예시 장면·조사된 말투 정보 | 구현됨(문서) | `docs/research/mbti/types/<MBTI>.md` (머리말 `version`) | F14 |
| FS-MBTI-03 | 감정 꼬리표 9개(감정 7 + 표시 전용 2)와 허용 점수, 같은 사건 안 켜진 감정의 한 칸 이동, 서운함 1번, 사건 끝 결론 | 구현됨(문서) | `04-emotions-and-traps.md` 1절 | F15·F16·F17·F20·E1 |
| FS-MBTI-04 | 함정: 상황 태그 × 하는 일 × 유형 → 미리 정한 값, 이길 길, 나인기 힌트·수첩 | 구현됨(문서·표) | `04` 2절, 유형 문서 7.5, `registry/type_traps.json` (44행) | F23, T2·T3·T6 |
| FS-MBTI-05 | 상황 태그 등록부 | 구현됨(표) | `registry/situation_tags.json` (상황 태그 21·하는 일 63) | F23, J7 |
| FS-MBTI-06 | 유형 반응표(기계 표) | 구현됨(표, 생성물) | `registry/type_reaction_tags.json` (352행) | 정본 지도 G2 |
| FS-MBTI-07 | 게임 안 적용(점수 계산·꼬리표 검사·함정 적용) | 미구현 | PR 3(사건 시스템)·PR 5(제작 DB)·런타임이 맡는다 | F24 |

### 동작 흐름
설계도 장 [parts/mbti.md](../design-book/parts/mbti.md)의 「한눈에」·「감정」 그래프.
1. 웹 조사 원자료(git 밖) → 02 기준표 → 유형 문서 16개.
2. 유형 문서 7.1~7.3 → `type_reaction_tags.json`, 7.5 → `type_traps.json` (`docs/research/mbti/tools/export_*.py`로 생성).
3. 선택 하나: 기본 결과(극 규칙·관계 품질 기본값) → 함정 값 → 편들기 → 켜진 감정 한 칸 이동 → 꼬리표(허용 점수 검사).
4. 사건 끝: 결론(좋음·보통·나쁨, 끝 감정, 기억)이 다음 사건 열림·등장·이탈을 정한다.

### 경계와 예외
- 꼬리표가 허용 점수를 벗어나면 검사 실패. 함정 값이 기본값과 같으면 경고. 함정 뒤 +5 선택지가 없는 히로인이 있으면 실패(이길 길).
- 유형 문서 판이 오르면 그 유형의 승인된 반응은 「오래됨」(변경 관리 R1).
- 세이브: 사건 중간 저장 시 히로인별 켜진 감정 하나가 세이브에 들어가야 한다(런타임 PR에서 처리).

### 확인한 것
- 2026-11-25, 로컬: 꼬리표↔점수 검사(16개 위반 0), 함정 표 검사(`intent_id` 등록부 일치·기본값과 다름·꼬리표 허용 점수), 유형 반응표 검사(유형마다 반응 종류 모두 있음·위반 0), 근거 줄 범위 검사(모두 범위 안), 나무위키 원문 5어절 겹침 검사(0). 검사 도구는 `docs/research/mbti/tools/`(원문 겹침 검사만 git 밖).
- 안 함: 게임 실행, Ren'Py 검사, 계산기·80점 예산 검사(event-system), 설계도 mermaid 그림 화면 확인.

## 사건 시스템 · PR 3 · 설계 (2026-11-25)

한 줄 요약: 제작자가 공통 사건·사다리 사건·화해 사건을 같은 틀(도입 → 비트 → 마무리, 비트 수는 공통 사건 5~7 · 사다리 2 · 화해 1 · 옛 본편 사건 1, 모두 늘릴 수 있음)로 만들고, 사건이 끝날 때 히로인마다 내린 결론으로 다음에 열릴 사건·등장·탈락·이탈이 정해지게 한다. **이 절은 설계이고, 게임 코드·`year.json`·세이브는 아직 바뀌지 않았다.** 정본은 [docs/design/event-system/](../design/event-system/README.md), 설계도는 [design-book 장 event-system](../design-book/parts/event-system.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-EVT-01 | 사건 틀: 도입 → 비트 → 마무리(비트 수 기준표 README 2.4), 자리(`@main` 등)로 16명이 같은 틀을 씀. 비트 안 대화 단락·대화 선택으로 넓힐 수 있음(README 2.5) | 미구현(설계) | event-system README 2절, `db-shapes.md` 5절 | F4·F21, 기획서 3쪽 |
| FS-EVT-02 | 비트: 본문 한 갈래 → 선택지 3개 → 등장 히로인별 반응 한 줄, 흐름(다음 비트 / 사건 끝 / +5면 다음 비트) | 미구현(설계) | README 2.1, `choice_option.flow` | F16, 기획서 14·15쪽 |
| FS-EVT-03 | 점수 규칙: 극 태그·관계 품질·함정(`type_trap`)·기억 꺼내기, 켜진 감정 한 칸 이동(서운함 1번), −5·0·+5 | 미구현(설계) | README 2.3, `traps.md` | 03·04 문서, F17·F23 |
| FS-EVT-04 | 사건 결론: 히로인마다 좋음·보통·나쁨, 끝 감정, 기억(사건당 ≤3) | 미구현(설계) | README 3절, `rule_event_outcome` | F16, EV25(검토) |
| FS-EVT-05 | 열림 조건: 사다리 층(호감 20·35·55, 층 비트 2·1·3, 층마다 가장 이른 날 4/19·6/21·9/20, 층 사이 28일 이상: F100), 기억 열쇠, 화해 사건, 경고 한마디, 특별 사건 | 미구현(설계) | README 4절, `event.open_condition_id` | F16, F100, EV26(검토) |
| FS-EVT-06 | 등장: 도입에서 한 번, 최대 5명, 등장 하한 5월 20·7월 40·10월 75, 순위 키 | 미구현(설계) | README 4.2, `event_presence_rule` | EV2, F18 |
| FS-EVT-07 | 점검·탈락·유력·이탈: 5월 끝 20, 7월 끝 40·60, 나쁨 2번 연속 또는 20→0 | 미구현(설계) | README 5절, `relationship_checkpoint`, `rule_dropout` | F17, EV21 |
| FS-EVT-08 | 단계 맞춤: 단계 비트만 호감 단계별 반응, 나머지는 단계 중립 + 단계 한마디, 표정 = 단계 + 감정 | 미구현(설계) | `stage-matching.md` | EV30~EV33, F19 |
| FS-EVT-09 | 말투 변형: 해요체·반말 둘만, 그 사건에서 닿는 수준만 | 미구현(설계) | `stage-matching.md` 8절 | F20·F22, EV39(검토) |
| FS-EVT-10 | 계산기: 단계 범위·대사 칸·예산(R1~R8)·시험 경로 Q1~Q12 | 부분 구현: 대사 칸·실행 수·R1~R8·단계 범위(`ranges.py`)는 FS-CALC(계산기 절). Q1~Q12는 아직 | `formulas.md` 4·5절, `db/tools/eventsys/` | — |

### 동작 흐름
1. 날짜가 오면 열림 조건으로 열린 사건을 고른다(설계도 그래프 3).
2. 도입에서 등장 히로인을 한 번 정한다(최대 5명, 등장 하한).
3. 비트마다 선택 → 점수 규칙 → 반응 한 줄 + 한마디 → 흐름(설계도 그래프 2).
4. 마무리에서 결론(좋음·보통·나쁨, 끝 감정, 기억)을 남긴다.
5. 결론과 점검이 사다리·화해·경고·이탈·탈락·유력을 정한다.

### 경계와 예외
- 사건 안에서 저장한 세이브는 비트를 바꿔도 ID 대응표로 옮기고, 못 옮기면 그 사건 마무리로 보낸다. 받은 점수는 다시 주지 않는다(README 11.3, EV15).
- 탈락·이탈은 되돌리지 않는다. 내보내기 검사가 `cut`·`dropped`를 끄는 효과를 막는다.
- 점수는 시드에 쓰지 않고 내보낼 때 규칙으로 계산한다(R4).

### 확인한 것
- 3월 사건 놀이판(그림 페이지)을 node로 돌려 문서의 ENTJ 예와 같은 값을 확인함.
- 단계 범위·대사 칸은 구간 계산 임시 스크립트로 셈(저장소에 넣지 않음). 정식 계산기는 안 만듦.
- 게임 실행·Ren'Py 검사·세이브 시험: 안 함(런타임 변경 없음).

## 런타임·세이브 · PR 6 · 브랜치 `claude/runtime-contract-ee66ec`

한 줄 요약: 패치(문장·이름·그림)를 해도 플레이어 세이브가 그대로 열리고, 게임 처리기가 사건 흐름(등장·결론·이탈·점검)과 말투 수준을 직접 계산하며, 판 5 콘텐츠 파일(구조 파일 + 글 표)을 읽을 수 있다. 설계 정본: [런타임·세이브 계약](../design/runtime-save-contract/README.md). 설계도: [`#runtime`](../design-book/index.html#runtime).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-RT-01 | 세이브는 **구조 지문**만 비교한다. 문장·이름·멤버·그림·버전 라벨이 바뀐 빌드는 세이브와 책장 회상을 그대로 연다 | 구현됨 | `save_contract.FIELD_CLASSES`·`fingerprints`, `p2_core.validate_state` | 변경 관리 R5, RC1 |
| FS-RT-02 | 배역 정체 = 배역 ID + 배역 MBTI. 멤버 교체는 세이브와 무관 | 구현됨 | `save_contract.cast_identity` | R5 |
| FS-RT-03 | 세이브 불러오기 준비: 판 4·5 변환, 구조가 바뀌면 추가형 자동 이전 또는 검토된 ID 대응표, 사라진 자리는 선택 전이면 사건 첫 줄로. 실패하면(옮길 길 없음·미래 판·손상·스크립트 위치 상실) 묻지 않고 같은 회차의 가장 최근 정상 세이브를 열고 이유를 한 번 알린다. 원본 슬롯은 쓰지 않고, 옮기기 전 원본은 칸마다 하나인 숨은 사본 `_backup-<칸>`에 덮어쓰며 그 칸에 새로 저장하면 지운다 | 구현됨 | `save_contract.prepare_load`, `script.rpy` `load_native`·`fail_over`·`newest_good_slot`·`backup_before_migration` | C9, RC2·RC5·RC26·RC27 |
| FS-RT-04 | 불러오기의 진행 정본은 세이브 JSON의 RunState. 불러온 뒤 언제나 진행 루프를 다시 시작(스크립트 위치를 잃어도) | 구현됨 | `p2_presentation.PENDING_LOAD`, `label year_resume`, `label year_load_failed` | K10(구현 중 발견) |
| FS-RT-05 | 출시 관문: 출시한 구조마다 지금 구조로 가는 길이 없으면 빌드 검사 실패 | 구현됨 | `scripts/save_compat.py check`, `game/data/save_migrations.json` | 4.2절 |
| FS-RT-06 | 조건 붙은 효과(`when`)와 사건 도입 효과(`onEnter`). 한 효과 목록은 한 상태로 평가, 겹치는 효과는 명령 전체 거절 | 구현됨 | `p2_core.apply_effects`, `_enter`, `_complete_event` | M2, RC7 |
| FS-RT-07 | 사건 흐름: 등장(순위·최대 5·루트 잠금 뒤 3), 사건별 기록(시작·점수 합·끝·결론), 진행 중 결론 조건 `eventOutcome`, 결론 좋음·보통·나쁨, 이탈(나쁨 2번 연속 또는 20을 찍은 뒤 0) → 이별 사건, 점검(탈락·유력), 모두 떠나면 공통 조기 종료, 일반 열림 조건, 10월 고백 후보에서 떠난·빠진 히로인 제외 | 구현됨(콘텐츠 대기) | `p2_core._decide_presence`·`_apply_conclusion_rules`·`_after_completion` | F16·J1·J2·J3, RC8~RC12 |
| FS-RT-08 | 한 선택에 말로 반응하는 히로인 최대 2명, 나머지는 표정만. 단계가 오르면 반응 동안 직전 단계 표정 값 | 구현됨(그림 대기) | `p2_core._choose_speakers`·`face_for`, `script.rpy` `active_faces` | EV35·EV36, RC13~RC15 |
| FS-RT-09 | 말투 수준: 해요체 → 반말 → 애교(한 방향 기록), 반응 동안 직전 수준, 수업 장면 조교 해요체, 변형은 해요체·반말 두 수준, 대화 기록은 그때 말투 | 구현됨(변형 대사 대기) | `p2_core._raise_speech_tiers`·`speech_tier_for`, `p2_presentation.line_text` | F20·F22, RC16~RC19 |
| FS-RT-10 | 이름 토큰 `{cast:배역\|조사}`·`{player\|조사}`(db-schema 문법). 대사·선택지·대화 기록·회상·화면 문구에서 그릴 때 푼다 | 구현됨 | `name_tokens.py`, `p2_presentation.render_text` | C2, 용어 사전 |
| FS-RT-11 | 판 5 콘텐츠 읽기: 구조 파일 + 글 표, 펼친 사건 그래프(비트마다 선택), 출시판 메모 없음 | 읽기 구현됨(전환은 db-schema 내보내기 뒤) | `content_loader.py`, `p2_core._install_v5_event` | year.json 검토 2·3·4, RC20~RC23 |
| FS-RT-12 | 결론 화면 표기 좋음·보통·나쁨 | 구현됨(쓰는 화면 대기) | `p2_presentation.OUTCOME_LABELS` | F21 T-G |
| FS-RT-13 | 옛 세이브 시험 자료: 이전 빌드(main `ddde144`)가 실제 UI로 만든 세이브 10개와 책장 기록 | 구현됨 | `tests/save-fixtures/app-0.6.1-main-ddde144/` | C10 |
| FS-RT-14 | 세이브에 쌓이는 이력 상한: 처리 기록 최근 64개(그 앞은 이력 해시 `receiptBase` 한 줄), 대화 기록 최근 200줄, 고른 선택지 ID 목록 `choicesMade`는 끝까지. 불러올 때 옛 세이브도 같이 줄인다. Ren'Py 되감기 기록 40개 | 구현됨 | `p2_core.trim_history`·`compact_history`·`validate_state`, `options.rpy` `rollback_length` | 설계 20절, RC24·RC25·RC29 |
| FS-RT-15 | 루아 3날짜 슬라이스는 개발용: 코드 이름 `dev_`, 화면 문구 「개발용」, 세이브에 저장되는 `lua`·`auto-lua-complete`는 유지. 타이틀 「이야기 선택」은 개발자 모드에서만 보인다 | 구현됨 | `route_catalogs.rpy`, `lua_loader.py`, `screens.rpy` `main_menu` | 설계 20.5절, RC28·RC30 |

### 동작 흐름

1. 화면이 명령(선택지 ID 등)을 보낸다 → `p2_core.execute`가 사본 위에서 효과·커서·사건 흐름·말투 수준을 한 묶음으로 확정한다(설계도 「한 선택 처리 순서」).
2. 저장하면 Ren'Py 세이브에 RunState와 그 JSON 사본(구조·문장 지문 포함)이 같이 들어간다.
3. 불러오면 JSON 사본을 `prepare_load`로 검사·변환·이전한 뒤 진행 루프를 다시 시작한다(설계도 「세이브 지문과 불러오기」).
4. 게임 시작 때 콘텐츠를 읽고 지문을 계산한다. 판 5면 구조 파일과 글 표를 합친다(설계도 「판 5 읽기」).
5. 사건이 끝날 때 결론 → 이탈·점검 → 완료 효과 → 기록 마감 → 이별 사건 → 경계 또는 모두 떠남(설계도 「사건 흐름 상태」).

### 경계와 예외

- 같은 명령을 다시 보내면 `AlreadyApplied`, 보상이 두 번 들어가지 않는다. 다른 내용으로 같은 토큰이면 거절.
- 효과가 겹치거나 검증에 실패하면 명령 전체가 거절되고 상태는 그대로다.
- 미래 판 세이브, 옮길 길이 없는 세이브, 손상 세이브는 원본을 지우지 않고 이유를 보인다. 새 회차로 몰래 바꾸지 않는다.
- 불러오기·화면 다시 그리기·회상은 효과를 다시 실행하지 않는다.

### 확인한 것 (2026-11-25, macOS arm64, 이 브랜치)

| 검사 | 결과 |
|---|---|
| `scripts/local_verify.sh --lint`(기존 Python 시험, 세이브 호환 검사, 세이브 계약 33·사건 흐름 29·말투 9·판 5 12, Ren'Py lint) | 통과(마지막 전체 실행: 판 5 커밋 시점) |
| 꾸러미 정리 때 정렬(이름 토큰 `\|`, 말투 변형 두 수준) 뒤 Python 시험 | 세이브 계약 33·사건 흐름 29·말투 10·판 5 12 통과. lint·실기는 다시 돌리지 않음 |
| Ren'Py 실기: 이전 빌드 세이브 10개 불러오기, 같은 세이브를 문장만 바꾼 빌드에서 불러오기, 손상 세이브 보존, 새 세이브 왕복 | 통과(세이브 판 6 시점에 다시 2건 통과) |
| 안 한 것 | Windows 실기, 패키지 빌드, 사람 플레이, 판 5 실제 내보내기 파일(아직 없음)로 하는 시험, 표정 그림 그리기 |

## 카사노바의 눈 · PR 7 · 브랜치 `claude/casanova-eye-564f3d`

한 줄 요약: 플레이어는 나인기를 만나고 히로인과 인사한 뒤에만 밤 요약과 수첩에서 그 히로인의 호감, 호감 단계, MBTI를 본다.

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-EYE-01 | 공개 조건: 월드 플래그 `naingi_introduced`와 그 히로인의 관계 플래그 `introduced`가 모두 참 | 구현됨 | `p2_core.casanova_eye` | 기획서 6쪽(나인기에게서 얻음). 히로인별 조건은 확장 |
| FS-EYE-02 | 공개되면 호감 숫자·막대, 호감 단계, MBTI 네 글자 전부 | 구현됨 | `p2_core.casanova_eye`, `p2_presentation.eye_rows` | 기획서 5·6·15쪽 |
| FS-EYE-03 | 호감 단계 이름: 0 눈과 고개를 돌림, 20 무표정, 40 살짝 웃음, 80 홍조(100 포함). 60은 이름 없이 구간만 | 구현됨 (글만. 표정 그림 없음) | `p2_presentation.eye_stage_text` | 기획서 15쪽, 용어 사전 「호감 단계」 |
| FS-EYE-04 | 밤 요약·수첩: 공개 전에는 숫자·막대 대신 「카사노바의 눈: 아직 보이지 않음」과 이유 | 구현됨. 이전에는 조건 없이 숫자·막대가 보였다 | `screens.rpy` `night_summary`, `journal` | Founder 지시 2026-11-24 |
| FS-EYE-05 | 인물 상세(10월 「자세히 보기」): 호감·MBTI를 같은 공개 조건으로 제한. 2026-11-26 후속: 밤 요약·수첩과 같이 호감 숫자·막대·호감 단계 이름·MBTI 네 가지를 다 보인다 | 구현됨 | `screens.rpy` `candidate_details` | Founder 지시 「기획서대로」 2026-11-24 |
| FS-EYE-06 | 대화창에는 숫자를 붙이지 않는다 | 유지 | — | Founder 결정 2026-11-24 |
| FS-EYE-07 | 방 허브의 「호감이 높으면 더 많은 정보」 | 미구현 | 방 허브 없음 | 기획서 17쪽 |

### 동작 흐름
설계도 `#casanova` 「언제 열리나」·「어디에 보이나」 그래프.
1. 프롤로그가 끝나면 `naingi_introduced`가 켜진다(기존 사건 효과).
2. 히로인의 첫 만남 사건이 끝나면 그 히로인의 `introduced`가 켜진다(사건 효과). 새얀·루아는 3/8 `p3.saeyan.meet`, 나츠는 3/29 3월 공통 사건 마무리 `p3.common.m03.end`(2026-11-26 후속에서 더함).
3. 화면이 `eye_rows`(또는 인물 상세는 `casanova_eye`)를 부른다. 두 플래그를 읽고 공개 여부와 값을 돌려준다.
4. 화면은 공개면 숫자·막대·단계·MBTI를, 아니면 잠김 문구를 그린다.

### 경계와 예외
- 상태를 바꾸지 않는다. 세이브·불러오기·되돌리기 뒤에도 같은 상태에서 같은 결과다.
- 세이브 필드와 `schemaVersion`은 바뀌지 않는다. 기존 세이브는 그대로 열린다.
- 모르는 배역 ID는 `RuleError`.
- 호감이 떨어져도 공개는 유지된다(공개 조건이 호감에 기대지 않는다). 단계 이름만 현재 호감을 따른다.

### 확인한 것
2026-11-24, 로컬 Mac, Python 3.14, Ren'Py 8.5.3.
- `tests/phase8/test_casanova_eye.py` 12건 OK(2026-11-25 다섯 단계 맞춤 뒤 다시 OK).
- `tests/phase3/test_presentation.py` 25건, `tests/phase8/test_pr12_ui_contract.py` 6건, `tests/phase3/test_annual_continuity.py` 3건, `tests/phase3/test_year_paths.py` 11건 OK.
- `tests/shell/test_shell_frame.py` 타이틀 문구 2건 실패. 변경 전 `ddde144`에서도 같다.
- Ren'Py lint 오류 없음. 실제 엔진 캡처 `eye_capture` PASS(밤 요약·수첩, 잠김/공개). 증거 `renpy/phase3-year-runtime/evidence/casanova-eye/`. 캡처는 다섯 단계 맞춤 전 판이며 그 화면의 문구(40–59점 · 살짝 웃음)는 바뀌지 않았다.
- 안 함: 인물 상세 실제 화면 캡처(10월까지 진행 필요).

## 제작 DB · PR 5 · 3656d08

한 줄 요약: 제작자가 게임 콘텐츠를 git의 표별 시드로 관리하고, 검사를 통과한 시드에서 게임 파일(`year.json`, actor JSON)과 Founder용 CSV를 만든다. 히로인 에이전트의 반응 초안은 대기열에서 사람이 승인한 것만 시드로 들어간다.

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-db-01 | 시드 → content.db → year.json·actor JSON 내보내기와 바이트 일치 검사 | 구현됨 | `db/tools/yeardb.py`, `yeardb/core.py`, `scripts/local_verify.sh` | Founder 2026-11-24(DB 두기), F2 |
| FS-db-02 | 시드 판과 마이그레이션, 실패하면 되돌림. 끝날 때 내보낸 파일 전부를 바이트 비교하고, 게임 파일을 일부러 바꾸는 마이그레이션은 `OUTPUT_CHANGE`로 표시(DB-08) | 구현됨 | `db/tools/migrate.py`, `db/migrations/001~011` | M3 |
| FS-db-03 | 이름·그림은 멤버가 가짐, 배역에 앉힌 이력, 조사 토큰 `{cast:…\|은}` | 구현됨 | `cast_member_assignment`, `member_name`, `yeardb/tokens.py` | H1~H3, C2·C3 |
| FS-db-04 | 자산 등록표(판·sha256·권리), 초상 16장, 출시 채널 권리 게이트 | 구현됨 | `asset`, `asset_revision`, `cast_asset`, `actor_layout` | C1, H4~H8 |
| FS-db-05 | 비트·비트별 선택·흐름, 결론·이탈·점검·사다리·등장 표(행은 데이터 단계에서) | 구현됨(표) / 미구현(게임이 읽기) | `template_beat`, `choice`, `rule_*`, `event_presence_rule` 등 | F16, F17, J1~J4 |
| FS-db-06 | 함정 표(유형 × 상황 태그 × 하는 일)와 이길 길·상한 검사 | 구현됨 | `type_trap`, `yeardb/rules.py`, `yeardb/registry.py` | F23, J7 |
| FS-db-07 | 말투 변형(해요체·반말) 표 | 구현됨(표) / 미구현(게임이 읽기) | `line_variant`, `base_tier` | F20, F22, J6 |
| FS-db-08 | 반응 초안 대기열: 패킷(판 2, 상황 태그·장소·하는 일·등록부 판 포함)·입력 해시 재사용·형식·말투·점수 검사·승인(직전에 규칙 다시 계산, R302·R304)·되돌리기 | 구현됨 | `db/tools/agentq/`, `db/agent_schema.sql` | F3, G1~G4 |
| FS-db-09 | 변경 영향 명령, 묘비, Founder용 CSV 내보내기 | 구현됨 | `yeardb.py impact`, `retired_id`, `yeardb.py export-csv` | C4·C5, J5 |

### 동작 흐름
1. 시드를 바꿀 때는 마이그레이션(`migrate.py`)만 표 모양을 바꾼다. 사람은 값 행을 고친다.
2. `yeardb.py build`가 시드를 `content.db`로 만들며 FK·CHECK를 검사한다.
3. `yeardb.py check`가 검사 뷰와 내보내기 검사를 거쳐 `year.json`과 actor JSON을 만들고 지금 파일과 바이트로 비교한다(설계도 「한눈에」 그래프).
4. 에이전트: `agentq.py packet` → `bin/loom-agent` 실행 → `agentq.py ingest` → `review approve --write-seed`(설계도 「에이전트 대기열」 그래프).
5. `yeardb.py export-csv`가 감정·단계·점검·사건 목록·함정 CSV를 한국어로 만든다.

### 경계와 예외
- 게임은 SQLite를 열지 않는다. 새 표(비트, 결론, 등장, 말투 변형)는 `year.json`에 아직 나가지 않는다(runtime-contract 몫). 새 관계 플래그는 `runtime_ready=0`이라 내보내지 않는다.
- 마이그레이션이 실패하면 시드 파일을 원래 바이트로 되돌린다(M003). 내보내기가 바이트로 다르면 M004.
- 저장소 시드에 승인 결과를 쓰려면 `MIYEONSI_SEED_AUTHORITY=db-seed`가 필요하다(R004). 승인 점수는 언제나 규칙 점수다.
- 세이브 영향 없음: 내보낸 파일이 바이트까지 같다.

### 확인한 것
2026-11-25, 이 Mac(Python 3.14.8, SQLite 3.53.4): `python3 -m unittest discover -s db/tests` 전부 통과, 저장소 시드 `migrate.py` 판 1→12와 재실행 NOOP, `yeardb.py check`가 `year.json`과 actor JSON 3개 바이트 일치, `scripts/local_verify.sh` 기본 모드 통과. Ren'Py lint·실행은 안 함. 실제 히로인 에이전트 실행은 안 함(페르소나·말투 등록이 아직 없다).

## 루아 등장 · PR 8 · 기준 main `de8be73`(시드 판 12)

한 줄 요약: 루아(INFP)가 새얀의 사건 2곳(3/8 첫 만남, 4/19 겹친 약속)에 같이 등장하고, 플레이어가 고른 선택지 하나가 새얀과 루아의 호감을 함께 바꾼다.

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-RC-01 | 루아(`cast.04`)를 루트 없는 연간 배역으로 둔다. 시작 호감은 14쪽 궁합표 INFP 열 | 구현됨 | `db/seed/cast.jsonl`, `cast_member_assignment.jsonl`(cast.04→M04), `narrative_rules.apply_approved_rules` | 기획서 14쪽, F9 |
| FS-RC-02 | 한 사건에 등장한 히로인만 그 사건의 선택지로 호감이 바뀐다(무대에 없으면 거부) | 구현됨 | `game/p2_core.py` `_target`, `compile_catalog`의 등장 검사 | F9, 확장(Founder 승인 2026-11-25) |
| FS-RC-03 | 3/8 「신발이 나온 하늘」: 도서관 쪽으로 가던 루아가 같이 선다. 도서관 새얀 −5·루아 +5 / 호수 +5·−5 / 다음에 0·0 | 구현됨 | `db/seed/event_line.jsonl`(`p3.saeyan.meet.*.lua.*`), `effect.jsonl`, `event_cast_binding.jsonl` | 기획서 15쪽 E/I 예시. 같이 있는 히로인에게도 적용은 확장 |
| FS-RC-04 | 4/19 「두 번 적힌 약속」: 루아가 끼어들어 새얀이 밀어 둔 약속이 루아의 것임이 드러난다. 루아 0 / +5 / −5(새얀과 같은 방향) | 구현됨 | 같은 시드 표(`p3.saeyan.overbook.*.lua.*`) | 확장(P 극 태그 선적용) |
| FS-RC-05 | 첫 만남 뒤 루아 `introduced` 기억 | 구현됨 | `effect.jsonl`(사건 마무리 효과) | — |
| FS-RC-06 | 루아는 10월 고백 후보에 나오지 않는다(루트가 없음) | 구현됨 | `p2_core` 경계·후보 계산이 루트 소유 배역만 셈 | 기획서 14쪽(80 이상 한 명 고르기)은 루트가 생긴 뒤 다시 정함 |
| FS-RC-07 | 0.6.1 세이브를 루아가 들어간 판으로 옮긴다(루아 = 시작 프로필 값) | 구현됨 | `game/data/save_migrations.json`, `game/data/save_structures/22f92ba4….json`, `save_contract._apply_step` | 런타임·세이브 계약 4.3(히로인 추가) |

### 동작 흐름
설계도 장 `docs/design-book/parts/ref-cast.md`의 「장면 흐름」 그래프.
1. 날짜에 새얀의 본편 사건이 열린다. 사건의 등장에 새얀과 루아가 적혀 있어 화면은 두 사람을 함께 세운다.
2. 도입 대사 중 루아의 첫마디가 나온다.
3. 선택지 3개 중 하나를 고르면 중앙 처리기 한 번에 두 히로인의 호감 변화가 함께 적용된다.
4. 반응 대사가 나오고 마무리로 사건이 끝난다. 대사는 사건 안에서 한 갈래다(F16, 상태로 갈리는 줄 없음).

### 경계와 예외
- 무대에 없는 히로인을 효과 대상으로 쓰면 콘텐츠를 읽을 때 거부한다(`Cross-cast authored binding`).
- 배역이 늘어 새얀 연간의 **구조 지문**이 바뀌었다(`22f92ba4…`). 출시된 0.6.1 구조(`bd270f7d…`)에서 오는 이전 기록 한 줄(`castChanges: cast.04 add`, Founder 승인 근거 기록)을 `game/data/save_migrations.json`에 더했다. 0.6.1 세이브는 「옮김」으로 열리고, 루아 관계 칸은 그 세이브의 시작 프로필 값(14쪽 궁합표)으로 채운다. 새얀 관계·커서·기록은 그대로다. 루아 개발 슬라이스 세이브는 추가만 있어 자동으로 옮겨진다. 이미 3/8을 지난 세이브는 루아의 첫 만남 점수를 받지 않는다(지어내지 않음).
- 줄마다 누가 서 있는지는 아직 모델에 없다. 호수 선택 뒤 루아가 떠나는 대사에도 그림은 남는다.

### 확인한 것
main(`1bf54a9`)을 이 브랜치에 병합한 상태(`180e267`)에서 2026-11-25, macOS arm64, Python 3.14.
- `python3 db/tools/yeardb.py check`: `year.json`과 배우 JSON 3개 바이트 일치(시드 판 12).
- `bash renpy/phase3-year-runtime/scripts/local_verify.sh`(Python만, `--lint` 없음): exit 0. 세이브 호환 검사(4 inventories, 2 released, 2 legacy, 1 migration), 세이브 계약 39, 사건 흐름 29 등 전부 통과.
- `db/tests/*` 19개 파일: 전부 통과(main `1bf54a9`, db-schema #24로 판 1 비교가 얼린 사본 기준이 된 뒤 다시 병합해 확인).
- Ren'Py lint·실제 실행: **안 함**(Founder 지시로 실행 시험 중지). 이전 판(시드 판 1)에서 lint exit 0, 시작 호감(ENTJ 새얀 30·루아 40)까지만 엔진에서 확인.

## 계산기·예산 검사 · 제작 1단계 · 브랜치 `claude/calculator-e50929`

한 줄 요약: 제작자가 프로토타입 공통 사건 4개의 대사 칸·에이전트 실행 수를 세고, 80점 예산 검사 R1~R8을 시작 호감 묶음마다 판정한다. 게임·시드·세이브는 바꾸지 않는 제작 도구다. 설계도는 [design-book 장 calculator](../design-book/parts/calculator.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-CALC-01 | 사건 JSON 읽기·검증: 선택지 3개, 성격 반응 세트, 자리 소속, 기억 쓰기 ≤3·읽기 ≤2, 함정 상한, 등장 ≤5, 열림 조건이 다른 사건의 선택(`choiceMade`)을 읽지 않음, 허용 점수 밖 꼬리표 | 구현됨 | `db/tools/eventsys/model.py` | formulas 5절, 04 1.2 |
| FS-CALC-02 | 선택 하나의 점수 규칙 ①~⑤의 유일한 구현(극·관계 품질·함정·기억·편들기·달래기·감정 이동·꼬리표·0~100) | 구현됨 | `db/tools/eventsys/rules.py` | README 2.3, 04, F23, EV28 |
| FS-CALC-03 | 사건 끝: 결론(Δ 합, 자르기 전 값), 나쁨 연속·20→0 이탈, 5·7월 점검 탈락·유력. 런타임과 같은 결과 | 구현됨 | `db/tools/eventsys/conclude.py` | README 3·5절, `p2_core.py` |
| FS-CALC-04 | 열림: 사다리 20·40·60(3월 `walk` 기억이면 1층 0에서), 화해, 경고, 등장(prototype 4.3 + 하한), 10월 경계 | 구현됨 | `db/tools/eventsys/open.py` | prototype 3·4절, checkpoints.csv |
| FS-CALC-05 | 사건 하나 안 경로 펼치기, 사건 사이 정책(opt·letter·min·slip1) × 시작 호감 0·10·20·30·40 × 대상 히로인으로 10월 경계까지 | 구현됨 | `db/tools/eventsys/simulate.py` | formulas 4.1 |
| FS-CALC-06 | 대사 칸 360·히로인 실행 79·실행 90·본문 초안까지 127, 비트×등장 64, 경로 729/243/243/729 | 구현됨 | `db/tools/eventsys/count.py` | formulas 3.1 |
| FS-CALC-07 | R1~R8 판정. 미정 값은 비관(−5)·낙관(+5) 두 번 돌려 PASS·FAIL·UNKNOWN, 궁합표에 없는 묶음은 N/A. 함정 상한은 데이터에서 읽음 | 구현됨 | `db/tools/eventsys/budget.py` | formulas 4.2, F26, F27 |
| FS-CALC-08 | 단계 범위 파일: 히로인이 말하는 장면(도입·비트) × 히로인마다 선택 직전 호감 최소·최대, 단계, 칸 수, 달, 관계, 말투 수준, 입력 해시. `ranges`(쓰기)·`--check`·`--json` | 구현됨 | `db/tools/eventsys/ranges.py`, `build/eventsys/stage_ranges.jsonl`, `docs/design/event-system/data/stage_ranges_prototype.csv` | formulas 5.2½, stage-matching 2절, F43 |
| FS-CALC-09 | 단계 맞춤·말투 변형 뒤 칸 수(270, 약 585)를 `count`에 넣기 | 미구현(범위 파일의 `cells`로 셀 수 있음) | `count.py`(다음) | formulas 3.2½ |
| FS-CALC-10 | 달력 실행에서 장면 채우기 게임 사본(`p3.common.m03.*`·`m05`·`m07`·`m10` 사건)은 건너뛴다. 같은 비트를 설계 데이터로 한 번만 센다 | 구현됨 | `simulate.run_between_events`, `scene_seed.owned_event` | 장면 채우기 README 10절 |

### 동작 흐름
1. `python3 -m db.tools.eventsys validate`가 3월 `first-month.event.json`과 5·7·10월 `fixtures/prototype.events.json`을 읽고 검증한다.
2. `count`가 사건 데이터에서 칸과 실행 수를 센다.
3. `budget`이 `year.json` 달력을 날짜 순서로 걷고 공통 사건을 정한 날짜에 끼운다. 비트마다 정책이 고르고, 등장한 히로인 모두 `rules.score`로 점수를 받는다. 사건 끝마다 `conclude.settle`, 일정 칸은 대상 히로인의 활동·사다리·화해.
4. 10월 경계에서 R1~R8을 판정한다. `--json`은 같은 입력이면 같은 바이트.

### 경계와 예외
- 표가 정하지 않은 값은 `null`로 두고 비관·낙관 두 번의 판정이 다르면 UNKNOWN이다. 5월 b2·b4, 7월 b2·b4, 10월 b4·b5의 `null`은 제작 2단계(장면 채우기, F28)에서 채워 지금은 미정 입력이 없다.
- 함정 비트의 함정 수는 `trapSlots`에 적힌 자리만 센다(검증 `model.py`와 같음, 장면 채우기에서 맞춤).
- 그 시작 묶음을 주는 플레이어 유형이 궁합표에 없으면(새얀·루아 10·20, 나츠 30) 그 칸은 「해당 없음」(N/A)이고 판정에서 뺀다.
- R5는 이탈 또는 점검 탈락을 관계가 끝나는 길로 센다(F27). 새얀이 최적 플레이로 3/29·5/24에 80이 되는 것은 알려진 항목(F26, EV16 적용 때 고침)으로 따로 낸다.
- 엔딩은 계산하지 않는다(10월 경계에서 멈춤). 여러 히로인이 동시에 100인 경우는 F26(실패)을 참고 줄로만 적는다.
- A·B 사다리 사건은 아직 쓰이지 않아 층마다 「추상 결정 2개(−5/0/+5)」로 본다. 출력에 이 가정을 적는다.
- 런타임 `year.json`에는 아직 결론·이탈 규칙이 켜져 있지 않다. 계산기는 프로토타입이 켜졌을 때의 규칙(시드 `rule_event_outcome`·`rule_dropout`)으로 계산한다.

### 확인한 것
2026-11-25, macOS arm64, 이 브랜치(main `68160ee` 위).
- `python3 -m unittest discover -s db/tests -p 'test_eventsys*.py'`: 39건 통과(2026-11-26).
- `python3 -m unittest discover -s db/tests`: 전부 통과.
- `budget --json` 두 번 실행: 같은 sha256.
- Ren'Py 실행·lint·플레이 시험: 안 함(Founder 지시로 중지).

## 장면 채우기 · 제작 2단계 · 브랜치 `claude/scene-fill-3d2ed7`

한 줄 요약: 프로토타입 공통 사건 4개의 도입·비트·마무리 30장면에 상황·시각·계절·날씨·장소·자리 역할·배경을 채우고, 줄 생성 에이전트에 넘길 장면 맥락(v1)을 정한다. 배경 26장을 기획서 VN 스타일로 새로 만들었다(원본은 git 밖). Founder 검토(2026-11-26)대로 **게임에도 반영**했다: 화면을 목업과 같게 바꾸고, 3월 b5 장면을 새 필수 사건(2024-03-29)으로 넣고, 배경 26장 게임 사본과 나츠(`cast.08`)·최종 초상 세 장을 넣었다. 설계도는 [design-book 장 scene-fill](../design-book/parts/scene-fill.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-SCN-01 | 장면 데이터: 사건마다 도입·비트·마무리, 칸은 시각·계절·날씨·빛·장소·등장·선택 축·상황·자리 역할·분위기·배경·각색·근거. 사건마다 앞 사건 흐름 근거 | 구현됨(초안) | `docs/design/scene-fill/scenes.json` | Founder 2026-11-26, F15 (6), F28 |
| FS-SCN-02 | 정해지지 않은 비트 값(5월 b2·b4, 7월 b2·b4, 10월 b4·b5)을 앞 사건 흐름으로 정함: 함정 3곳(ISTP·ENFP·INFP), 기억 열쇠 `act.since.*`, 딴청 −5 | 구현됨 | `db/tools/eventsys/fixtures/prototype.events.json` | F28, traps.md, 유형 문서 7.5 |
| FS-SCN-03 | 장면 검사 S001~S009(열거값, 계산기 비트와 일치, 등장, 선택 축, 장소, 배경 등록, 파일 해시, 글, 계절) | 구현됨 | `db/tools/eventsys/scenes.py`, `python3 -m db.tools.eventsys scenes [--storage]` | README 7절 |
| FS-SCN-04 | 줄 생성 에이전트 입력 계약: 장면 맥락 v1과 쓰기 규칙 6줄. `--block <장면 ID>`로 만든다 | 구현됨(계약·함수). 묶음(packet) 연결은 미구현 | `scenes.scene_block`, `line-agent-input.example.json` | README 4절, F14, F16 |
| FS-SCN-05 | 배경 등록표: 경로·sha256·크기·프롬프트·참고 그림·생성 경로·권리 상태 | 구현됨 | `docs/design/scene-fill/backgrounds.json`, 원본 `/Users/yuminseog/loom_hq/storage/miyeonsi/backgrounds/` | Founder 2026-11-26 |
| FS-SCN-06 | 비트 하나 화면 목업(배경 + 등장 히로인 + 자리 표시 대사) | 구현됨(정지 그림) | `docs/design/scene-fill/mock/m03-b5.jpg` | 과제 4번 |
| FS-SCN-07 | 게임 화면 = 목업: 오른쪽 위 정보 띠, 파란 이름표, 흰 둥근 대사 상자, 어두운 글자, 상자 안 메뉴, 글자 기본 34 | 구현됨(Ren'Py 실행 확인 전) | `game/screens.rpy` `story_stage`·`say`·`scene_controls`, `game/images/ui/scene-*.png` | Founder 2026-11-26 |
| FS-SCN-08 | 정보 띠 「날짜 요일 · 날씨 · 시각 · 장소」: 날짜는 달력, 나머지는 사건 `sceneInfo`. 없으면 날짜만 | 구현됨 | `game/motion.rpy` `scene_badge_text()`, 시드 `event.extra_json.sceneInfo` | 기획서 16~17쪽(게임 내 시간·날씨) |
| FS-SCN-09 | 최종 초상(새얀·루아·나츠) 움직임 없는 한 장, 목업 배치(1명 800 / 2명 528·1072 / 3명 320·800·1280, 540×720). 선택 화면은 왼쪽에 작게 | 구현됨 | `game/p4_composition.py` `portrait=True`, `game/data/*_actor.json`(내보낸 것) | 승인된 초상 교체(PR 8 미룬 일) |
| FS-SCN-10 | 배경은 장면 ID로 찾는다: 옛 ID는 기존 표, `bg.*`는 내보낸 `year.json` `scenes`(시드 `scene`) | 구현됨 | `game/motion.rpy` `stage_background()` | F30 |
| FS-SCN-11 | (1차, 대체됨) 3월 b5 한 장면 사건. 2차에서 FS-SCN-12로 바뀜 | 대체됨 | — | README 9절 |
| FS-SCN-12 | 4개 사건 모든 대사(도입·본문·선택지·반응·결론, 초안 350줄·선택지 66개)를 장면 하나 = 필수 게임 사건 하나로 게임에 넣음. 10월은 새 달력 날 2024-10-24 | 구현됨(말투 검사 전 초안) | `docs/design/scene-fill/lines/*.json` → `python3 -m db.tools.eventsys seed-scenes` → 시드 → 내보내기 | Founder 2026-11-26, README 10절 |
| FS-SCN-13 | 기억 읽기·같이 걸은 사람 점수를 조건 효과(`when`)로, 달 결론을 조건 `groupOutcome`(달 비트 사건들의 호감 합)으로 | 구현됨 | 마이그레이션 012(seed 13), `p2_core.group_outcome` | F16 |
| FS-SCN-14 | 이름표 색 토큰: 히로인 16명(`member.name_color`)·나인기·플레이어·서술·침입한 목소리(`speaker.name_color`) → `speakers.*.nameColor` → 이름표 물들임 | 구현됨 | `screens.rpy` `say`, `motion.rpy` `speaker_color()` | Founder 2026-11-26 |
| FS-SCN-15 | 3명 등장이면 사건 주인 히로인을 가운데에(목업과 같은 줄) | 구현됨 | `p4_composition.compose(portrait=True)` | 목업 |
| FS-SCN-16 | 선택 화면 = 위로 커진 대사 상자(같은 x·너비·아래 끝): 질문, 번호 선택지 줄(초점 파랑, 불가 회색), 키 안내. 초상은 대사 자리 그대로. 높이는 글 길이·글자 크기로 계산, 넘치면 선택지만 스크롤. 선택 ID·명령 길 그대로 | 구현됨 | `screens.rpy` `route_choice`, `motion.rpy` `choice_box_layout`, `images/ui/scene-choice-row*.png` | Founder 2026-11-26 |

### 동작 흐름
1. 작가(이 세션)가 앞 사건 흐름(본편 같은 날 사건, 앞 공통 사건의 기억·결론, 등장 규칙)을 읽고 `scenes.json`을 쓴다.
2. 비트마다 배경 ID를 정하고, 없는 배경은 Codex `gpt-6-luna`(medium)로 만들어 git 밖에 두고 등록표에 해시를 적는다.
3. `python3 -m db.tools.eventsys scenes`가 장면을 계산기 비트·자리·선택 축과 대조한다. `--storage`는 파일 해시까지 본다.
4. 다음 단계에서 묶음 만들기가 `scenes.scene_block()`의 장면 맥락을 에이전트 묶음에 넣는다.

### 경계와 예외
- 5·7·10월의 `@a`·`@b`는 도입에서 정하는 등장이라 0~2명이다. 상황 글은 자리 중립, 사람별 동작은 `slotRoles`. 등장하지 않은 자리는 쓰지 않는다.
- 장면 맥락에는 플레이어가 고른 것·점수·기억 상태를 넣지 않는다(F16 한 갈래). 기억은 꽂는 한마디로만.
- 7월 사건 이름 「방학 전」과 본편 7/19(이미 방학)가 어긋난다. 장면은 계절학기 마지막 날로 두고 Founder 결정을 기다린다.
- 배경 권리: 「Founder-commissioned generation, release clearance not yet confirmed」(시드 `rights_status` `unknown`). 개발 빌드에는 들어가지만 출시 채널 검사(A003)는 막는다.
- 단순화(README 10.4): 5·7·10월도 세 사람 모두 등장, 감정 이동 없음, 단계별 반응 없음, 3월 b6 초상 없음, 셋 다 같은 점수면 나츠는 서술로만 반응. 이미 그 날짜를 지난 세이브는 새 사건을 보지 않는다.
- 달 비트 묶음 안 사건은 사건별 결론·이탈 규칙을 돌리지 않는다(달 결론은 `groupOutcome`).
- 초상 흰 테두리(H8)는 알려진 항목으로 남는다.

### 확인한 것
2026-11-26, macOS arm64, 이 브랜치(main `2daa393` 위).
- `python3 -m db.tools.eventsys scenes --storage`: 결과는 PR 「확인」 절.
- `python3 -m db.tools.eventsys budget`: R1·R2·R4~R8 PASS, R3 UNKNOWN(EV10), 미정 입력 0. (2026-11-26 당시 기록. EV10은 F83·F93~F101로 정해졌고, 지금은 R3 시작 0·10 PASS·20~40 정보, FS-CAP-05.)
- `python3 -m unittest discover -s db/tests -p 'test_eventsys*.py'`: 결과는 PR 「확인」 절.
- `bash renpy/phase3-year-runtime/scripts/local_verify.sh`(Python만): 통과. 세이브 호환 6 inventories, 4 migrations. 새 시험 `test_scene_fill_flow`, `test_name_colors`.
- Ren'Py(Founder 허락, 필요한 부분만): lint exit 0, 3월 길 한 번 + 스크린숏 5장(README 10.6). 전체 자동 플레이는 안 함.

## 말투 검사기 · 제작 3단계

한 줄 요약: PR 4 설계대로 말투 검사기를 제작 도구로 만들고(게임 실행에는 안 들어감), 프로토타입 세 유형(ENFP·INFP·ISTP)과 공통·플레이어 말투 프로필을 쓰고, 장면 채우기 초안 대사에 돌려 결과 보고를 냈다. 대사는 고치지 않았다. 설계 정본: [docs/design/voice/README.md](../design/voice/README.md) 12절. 설계도: [`#voice-checker`](../design-book/parts/voice-checker.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-VCHK-01 | 말투 프로필 5개: 공통 `voice.global`, 유형 `voice.type.ENFP`·`INFP`·`ISTP`, 플레이어 `voice.player`. `extends`로 상속, `forbidden`은 합침 | 구현됨(초안) | `db/voice/profiles/*.json` | F14, README 3절 |
| FS-VCHK-02 | 유형 말투 문서 3개([조사]/[초안] 표시, 예시 대사는 검사기 통과) | 초안 | `docs/design/voice/types/{ENFP,INFP,ISTP}.voice.md` | F14, TEMPLATE |
| FS-VCHK-03 | `check_line`·`check_variants`·`check_batch`·`profile_fingerprint`, 결과 `voice_check_result.v1` | 구현됨 | `db/tools/voice/` | README 4·6절 |
| FS-VCHK-04 | 호감 단계 목록 검사: 단계마다 덮어쓴 프로필로 돌고 `verdictByStage`와 가장 나쁜 판정 | 구현됨 | `check.py` `check_line` | README 3.4 |
| FS-VCHK-05 | 말투 수준 변형 검사: 닿는 수준 계산(관계·달·단계), `VARIANT_MISSING/EXTRA/TIER_LEVEL/CONTENT_DRIFT/IDENTICAL` | 구현됨 | `check.py` `check_variants`, `tier_for` | F20·F22, README 3.8 |
| FS-VCHK-06 | 플레이어 대사·선택지 검사(선택지 길이·문장 수·끝 부호, 세 선택지 길이 차) | 구현됨(초안 규칙) | `player.voice.json`, `choice_skew` | player.md 3.1·3.2 |
| FS-VCHK-07 | ingest 연결: 형식 → 말투 → 점수. `MIYEONSI_VOICE_VALIDATOR`가 없으면 저장소 검사기를 쓴다. 등록부에 세 배역 말투 프로필 | 구현됨 | `agentq/contracts.py` `default_voice`, `db/agent_registry.json` | INGEST_SPEC, F20_VARIANT_SPEC |
| FS-VCHK-08 | 장면 채우기 대사 검사 보고(JSON + 한국어 표), `--check`로 최신인지 확인 | 구현됨 | `python3 -m db.tools.voice scene-report`, `docs/design/voice/reports/scene-fill-draft.*` | 과제 3번 |
| FS-VCHK-09 | 한 줄 CLI: JSONL 입력 → 결과 JSONL, 종료 코드 0/1/2 | 구현됨 | `python3 -m db.tools.voice check` | README 6.2 |
| FS-VCHK-11 | 화면별 금지 예외: 장면 `dialogueChannel` → ctx `channel`, 프로필 `forbiddenExceptions`(ISTP 문자 화면 「ㅇㅋ·ㅇㅇ·ㄱㄱ」). ENFP 느낌표 줄 비율 50%. 세 유형 프로필 0.2.0 승인 | 구현됨 | `check._stage_issues`, `scenes.json`, `db/voice/profiles/` | F40 |
| FS-VCHK-12 | 단계 근거: 계산기 단계 범위(`ranges.rows()`, 실행 안에서 계산, `build/` 파일에 기대지 않음, 입력 해시를 보고에 적음)를 쓰고, 범위 줄이 없는 장면만 달별 표 + 「어림」 표시. `VARIANT_MISSING`·`VARIANT_EXTRA`는 「콘텐츠 할 일: 판 필요」로 분리, `--check`는 진짜 말투 실패·낡은 보고에만 실패. 루아 배역 덮어쓰기는 달만 | 구현됨 | `scene_report.load_stage_ranges`·`_split_todo`, `cast.cast.04.voice.json` | F42 수정, F43 |
| FS-VCHK-10 | 첫 만남 전은 해요체만 닿음: 프로필 `speechTiers.firstMeeting`, ctx `beforeFirstMeeting`. 보고는 시드의 `introduced` 효과(없으면 첫 active 등장)로 첫 만남 사건을 찾는다 | 구현됨 | `check.tier_for`, `scene_report.first_meetings` | F39 |

### 동작 흐름
1. `scene-report`가 시드 `event_line`·`choice_option`에서 프로토타입 사건 4개(`p3.common.m03|m05|m07|m10.*`)의 줄을 읽는다.
2. 히로인 줄은 배역 MBTI 프로필로 `check_variants({원고 말투 수준: 문장})`, 플레이어 줄·선택지는 플레이어 프로필로 `check_line`. 서술·나인기 줄은 프로필이 없어 세기만 한다.
3. ctx 가정: 상대 플레이어, 관계 동기, 닿는 단계 = 달별 근사표(3월 0~80, 5월 20~, 7월 40~, 10월 60~).
4. 히로인별 `check_batch`, 선택지 묶음별 길이 차를 더해 JSON과 표를 쓴다.

### 경계와 예외
- 검사기는 판정만 한다. 대사 수정은 Founder 결정 뒤 다른 단계에서 한다.
- 규칙 통과는 그 히로인다움의 보증이 아니다(README 7절). 사람 검토가 남는다.
- 상대·관계·단계가 다르면 판정이 바뀐다. 지금 값은 가정이다(보고서 「가정」 표).
- 문턱은 모두 「넘으면」이다(`> 값`). 설계서의 「4개 경고」 같은 표현은 `warn: 3`으로 적었다.

### 확인한 것
2026-11-26, macOS, Python 3.14: `python3 -m unittest discover -s db/tests` 전부 통과(새 `test_voice_check` 포함), `yeardb.py check` 바이트 일치, `eventsys scenes`·`validate` 통과, `voice scene-report --check` 최신. Ren'Py 실행 안 함(게임 코드 안 바뀜).

## 후속 정리 · 나츠 첫 만남 · 단계 비트 · 범위 열쇠 (2026-11-26)

한 줄 요약: 나츠를 만난 것이 게임에 기록되어 카사노바의 눈이 나츠의 호감·단계·MBTI를 연다. 인물 상세도 밤 요약·수첩과 같은 네 가지를 보인다. 단계 비트 4개의 `stage_split`이 계산기 값(1)을 따르고, 대사 묶음 도구(`agentq`)가 범위 줄을 바른 열쇠로 찾는다. 설계도: [`#followups-casanova-natsu`](../design-book/parts/followups-casanova-natsu.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-FU-01 | 장면 채우기 사건에 처음 나오는 히로인은, 그 전에 다른 시드 사건이 `introduced`를 켜지 않았으면 그 사건 마무리 장면이 끝날 때 `introduced`가 켜진다. 지금은 나츠(`cast.08`) 하나: `p3.common.m03.end` | 구현됨 | `scene_seed.Builder.introduce`·`introduced_before`, 시드 `effect` 10117, `year.json` `onComplete` | F39(첫 만남은 사건이 끝날 때) |
| FS-FU-02 | 인물 상세: 공개면 호감 숫자·막대·호감 단계 이름·MBTI. 밤 요약·수첩은 단계 이름과 MBTI를 한 줄로(세 사람이 다 열려도 밤 요약 틀 안에 들어가게) | 구현됨 | `screens.rpy` `candidate_details`, `night_summary`, `journal` | 카사노바의 눈 설계 「보여주는 것」 |
| FS-FU-03 | 옛 세이브: 이전 구조(`149614a0…`)에서 이미 `p3.common.m03.end`를 마친 세이브는 불러올 때 나츠 `introduced`를 켠다. 점수·점검·탈락·결론은 다시 돌리지 않는다. 3월 사건 전이나 사건 중 세이브는 마무리가 끝날 때 켜진다 | 구현됨 | `save_migrations.json` 이전 줄 `flagBackfill`, `save_contract._backfill_flag` | 런타임·세이브 계약 4.2·4.3 |
| FS-FU-04 | 단계 비트(계산기 `stageBeat`: 3월 b5·5월 b5·7월 b5·10월 b6)는 시드 `template_beat.stage_split = 1` | 구현됨 | `scene_seed` → `template_beat.jsonl` | EV30·EV31 |
| FS-FU-05 | 단계 비트가 0이면 `ranges --check`가 `E_STAGE_SPLIT`으로 실패 | 구현됨 | `ranges.check` | Founder 2026-11-26 「0으로 남지 않게」 |
| FS-FU-06 | 단계 비트의 반응 줄이 모두 단계 없음(단계별 판을 아직 안 씀)이면 내보내기는 `WARN F168`(콘텐츠 할 일)만 내고 통과. 일부만 단계가 있거나 사이 단계가 빠지면 지금처럼 `ERROR F168` | 구현됨 | `yeardb.core.check_f16_export` | 이번 PR 판단(검토할 것) |
| FS-FU-07 | `agentq` 묶음·검토는 범위 줄을 (`game_event_id`, `game_beat_id`, `game_cast_id`)로 찾는다 | 구현됨 | `agentq/packet.load_stage_ranges` | F44 |

### 동작 흐름
1. `seed-scenes`가 사건 4개를 달력 순으로 보고, 그 사건에 등장하는 히로인 중 앞 시드 사건이 아직 `introduced`를 켜지 않은 사람에게 마무리 장면 완료 효과를 단다(효과 ID는 맨 뒤에 붙여 앞 ID가 밀리지 않게).
2. `yeardb.py export`가 효과를 `year.json` `p3.common.m03.end.onComplete`로 낸다.
3. 3/29 마무리가 끝나면 `introduced`가 켜지고, 그날 밤 요약부터 카사노바의 눈이 나츠를 보인다. 같은 플래그로 나츠도 5월·7월 점검(탈락)과 이탈 규칙에 들어간다(계산기 `simulate`는 이미 그렇게 셌다).

### 경계와 예외
- 첫 만남 사건 중간(3/29 도입~b6)에는 아직 잠겨 있다(F39와 같은 경계, 말투도 해요체).
- 3/29가 지난 옛 세이브라도 그 회차가 3월 장면을 안 거쳤으면(장면 채우기 전 구조에서 이미 3/29를 지남) `p3.common.m03.end`가 완료 목록에 없어서 켜지지 않는다. 실제로 만나지 않았기 때문이다.
- 이전에 지난 점검(5월 등)은 다시 판정하지 않는다. 다음 점검부터 나츠도 대상이다.

### 확인한 것
- Codex Luna(`gpt-6-luna`, medium, `bin/loom-agent`, 경로 확인 실행 `ea450085`), 커밋 `499bb3a`에서 실행 `c580b5e1`(앞 커밋 `9e70a11`에서 `3488b3a9`도 모두 통과):
  - `python3 -m unittest discover -s db/tests` — 230건 OK(건너뜀 1)
  - `eventsys ranges --check` OK(76줄) · `voice scene-report --check` OK(진짜 말투 실패 0) · `yeardb.py check` 바이트 일치(`WARN F168` 4줄) · `eventsys validate`·`scenes`·`migrate.py --check` OK · 설계도 JSON 2개 OK
  - `scripts/save_compat.py check` OK(구조 7, 출시 2, 이전 줄 5)
  - `tests/phase8/test_casanova_eye.py` 12 · `test_pr12_ui_contract.py` 6 · `tests/phase9/test_scene_fill_flow.py` 4 · `test_speech_tiers.py` 10 · `test_save_contract.py` 40 — 모두 OK
- Ren'Py 8.5.3(SDK, 한 번에 하나): 최종 `screens.rpy`로 lint 오류 없음. 화면 캡처 `followups_capture` PASS(단언 4) — 밤 요약·수첩·인물 상세(나츠) 세 장 + 제안 그림 1장, `renpy/phase3-year-runtime/evidence/followups-casanova-natsu/`. 3/29 밤 상태는 엔진 밖에서 같은 `p2_core` 명령 145개로 만들어 불러왔다(엔진 안에서 3/29까지 걷지 않음). 첫 시도는 테스트 고리(`native_common.rpy`)를 빠뜨려 화면이 진행되지 않아 4분 30초 뒤 직접 멈췄다(원인 확인 후 다시 실행).
- 안 함: 전체 Ren'Py 시험 묶음, `local_verify.sh` 전체, 10월까지 실제로 걸어 인물 상세 열기, 수첩 스크롤한 화면.

## 판 5 내보내기·게임 연결 · 제작 5단계 · 브랜치 `claude/format5-export-50085d`

한 줄 요약: 제작 DB 내보내기 하나가 게임 콘텐츠 파일을 모두 쓰고(구조 파일 `story.json`, 글 표 `text.ko.json`, 개발판 메모 `story.notes.json` 포함), 게임 본편은 「같은 결과 시험」을 통과한 판 5 파일을 읽는다. 플레이어에게 보이는 것은 같고 기존 세이브는 자동으로 옮겨진다. 설계 정본: [런타임·세이브 계약](../design/runtime-save-contract/README.md) 18절(18.8). 설계도: [`#format5`](../design-book/parts/format5.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-F5-01 | `yeardb.py export` 한 번이 `year.json`·actor JSON·`annual-bundle.json`·`story.json`·`text.ko.json`·(개발 채널만) `story.notes.json`을 쓴다. 모두 계산한 뒤에만 쓰고, 실패하면 아무것도 바꾸지 않고 1로 끝난다. `--list`는 목록만 | 구현됨 | `yeardb/cli.py` `_generated`·`_write_all` | RC20, Unity 협업(#37) 맞춤 고리 |
| FS-F5-02 | `yeardb.py check`가 위 파일을 모두 시드 내보내기와 바이트 비교한다 | 구현됨 | `yeardb/cli.py` `cmd_check` | K1 |
| FS-F5-03 | 판 5 변환: 사건 = 펼친 노드 그래프(노드·선택지·사건 ID는 지금 게임 것 그대로), 모든 글은 열쇠. 대화 열쇠는 시드 `text_key`, 변형은 `base_tier`·`line_variant`. 사건의 S·T 칸은 그래프가 대체하는 칸 말고 모두 옮기고 `sceneInfo` 글은 글 표로 | 구현됨 | `yeardb/format5.py`, `game/format5_event.py` | 설계 18.2, 18.8 |
| FS-F5-04 | 출시·시험 채널은 집필 메모를 쓰지 않는다. 구조 파일에 D 칸이 없다 | 구현됨 | `cli._generated`, `format5.convert` | RC21 |
| FS-F5-05 | 배역 `relation`·`speechTiers`를 `year.json`·`story.json`에 넣는다. 값은 말투 프로필과 시드 관계에서 `voice/tiers.py`가 만든다(말투 검사기와 같은 출처). 관계가 비면 검사기 기본값(동기)으로 계산 | 구현됨 | `voice/tiers.py`, `yeardb/core.py` `cast()` | F20, F35, F39, F41~F43 |
| FS-F5-06 | 게임 본편 카탈로그는 `content_loader.build_catalog(story.json, text.ko.json)`. 루아 개발 슬라이스와 모듈 검토는 `year.json` | 구현됨 | `script.rpy`, `route_catalogs.rpy`, `module_review.rpy` | RC22, RC23 |
| FS-F5-07 | 같은 결과 시험을 내보낸 파일로 돌린다: 노드 칸, 사건 시작점, 사건 S·T 칸, ID 목록·규칙 지문, 증인 경로, 옛 빌드 세이브, main 빌드 세이브, 회상 | 구현됨 | `tests/phase9/test_format5.py` `ExportedSameGame` | RC22 |

### 동작 흐름
1. 사람이 시드를 고친다(또는 Unity 협업 맞춤 고리가 `seed-scenes` 뒤 부른다).
2. `yeardb.py export`: 시드 → SQLite → `year.json`(배역에 말투 수준 규칙) → 같은 실행에서 번들 → 지금과 같은 연간 카탈로그 컴파일 → `format5.py`가 구조 파일·글 표·메모로 옮김 → 모두 성공하면 한꺼번에 씀.
3. 게임 시작: `story.json` + `text.ko.json`을 읽어 열쇠 검사(빠진 열쇠·안 쓴 열쇠) 뒤 카탈로그를 만들고 지문을 계산한다.
4. 세이브를 불러오면 구조 지문이 다르므로 추가형 판정으로 옮긴다. 말투 수준 플래그는 다음 명령에서 오른다.

### 경계와 예외
- 같은 글 열쇠를 두 노드가 쓰는데 문장이 다르면 내보내기 실패.
- 합성 시험 카탈로그(게임 연간 범위가 아님)는 판 5 단계를 건너뛰고 `year.json`·actor만 쓴다.
- 시드가 `tier.casual`·`tier.close`를 등록하지 않았으면 `relation`·`speechTiers`를 내보내지 않는다(옛 시드).
- 말투 프로필의 `never` 규칙은 게임이 표현하지 못하므로 내보내기 실패.
- `events[].audio`(Unity 협업 #37)의 분류는 그 PR이 정한다. 이 PR은 자막을 글 표로 옮기는 자리만 둔다.

### 확인한 것
러너: Codex Luna(`gpt-6-luna`, medium, 실행 `eb3fce2f`, 커밋 `8c72afd`)로 첫 회 → Codex 사용 한도(21:06까지)로 막힌 뒤 **Founder 허가로 Haiku 하위 에이전트**(runner: Haiku subagent)가 커밋 `8e54115`(+ 마지막 `format5_ready` 고침)에서 실행. 명령마다 종료 코드 기록.
- `python3 -m unittest discover -s db/tests` — 234건 OK(건너뜀 1). 첫 회 21건 실패(마이그레이션 시험 자료에 말투 플래그 없음, 합성·phase-1 런타임에 판 5 재료 없음) → 고친 뒤 OK
- `yeardb.py check` — 9파일 바이트 일치(`WARN A101` 31·`A102` 15·`F168` 4는 기존 경고) · `export --list` 9줄 · `test_format5_export` 4건 OK
- `migrate.py --check` OK(판 13) · `eventsys ranges --check` OK(76줄) · `voice scene-report --check` OK(진짜 말투 실패 0) · `eventsys validate` OK · 설계도 JSON 2개 OK
- 인벤토리 검사(읽기만): main 새얀 `fc91d2b5…`·`149614a0…` → 새 새얀 `96e5b67e…` 추가형, main 루아 `34438494…` → 새 루아 `39166ae7…` 추가형
- `build_annual_module.py --check` OK · `save_compat.py check` OK(인벤토리 9, 출시 2, 옛 판 4 2, 이전 줄 5)
- 런타임 시험: `test_format5` 19 · `test_save_contract` 40 · `test_event_flow` 29 · `test_speech_tiers` 10 · `test_scene_fill_flow` 4 · phase3 `test_presentation` 25 · `test_year_paths` 11 · `test_annual_continuity` 3 · phase7 `test_all_event_modules` 16 · `test_approved_player_paths` 1 · phase8 `test_pr12_ui_contract` 6 · `test_casanova_eye` 12 · `test_name_colors` 3 — 모두 OK
- Ren'Py 8.5.3(SDK, 한 번에 하나, 직접 실행): lint 오류 없음(본편 판 5 카탈로그가 Ren'Py Python에서 컴파일됨). 3/29 걷기 PASS(단언 13): 판 5 상태로 3/29 달력에서 시작해 실제 화면 클릭으로 새얀 사건 + 장면 채우기 3월 8사건(`m03.entry`~`m03.end`)을 지나 밤 요약까지(선택지 7번 클릭, 대사는 화면 진행). 저녁 일정 「혼자 쉬기」 두 번만 처리기 명령으로 넘김(클릭이 시험 도구에서 잡히지 않음). 화면 2장: 3월 선택지 화면(정보 띠 「맑음 · 15:40 · 경영학관」이 글 표에서), 3/29 밤 요약(새얀·루아·나츠). 3/29 밤 상태: 나츠 `introduced`, 새얀·나츠 `tier.casual`, 구조 지문 `96e5b67e…`. 증거 `renpy/phase3-year-runtime/evidence/format5/`. 걷기 시작 상태(명령 61개)는 엔진 밖에서 같은 `p2_core`로 만들었다. 걷기 스크립트를 고치느라 4번 다시 돌렸다(시험 도구 쪽 문제, 게임 오류 없음).
- 시험이 다시 쓰는 기존 증거 파일 3개(`PHASE3_LEGAL_PATHS.*`, `phase7/approved-player-paths.json`)는 되돌렸다(이 PR과 무관).
- 안 함: 옛 세이브 Ren'Py 실기 불러오기·새 세이브 왕복, 10월까지 걷기, 전체 Ren'Py 시험 묶음, `local_verify.sh` 한 번에 전체, Windows·패키지 빌드.

## 협업 도구(웹) · 백엔드 코드 반영 (배포·브라우저 검증 대기)

한 줄 요약(v2): 그림·기획·작가·소리 담당이 로그인 없는 장별 웹 시제품에서 네 사건의 장면 변경을 보낸다. 변경은 Supabase 운송함에 들어가며, 개발자 `collab pull`과 로컬 `apply-changeset` 검사 뒤 게임 데이터가 된다. 쓰기와 규칙은 Python 명령 `db.tools.collab` 한 곳. 정본: [협업 도구 설계](../design/collab-tool/README.md). 설계도: [`#collab-tool`](../design-book/parts/collab-tool.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-COLW-01 | 파일 하나 = 파트 하나: 기획·작가(`lines/<사건>.json`, `scenes.json` 글 칸), 그림(`art.json`·`backgrounds.json`·게임 그림·영상 사본), 소리(`audio.json`·게임 소리 사본), 만들어짐(시드 장면·자산 행, `year.json`·annual bundle, 보고). 변경 묶음 `part`가 파트이면 그 파트 연산만 | 구현됨 | README 2절 | ADR-0003(제안) |
| FS-COLW-02 | `collab site --out <dir>`: 네 장의 장면 표시 자료 `collab.site.v2`, 정적 화면, 그림·소리 사본, 공개 anon `config.js`만 생성. Python·시드·말투 문맥·점수·게임 빌드 없음. 끝에 `collab guard` 실행 | 로컬 구현·가드 확인 | README 「데이터와 권위」, `db/tools/collab/site.py` | Founder 2026-11-26 |
| FS-COLW-03 | `collab apply-changeset --dir <dir>`: `collab.changeset.v1` 11개 연산을 먼저 모양 검사, 배열 순서대로 적용(각 경로는 앞 연산 뒤 상태), 파트 검사, `sync`. 어디서든 실패하면 건드릴 수 있는 트리를 모두 되돌리고 JSON 실패 | 구현됨 | README 4절 | — |
| FS-COLW-04 | 올리기: 배경(1600×900 JPEG → 게임 사본·등록표·시드 scene/asset 행, 그 장면에 적용), 초상 새 판(배우 캔버스 크기), 장면 영상(`background`·`cutin`), 소리(ogg → 시드 자산 행). 확장자·파일 머리·크기·그림 크기 확인 | 구현됨 | README 4절 | 자산 표 |
| FS-COLW-05 | 한 번 「보내기」는 한 UUID 배치. Storage 파일·권리 행을 먼저, 변경 행을 다음에 Supabase에 삽입한다. 실패하면 브라우저 변경을 유지하고 zip 내려받기를 제공한다 | 로컬 구현·실연결 미검증 | README 「전송과 가져오기」 | Founder 2026-11-26 |
| FS-COLW-06 | `collab pull`: 새 배치를 로컬 변경 묶음으로 변환, 파일 원본을 저장소 밖에 보관, `apply-changeset` 성공 뒤에만 delivered. `--dry-run`, `--no-apply`, `--branch`, `--pr`, `--reject-failed` 지원 | 로컬 구현·실연결 미검증 | README 「전송과 가져오기」 | Founder 2026-11-26 |
| FS-COLW-07 | 공개 화면은 `line.voiceException` 요청만 보낸다. 가져올 때 로컬 검사에서 그 줄의 실패 중 끌 수 있는 코드만 `line.voiceOff`로 전환하고 결과에 기록한다 | 로컬 구현·실연결 미검증 | README 「데이터와 권위」 | Founder 2026-11-26 |
| FS-COLW-08 | 게임 미리보기 대신 1600×900 정적 HTML 장면 미리보기. 배경·초상·이름표·글 상자를 축소 표시하고 줄 클릭으로 갱신 | 로컬 구현·브라우저 검증 대기 | README 「한눈에」 | Founder 2026-11-26 |
| FS-COLW-09 | 장면 영상: `art.json` `video` → `events[].video`(T 지문), 배경 반복은 `Movie(loop)`, 컷인은 사건 시작 한 번(불러오기 뒤 다시 안 틂) | 구현됨(Ren'Py 화면 검증 대기) | README 7절 | 세이브 계약 |
| FS-COLW-10 | 권리 칸(제작자·출처 종류·이용 조건·증빙·표기·권리 상태). 화면·저장 함수·명령 모두 `unknown`·`private_only`만 | 구현됨 | README 8절 | 자산 표, A003 |
| FS-COLW-11 | `collab guard --dir`: 공개 폴더의 모든 파일·크기, 금지 확장자/이름/경로, v2 JSON 허용 키, 서비스 역할 JWT를 검사. 실패한 사이트는 배포하지 않음 | 로컬 구현·스모크 통과 | README 「한눈에」 | 보안 |
| FS-COLW-13 | 노드 그래프 보기(v1 복원): `site.json` `nodeMap`은 내부 `graph`에서 노드 `id·kind·title·sub·parent`와 편집 대상 `chapter·scene`, 선 `flow·next·opens`와 이름표만 옮긴다(노드 `data`·효과·활동 횟수 없음). 화면 `graph.js`는 달 열·접기·끌기·확대·미니맵·찾기를 하고, 장면 원고가 있는 노드를 누르면 기존 편집기에서 그 장·장면을 연다. 그래프는 아무것도 보내지 않는다 | 로컬 구현·브라우저 미리보기 확인·배포 전 | README 「노드 그래프 보기」, `db/tools/collab/site.py`(`node_map`), `tools/collab-site/graph.js` | Founder 2026-12-01, ADR-0003 |
| FS-COLW-12 | 빈 공개 설정 막기: `collab site`는 Supabase 주소나 anon 키가 환경 변수(`COLLAB_SUPABASE_URL`·`COLLAB_SUPABASE_ANON_KEY`)에도 저장소 루트 `.env.local`에도 없으면 `SITE_CONFIG_EMPTY`(비어 있는 이름과 값이 있어야 할 곳을 알리는 한국어 메시지)로 출력 폴더를 건드리기 전에 멈춘다. 화면만 보는 미리보기·시험은 `--allow-empty-config`로만 만든다(이때 결과에 미리보기 안내). `deploy.sh`는 이 플래그를 쓰지 않고, 배포 뒤 라이브 `config.js`를 `collab config-check`(표준입력, 비었거나 https가 아니면 종료 1, 값은 출력하지 않음)로 확인하며 실패하면 되돌린다 | 구현됨 | `db/tools/collab/site.py`(`public_config`·`config_js_problems`), `__main__.py`, `tools/collab-site/deploy.sh` | 빈 설정 배포 사고 2026-11-28 |

### 동작 흐름
1. 담당자가 웹 페이지에서 장과 장면을 고르고 고친다. 선택한 줄을 정적 화면에서 본다.
2. 「보내기」는 업로드와 변경 행을 Supabase에 쓴다. 실패하거나 설정이 없으면 zip을 내려받는다.
3. 개발자가 `collab pull`로 배치를 가져와 `apply-changeset`을 통과시킨다. 성공하면 보낸 행이 `delivered`가 된다.
4. PR 작성과 Founder 병합은 별도 선택·검토 단계다.

### 경계와 예외
- 화면에 쓰기·판정 사본을 두지 않는다. 판정은 Python 명령만.
- 선택지 수·점수·등장·흐름은 바꾸지 않는다(사건 설계·계산기 PR).
- 업로드는 Storage로 직접 보낸다. 크기·형식은 DB/Storage와 로컬 미디어 검사 모두 통과해야 한다.
- `cleared_for_release`는 Founder만.

### 확인한 것
v1 기록(2026-11-26): `apply-changeset` 11개 연산 성공과 복원, 옛 `--game` 웹 빌드, 말투 보고·시드·내보내기 검사. v2 로컬 확인: `collab site`(30장면, 가드 통과), `collab guard`, `py_compile`, `node --check`, 단일 변환 스모크. v2 단위 시험은 작성만 했고 다른 검토자가 실행한다. 브라우저·Vercel·Supabase 실연결은 확인하지 않았다.

## F16 사건 런타임 · 여러 비트 사건 · 브랜치 `claude/f16-multibeat-1d4a0b`

한 줄 요약: 프로토타입 공통 사건 4개가 게임에서 사건 하나(도입 → 비트 → 마무리)로 돌고, 사건 끝 결론이 결론 플래그·이탈·점검·다음 등장을 정한다. 장면 채우기의 「장면 하나 = 사건 하나」 우회와 `groupOutcome`을 없앴다. 설계 정본: [런타임·세이브 계약](../design/runtime-save-contract/README.md) 15·21절, [사건 시스템](../design/event-system/README.md) 2~5절. 설계도: [`#f16-runtime`](../design-book/parts/f16-runtime.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-F16R-01 | 사건 하나가 여러 비트를 가진다: 비트마다 본문 → 결정 1개(선택지 3) → 반응, 마지막 비트 뒤 마무리. 노드마다 비트의 배경·서 있는 사람 | 구현됨 | `p2_core.compile_catalog`(`beatChain`), `_install_v5_event`, `yeardb/core.py`, `yeardb/format5.py` | F16, 사건 시스템 2.1·9.1 |
| FS-F16R-02 | 공통 사건 4개 `p3.common.m03`·`m05`·`m07`·`m10`(비트 30). 비트·선택·선택지·대사 ID는 장면 채우기 것 그대로 | 구현됨 | `eventsys/scene_seed.py` | 11.3 C8 |
| FS-F16R-03 | 마무리 결론 줄은 이 사건의 히로인 합(`eventOutcome`)으로 골라진다. 사건 끝에 `concl.<사건>.good/.bad` | 구현됨 | 시드 조건, `p2_core._apply_conclusion_rules` | F16, 15절 |
| FS-F16R-04 | 결론·이탈 규칙(`rules.eventOutcome`, `rules.dropout`)을 내보내 모든 흐름 사건에 켠다. 5월 점검 20, 7월 점검 40·유력 60 | 구현됨 | `yeardb/core.py`, 시드 `relationship_checkpoint` | F16, F27, 5.1 |
| FS-F16R-05 | 공통 사건 등장: 계산기 `open.presence`와 같은 조건(하한 0·20·40·75, 루아·나츠 짝 규칙). 등장 안 한 히로인의 대사·점수·결론 줄·그 사람을 고르는 선택지는 빠진다 | 구현됨 | 시드 `event_presence_rule`·`event_slot_candidate`·조건 | prototype.md 4.3, checkpoints.csv |
| FS-F16R-06 | 정보 띠·배경 영상·소리는 비트 값을 읽고, 비트가 바뀔 때 소리·컷인을 부른다 | 구현됨 | `p2_core.beat_meta`·`beat_marker`, `motion.rpy`, `script.rpy` | 장면 채우기 |
| FS-F16R-07 | 세이브 이전 `eventMerge`: 그날을 지난 세이브는 기록을 합치고, 사건 안 고르기 전은 사건 처음부터, 고른 뒤는 같은 회차 최근 정상 세이브 | 구현됨 | `save_contract._event_merge`, `save_migrations.json` | RC2, RC3, RC27, F49 |
| FS-F16R-08 | EV16: 새얀 +5 기회는 3월 3·5월 1·7월 2·10월 2 = 한 해 8개(F106, 처음의 「사건당 2개」 F90 대체). 누가 +를 받는지는 점수 초점 규칙 `rules.plan` 하나가 정한다(F102, FS-NLB-02). 점수 표는 계산기 명령이 만든다 | 구현됨(바뀜) | `eventsys/rules.py`(`plan`), `eventsys/score_table.py`, 계산기 자료 | EV16, F102, F106, 커맨더 2026-11-27 |
| FS-F16R-09 | 나츠(`cast.08`) 관계 = 동기 | 구현됨 | 시드 `cast.relation` | EV38 |

### 동작 흐름
1. `seed-scenes`가 원고·장면·점수 표·점검 표에서 사건 4개, 비트 30개, 등장·점검 행, 조건(등장 가리기 포함)을 만든다.
2. `yeardb.py export`가 `year.json`(비트 사슬, 규칙)과 판 5(`beats[]` 비트 화면 값, 노드 `beat`)를 쓴다.
3. 사건 시작: 등장을 정하고 시작 기록을 남긴다. 비트마다 결정 → 반응·점수(등장한 사람만) → 다음 비트. 마무리에서 결론 줄. 사건 끝: 결론 플래그 → 이탈 → 점검 → 완료 효과(첫 만남) → 등장 표시 지움.
4. 옛 세이브를 열면 `eventMerge` 이전을 거친다.

### 경계와 예외
- 선택마다 조건 없는 선택지가 하나 이상 남아야 한다. 3월 b5의 나츠 선택지는 나츠가 그 사건에서 처음 만나 탈락·이탈일 수 없으므로 조건 없이 둔다.
- 사다리 사건이 아직 없어 등장 순위의 사다리 칸 수는 0으로 본다.
- 10월 사건 날은 10/24 그대로(다녀간 날짜 삭제 금지).
- 지난 달의 결론은 옮긴 세이브에서 다시 판정하지 않는다.

### 확인한 것
러너: Haiku 하위 에이전트(Founder 지시 2026-11-27 「코덱스 말고 바로」. Codex Sol 1·2회차 구현 뒤 사용 한도). 커밋 `a28f8bc`, 명령마다 종료 코드 기록.
- `python3 -m unittest discover -s db/tests` — 262건 OK(건너뜀 1)
- `yeardb.py check` — 9파일 바이트 일치 · `migrate.py --check` OK(판 14) · `eventsys score-table --check`·`ranges --check`(76줄) OK · `build_annual_module.py --check` OK · `save_compat.py check` OK(인벤토리 10, 출시 2, 옛 판 4 2, 이전 줄 7)
- 런타임: phase3 `test_year_paths`(11)·`test_annual_continuity`(3) · phase7 `test_all_event_modules`(16)·`test_approved_player_paths`(1) · phase8 `test_pr12_ui_contract`(6)·`test_casanova_eye`(12)·`test_name_colors`(3) · phase9 `test_save_contract`(40)·`test_event_flow`(29)·`test_speech_tiers`(10)·`test_format5`(19)·`test_scene_fill_flow`(6)·`test_event_merge`(5) · `test_format5_export`(4) — 모두 OK
- phase3 `test_presentation` 25건 중 15건 오류는 **main(`df2e682`)에서도 같다**(`FakeRenpy`에 `music` 없음, #37 소리 뒤). 이 PR과 무관해 고치지 않음
- main 빌드 세이브 5개(3월 도입·b1 선택 전·b2·3/29 밤·10/24 밤)는 main 체크아웃에서 실제 명령으로 만들었다(`tests/phase9/make_f16_main_saves.py`)
- Ren'Py 8.5.3(SDK, 한 번에 하나): lint 오류 없음. 3/29 걷기 PASS(단언 12): 판 5 게임으로 3/29 달력에서 새얀 사건 → 3월 사건 하나(도입 → b1~b6 → 마무리) → 밤 요약, 선택지는 화면 클릭(b5는 루아와 걷기). 화면 4장 `renpy/phase3-year-runtime/evidence/f16/`: b1 선택(정보 띠 「15:40 · 경영학관」, 강의실, 새얀만), b5 선택(「18:50 · 정문 앞」, 노을, 셋), 마무리(「22:30 · 기숙사 방」, 나인기), 밤 요약. 끝 상태: `completedEvents`에 `p3.common.m03` 하나, `concl.p3.common.m03.*` 켜짐, 나츠 `introduced`, 구조 지문 `1b49f6ac…`. 저녁 일정 「혼자 쉬기」 두 번은 처리기 명령(앞 판과 같음)
- 시험이 다시 쓰는 기존 증거 파일(`PHASE3_LEGAL_PATHS.*`, `phase7/approved-player-paths.json`)은 되돌렸다
- 안 함: 5·7·10월 Ren'Py 걷기, 옛 세이브의 Ren'Py 실기 불러오기·새 세이브 왕복, 전체 Ren'Py 시험 묶음, `local_verify.sh` 한 번에 전체, Windows·패키지 빌드


## 화면 정리 · 하나의 디자인 (2026-11-27)

한 줄 요약: 플레이어가 보는 모든 화면을 장면 채우기(#29)의 새 디자인(흰 반투명 판·파란 테두리·파란 이름판·검은 정보 띠·선택지 줄) 하나로 칠하고, 개발용 문구를 걷어낸다. 동작은 바꾸지 않는다. 설계도: [`#ui-cleanup`](../design-book/parts/ui-cleanup.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-UI-01 | 색·모서리·테두리·글꼴은 UI 토큰(`UI_INK`·`UI_SUB`·`UI_MUTED`·`UI_ACCENT`·`UI_LINE`·`UI_TRACK`·`UI_VEIL`·`UI_DIM`, 판 `UI_PANEL`·`UI_ROW`·`UI_ROW_FOCUS`·`UI_ROW_OFF`·`UI_PLATE`·`UI_PLATE_HOVER`·`UI_BADGE`)에서만 온다. 기본 스타일(`default`·`button`·`primary_button`·`frame`·`bar`·`slider`·`vscrollbar`)이 토큰을 쓰고, 화면은 자기 판 색을 고르지 않는다 | 구현됨 | `screens.rpy` 맨 위 `init -2 python` | Founder 2026-11-26 |
| FS-UI-02 | 타이틀·시작 설정·달력 카드·활동 고르기·하루를 접으며·함께할 사람 선택·인물 상세·결말·메뉴·기록 저장/불러오기·대화 기록·수첩·설정·크레딧·확인 창·오류 창·읽기 도움말·읽기 미리보기·알림이 새 디자인을 쓴다. 대화창·선택지·정보 띠(#29)는 그대로 | 구현됨 | `screens.rpy`, `reading_ux.rpy`, `situational.rpy` | Founder 2026-11-26 |
| FS-UI-03 | 메뉴 화면은 흐린 배경 + 밝은 덮개 + 파란 이름판 제목 + 흰 판 내용 + 파란 「돌아가기」 | 구현됨 | `menu_backdrop` | 같은 지시 |
| FS-UI-04 | 개발 정보(배역·원본 ID, 그림 상태, 검수 옵션, 「현재 가능한 다음 단계」 안내, 앱 버전, 루아 슬라이스 기록 칸, 오류 예외 원문)는 `config.developer`일 때만 보인다 | 구현됨 | `player_setup`, `agenda`, `journal`, `file_slots`, `candidate_details`, `ui_message` | 같은 지시 |
| FS-UI-05 | 콘텐츠의 달력 제목이 자리표시(「<날짜> · 연간 개발 검증」)면 화면은 숨긴다. 달력 카드는 날짜를 제목으로, 수첩은 「3월 8일 금요일」만 보인다 | 구현됨 | `calendar_title`, `current_date_label` | 같은 지시 |
| FS-UI-06 | 결말 화면 이름은 「<히로인> · 행복한 결말/숨겨진 결말/엇갈린 결말/이른 작별」. 개발 QA 책장(개발 빌드)은 옛 「초안 (QA)」 이름을 그대로 쓴다 | 구현됨 | `player_ending_title` | 같은 지시, 검토할 것 1 |
| FS-UI-07 | 오류·확인·알림 창의 글은 글자 치환을 하지 않는다(`[`가 든 예외 글에서 창이 죽던 문제) | 구현됨 | `operation_error`, `fatal_load_error`, `confirm`, `notify` | 이번 PR에서 찾음 |
| FS-UI-08 | 수첩 단서는 ID 대신 「기억의 조각 1, 2…」로 보인다 | 구현됨 | `journal` | 같은 지시 |

### 동작 흐름
1. `screens.rpy` `init -2`에서 토큰을 만들고, 같은 파일의 기본 스타일이 토큰을 읽는다.
2. 각 화면은 기본 스타일(`frame` = 흰 판, `button` = 선택지 줄, `primary_button` = 파란 이름판)과 글 색 토큰만 쓴다.
3. 개발 정보는 화면 안의 `if config.developer:` 뒤에 둔다. 출시 빌드(`config.developer` 거짓)에서는 그리지 않는다.

### 경계와 예외
- 동작은 그대로다: 화면 ID(`id "..."`), 동작(`Return`, `Function(save_native…)` 등), 선택 ID와 명령 길, 되돌리기·저장·카사노바의 눈 조건을 바꾸지 않았다.
- 저장 칸 목록(`reading_save_slots`)은 그대로다. 「이어하기」가 찾는 칸도 같다. 루아 칸은 화면에서만 거른다.
- 달력 제목 숨김은 표시만이다. 콘텐츠 파일은 고치지 않는다(실제 제목은 콘텐츠 할 일).

### 확인한 것
- Ren'Py 8.5.3 lint 오류 없음(마지막 `screens.rpy`).
- 화면 그림 20장 전·후(`docs/design/ui-cleanup/before|after/`), 기본 글자 크기, `config.developer = False`. 임시 캡처 스크립트로 화면을 직접 띄웠다(엔진 안에서 3/8 밤까지 명령을 돌려 상태를 만듦, 스크립트는 저장소에 넣지 않음). 오류 창은 `[Errno 28]`이 든 글로 찍어 고친 것을 확인했다.
- Python(Haiku 하위 에이전트): `test_pr12_ui_contract` 6 OK, `test_casanova_eye` 12 OK. `test_presentation`(오류 15)과 `test_shell_frame`(실패 15)은 병합 기준 `df2e682`에서도 같은 15건이다(이번 변경과 무관).
- 안 함: 실제 키보드·마우스로 화면 걷기, 높은 대비·글자 크기 38 그림, 개발 화면 그림, 전체 Ren'Py 시험.

## 호감 속도 (F83) · 브랜치 `f83`

한 줄 요약: 게임에 호감 천장은 없다. 히로인이 점수를 얻는 비트와 사다리 층 날짜를 나눠, 80이 처음 만난 날 + 6개월(늦어도 2024-09-20) 무렵에 오게 한다(Founder 리뷰 2026-11-27). 창은 계산기 설계 검사. 설계도: [`#affection-cap`](../design-book/parts/affection-cap.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-CAP-01 | 게임은 호감을 0~100으로만 자른다(상한 규칙·`metOn`·밤 요약 줄 없음, 세이브 판 6) | 구현됨 | `p2_core.apply_effect`(F16 그대로) | F83 Founder 리뷰 |
| FS-CAP-02 | 공통 사건 비트마다 히로인이 +를 받을 수 있는지 계산기 자료 `capSlots`로 정하고, 점수표가 같은 값(기억 보상 포함)을 게임 효과로 낸다. 비트 전체를 막지 않는다(FS-NLB-01·02) | 구현됨 | `fixtures/prototype.events.json`, `score_table.py` → `seed-scenes` | F83, EV16 |
| FS-CAP-03 | 사다리 층 설계 자료: 문턱 20·35·55, 층 비트 2·1·3, 가장 이른 날 4/19·6/21·9/20, 층 사이 28일 | 구현됨(계산기만) | `open.ladder`, `simulate` | F83, EV26 |
| FS-CAP-04 | 창 = 처음 만난 날 + 6개월, 늦어도 9/20 | 구현됨(계산기만) | `db/tools/eventsys/window.py` | F83 |
| FS-CAP-05 | 계산기 R3(시작대 0·10에서 창 전 80 없음, 모든 정책·경계·히로인. 20~40은 INFO), R9(히로인마다 10/25까지 80), R10(점수 기회 간격 스펙트럼) | 구현됨 | `budget.py`, `__main__.py` | F83, Founder 결정 안 가 |
| FS-CAP-06 | 새얀 검수 일정(증인 20개)을 지금 `year.json`으로 짜고 창 전 80을 두지 않는다. 경계 전 부족분은 공통 사건 새얀 +5 선택(`commonChoices`, 일정 `@common`)으로 | 구현됨 | `phase3-saeyan-year/qa/MBTI_BUDGET_calc.py`, `tests/phase3/paths.py` | F83 Founder 리뷰 2번 |
| FS-CAP-07 | 새얀 활동 해금일 다시 짬(시드 `event.not_before`): a01 4/19, a02 6/21, a03·a04 9/20, a05·a06 10/25, a07·a08 11/15, a09·a10 12/20, a11·a12 1/17. 7월 새얀 +5 비트 b1·b3 | 구현됨 | 시드 → `yeardb export`, 계산기 자료 | F83 안 가 |

### 동작 흐름
1. 계산기 자료에서 비트별 `capSlots`와 사다리 층 날짜를 정한다.
2. `score-table` → `seed-scenes` → `yeardb export`로 게임 효과가 같은 값이 된다.
3. `budget`이 달력 실행으로 첫 80·점수 기회 날짜를 세어 R3·R9·R10을 낸다.

### 경계와 예외
- 시작대 20~40은 의도한 앞서 출발(14쪽 궁합): 5/24~7/19에 80. R3에서 정보로만 보고(Founder 2026-11-27, 안 가).
- 9/20 뒤 활동 칸이 10개라 한 회차에 새얀 활동 12개와 셋째 조사를 함께 할 수 없다(대가).
- 원고 `saeyan-year.draft.json`은 그대로, 해금일은 시드가 정본(원고 대조 시험은 해금일 차이만 허용).
- 창은 게임에 없다. 플레이어는 막히지 않는다.

### 확인한 것
러너: Haiku 하위 에이전트, 구현은 Claude 하위 에이전트 + 검토(Founder 「코덱스 말고 바로」). 커밋 `a1a7224`.
- `python3 -m unittest discover -s db/tests` — 276건 OK(건너뜀 1)
- `yeardb.py check` 9파일 바이트 일치 · `migrate.py --check` OK(판 14) · `eventsys budget` R1~R10 통과(R3 시작 0·10 측정, 20~40 정보) · `save_compat.py check` OK(인벤토리 11, 이전 줄 7) · `build_annual_module.py --check` OK
- 런타임: phase3 `test_year_paths`·`test_annual_continuity`(3) · phase7 `test_all_event_modules`(16)·`test_approved_player_paths`(1) · phase8 `test_pr12_ui_contract`(6)·`test_casanova_eye`(12)·`test_name_colors`(3) · phase9 `test_save_contract`(40)·`test_event_flow`(29)·`test_speech_tiers`(10)·`test_format5`(19)·`test_scene_fill_flow`(6)·`test_event_merge`(5) · `test_format5_export`(4) — 모두 OK
- 옛 빌드 세이브(app-0.6.1 시험 자료, main 빌드 세이브 5개)가 열린다. 새얀 활동 열리는 날이 늦어져 옛 세이브의 이른 활동이 「날짜 창 밖」으로 거절되던 것을 고쳤다: 끝난 사건 기록은 역사라 지금 창으로 다시 판정하지 않는다(RC3·F49), 진행 중인 사건만 본다
- 기존 문제(main `df2e682`·#47에서도 같음, 무관): phase3 `test_presentation` 15건, `tests/shell/test_shell_frame` 15건, phase5 `test_annual_module.test_other_events_still_legacy`(사건 수 51 고정)
- Ren'Py 8.5.3 lint 오류 없음(`92361b5`, 그 뒤는 Python만 바뀜). 화면 걷기는 안 함(화면 변경 없음)
- 시험이 다시 쓰는 증거 파일(`PHASE3_LEGAL_PATHS.*`, `phase5/annual-module-parity.json`, `phase7/approved-player-paths.json`)은 되돌렸다

## 지는 선택만 남은 비트 없애기 · 선택으로 정해지는 등장 (2026-11-27 플레이 점검) · 브랜치 `claude/no-lose-beats-b6-focus`

한 줄 요약: 모든 비트에는 그 비트에 서 있는 누군가가 +를 받는 선택지가 하나 이상 있다(Founder: 「여기서 막지는 말아라」). 속도는 비트를 막지 않고 「한 비트는 한 히로인 쪽」으로 나눠 맞춘다. 앞선 선택으로 정해지는 등장(`@focus`, b5에서 같이 걷기로 한 사람)은 게임이 고른 선택지로 풀어 화면에 세운다. 설계도: [`#no-lose-beats`](../design-book/parts/no-lose-beats.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-NLB-01 | 계산기 R11: **실제로 보이는** 비트마다 그 비트에 선 히로인 누군가에게 +인 선택지가 있다. 원형 배정과 `@a`·`@b`를 바꾼 배정 × 모든 등장 결과. `@focus` 비트는 초점 후보마다. 기억 선택지는 선 모두가 받을 수 있을 때만, `@d`는 선 흐르는 쪽 후보가 모두 +일 때만 센다. R12: 사건마다 보이는 결정 비트 2개 이상(`@main`만 등장하면 1개 이상, Founder 안 나) | 구현됨 | `db/tools/eventsys/budget.py`(`lose_only`), `__main__.py` | Founder 플레이 점검 2026-11-27, PR #50 검토 |
| FS-NLB-02 | 점수 초점 규칙 하나(`rules.plan`): 템플릿 정책(비트 `scoreFocus` shared/rotate, 사건 `pacing.mainChances`)과 배정·앞선 기회 수·첫 만남·9/20 창으로 비트마다 + 받을 자리를 정한다. 데이터에 자리 목록(`capSlots`) 없음(`E_CAP_SLOTS`) | 구현됨 | `rules.py`, 계산기 자료, `score_table.py`, `scene_seed.py` | PR #50 검토, F83, EV16 안 A |
| FS-NLB-06 | `rotate` 비트, 그리고 몫을 넘어 `@main`에게 닫힌 공유 비트는 열린 히로인이 하나도 없으면 건너뛴다: 내보낸 비트 `showWhen`이 거짓이면 `p2_core._settle`이 다음 비트 첫 노드로 간다(그 비트 선택을 이미 했으면 그대로). 건너뛴 비트는 선택·효과·기록 없음. 계산기는 `rules.shown` | 구현됨 | `scene_seed.py`(조건), `yeardb/core.py`·`format5.py`, `p2_core._skip_to`, `simulate.py` | PR #50 검토(안 C) |
| FS-NLB-07 | 계산기 달력 실행이 기억 열쇠 `act.since.<달>`을 게임 시드와 같이(활동 완료) 켠다 | 구현됨 | `simulate.py`(`ACT_SINCE`) | 계산기와 게임 일치 |
| FS-NLB-03 | 장면 `present`의 슬롯이 아닌 역할을 시드에 남기고(`presentRoles`, `focus_from_beat_id`), 내보내기가 `@focus`를 「초점 비트에서 고른 선택지 → 히로인」 표(`activeCastByChoice`)로 푼다 | 구현됨 | `scene_seed.py`, `yeardb/core.py`(`resolve_present_roles`), `format5.py` | 같음 |
| FS-NLB-04 | 런타임은 비트에 `activeCastByChoice`가 있으면 `choicesMade`로 등장 히로인을 고른다(화면 코드에 캐스트 ID 없음) | 구현됨 | `p2_core.current_node` | 같음 |
| FS-NLB-05 | 내보내기·검사: 어떤 캐스트로도, 런타임 역할로도 풀리지 않는 `present` 역할은 실패. 일부러 미룬 것만 `db/pending_rule_exceptions.json` `present_roles_unresolved`에 이유와 함께 둔다(다시 풀리면 그 줄도 실패) | 구현됨 | `yeardb/core.py`(`check_present_roles`) | 같음 |

### 동작 흐름
1. 계산기 자료에서 비트별 `capSlots`를 정하고 `budget`으로 R1~R11을 본다.
2. `score-table` → `seed-scenes` → `yeardb export`로 게임 효과가 같은 값이 된다. `seed-scenes`는 `@focus` 장면에 `presentRoles`·`focus_from_beat_id`를 남긴다.
3. `yeardb`가 역할을 풀어 `activeCastByChoice`를 내보내고, 못 풀면 내보내기를 멈춘다.
4. 게임은 b6에서 b5에 고른 선택지(`choicesMade`)로 서 있는 히로인을 정한다.

### 경계와 예외
- R11·R12는 중립 상태(감정 없음)의 정적 검사다. 삐짐(+ 막힘)처럼 실행 중 감정이 만드는 일시적인 막힘은 세지 않는다.
- 새얀만 등장한 사건은 보이는 결정 비트가 1개여도 된다(Founder 안 나): 5월 새얀 혼자는 도입 → b2 → 마무리(대사 10줄, 선택 1).
- 건너뛰는 비트 뒤 대사가 앞 비트를 전제하는 곳은 콘텐츠 할 일로 남김(설계도 「검토할 것」). → 프로토타입 마무리에서 고침(FS-QUICK-05).
- 30장면 중 슬롯이 아닌 역할은 `m03.b6`의 `@focus` 하나다. 마무리 장면 4개는 `present`가 비어 있다(나인기 내레이션, 의도).
- 등장 표는 보이는 것만 바꾼다(T 값). 점수·결론·세이브 구조는 바뀌지 않는다.


## 자동 생성 파이프라인 · 대사와 장면 (2026-11-27) · 브랜치 `claude/generation-pipeline`

한 줄 요약: 우리 스크립트 + 모델(HQ 기본 Grok 경로)이 장면 채우기와 같은 입력으로 히로인 반응 대사와 사건 장면 초안을 만들고, 말투·점수·장면·계산기 검사를 거쳐 대기열에 넣고, 사람이 승인한 것만 승인 원본 → `seed-scenes` → 내보내기로 게임에 간다. 기존 350줄은 같은 기준으로 자동 검토 보고를 낸다. 설계도: [`#generation-pipeline`](../design-book/parts/generation-pipeline.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-GEN-01 | 페르소나 요약: 유형 문서(ENFP·INFP·ISTP)의 절 12개를 그대로 복사하고 `{#s<절>}` 앵커, 원본 sha256·판 고정. 등록부 `persona` 3행. `persona build|check` | 구현됨 | `db/tools/agentq/persona.py`, `db/personas/`, `db/agent_registry.json` | F14, INGEST_SPEC 3·5절 |
| FS-GEN-02 | 규칙 점수 기본값: `resolve_rule`이 `eventsys/agent_rule.rule_delta`(→ `score_table.cell` → `rules.score`, `plan`·`may_gain`·`shown`). 기억 선택지·다른 사건은 `None` | 구현됨 | `contracts.py`, `eventsys/agent_rule.py`, `score_table.cell` | INGEST_SPEC 6절, R2 |
| FS-GEN-03 | 패킷 v3(장면 비트): v2 + `sceneContext`(장면 맥락 v1 + 비트 본문·선택 질문·같은 선택지 다른 화자 반응) + `castBinding`, 선택지마다 `ruleDelta`·`ruleTag`. 프롬프트 `heroine_reaction.v4`. 생성 대사에 `{slot:` 토큰이면 F021 | 구현됨 | `packet.py`(`to_scene_packet`), `output.py`, `db/prompts/heroine_reaction.v4.md` | scene-fill README 4절 |
| FS-GEN-04 | 실행기 `generate`: 입력 새로 만들기 → 패킷 → 캐시 확인 → `loom-agent run`(등록부 binding) 또는 `--canned` 녹음 재생 → ingest(형식·말투·점수) → 후보 출력. `--record`로 녹음 | 구현됨 | `driver.py`, `runner.py` | Founder 2026-11-27 |
| FS-GEN-05 | DB-03 lines-only: 공통 사건 승인은 승인 원본 `agent-approved.jsonl`만 쓰고 `seed-scenes`가 바꾸기/더하기로 반응 줄·말투 변형·출처를 만든다. 점수 행 없음. EV35(말하는 히로인 둘) 넘으면 거절 | 구현됨 | `linesonly.py`, `review.py`, `scene_seed.py` | db.md DB-03, 커맨더 지시 |
| FS-GEN-06 | DB-06: 파일을 쓰는 승인은 job(이전 바이트 백업·전후 sha) → 원자 교체 → 대기열 승인과 job 끝을 한 커밋. 중단되면 다음 실행·`review recover`가 되돌림, 손으로 바뀐 파일은 J002 | 구현됨 | `jobs.py`, `approval_job` | db.md DB-06 |
| FS-GEN-07 | 장면 생성 `scene-gen`: 템플릿·달력·장소 등록부·기획서 쪽 글·앞 사건 마무리 → 모델 → D-코드 → `scenes` S001~S009 → 계산기 R1~R12 → `scene_candidate`. `scenes approve --write-source`는 scenes.json 교체 + seed-scenes를 job으로 | 구현됨 | `scenegen.py`, `db/prompts/scene_draft.v1.md`, `scenes.check(data=)` | Founder 2026-11-27 |
| FS-GEN-08 | 350줄 자동 검토 `line-review`: 말투 수준 ↔ 단계 범위(검사기·ranges), 어조 ↔ 장면 분위기·흐름(모델, 사건마다). 둘 다 안 맞는 줄 따로 | 구현됨(모델 축은 실행 결과에 따름) | `linereview.py`, `db/prompts/line_review.v1.md`, `docs/design/voice/reports/line-review.*` | 같음 |

### 동작 흐름
1. `generate`가 content.db·단계 범위를 새로 만들고 비트 × 히로인마다 패킷 v3을 만든다(설계도 1절 그래프).
2. 해시가 이미 성공했으면 재사용, 아니면 `bin/loom-agent run --profile grok --model grok-4.6 --effort xhigh`.
3. ingest가 형식 F001~F021, 말투 검사기, 규칙 점수·꼬리표를 보고 대기열에 넣는다.
4. 사람이 `review approve ID --write-seed`(권한 `MIYEONSI_SEED_AUTHORITY=db-seed`) → 승인 원본 → `seed-scenes`(준비 사본에서 검사) → job으로 교체.
5. `yeardb.py export`가 `story.json`·`text.ko.json`에 쓴다. `review verify`가 원본·대기열·시드 출처를 맞춘다.
6. 장면은 `scene-gen` → `scenes approve`, 검토 보고는 `line-review`.

### 경계와 예외
- 모델 경로 실패(예: 402)는 `ROUTE_ERROR`와 실패 실행 기록만 남기고 다른 경로로 바꾸지 않는다.
- 단계 비트의 단계별 반응, 3월 b6 `textByFocus`, 기억 선택지(규칙 없음)는 승인할 수 없다.
- 원고(`lines/*.json`)가 바뀌어 승인 행이 맞지 않으면(선택지 사라짐, 말하는 히로인 셋) `seed-scenes`가 실패한다. 패킷 해시도 바뀌어 `--canned` 녹음은 G001.
- 대기열이 마지막 커밋이라 중단은 늘 「승인 안 됨」. 되돌리기는 이후 sha와 같은 파일만.

### 확인한 것
- `python3 db/tests/test_generation_pipeline.py` (17), 기존 `test_agentq_*` 7개·`test_f20_*` 3개·`test_review_fixes`, `test_present_roles`, `test_voice_check`, `python3 -m unittest db.tests.test_eventsys_scenes db.tests.test_eventsys_rules db.tests.test_eventsys_cli`: 모두 통과(exit 0).
- `eventsys scenes`, `score-table --check`, `ranges --check`, `budget`(R1~R12 PASS), `yeardb.py check`, `voice scene-report --check`, `persona check`: 통과.
- 실제 모델 실행과 Ren'Py 실행은 설계도 7절 기록. Ren'Py는 안 함(커맨더 몫).

## 프로토타입 마무리 · 건너뛴 비트 뒤 대사 · 조기 종료 예외 길(짧은 결말) · 브랜치 `claude/prototype-finish` · 기준 `e6e9127`

한 줄 요약: 건너뛸 수 있는 비트 뒤의 대사가 앞 비트를 보았든 아니든 맞게 읽힌다. 루트 히로인(새얀)이 모두 떠나 한 해가 일찍 닫힐 때, 남은 히로인 중 호감 80 이상인 사람이 있으면 그 히로인의 「짧은 결말」로 끝난다. 설계도: [`#prototype-finish`](../design-book/parts/prototype-finish.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-QUICK-01 | 사건 완료 뒤(이별 장면 대기열 뒤 포함) 모든 런타임 루트 히로인이 `dropped` 또는 `cut`이면 그 자리에서 엔딩을 정한다. 10월 루트 경계보다 먼저 본다 | 구현됨 | `p2_core._after_completion` | RC12, Founder 2026-11-27 |
| FS-QUICK-02 | 엔딩 종류 `quick` 행의 배역 중 만났고(`introduced`) 이탈·탈락이 아니며 호감 ≥ `rules.quickEnding.minAffection`(80)인 사람을 고른다. 가장 높은 호감, 같으면 엔딩 표 순서(시드 `ending.sort_order`). 없으면 공통 조기 종료. 이유 값은 둘 다 `all_departed` | 구현됨 | `p2_core._quick_ending_id`, `eventsys/conclude.close_year` | Founder 2026-11-27 |
| FS-QUICK-03 | 루아·나츠 짧은 결말 사건: 도입 → 결정 비트 2개 → 마무리. 선택은 반응 대사만 바꾸고 점수가 없다. 엔딩 화면 제목 「<히로인> · 짧은 결말」 | 개발 초안 | `docs/design/quick-ending/quick-endings.json` → `seed-quick-endings`, `screens.rpy player_ending_title`, `p2_presentation.ending_title` | Founder 2026-11-27 |
| FS-QUICK-04 | 계산기 R13: 데이터 일관(짧은 결말 배역은 루트 없음·하나씩·규칙 있음), 8개 시나리오가 기대한 갈래로, 짧은 결말 히로인마다 10/25까지 80에 닿는 달력 실행. 달력 실행마다 「모두 떠남」 날짜와 갈래를 INFO로 | 구현됨 | `eventsys/budget.quick_ending_check`, `simulate.run_between_events`(`allDeparted`) | 같음 |
| FS-QUICK-05 | 건너뛸 수 있는 비트 뒤 대사 7줄과 새얀 활동 a06 첫 줄을 앞 비트·계절을 전제하지 않게 고침(줄 ID 그대로) | 구현됨 | `docs/design/scene-fill/lines/*.json` → `seed-scenes`, 시드 `p3.saeyan.a06.line.001` | Founder 2026-11-27, PR #50 검토할 것 |
| FS-QUICK-06 | 짧은 결말 대사 말투 보고(`voice quick-report [--check]`) | 구현됨 | `db/tools/voice/quick_report.py`, `docs/design/voice/reports/quick-ending-draft.*` | F14, F33 |

### 동작 흐름
1. 원고 `quick-endings.json`을 `python3 -m db.tools.eventsys seed-quick-endings`가 시드(`ending` kind `quick`, `event` type `ending`, `template_beat`, `event_line`, `choice`, `choice_option`, `event_cast_binding`)로 만든다. 규칙은 시드 `rule_quick_ending` 한 행.
2. `yeardb export`가 `rules.quickEnding`과 엔딩을 내보낸다(짧은 결말 행과 규칙 행이 함께 있을 때만).
3. 게임: 사건 완료 → 결론·이탈·점검 → (이별 장면) → `_after_completion`이 「모두 떠남」을 먼저 보고, 맞으면 `_quick_ending_id` 또는 공통 조기 종료로 `_begin_ending`.
4. 계산기 `close_year`가 같은 시드 행으로 같은 판정을 하고 R13이 본다.

### 경계와 예외
- 판정은 떠나는 순간 한 번. 80 미만이면 공통 조기 종료(해를 잇지 않음): 루아·나츠는 해의 나머지 콘텐츠가 없고, 이으면 떠난 새얀의 본편 사건이 계속 돈다.
- 3/29 조기 종료(PR #51 지적, 3/8 도서관 → 3/29 「내가 다 해 볼게」): 그날 남은 히로인은 80일 수 없어 공통 조기 종료. 날짜와 갈래 수는 설계도 「확인」.
- 루아 개발 슬라이스는 규칙·짧은 결말 엔딩·사건을 빼고 만든다(구조 `b279f8d0…` 그대로).
- 세이브: 새얀 구조 `b30882ad…` → `b1a290f4…`(검토한 `mapped` 줄, `rulesPolicy: applyForward`). 이미 내린 판정은 다시 하지 않는다.

### 확인한 것
설계도 [`#prototype-finish`](../design-book/parts/prototype-finish.md) 「확인」에 명령·종료 코드. Ren'Py 8.5.3: lint 0, 7월 예외 걷기(단언 18)와 새얀 혼자 5월 걷기(단언 11) PASS. 안 함: 나츠 짧은 결말의 Ren'Py 걷기(Python 시험만), 전체 시험 묶음.

## 원고 검토 관문 · 관계 원본 · 협업 검토 · 다중 모델 시험 (2026-11-28) · 브랜치 `claude/review-gate`

한 줄 요약: 생성 대사는 자동 검토 노드(대사 검토와 같은 기준)와 사람 결정(CLI 또는 협업 사이트)을 거쳐 **원고**(`lines/*.json`)로 승격되고, 시드는 원고만으로 만든다. 히로인마다 관계·말투 수준 시간표는 관계 원본 한 곳에서 읽는다. 설계도: [`#review-gate`](../design-book/parts/review-gate.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-GATE-01 | 관계 원본: 배역마다 관계(동기·선배·조교), 결정 번호, 첫 만남 사건, 달마다 기본 판. `voice relations [--check]`가 시드 `cast.relation`·첫 만남·프로필 달 조건·원고 `registers`와 맞는지 본다 | 구현됨 | `db/voice/relations.json`, `db/tools/voice/relations.py` | Founder 2026-11-27, EV38, F35·F39·F41·F42·F43·F72·F91. F132(2026-11-28): 16명 모두 미리 지정. 3명(새얀·루아·나츠)만 확정, 나머지 13명은 `pendingCasts`에 `unknown`과 질문으로 둔다(기획서·시드에 관계 없음) |
| FS-GATE-12 | 편집자 읽기: 후보마다 사건 원고 전체·자리·페르소나·관계·규칙 방향을 모델에 넘겨 pass·revise·reject를 받는다. 패킷에는 고치는 규칙 한 글(`modelContext`, FS-LED-09)이 실린다. revise는 줄을 다시 쓰지 않고 **판마다 `{span, to, draftVerb, editedVerb, sameAction}`**를 내며, 파서가 초안에 끼워 수정 줄을 만들고 국소 수정·행동 진술 검사(FS-LED-01~04·10)를 거친 뒤 말투·규칙 검사에 다시 넣는다. 내보내기와 사이트는 읽기가 통과한 후보(pass, 초안을 둔 `revise_rejected_overedit`, 말투 검사를 지난 revise)만 싣고 읽기 글과 제안을 보인다 | 구현됨(2026-11-28 실행 기록, 국소 수정 개정 2026-11-28) | `db/tools/agentq/gate.py` `cmd_read`·`validate_reading`·`reading_ok`, `db/tools/agentq/localedit.py`, `db/prompts/editor_reading.v3.md`, `tools/collab-site/app.js`, `db/tools/collab/site_guard.py` | Founder 2026-11-28 |
| FS-GATE-13 | 관계 제안: 맥락 묶음(고정된 규칙 원본)을 읽고 관계 미정 13명의 관계, 첫 만남 시기·장소, 말투 시간표를 제안한다. 최종 응답은 JSON 객체 하나여야 하고, 적용은 검토 뒤에만 한다. 생성 배역은 `generated`로 표시하고 출처를 붙인다 | 부분 구현(시드 행·말투 프로필·사건은 대기) | `db/tools/agentq/relgen.py`, `db/prompts/relation_proposal.v1.md`, `db/voice/relations.json`, `db/tools/voice/relations.py` | Founder 2026-11-28 「13명 애들한테 지금 3명 뽑은 것처럼 만들어오세요」 |
| FS-GATE-14 | 생성 배역 16명 전부: 13명의 말투 프로필(draft, origin generated)·말투 문서, 초상 파생(WebP 816×1088, 권리 private_only), 시드 행과 배우 배치. 숫자는 ENFP 템플릿에서 복사한다(F43). 말투 검토는 도구 없는 Claude 경로로 돌린다 | 부분 구현(검토 9개 미반영, 사건 주기 대기) | `db/tools/agentq/voicegen.py`, `db/tools/agentq/relgen.py --seed`, `db/tools/yeardb/paths.py`, `docs/design/actor-portraits/derivation.json`, `docs/portfolio/2026-11-28-generated-casts.md` | Founder 2026-11-28 「16명 전부 처리」 |
| FS-GATE-02 | 패킷 v3에 `sceneContext.relation`(관계·기본 판·첫 만남 전인지·결정), `speechTiers` 첫째 = 기본 판. 프롬프트 `heroine_reaction.v5`. 말투 검사 문맥에 `beforeFirstMeeting`. 관계 원본에 없는 배역은 P022 | 구현됨 | `packet.py`, `contracts.speech_ctx`, `db/prompts/heroine_reaction.v5.md` | 같음 |
| FS-GATE-03 | 자동 검토 노드 `gate review`: 사건마다 모델 1회. 패킷 = 대사 검토 사건 패킷 + `candidates`(판마다 문장, 바꿀 원고 줄, 규칙 점수·꼬리표, 관계 블록, 닿는 단계, 말투 판정). 출력 `manuscript_gate` v2를 대사 검토와 같은 파서로 검사(L002~L011). `gate_review`에 판정·점수·표시·영수증 | 구현됨 | `gate.py`, `linereview.validate_review`, `db/prompts/manuscript_gate.v1.md` | Founder 2026-11-27 |
| FS-GATE-04 | 사람 결정 `gate decide ID pass|reject|edit-pass [--tier T --text X]… [--over-auto]`: 고친 판은 말투 검사기로 다시 본다. 대기 중 거절은 후보 rejected | 구현됨 | `gate.py` | 같음 |
| FS-GATE-05 | 승격 `gate promote [IDs] --write-manuscript`: 원고의 그 히로인 첫 반응 자리(같은 줄 ID)에 `{speaker,text,generated}`를 쓰고 승인 원본의 그 칸을 지우고, 준비 사본에서 seed-scenes·시드 검사 뒤 DB-06 job(`manuscript_promote`)으로 교체. `gate revert`로 바꾸기 전 줄을 되돌림 | 구현됨 | `gate.py`, `linesonly.stage(lines_dir, lines_changes)`, `jobs.py`, `scene_seed.promoted_override` | DB-03, DB-06 |
| FS-GATE-06 | `review verify`가 원고 생성 줄 ↔ 대기열 ↔ 결정 ↔ 시드 출처를 맞추고, 한 칸이 승인 원본과 원고에 함께 있으면 `slot_twice` | 구현됨 | `gate.verify`, `linesonly.verify(promoted=)` | 같음 |
| FS-GATE-07 | 협업 사이트 「원고 검토」: 후보·지금 원고·선택지·규칙 점수와 감정·관계·말투·자동 검토를 보고 통과/거절/고쳐서 통과 → `collab_changes` 새 종류 `review.decision`. `collab pull`은 목록만, `--accept-reviews`일 때 결정 기록 → 승격. 원고 생성 줄은 사이트에서 잠김, `apply-changeset`은 `PROMOTED_LINE`으로 거절 | 구현됨(배포 전) | `tools/collab-site/`, `site.py`, `site_guard.py`, `pull.py`, 마이그레이션 `20261128000000_review_decision.sql` | Founder 2026-11-27 |
| FS-GATE-08 | 모델 경로 `--route provider:model:effort`: Grok은 `bin/loom-agent`, Claude는 `claude -p`(도구 없음, 세션 저장 없음). 영수증(host·공급자·모델·노력·보고 모델·시간·비용·입력/출력 해시). 기본은 등록부 binding | 구현됨 | `runner.py`, `__init__.py` | Founder 2026-11-27 |
| FS-GATE-09 | 시험 `trial`: 같은 세 패킷 × 생성 경로 다섯 × 검토 경로 둘, 버리는 대기열, 보고 두 개. `--canned`로 녹음만으로 다시 만듦 | 구현됨 | `trial.py`, `db/tests/fixtures/agentq_canned_trial/`, `docs/design/voice/reports/generation-trial.md`·`reviewer-comparison.md` | 같음 |
| FS-GATE-10 | 두 검토 경로(F127): 규칙 점수 −5 후보의 자동 상태는 `gate.review_state` 한 곳이 두 경로(Grok·Claude)의 현재 줄 검토로 계산한다: 하나라도 fail이면 `fail`, fail은 없고 한 경로가 없으면 `needs_second_review`, 둘 다 통과면 `pass`. 나머지 후보는 지금처럼 최신 검토 하나. `gate list`·`gate export`(협업 사이트)·`gate decide`(통과·고쳐서 통과는 `needs_second_review`면 G036, 거절은 됨)·`gate promote`(G046, `--over-auto`는 사람의 기록된 예외)·`review verify`(`promoted_auto_not_pass`)·협업 `gateKey`(두 검토 모두 포함)가 같은 값을 읽는다 | 구현됨 | `gate.py`(`review_state`) | F127 |
| FS-GATE-11 | `gate review --needs-second`: 상태가 `needs_second_review`이고 선택한 경로(전역 `--route provider:model:effort`, 기본은 등록부 binding)의 계열이 빠진 −5 후보에만 그 경로를 돌린다. 해당 후보가 없으면 `GATE_NEEDS_SECOND none …`을 출력하고 모델을 부르지 않는다. 경로를 바꿔 끼우지 않는다 | 구현됨 | `gate.cmd_review`, `__init__.py` | F127, NFR-GATE-02 |

### 동작 흐름
1. `generate`(기본 binding) → ingest(형식·말투·규칙) → 대기열 pending.
2. `gate review`(검토 경로는 `--route`로 고름) → `gate_review`.
3. 사람 결정: `gate decide` 또는 사이트(`gate export` → `collab site --review-queue` → 배포 → 사이트에서 결정 → `collab pull --accept-reviews`).
4. `MIYEONSI_SEED_AUTHORITY=db-seed python3 db/tools/agentq.py gate promote --write-manuscript` → 원고·승인 원본·시드 교체(job).
5. `yeardb.py export`로 게임 자료. `review verify`로 확인.

### 경계와 예외
- 자동 상태 fail이면 사람 통과만으로 승격하지 않는다(`--over-auto`와 메모가 필요).
- 고쳐서 통과는 모든 판을 같은 뜻으로 고쳐야 한다(한 판만 고치면 `VARIANT_CONTENT_DRIFT`로 G034).
- 협업 결정의 `gateKey`가 지금 검토와 다르면 낡은 결정(G060). 묶음에 검토 결정과 다른 변경이 섞이면 거절.
- 단계 비트 단계별 반응, `textByFocus` 선택지, 기억 선택지는 여전히 대상이 아니다(G021·R012).
- 모델 경로 실패는 그 사건만 미실행으로 두고 다른 경로로 바꾸지 않는다.

### 확인한 것
- `python3 db/tests/test_review_gate.py` (17) 통과. 기존 `test_generation_pipeline`, `test_agentq_*`, `test_f20_*`, `test_voice_check`, `python3 -m unittest db.tests.test_eventsys_ranges db.tests.test_collab db.tests.test_collab_pull` 통과(PR 본문 「확인」의 exit code).
- `voice relations --check`, `voice scene-report --check`, `voice quick-report --check`, `eventsys ranges --check`, `review verify`(공유 대기열), `collab site --review-queue` + `collab guard` 통과.
- 실제 모델 실행: 생성 15회, 검토 경로 둘 × 큐 여섯(보고 두 개). Ren'Py는 실행하지 않음(커맨더 몫).

## 사건 표 · 새 히로인 한 바퀴 (2026-11-28) · 브랜치 `claude/event-table-cycle`

한 줄 요약: 파이프라인이 다루는 사건을 코드 목록이 아니라 데이터 한 장(사건 표)으로 옮겼고, 그 표에 13명 중 한 명(모아, `cast.16`)의 첫 만남 사건을 한 줄 더해 관계 → 사건 → 대사 → 편집자 읽기 → 협업 검토 → 원고 → 게임이 한 번 이어지게 했다. 설계도 장: [event-table-cycle](../design-book/parts/event-table-cycle.md). 실행 기록: [docs/portfolio/2026-11-28-new-heroine-cycle.md](../portfolio/2026-11-28-new-heroine-cycle.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-EVT-01 | 사건 표 `docs/design/scene-fill/event-table.json`: 사건 ID, 게임 사건 ID, 비트 접두사, 틀 종류(`common_slots`·`heroine_short`), 장면 파일, 원고 파일, 소유 시드 접두사, 달력 칸(새 날 포함). 읽는 쪽은 `eventsys/event_table.py` 하나 | 구현됨 | `db/tools/eventsys/event_table.py`, `db/tests/test_event_table.py` | Founder 2026-11-28 |
| FS-EVT-02 | 같은 표를 읽는 도구: `seed-scenes`(소유 접두사·달력·장면·원고), 패킷 v3(장면 맥락·슬롯 묶음·규칙 점수), 원고 관문(`gate review·read·export·promote`, 후보 거르기), `line-review`, `scene-gen`·`scenes approve`(자기 장면 파일), 말투 장면 보고, 관계 원본 검사, 협업 사이트 내보내기·`collab` 쓰기·가져오기 | 구현됨 | `scene_seed.py`, `packet.py`, `gate.py`, `linereview.py`, `scenegen.py`, `voice/scene_report.py`, `voice/relations.py`, `collab/site.py`, `collab/__main__.py` | 같음 |
| FS-EVT-03 | 틀 종류 `heroine_short`: 히로인 한 명(`@main`)이 늘 나오고 도입 → 결정 비트 1~2 → 마무리. 사건 타입 mandatory, 등장 규칙·결론·점검 없음, 효과·줄에 `present` 조건 없음, 완료 때 `introduced`(첫 만남, F39). 달력은 새 날을 만든다(`newEntry`). 템플릿은 `fixtures/heroine.events.json` | 구현됨 | `scene_seed.py`(`present_always`·`newEntry`), `model.heroine_events()`, `score_table.py`, `agent_rule.py` | 같음 |
| FS-EVT-04 | 호감 범위·말투 수준: 히로인 사건 줄은 자기 시작값(궁합표 열)과 규칙 점수 범위로 단계를 구하고 자기 입력 해시를 가진다. 기존 사건 줄·해시는 그대로 | 구현됨 | `eventsys/ranges.py` `heroine_rows` | 같음 |
| FS-EVT-05 | 히로인 사건 예산: 결정 비트마다 그 히로인을 올리는 선택지가 있고(R11), 보이는 결정 비트가 2개 이상이며(R12), 한 사건 뒤 호감이 80에 닿지 않는다(R3). 계산기 R1~R13 숫자는 바뀌지 않는다 | 구현됨 | `budget.heroine_report`, `eventsys budget --heroines` | 같음 |
| FS-EVT-06 | 장면 생성 패킷: 히로인 사건이면 `heroine`(페르소나 요약·관계 블록·모델 맥락 묶음 28원본 sha256과 규칙 글)과 쓰기 규칙 H1~H4를 더한다. 기존 사건 패킷 해시는 그대로 | 구현됨 | `scenegen.heroine_context` | 같음 |
| FS-EVT-07 | 등록부: 페르소나 요약과 말투 등록부는 사건 표에 묶인 배역마다 한 행(`persona.TYPES`가 표에서 나옴) | 구현됨 | `persona.py`, `db/agent_registry.json` | 같음 |

### 동작 흐름 (새 히로인)
1. 사건 표에 행, 템플릿(`heroine.events.json`), 장면 파일(빈 껍데기) 추가.
2. `agentq scene-gen --event <ID>`(`grok-4.6`·`xhigh`) → 검사 S·R → `scenes approve --write-source`(원고·배경 연결 뒤).
3. 도입·비트 본문·선택지 글·마무리·손으로 쓴 첫 반응은 Claude 초안(원고). `generate`가 히로인 반응을 만든다.
4. `gate review`(−5는 `--route claude… --needs-second`) → `gate read` → `gate export` → 배포 → 사이트에서 사람이 통과·고쳐서 통과 → `collab pull --accept-reviews` → 원고 승격 → `seed-scenes` → `yeardb export`.

### 경계와 예외
- 이 히로인의 사건은 그 히로인의 첫 만남이다. 관계 원본 `firstMeeting.event`가 그 사건을 가리키고 `voice relations --check`가 시드와 맞는지 본다.
- 계산기(R1~R13)는 루트 세 히로인만 본다. 새 히로인의 시작·한 사건 뒤 범위는 `budget --heroines`가 따로 본다.
- 단계 비트 단계별 반응, `textByFocus`, 기억 선택지는 여전히 생성 대상이 아니다.

## 국소 수정 읽기 · 모든 판 함께 · −5 서운함 · 승인 줄 거절 (2026-11-28)

한 줄 요약: Founder가 생성 21줄을 읽고 고칠 것 셋을 정했다. 읽기의 수정은 초안의 국소 수정이어야 하고(검사로 강제), 후보가 가진 모든 판에 같이 적용되어야 하며, 생성은 −5에서 서운함이 줄에 보이게 쓴다. 설계도 [`#local-edit-revisions`](../design-book/parts/local-edit-revisions.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-LED-01 | 국소 수정 검사 `localedit.check_tier(draft, revision, spans)`: 어절 단위 비교. 새 문장 없음, 물음표·느낌표 수와 끝 부호 같음, 낱말 hunk ≤ 2, hunk ≤ 3, hunk 한쪽 ≤ 4어절, 남는 몫 ≥ 0.45, 어절 이동 없음, 바뀐 어절은 이름 붙인 span 안. 어기면 코드와 함께 거절 | 구현됨 | `db/tools/agentq/localedit.py` | `test_local_edit` (Founder 사례 #2·#4·#6·#10·#13·#15·#17·#18·#19 받음, #3·#5·#12 막음) |
| FS-LED-02 | 읽기 답 v3(`outputSchemaVersion` 3): `edits` = {판: [{span, to, draftVerb, editedVerb, sameAction}] 1~3개}. 한 파서 `validate_reading`이 판마다 초안에 끼워 수정 줄을 만들고 `localedit.judge`에 넘긴다. 넘치면 초안을 두고 상태 `revise_rejected_overedit`(이유 코드는 `proposal_json`) | 구현됨 | `gate.validate_reading`, `db/prompts/editor_reading.v3.md` | `test_gate_reading` |
| FS-LED-03 | 모든 판 함께: 후보의 모든 판에 수정이 있고(`tier_missing`), 수가 같고(`tier_count_differs`), 같은 자리의 두 판이 같은 낱말을 쓴다(`tier_drift`). 기본 판 span은 읽기 글에 인용돼 있다(`span_not_named`) | 구현됨 | `localedit.judge` | `test_local_edit`, `test_gate_reading` |
| FS-LED-04 | 초안을 둔 후보도 사이트에 간다(초안 + 읽기 글, 제안 수정 없음). 사이트 라벨 「고칠 곳 있음 · 제안은 범위를 넘어 후보 줄을 그대로 둠」 | 구현됨 | `gate.reading_ok`, `tools/collab-site/app.js` | `test_gate_reading.SiteGate` |
| FS-LED-05 | 낱말 고르기 기준(규칙 E6): 명사·동사가 이 장면의 대상·행동에 맞는 구체적인 낱말인지, 높임 정도가 관계와 첫 만남 거리에 맞는지. 이미 자연스러우면 pass(E5). 규칙 글은 모델 맥락 `editing-rules`에 있고 읽기 프롬프트는 가리키기만 한다 | 구현됨 | `docs/design/model-context/editing-rules.md`, `db/prompts/editor_reading.v3.md` | 실행 기록 |
| FS-LED-06 | `gate_reading` 표 다시 만들기: `prompt_id`(옛 행은 v1)·`proposal_json` 열, 새 상태, 유일 키에 `prompt_id`. 새 프롬프트는 다시 읽고 옛 읽기는 남는다 | 구현됨 | `gate.ensure_tables`·`_migrate_reading_table` | `test_gate_reading.MigrateReadingTable` |
| FS-LED-07 | 생성 프롬프트 `heroine_reaction.v6`: 규칙 점수 −5(`hurt`)는 서운함이 줄 안에 보여야 하고(수긍·양보·괜찮다는 말만으로는 안 됨), 성격·말투 프로필·관계를 지킨다. 해요체 줄은 문장마다 해요체로 끝내고, 줄마다 말을 바꾼다(규칙 E8·E4, 글은 모델 맥락 `editing-rules`에 있고 생성 프롬프트는 가리키기만 한다). 검토 −5 두 경로(F127)는 그대로 | 구현됨 | `db/prompts/heroine_reaction.v6.md`, `docs/design/model-context/editing-rules.md`, `packet.SCENE_PROMPT_TEMPLATE_ID` | `test_generation_pipeline`, 실행 기록 |
| FS-LED-08 | `gate withdraw [IDS] --write-manuscript`: 사람이 거절한 승인 줄(검토 관문 이전 승인)이 시드에서 빠지게 한다. 승인 원본 행 삭제 + 시드 다시 만들기 + 후보 rejected를 DB-06 job 하나로 한다 | 구현됨 | `gate.cmd_withdraw` | `test_review_gate` |
| FS-LED-09 | 고치는 규칙 한 곳: [`docs/design/model-context/editing-rules.md`](../design/model-context/editing-rules.md)(E1 국소 수정 · E2 행동·대상·뜻·문장 순서 유지 · E3 같은 행동의 낱말로만 · E4 모든 판 같은 수정 · E5 초안 우선 · E6 낱말 고르기 · E7 행동 진술 · E8 −5 서운함)가 모델 맥락 묶음(그룹 `rules.editing`)에 sha256으로 고정돼 있다. 읽기 패킷(`modelContext`)과 생성 패킷(`sceneContext.modelContext`)이 같은 글을 `modelctx.block`으로 싣고, 프롬프트는 규칙을 되풀이하지 않고 가리킨다. 예시는 지어낸 줄이다. 글을 바꾸면 `modelctx build`로 색인을 다시 만들고 입력 해시가 바뀐다 | 구현됨 | `docs/design/model-context/editing-rules.md`, `db/tools/modelctx.py`(`SOURCES`·`block`), `gate.reading_packet`, `packet.to_scene_packet` | `test_model_context`, `test_generation_pipeline`, `test_review_gate.ReadFlow` |
| FS-LED-10 | 행동 진술(규칙 E3·E7): 수정마다 `draftVerb`(span에 적힌 동사 또는 null)·`editedVerb`(`to`에 적힌 동사 또는 null)·`sameAction`을 낸다. `localedit.check_action`이 수정을 버리는 경우: `sameAction`이 true가 아님(`action_changed`), 진술한 동사가 span·`to`에 없음(`verb_not_in_span`·`verb_not_in_replacement`), 동사가 더해지거나 빠짐(`verb_added`·`verb_dropped`), span·`to`에 진술하지 않은 서술어가 있음(`verb_unstated`, 어미 규칙으로 찾음), 두 판이 다른 동사를 진술함(`tier_drift`). 어기면 초안을 둔다(`revise_rejected_overedit`) | 구현됨 | `localedit.check_action`·`predicates`, `gate.validate_reading` | `test_local_edit.Action`, `test_gate_reading` |

### 동작 흐름
1. `gate read`(패킷에 `modelContext`) → 읽기 답 v3 → `validate_reading`(모양 E002~E009, 국소 수정·행동 진술 검사) → 말투·규칙 검사(수정이 살아남은 경우) → `gate_reading`.
2. 통과한 읽기(초안을 둔 것 포함)가 `gate export` → 사이트. 사람 결정은 그대로 `gate decide`·`collab pull --accept-reviews`.
3. 승인 줄을 사람이 거절하면 `gate decide ID reject` 다음 `gate withdraw ID --write-manuscript`(시드 권한 필요).

### 경계와 예외
- 검사는 구문 수준이다. 낱말 하나가 다른 뜻의 낱말로 바뀌는 것은 못 막는다(프롬프트와 사람 결정 몫).
- 옛 읽기(v1) 기록은 그대로 읽는다(`prompt_id` v1). 사이트와 `gate export`는 가장 최근 읽기를 쓴다.
- 이 PR은 게임 규칙·세이브 구조를 바꾸지 않는다. 승격된 줄은 문장만 바뀐다.

## 등록 명령 · 사전 점검 · 협업 장 규칙 (2026-11-28) · 브랜치 `claude/register-verify`

한 줄 요약: 새 히로인과 새 히로인 사건을 더하는 일이 손으로 파일 여러 개를 고치는 일이었고(#59의 `cast.02` 중복, 빠진 저장 호환 인벤토리, 개수를 박은 시험, 협업 변경함 제약의 사건 목록, 넓은 점검 없는 병합), 이를 한 명령(`db.tools.register`)과 사전 점검 한 줄(`db.tools.verify`)로 묶고, 협업 변경함의 장 규칙을 사건 표에서 나오게 했다. 설계도 장: [register-verify](../design-book/parts/register-verify.md). 실행 기록: [docs/portfolio/2026-11-28-register-verify.md](../portfolio/2026-11-28-register-verify.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-REG-01 | `register event --heroine cast.NN --template heroine_short --date YYYY-MM-DD`: 사건 표 행, 계산기 템플릿, 줄 껍데기(`scenes: []`, 첫 만남 말투 register), 관계 원본의 첫 만남(사건·날짜), 에이전트 등록부의 말투 행을 쓰고, 점수 표·모델 맥락 묶음·말투 보고·페르소나 요약을 정본 도구로 다시 만든다. 달력은 앞선 날 칸이거나 새 날(개발 슬라이스 앞 세 날 뒤, 게임 해 안) | 구현됨 | `db/tools/register/event.py` | Founder 2026-11-28 |
| FS-REG-02 | `register heroine --member MNN --relation … --place … --month …`: 관계 원본 자리표시 행을 쓰고 시드 행(배역·배정·배역 그림·화자·배우 배치·초상 파생 개정·초기 호감)은 `relgen.seed_casts`(13명을 만든 그 쓰기 코드)로 쓴다. 멤버·이름·초상 자산·초상 파생 기록은 밖에서 오는 입력이라 없으면 멈춘다. 화자는 자기 `name_color`를 갖지 않는다 | 구현됨 | `db/tools/register/heroine.py`, `agentq/relgen.py` | 같음 |
| FS-REG-03 | ID 등록부 대조: 배역·멤버·화자·배우·사건·게임 사건·비트 접두사·소유 접두사·달력 날을 시드, 사건 표, 템플릿, 관계 원본, 에이전트 등록부, 폐기 ID(`retired_id`)와 대조해 겹치면 어디에 있는지 적고 아무것도 만들기 전에 멈춘다. `register ids [--check]`는 다음 빈 ID와 등록부끼리의 어긋남을 보인다 | 구현됨 | `db/tools/register/ids.py` | 같음 |
| FS-REG-04 | 한 거래: 저장소를 임시 복사본에 떠서(큰 그림 폴더는 연결) 거기서 쓰고, 정본 도구로 다시 만들고, 저장 호환 초안을 쓰고, 사전 점검을 돌린 뒤, 통과하면 바뀐 파일만 한꺼번에 쓴다(중간에 실패하면 되돌림). `--dry-run`은 diff와 체크리스트만, `--no-verify`·`--force`는 명시할 때만 | 구현됨 | `db/tools/register/core.py`, `__main__.py` | 같음 |
| FS-REG-05 | 저장 호환 초안: 구조 지문이 바뀐 길마다 인벤토리를 쓰고, 배역이 더해지면 `mapped` 이전 줄(`castChanges` `add`)을 쓰되 `approvedBy`는 `NEEDS-APPROVAL-REFERENCE: …`다. ID가 빠지거나 바뀌면 거절한다. `save_compat.py check`는 표식이 남은 줄을 실패로 본다 | 구현됨 | `scripts/save_compat.py` `describe`·`draft`·`check` | 같음, 런타임 계약 4.3 |
| FS-REG-06 | 사전 점검 한 줄: 21단계(시드·이전·저장 호환, 계산기 R1~R13·히로인 예산, 호감 범위·점수 표, 관계·말투 보고·모델 맥락·페르소나, 원고 관문 읽기 전용, 사건 표 일관성, 협업 장 규칙, 단위 시험 하나, 실행 시험 6개)를 한 표(단계·상태·종료 코드·초·설명)로 보이고 하나라도 FAIL이면 종료 코드 1. 시험이 다시 쓴 증거 파일을 되돌린다 | 구현됨 | `db/tools/verify.py`, `scripts/premerge.sh` | 같음 |
| FS-REG-07 | 사건 표 일관성 점검: 행의 파일·달력·템플릿 비트·소유 접두사·관계 원본 첫 만남·에이전트 등록부·장면 비트가 서로 맞는지. 사건 상태는 `registered`(껍데기) → `scenes`(장면 초안) → `seeded`(게임이 연주) | 구현됨 | `eventsys/event_table.py` `check`·`status`, `eventsys event-table --check` | 같음 |
| FS-REG-08 | 시험 기대값은 데이터에서 나온다: 사건·선택·달력 날·배역 개수를 사건 표·시드·짧은 결말 원본에서 구하고 옛 51사건·101선택·125조건 노드만 얼린 값이다. 옛 연간 모듈 묶음 시험의 원본 지문은 현재 `year.json`으로 다시 박는다 | 구현됨 | `tests/phase3/derived.py`, phase3·5·7 시험 | 같음 |
| FS-REG-09 | 협업 장 규칙: 변경함이 받는 장·장면을 SQL에 적지 않고 사건 표에서 만든 조회표 `collab_chapters`(외래 키 + 장면 소속 트리거)로 둔다. `collab chapters check`는 오프라인 규칙 점검, `--remote`는 배포된 조회표와의 차이만 읽는다. `sync --apply`와 마이그레이션 적용은 사람 몫 | 구현됨(원격 적용 대기) | `db/tools/collab/chapters.py`, 마이그레이션 `20261128020000_collab_chapter_lookup.sql` | 같음 |
| FS-REG-10 | 껍데기 사건은 장면 초안이 없어도 도구를 깨지 않는다: `linereview`는 건너뛰고, 말투 보고·협업 사이트·장면 검사는 장면이 있는 사건만 센다(`drafted_entries`), 관계 검사는 시드에 아직 없는 등록된 첫 만남을 받아들인다 | 구현됨 | `linereview.py`, `voice/relations.py` `pending_meetings` | 같음 |

### 동작 흐름
1. `register event` → 복사본에서 표·템플릿·줄 껍데기·관계·등록부를 쓰고 다시 만들기 → 사전 점검 → 통과하면 쓰기.
2. 다음 칸(사람·모델): `scene-gen` → `scenes approve` → 줄 쓰기 → `generate` → `gate review·read` → 협업 사이트 → `collab pull --accept-reviews` → `seed-scenes` → `yeardb export` → (구조가 바뀌면) `register compat` → `db.tools.verify`.

### 경계와 예외
- 이 명령은 모델을 부르지 않고, 원격에 쓰지 않고, 장면·줄 글을 만들지 않는다.
- 새 멤버(이름·초상 그림)는 외부 입력이다. 없으면 `register heroine`이 무엇이 없는지 적고 멈춘다.
- 저장 호환 승인 근거는 사람이 적는다. 초안 표식이 남은 채로는 `save_compat check`가 실패한다.

## 줄 그래프 · 사건 하나에서 반응 대사 전부 (2026-11-29) · 브랜치 `feat/line-graph`

한 줄 요약: 사건 표의 사건 하나를 주면 그 사건의 모든 비트 · 모든 선택지(규칙 점수 +5·0·−5) · 나오는 모든 히로인의 반응 대사가 한 번의 실행으로 후보 대기열까지 나온다. 기존 검사(형식 파서·말투 검사·점수·꼬리표 검사·두 경로 검토·내보내기 필터·승격 job)는 한 번도 다시 쓰지 않고 LangGraph 그래프가 순서와 예산만 맡는다. **기본 길은 v5 때의 길이다**(Founder 2026-11-29): 히로인 × 비트마다 **초안 하나**(프롬프트 `heroine_reaction.v5` 그대로) → 검토는 **걸러내기만** 한다(`manuscript_gate.v3`, 점수 계급 +5·0·−5마다 기준; 실패한 줄은 한 번 다시 쓰고 점수 3 이하는 「사람 확인」, 초안 사이의 선택에는 쓰지 않는다) → 읽기는 후보마다 한 번(`editor_reading.v7` = `editor_reading.v1`의 글, 판마다 고친 줄) → 읽기의 수정이 제안 줄로 사이트에 가고 사람이 결정한다. 초안 셋과 검토 점수로 고르기(best of 3)는 `--drafts N` 선택이다. 설계도 장: [line-graph](../design-book/parts/line-graph.md). 실행 기록: [docs/portfolio/2026-11-29-line-graph.md](../portfolio/2026-11-29-line-graph.md).

| 기능 ID | 기능 | 상태 | 있는 곳 | 근거 |
|---|---|---|---|---|
| FS-LGR-01 | 그래프 한 번: `python3.14 -m db.tools.agentq.graph run --event <사건 ID> [--heroines …] [--workers N] [--canned DIR \| --record DIR] [--dry-run]`. 노드 12개(context · generate · checks · retry_format · review · review_second · select · read · regen_line · export · human · promote), SQLite 체크포인트는 `agent.db` 옆 `graph.db`. 같은 입력의 재실행은 모델 호출 0회(입력 해시 캐시), 멈춘 노드에서 이어 간다 | 구현됨 | `db/tools/agentq/graph.py`, `graphnodes.py` | Founder 2026-11-29, AGENTIC_WORKFLOW_REFERENCE §2~§5·§9(컨트롤러가 상태와 수락을 가짐, 멱등 키, 정확한 맥락 묶음) |
| FS-LGR-02 | context 노드(결정적): 사건 표 행, 비트·선택지, 규칙 점수 계획(+5·0·−5 칸 수), 나오는 역할, 관계·말투·페르소나·프롬프트 해시를 고정한다. 같은 고정 해시는 같은 스레드 | 구현됨 | `graphnodes.build_context` | 같음 |
| FS-LGR-03 | 생성: **히로인 × 비트마다 모델 1회**(`beatgen`, 기본 초안 하나), 나란히(`--workers`, 기본 4). 패킷은 장면 패킷 v3(편집 규칙 블록 없음), 프롬프트는 **`heroine_reaction.v5` 그대로**(v8의 −5 한 문장은 줄이 감정을 이름으로 말하게 해서 뺐다; v8 파일은 기록으로만 남고 읽히지 않는다; v6·v7도 쓰지 않는다). 선택: `--drafts N`은 독립 초안 N개(`agent_run.sample_index`, 입력 해시에만 들어가고 프롬프트 글은 템플릿 그대로), `--draft-base B`는 첫 초안 번호(새 번호 = 새 입력이라 캐시된 옛 실행과 겹치지 않는다). **규칙 점수가 없는 선택지(예: 7월 b2 a)는 패킷에서 뺀다**: 모델이 없는 점수를 답하다 F005를 내는 일이 없고 보고에 `NOT_GENERATED`로 적힌다. 스테이지 분할 비트(승격할 단계 칸이 없다, DB-03)도 만들지 않는다 | 구현됨 | `db/tools/agentq/beatgen.py`, `packet.prepare_packet(scored_only, draft)`, `packet.is_scored_only` | Founder 2026-11-29(최종), 기존 `driver.cmd_generate`와 같은 길 |
| FS-LGR-04 | checks 노드(결정적): 답을 `output.validate_parsed`(F001~F021)로 읽고 통과한 반응을 `ingest.insert_reactions`(말투 검사 모든 판 · 규칙 점수 · 꼬리표)로 후보로 만든다. 한 줄 실행(`gate`·`review`)과 같은 코드다 | 구현됨 | `ingest.ingest_run`, `output.validate_parsed` | 같음 |
| FS-LGR-05 | retry_format: 호출이 되돌아온 이유를 둘로 가른다. **길 실패**(네트워크·재시도 기한·종료 코드 0이 아님·완료되지 않은 실행)는 답이 아니므로 **같은 입력 그대로**(정정 문단 없음, 같은 입력 해시) 한 번 다시 부르고, **형식 실패**(답이 형식 검사에 막힘)는 오류 코드·글을 프롬프트 글 뒤의 정정 문단에 넣어 한 번 다시 부른다. 두 가지는 `graph_step`에 따로 기록되고(`failure: route`, `reason: route | format`) 보고에 따로 센다. 두 번째도 틀리면 더 부르지 않고 빠진 초안을 보고한다 | 구현됨 | `graphnodes.Nodes.retry_format`·`_record_calls`, `packet.correction_text` | 같음, Founder 2026-11-29 |
| FS-LGR-06 | review 노드: 이 실행의 후보(검사를 통과한 것)를 **사건 1회**(초안이 둘 이상이면 히로인마다 1회, 나란히)로 `gate.cmd_review`(프롬프트 `manuscript_gate.v3`)에 넘긴다. review_second: 규칙 점수 −5 후보가 `needs_second_review`일 때만 그 후보들을 Claude(`claude:claude-opus-5-5:xhigh`)에 1회(F127). 같은 프롬프트를 두 길이 쓴다. −5가 없으면 돌지 않는다. **검토는 걸러내기다**: fail은 한 번 다시 쓰고 점수 3 이하는 사람 확인으로 가며, 초안을 점수로 고르는 데 쓰지 않는다(그 선택은 `--drafts N` 옵션에서만) | 구현됨 | `graphnodes.Nodes.review`·`review_second`, `gate.cmd_review(needs_second=True, split_by_cast, workers)` | F127, Founder 2026-11-29(최종) |
| FS-LGR-07 | **검토 프롬프트 `manuscript_gate.v3`**(v1·v2 파일은 그대로): 같은 패킷에 축 `mood`·`flow`·`speech`·`natural`과, **점수 계급마다 다른 기준을 갖는 `tone`**을 둔다. +5: 그녀의 목소리로 정말 기쁘거나 따뜻하고 플레이어가 방금 한 말에 반응한다(과장되지 않고, 어느 선택에나 맞는 일반 감사가 아니다). 0: 담담하거나 가볍고 장면을 이어 간다(차갑지 않고, 몰래 상처받은 것도, 지나치게 따뜻한 것도 아니다). −5: 서운함·실망이 **주저, 물러남, 작은 반박, 바뀐 계획 같은 반응으로 드러나며 감정을 이름으로 말하지 않는다**(속상해요·아파요·서운해요를 그대로 말하면 적어도 `weak`; 그냥 받아들이는 말은 `misfit`); 인물에 맞고 자연스럽다. 한 칸의 초안들은 서로 대안이라 서로 비교하지 않는다. `misfit` → fail, `weak`가 있으면 점수 3 이하, `misfit`이면 2 이하. 두 길(grok·Claude)이 같은 프롬프트를 쓴다. 검토 행은 `prompt_id`를 기록한다 | 구현됨 | `db/prompts/manuscript_gate.v3.md`, `linereview.GATE_AXES`, `gate.cmd_review` | Founder 2026-11-29 |
| FS-LGR-08 | **사람 확인(`needs_human`)**: 현재 프롬프트(v3)의 검토 점수가 3 이하(−5는 두 경로 중 낮은 점수)이면 모델 판정이 pass여도 자동 상태가 `needs_human`이다. **`review_state` 한 곳에서만** 계산한다(`gate list`·`export`·`decide`·`promote`·`review verify`가 같이 읽음). 우선순위: fail > needs_second_review(−5의 둘째 경로가 아직) > needs_human > pass. 기계 거절이 아니고 다시 쓰기를 부르지 않는다: 검토자의 글과 함께 사이트로 가고 「사람 확인」으로 표시된다. 사람의 결정(통과·고쳐서 통과·거절)이 곧 해소이므로 `decide`·`promote`는 막지 않는다(`needs_second_review`처럼 `--over-auto`를 요구하지 않는다). 옛 프롬프트(v1·v2) 검토의 점수에는 이 규칙을 적용하지 않는다 | 구현됨 | `gate.review_state`·`HUMAN_CHECK_SCORE`, `tools/collab-site/app.js` | 같음, F127 |
| FS-LGR-09 | **현재 검토만 센다**: 후보의 자동 상태는 현재 프롬프트(v3)의 검토만 본다. 옛 검토(v1·v2)는 그대로 저장되고, 결정이 어느 검토 위에서 내려졌는지에 따라 그 검토의 프롬프트로 다시 확인된다(`promoted_auto_not_pass`). 옛 검토만 있는 후보는 다시 검토하기 전에는 사이트로 가지 않는다 | 구현됨 | `gate.review_prompt`·`_latest_review`·`_add_review_prompt` | 같음 |
| FS-LGR-10 | read 노드: **후보마다 모델 1회**(`gate.read_candidates`, 프롬프트 **`editor_reading.v7` = `editor_reading.v1`의 글 그대로**: v5 때의 읽기, 한국어, 가이드 문장을 더하지 않았다), 나란히. v1과 다른 것은 답을 설명하는 줄뿐이다: 말투 판이 둘인 후보도 판마다 고친 줄을 받는다(`revision`은 후보의 모든 판을 키로 갖는 객체, `outputSchemaVersion` 7). `revise`의 수정은 모든 판 말투 검사를 다시 받는다. 읽기의 수정이 **사이트에 제안 줄**(초안 옆, 「제안을 고치기 칸에 넣기」)로 가고 사람이 결정한다(v5 때의 「편집자 제안을 그대로 고쳐서 통과」와 같은 효과). 편집 규칙 묶음을 읽지 않고 span 검사·`revise_rejected_overedit`는 기본 길에서 뺐다. v6(감정을 약하게 하지 않는다는 문장을 더한 영어 읽기)·v5는 파일로 남는다 | 구현됨 | `gate.read_candidates`·`validate_reading_v5(schema=7)`, `db/prompts/editor_reading.v7.md` | Founder 2026-11-29(최종) |
| FS-LGR-11 | regen_line: **어떤 초안도 말투·점수·꼬리표 검사를 넘지 못한 칸**, **검토가 fail한 줄**, 읽기가 reject한 줄을 **칸마다 한 번만** 다시 쓴다(읽기·검토 전에 또는 뒤에). 한 (히로인, 비트)의 막힌 칸들은 호출 1회로 모아 정정 문단(옛 초안과 이유, 검토가 fail한 줄은 검토자의 글과 표시)을 붙여 다시 받고, 그 선택지의 새 후보만 대기열에 넣는다. 새 후보는 checks로 돌아가 같은 검사를 받고 옛 후보는 `rejected`(기계 거절, `review_log`에 `line-graph`로 남음). 다시 쓴 줄이 또 fail이면 더 쓰지 않고 실패 표시로 사이트에 간다 | 구현됨 | `graphnodes.Nodes.regen_line`·`select` | 같음 |
| FS-LGR-12 | export 노드: `gate export`(읽기가 현재 프롬프트(`editor_reading.v7`)인 후보만 사이트로). human 노드: LangGraph 중단으로 사이트 결정을 기다린다. 재개: `collab pull --accept-reviews`(시드 권한 필요) 뒤 `graph resume --event …`. promote 노드: 결정된 통과 후보 중 아직 승격되지 않은 것을 `gate promote --write-manuscript`(DB-06 job)로 올리고 `seed-scenes` → `yeardb export` → `db.tools.verify --skip-tests`를 돌린다 | 구현됨 | `Nodes.export`·`human`·`promote`, `gate._latest_reading(current=True)` | 같음, 감사 5번 |
| FS-LGR-13 | 실행 기록: `graph_run`(사건·히로인·고정 해시·상태·그래프 판 `line_graph.v4`·`approval_job` 연결), `graph_step`(노드·범위·시도·모델·effort·입력/출력 해시·호출 수·초·판정 개수·모델 실행 ID), `graph_candidate`. **호출마다·노드마다 잰 것**은 `counts_json`에 남는다: `modelSeconds`(호출 시간의 합 = 같은 호출을 차례로 했을 때의 시간), `tokens`(길이 알려 주는 사용량의 합: grok은 이벤트의 `usage`, Claude는 영수증; 안 알려 주면 null, `tokensReportedFor`가 몇 호출이 알렸는지), `costUsd`, `callDetail`(호출마다 실행·길·초·사용량), `cacheHits`(같은 입력 해시라 호출 0인 검토·읽기·생성), 재시도의 이유. `review verify`가 읽는다. 실행 보고는 노드별 호출 수·벽시계 초·직렬 초·토큰·캐시 적중과 줄별 검토 점수·자동 상태·읽기 판정을 보인다 | 구현됨 | `graphdb.py`, `graph.report`·`efficiency`, `runner.usage_of` | 같음, Founder 2026-11-29(최종) |
| FS-LGR-14 | `decidedBy`(감사 8번): 사이트 결정은 변경함 `author`(검토자 이름)를 `gate_decision.reviewer`에, `collab pull`을 돌린 계정은 `actor`에 남긴다. 승격된 줄의 `generated.decidedBy`는 검토자, `pulledBy`는 그 계정이다 | 구현됨 | `gate.record_decision(reviewer=…)`, `gate.apply_collab` | 감사 8번 |
| FS-LGR-15 | 본문 단위 자리: 후보 `unit_kind`(`reaction`·`narration`·`option_text`·`conclusion`, 기본 reaction). 지금은 `reaction`만 만든다. 슬롯 유일 색인에 `unit_kind`가 들어가 있다. 다른 종류는 `option_id`·`cast_id`를 풀어 주는 자기 마이그레이션이 필요하다(이번 PR 밖) | 구현됨(자리만) | `store.ensure_unit_kind`, `agent_schema.sql` | Founder 2026-11-29 |
| FS-LGR-16 | 쓰지 않는 선택 길(처음 판): 사건 한 번 생성(`batch.py`, `heroine_reaction.v7`, 배치 패킷 v4)과 사건 한 번 읽기(`readbatch.py`, `editor_reading.v4`, `gate read --batch`). 코드·프롬프트·시험은 남아 있고 그래프의 기본이 아니다. v4 읽기는 현재 읽기가 아니라 사이트로 가지 않는다 | 구현됨(쓰지 않음) | `batch.py`, `readbatch.py` | Founder 2026-11-29(되돌림) |
| FS-LGR-17 | `select` 노드(모델 호출 0): **기본(초안 하나)에서는 걸러내기만** 한다: 검토가 fail한 줄을 알려 한 번 다시 쓰게 한다(다시 쓴 줄은 새 후보로 검사·검토·읽기를 거친다). **`--drafts N`(N>1) 옵션에서만** 한 칸(비트·선택지·히로인)의 초안들 가운데 검토 상태(pass > needs_human > fail), 검토 점수(−5는 두 경로 중 낮은 쪽), grok 점수, 낮은 초안 번호 순으로 하나를 남기고 나머지를 `superseded`(사유와 남긴 후보 번호가 `review_log` `supersede`)로 한다. 선택과 걸러냄은 `graph_step`(`select`)에 기록된다 | 구현됨 | `graphnodes.Nodes.select`·`select_key`·`route_after_select` | Founder 2026-11-29(최종) |
| FS-LGR-18 | **효율 보고**: 사건마다 노드별 호출·벽시계 초·직렬 초(호출 시간의 합)·토큰(길이 알린 만큼, 모르면 null)·캐시 적중·길 실패와 길·형식 재시도, 읽기 재호출(답이 실패한 읽기를 같은 입력으로 한 번 다시 부른 수, `reReads`)을 보인다(`graph run`·`graph status`의 `EFFICIENCY` 줄과 `--json`의 `efficiency`). 어떤 모델 입력 글도 바꾸지 않는다(재시도 규칙만 길 실패와 형식 실패를 가른다) | 구현됨 | `graph.efficiency`·`format_report`, `graphnodes.measure` | Founder 2026-11-29(최종) |

### 동작 흐름
1. `context` → `generate`(히로인 × 비트마다 초안 하나, 나란히) → `checks`.
2. `checks`가 형식이 틀린 호출·길 실패를 보면 `retry_format`(호출마다 최대 1회; 길 실패는 같은 입력, 형식 실패는 정정 문단과 함께) → `checks`. 어떤 초안도 검사를 넘지 못한 칸이 있으면 `regen_line`(칸마다 1회) → `checks`.
3. `review`(사건 1회) → `review_second`(−5가 있을 때만 1회) → `select`(걸러내기: 검토가 fail한 줄 → `regen_line` → `checks` → (새 줄만) `review`; 선택은 `--drafts N`일 때만) → `read`(후보마다 1회, 나란히) → 읽기가 reject한 줄이 있으면 `regen_line` → `checks` → (새 줄만) `review` → `select` → `read`.
4. `export` → `human`(중단). 사이트에서 사람이 결정 → `collab pull --accept-reviews` → `graph resume` → `promote`.
설계도 그래프: [line-graph](../design-book/parts/line-graph.md).

### 경계와 예외
- 모델이 부르는 길(Grok·Claude)과 effort는 지정한 것만 쓴다. 대체하지 않는다. 길이 실패하면 호출 하나가 실패로 기록되고(한 번 더 부름) 다른 호출은 그대로 간다. 읽기·검토가 끝내 실패하면 노드가 멈추고(`GRAPH_HOLD`) 같은 명령으로 그 노드에서 이어 간다.
- 그래프는 사람 결정·승인·승격을 대신하지 않는다. 기계가 거절하는 것은 검사가 막은 줄과 읽기가 reject한 줄(다시 쓴 뒤)뿐이고 `review_log`에 남는다. 점수 3 이하는 기계 거절이 아니라 「사람 확인」 표시다.
- 같은 비트 안의 모든 선택지를 새로 받으므로 이전 후보와 같은 칸의 새 후보가 생긴다. 이미 승격된 줄은 건드리지 않고, 새 후보가 통과해 승격되면 기존 `gate promote`가 이전 줄을 교체한다(되돌리기 가능).
- 규칙 점수가 없는 선택지(`ruleDelta`가 null: 기억 선택지 등)는 생성 패킷에서 뺀다. 모델이 없는 점수를 답하다 F005를 내던 일(2026-11-29 첫 되돌림 판의 실제 실행: 7월 b2 세 호출, 루아는 재시도도 틀려 두 줄이 비었다)이 없고, 그 선택지는 보고에 `NOT_GENERATED`로 이유와 함께 적힌다. 그래프 밖의 `generate` 명령은 옛 패킷(모든 선택지)을 그대로 쓴다.
- 이 PR은 게임 규칙·세이브 구조를 바꾸지 않는다. 본문(도입·비트 서술·선택지 글·결론) 생성은 만들지 않는다.

## 공유 모델 맥락 · 확장 생성 틀 (설계 PR 0, 2026-11-30, Founder 검토 반영) · 브랜치 `claude/model-context-frame-403fda` · 기준 `514a1e2`(PR #66 위)

한 줄 요약: 한 틀이 사건 → 선택지와 대사 → 호감 점수 → 점수에 따라 달라지는 대사까지 만들고 협업 사이트를 거쳐 게임으로 보낸다. 뒤 단계는 앞 단계의 맥락을 물려받는다(F158). 이 절은 **설계만** 적는다. 아래 기능은 모두 미구현이고 구현 PR 1~9가 하나씩 채운다(설계서 17절). 설계서: [generation-frame](../design/generation-frame/README.md). 설계도 장: [model-context](../design-book/parts/model-context.md).

| 기능 ID | 기능 | 상태 | 있는 곳(계획) | 근거 |
|---|---|---|---|---|
| FS-MCX-01 | F134 관계 표: 단계 0·20·40·60·80 → 처음 보는 사이 · 얼굴과 이름을 아는 사이 · 편한 친구 · 호감 있는 친구 · 썸. 모든 히로인에게 같은 5행이고 관계 종류별 문장은 없다. 말투 수준(F33~F43)은 바꾸지 않는다. `relations.spec()`이 지금 칸에 `relationStages`(5행)와 `currentRelation`(첫 만남 전은 점수와 상관없이 「처음 보는 사이」, 뒤에는 `affection` 점수의 단계, 점수 없으면 없음)을 더해 돌려준다. 이 표 이전 패킷(생성 v3~v7·검토·읽기 v7·장면 초안)은 `without_relation_table()`로 예전 블록을 그대로 넣어 입력 해시가 같다. `stages.csv`의 `relation_ko` 열은 시드에서 만든다(`voice relations --stages-csv`, 다르면 `--check` 실패). 선배·조교 고려는 FS-MCX-17(생성) | 구현됨(PR 1: 표·제공. 패킷에 넣기는 PR 4) | 시드 `stage_meaning.relation_ko`(마이그레이션 015, 시드 판 16), `db/tools/voice/relations.py` `relation_stages`·`relation_at`·`spec`, `stages.csv` | F134, F151 |
| FS-MCX-02 | 사건 카드 `event_card.v1`: 사건마다 `carryIn`(앞 사건이 끝난 모습, 히로인별 닿는 지난 결론·끝 감정·꺼낼 수 있는 기억·관계 범위 + 모델 요약), 진행(비트마다 `happens`·`handsOff`), 장면 목적, 감각, 히로인별 상태와 바람(`carryIn` + 상황, 유형 설명 없음), 발화 계획(`speechPlan`). 뼈대·장면·원고 해시에 묶임. 모델 초안 → 사람 승인. 여러 사건을 한꺼번에 만들 수 있다. **PR 2**: 계약 검사(칸·값·턴 ID·말할 자리·카드 문장에 유형 글자·점수 말 없음 C008), 결정적 칸의 단일 빌더 `cards.deterministic`(앞 사건 끝 장면 `previousEvent`, 히로인별 `carryIn`: 앞 사건·있었는지·닿는 결론·끝 감정·기억 키·관계 범위, 비트마다 관계 이름, 첫 만남 사건은 모든 비트 「처음 보는 사이」), 저장소 검사(뼈대·장면·원고 해시가 지금과 같은지 C011, 결정적 칸이 계산기와 같은지 C012). **PR 3**: `agentq.py card gen`이 사건마다 `event_card.v1`(요약·진행·목적·감각·상태와 바람)과 `event_body_plan.v1`(발화 계획)을 부르고 결정적 칸을 붙여 대기열에 넣는다. 여러 사건을 나란히 다시 쓰기: `card gen --beats <비트>`(그 비트의 선택지 카드만, 승인된 사건 카드에 묶음, K260)과 `--fresh`(같은 입력이라도 새 표본으로 다시 부름, 앞 실행은 기록). | 구현됨(PR 2: 계약·검사·저장, PR 3: 모델 초안 `card gen`) | `db/tools/agentq/cardgen.py`, 프롬프트 `db/prompts/event_card.v1.md`·`event_body_plan.v1.md`, `db/tools/yeardb/cards.py` `check_event_card`, `db/tools/agentq/cards.py` `deterministic`·`check_repository`, `card_candidate`, 시드 `event_card` | F135, F136, F152, F158 |
| FS-MCX-03 | 선택지 카드 `option_card.v2`(F173, 2026-12-01; 처음 판 v1): 선택 비트마다 1개, 등장 히로인 모두. 선택 앞 발화 `leadIn`(발화 계획에서 복사), 선택지마다 플레이어 행동·`fit`(ok · tangled · off_scene), 히로인마다 묻는 것·이유(사건 카드의 `carryIn`·진행을 읽음). `ruleDelta`·`closedByFocus`·닿는 실제 점수와 **그 선택지가 켜는 감정 `emotion`(7감정 또는 `none`, 규칙의 꼬리표)·닿는 감정 `reachableEmotions`**는 읽기 전용(`reach.option_facts`), 카드 패킷은 감정 정의(`emotions.csv`)를 함께 준다. v2 검사: 감정 값 목록(C005), 감정 = 지금 규칙의 꼬리표(C012). v1 초안의 검사: 편함/부담 방향 = `ruleDelta`, `fit`이 ok가 아니면 줄 생성 멈춤, `leadIn` = 발화 계획. **PR 2**: 결정적 검사 구현 — `feel` ↔ `ruleDelta`(comfortable +5 · neutral 0 · burden −5, 기억 선택지는 comfortable·neutral, C005), `closedByFocus`면 neutral(C006), `fit`이 ok가 아니면 이유 필수 + 보류 `hold`(C007, 승인은 되고 그 선택지 줄만 멈춤), `leadIn` = 그 비트의 히로인 본문 차례(C004), 사건 카드 해시·비트·선택·선택지 ID 묶음(C003), `ruleDelta`·`closedByFocus`·`reachableGiven`이 점수 규칙과 같은지(C012, `eventsys reach`). **PR 3**: `option_card.v1` 한 번에 사건의 선택지 카드 전부(`leadIn`·규칙 칸은 스크립트가 복사), `card_review.v1`이 걸러내기만(걸리면 보류 K101), 사람 결정에서 멈춤, 줄 그래프 `--cards`는 카드 승인 전 `GraphHold`이고 `fit`이 ok가 아닌 선택지의 줄은 만들지 않는다 | 구현됨(PR 2: 검사, PR 3: 모델 초안·카드 검토·줄 그래프 멈춤) | `db/tools/agentq/cardgen.py`, `option_card.v1.md`·`card_review.v1.md`, `cards.gate`, `graphnodes.card_gate`, `db/tools/yeardb/cards.py` `check_option_card`·`check_binding`·`lead_in`, `db/tools/eventsys/reach.py` `option_facts`, `card_candidate`, 시드 `option_card` | F135, F155, F158 |
| FS-MCX-04 | 줄 맥락 `line_context.v1`: 블록 순서 계약 → 성격 → 관계 표 → 사건 카드(그 히로인의 `carryIn`을 앞에) → 선택지 카드(이 히로인 몫: 묻는 것·이유와 규칙 칸 `ruleDelta`·`emotion`·`reachableEmotions`(option_card.v2, F173; v1 카드면 `L002`로 멈춤) + `leadIn`) → 대본(앞 순서 히로인이 쓴 줄, 안 쓴 차례는 요지) → 요청. `contextHash` = 블록 1~5 + 프롬프트 ID, `scriptHash` = 블록 6. 반응 형태 목록(`silence`·`mixed_refusal`·`alternative`·`comparison`·`hesitation`·`withdrawal`·`small_rebuttal`·`changed_plan`)은 계약 칸 **PR 4**: 블록 1 계약(역할극 틀·반응 형태 목록·출력 형식, 모든 호출이 같은 글이라 캐시 앞부분), 2 성격(페르소나 요약 글·말투 프로필), 3 관계(F134 5행 + 관계 종류·달·이 사건의 단계 범위, 데이터만), 4 사건 카드(그녀의 `carryIn`을 앞에), 5 선택지 카드(그녀 몫만), 6 대본(v9 그리기의 장면 머리·이름표를 사건 전체로: 앞 순서 히로인의 이번 실행 초안, 없으면 원고, 아직 안 쓴 차례는 요지, 그녀 자신의 원고 줄은 요지로만), 7 요청(칸마다 `ruleDelta`·실제 준 점수 `given`·관계 이름·말투 판·`cause`) | 구현됨(PR 4) | `db/tools/agentq/linegen.py` `build_blocks`·`context_hash`·`script_hash`, 프롬프트 `db/prompts/heroine_reaction.v10.md` | F135, F146 |
| FS-MCX-05 | 생성 단위: 한 호출 = 히로인 하나 × 사건 전체(그 히로인의 `relationRead`·본문 줄 `beat_line`·도입 첫마디·모든 비트의 반응과 변형 키·결론 줄). 히로인을 섞지 않는다. 출력 판 5(칸마다 `unitKind`·`slot`·`variantKey`·`given`), 저장은 칸마다 `candidate` 행. 비트마다 vs 사건 전체 A/B **PR 4**: 출력 판 5(`relationRead` 한 줄 + 비트마다 칸: `unitKind`·`slot`·`variantKey`·`lines`·`form`, 반응은 `reactionClass`·`affectionDelta`(= `given`)·`emotionTag`), 칸 검사(요청한 칸과 정확히 같음, 말투 판, 반응 형태 ID, 페르소나 참조, 점수 = given, 말투 검사기) 뒤 `candidate` 한 행씩(단위 종류·자리·변형 키). 기본은 빈칸만(원고·승격 줄이 있는 칸은 `NOT_GENERATED`), `--all-cells`는 비교용. A/B: `--unit beat`(비트마다), `--stage split`(단계마다). 단계 비트의 칸은 한 단계의 줄이라 그 단계에서 그녀가 쓰는 말단 하나만 묻고(말투 검사기와 같은 `tier_for`), 그 단계 하나로 말투를 검사한다. `given` 변형 칸은 그 점수에 맞지 않는 규칙 꼬리표를 싣지 않는다 | 구현됨(PR 4: 생성과 저장. 관문은 PR 5) | `linegen.run_event`·`call_heroine`·`validate_reply`·`insert_cells`, `agentq.py linegen` | F136 |
| FS-MCX-06 | 말하는 사람: 비트에 선 히로인 모두의 줄을 만들고, 시드는 선택지마다 히로인 한 명당 반응 줄 하나를 허용한다(세 번째 히로인 거절을 없앰). 말로 반응할 2명은 런타임 EV35가 고른다 | 미구현(설계) | `scene_seed.py:603-606`, `p2_core._choose_speakers` | F137, EV35 |
| FS-MCX-07 | 감정 이동: 시드가 `rules.score`로 선택지 × 히로인 × 들어온 감정의 결과를 내보내고 런타임이 켜진 감정 하나를 들고 적용한다(F149). 실제 준 점수가 기본 점수와 다른 칸은 같은 호출에서 `given` 변형 줄을 쓰고 런타임이 실제 준 점수로 고른다 | 미구현(설계) | `scene_seed.py`, `p2_core.py`, 생성 요청 칸 | F138, F149, F150 |
| FS-MCX-08 | 단계 비트: 사건마다 여러 개. 승격 슬롯·시드·내보내기·런타임·세이브 분류·사이트에서 단계 줄이 지나간다. Q4는 A/B(권함: 같은 호출에서 관계 이름으로 이름 붙인 단계 갈래) | 미구현(설계) | `gate.manuscript_slot`, `scene_seed.py:572`, `yeardb/core.py:625`, `p2_core.py`, `save_contract.FIELD_CLASSES` | F139, F154 |
| FS-MCX-09 | 변형 키: `축=값\|축=값`(등록 순서: `stage`, `given`, 나중 축), 기본 `''`, 말투 판은 키 밖. 생성·agent DB·사이트·승격·원고·시드·내보내기·런타임이 같은 글을 쓴다. 런타임 `variant_for`: 모든 축이 지금 상태와 같은 변형 중 가장 구체적인 것 → 없으면 기본 줄 → 말투 판. **PR 2**: 축 등록부와 키 읽기·쓰기(`variants.parse`·`key`·`validate`, 순서·값·중복 거절), agent DB `candidate.variant_key`(기본 `''`)·`slot_id`, `stage` 열은 키의 거울(CHECK), 승인 하나는 (단위 종류, 사건, 비트, 자리, 배역, 변형 키)마다 | 부분(PR 2: 키와 agent DB. 시드·내보내기·런타임은 PR 6) | `db/tools/agentq/variants.py`, `candidate.variant_key`·`slot_id`(agent DB 판 4), `event_line.variant_key`(PR 6), 반응 노드 `variants` | F140, F157 |
| FS-MCX-10 | 관문이 같은 맥락: `manuscript_gate.v4`·`editor_reading.v8`이 생성과 같은 `contextHash`를 읽고(다르면 `CONTEXT_MISMATCH`) 상황·관계 축과 같은 반응 형태 목록을 쓴다. 관계 축은 F134 이름과 그 실행의 `relationRead`에 줄이 맞는지 본다. 읽기 A/B(후보마다 vs 히로인 × 사건). **PR 5**: v10 후보(`heroine_reaction.v10`이 쓴 줄)는 `gate review`·`gate read`가 `gatectx`로 보낸다(나머지 후보는 v3·v7 그대로). 블록 1~5를 지금 다시 만들어(`linegen.build_blocks`) 생성 프롬프트와 함께 해시하고 후보의 `candidate.context_hash`와 다르면 그 히로인 × 사건을 부르지 않는다(`GATE_HOLD`·`READ_HOLD … CONTEXT_MISMATCH`). 대본(블록 6)은 지금 대기열의 앞 히로인 초안으로 다시 그리고(사람이 고친 줄 우선), `candidate.script_hash`와 다르면 부르되 대기열 항목의 `scriptHash`·`currentScriptHash`로 「대본 바뀜」을 알린다. 검토는 히로인 × 사건 1회(생성 단위), 축에 `situation`·`relation`을 더하고 −5 `tone`은 블록 1의 반응 형태 목록을 읽는다(출력 판 4). 읽기는 v7의 글 그대로 맥락만 바꾸고 답은 후보마다 한 칸(출력 판 8). **읽기 기본은 히로인 × 사건 1회**(F174, 2026-12-01: 「후보마다 부르면 안되니까 모아서 처리해야지」), 다툼이 있는 한 줄은 `gate read --ids N --unit candidate`로 다시 읽는다. 현재 읽기는 그 줄의 가장 최근 읽기(단위와 상관없이). 검토·읽기 행에 `context_hash`·`script_hash`, 읽기 행에 `read_unit` | 구현됨(PR 5) | `gatectx.review`·`read`·`groups`·`current_drafts`·`queue_item`, `gate.current_review_prompt`, `manuscript_gate.v4.md`, `editor_reading.v8.md` | F141 |
| FS-MCX-11 | 카드 저장: 초안 agent DB `card_candidate`, 승인본 **시드 표 `event_card`·`option_card`**(마이그레이션, 다음 시드 판, 구조 표, 내보내지 않음, DB-10이 production-only로 분류). 시드 쓰기는 `card promote` job 하나. `extra_json`·원고 파일·카드 파일에는 두지 않는다. **PR 2**: 마이그레이션 016(시드 판 16 → 17)이 빈 표 둘을 만든다(행이 있으면 거절). `card_candidate`(초안·검사 결과·결정·판 `revision_of`), 결정(`card decide`: 승인은 검사 `fail`이면 거절, 선택지 카드는 승인된 사건 카드와 같은 해시일 때만, 새 사건 카드 승인은 옛 선택지 카드를 `stale`로), `card promote`(미리 보기 → 사본 시드 검사 → `approval_job` kind `card_promote`: 이전 바이트 백업 → 교체 → 대기열 커밋과 job 끝이 한 커밋, 멈추면 `recover`가 되돌림, 저장소 시드는 `MIYEONSI_SEED_AUTHORITY=db-seed` 필요, 바뀐 사건 카드에 묶이지 않는 시드 선택지 카드는 빼고 `stale`). `yeardb check`가 시드 카드 행을 다시 검사한다(계약·묶음 실패, 뼈대 바뀜은 경고 C011). 카드가 차 있어도 내보내기 바이트·세이브 지문이 같다 | 구현됨(PR 2: 저장·검사·승격. 사이트 op는 PR 7) | `db/schema.sql` `event_card`·`option_card`, `db/migrations/016_card_tables.py`, `db/seed/event_card.jsonl`·`option_card.jsonl`, `db/tools/agentq/cards.py`, `db/tools/yeardb/cards.py` `check_seed_cards`, `agentq.py card add·list·show·decide·check·promote` | F142, F152 |
| FS-MCX-12 | 협업 사이트: 카드 블록, 관계 이름·단계·변형 키·실제 점수 항목, 그녀의 줄 옆 `relationRead`(보기만), op `card.set`·`card.decision`(Supabase 마이그레이션). 배포는 따로 승인 | 미구현(설계) | `db/tools/collab/site.py`, `__main__.py` `CHANGESET_OPS`, `tools/collab-site/` | F143 |
| FS-MCX-13 | 본문 생성기: 사건 본문 계획(사건 1회)이 서술·선택지 글·발화 계획(차례 ID·말할 자리·요지, 히로인 말 글 없음)을 쓴다. 히로인의 본문 줄(`beat_line`, 대화 선택 답 포함)·도입 첫마디·반응·결론 줄은 그 히로인의 히로인 × 사건 호출 안. 한마디는 히로인 1회. `unit_kind`에 `beat_line`·`entry_line`·`aside`. **PR 2**: agent DB 판 4가 `candidate`를 다시 만들어 새 단위 종류와 칸 모양 CHECK를 둔다(반응은 선택지·배역·점수 칸 필수, `beat_line`은 비트·배역, `entry_line` 자리 `entry`, `conclusion` 자리 good·same·bad, 서술·선택지 글은 배역 없음, `aside`는 사건 없어도 됨. 점수 승인 규칙은 반응에만). 옛 판의 행·ID는 그대로(`.v3.bak` 백업). **PR 3**: 사건 본문 계획이 발화 계획을 쓴다(원고 본문 줄마다 고정 차례 ID `<비트>.t20`·`.t40`…와 요지, 필요하면 새 차례는 빈 홀수 열 `t10`·`t30`…; 새 서술 차례의 서술 글과 글 없는 선택지의 글은 카드 출처에 둔다. 원고에 줄이 있는 칸은 만들지 않음, F147) **PR 8**: 한마디(`aside`)는 히로인 1회(`agentq.py aside --cast`, `heroine_aside.v1`, 출력 판 6)가 그녀의 한마디 전부(감정 7 × 단계 5 · 기억 · 단계 5 × 결과 3)를 쓰고, 블록 1~3(줄 맥락과 같은 함수) + 한마디 목록을 읽는다. 후보 한 칸씩(`unit_kind` aside, 사건 없음, `slot` = 한마디 ID), 말투 검사(`lineKind` aside · `asideKind`), 검토 v4 · 읽기 v8은 줄 맥락 줄과 같은 `gatectx` 길(같은 `contextHash`). 시드 표 쓰기는 없다 | 부분(PR 2: 저장 모양, PR 3: 발화 계획, PR 4: 히로인 줄, PR 8: 한마디. 서술·선택지 글은 아직) | `candidate.unit_kind`·`slot_id`(`db/agent_schema.sql` 판 4, `store.upgrade_v4`), 사건 카드 `speechPlan`, `asidegen.py`(한마디) | F144, F155, F159 |
| FS-MCX-14 | DB-10: 콘텐츠 열 → `year.json` 경로 표(`EXPORT_PATHS`) × `FIELD_CLASSES`로 S·T·D·production-only를 내고, 미분류는 `db.tools.verify` 실패. DB-09: 손으로 맞추는 플레이 거울 표 은퇴(F153). **PR 2**: DB-10의 첫 행 — `impact`에 `production-only` 묶음을 두고 `event_card`·`option_card`·`stage_meaning`을 거기로 분류(전에는 「미분류」). 전체 `EXPORT_PATHS` × `FIELD_CLASSES`와 미분류 실패는 PR 6 | 부분(PR 2: 카드·관계 표 분류. 나머지 PR 6·9) | `db/tools/yeardb/impact.py` `PRODUCTION_ONLY_TABLES`, `db/schema.sql` 2절 | F145, F153 |
| FS-MCX-02 | 사건 카드 `event_card.v1`: 사건마다 `carryIn`(앞 사건이 끝난 모습, 히로인별 닿는 지난 결론·끝 감정·꺼낼 수 있는 기억·관계 범위 + 모델 요약), 진행(비트마다 `happens`·`handsOff`), 장면 목적, 감각, 히로인별 상태와 바람(`carryIn` + 상황, 유형 설명 없음), 발화 계획(`speechPlan`). 뼈대·장면·원고 해시에 묶임. 모델 초안 → 사람 승인. 여러 사건을 한꺼번에 만들 수 있다. **PR 2**: 계약 검사(칸·값·턴 ID·말할 자리·카드 문장에 유형 글자·점수 말 없음 C008), 결정적 칸의 단일 빌더 `cards.deterministic`(앞 사건 끝 장면 `previousEvent`, 히로인별 `carryIn`: 앞 사건·있었는지·닿는 결론·끝 감정·기억 키·관계 범위, 비트마다 관계 이름, 첫 만남 사건은 모든 비트 「처음 보는 사이」), 저장소 검사(뼈대·장면·원고 해시가 지금과 같은지 C011, 결정적 칸이 계산기와 같은지 C012) | 부분(PR 2: 계약·검사·저장. 모델 초안은 PR 3) | 카드 그래프(PR 3), `db/tools/yeardb/cards.py` `check_event_card`, `db/tools/agentq/cards.py` `deterministic`·`check_repository`, `card_candidate`, 시드 `event_card` | F135, F136, F152, F158 |
| FS-MCX-03 | 선택지 카드 `option_card.v1`: 선택 비트마다 1개, 등장 히로인 모두. 선택 앞 발화 `leadIn`(발화 계획에서 복사), 선택지마다 플레이어 행동·`fit`(ok · tangled · off_scene), 히로인마다 묻는 것·편함/부담·이유(사건 카드의 `carryIn`·진행을 읽음). `ruleDelta`·`closedByFocus`·닿는 실제 점수는 읽기 전용. 카드 검사: 편함/부담 방향 = `ruleDelta`, `fit`이 ok가 아니면 줄 생성 멈춤, `leadIn` = 발화 계획. **PR 2**: 결정적 검사 구현 — `feel` ↔ `ruleDelta`(comfortable +5 · neutral 0 · burden −5, 기억 선택지는 comfortable·neutral, C005), `closedByFocus`면 neutral(C006), `fit`이 ok가 아니면 이유 필수 + 보류 `hold`(C007, 승인은 되고 그 선택지 줄만 멈춤), `leadIn` = 그 비트의 히로인 본문 차례(C004), 사건 카드 해시·비트·선택·선택지 ID 묶음(C003), `ruleDelta`·`closedByFocus`·`reachableGiven`이 점수 규칙과 같은지(C012, `eventsys reach`) | 부분(PR 2: 검사. 모델 초안은 PR 3) | `db/tools/yeardb/cards.py` `check_option_card`·`check_binding`·`lead_in`, `db/tools/eventsys/reach.py` `option_facts`, `card_candidate`, 시드 `option_card` | F135, F155, F158 |
| FS-MCX-04 | 줄 맥락 `line_context.v1`: 블록 순서 계약 → 성격 → 관계 표 → 사건 카드(그 히로인의 `carryIn`을 앞에) → 선택지 카드(이 히로인 몫 + `leadIn`) → 대본(앞 순서 히로인이 쓴 줄, 안 쓴 차례는 요지) → 요청. `contextHash` = 블록 1~5 + 프롬프트 ID, `scriptHash` = 블록 6. 반응 형태 목록(`silence`·`mixed_refusal`·`alternative`·`comparison`·`hesitation`·`withdrawal`·`small_rebuttal`·`changed_plan`)은 계약 칸 | 미구현(설계) | `graphnodes.build_context`, 새 프롬프트 `heroine_reaction.v10` | F135, F146 |
| FS-MCX-05 | 생성 단위: 한 호출 = 히로인 하나 × 사건 전체(그 히로인의 `relationRead`·본문 줄 `beat_line`·도입 첫마디·모든 비트의 반응과 변형 키·결론 줄). 히로인을 섞지 않는다. 출력 판 5(칸마다 `unitKind`·`slot`·`variantKey`·`given`), 저장은 칸마다 `candidate` 행. 비트마다 vs 사건 전체 A/B | 미구현(설계) | `batch.py` 확장(PR 4) | F136 |
| FS-MCX-06 | 말하는 사람: 비트에 선 히로인 모두의 줄을 만들고, 시드는 선택지마다 히로인 한 명당 반응 줄 하나를 허용한다(세 번째 히로인 거절을 없앰). 말로 반응할 2명은 런타임 EV35가 고른다 **PR 6**: 찾은 것 — 내보낸 게임 자료에 `reactionOf`도 `rules.reactionSpeakers`도 없어 EV35가 실제 게임에서는 꺼져 있었다(모든 등장 히로인의 반응 줄이 나옴). 이제 시드가 히로인마다 그 선택지의 반응 항목을 반응 줄로 표시하고(`event_line.reaction_cast_id`), 내보내기가 `reactionOf`와 `rules.reactionSpeakers`(표 `rule_reaction_speaker`, 2)를 낸다(반응 줄이 있을 때만). 세 번째 히로인 거절은 「선택지마다 히로인 한 명당 반응 줄 하나」(런타임과 같은 규칙, DB 고유 색인 `event_line_reaction`)로 바뀌었다. 기억 줄(`memoryLines`)은 반응 줄이 아니다(기억 축 G3 전까지 그대로 조건 줄) | 구현됨(PR 6) | `scene_seed.py` 반응 표시·`_variant_lines`, `event_line.reaction_cast_id`, `rule_reaction_speaker`, `yeardb/core.py` `reactionOf`·`reactionSpeakers`, `p2_core._choose_speakers` | F137, EV35 |
| FS-MCX-07 | 감정 이동: 시드가 `rules.score`로 선택지 × 히로인 × 들어온 감정의 결과를 내보내고 런타임이 켜진 감정 하나를 들고 적용한다(F149). 실제 준 점수가 기본 점수와 다른 칸은 같은 호출에서 `given` 변형 줄을 쓰고 런타임이 실제 준 점수로 고른다 **PR 6**: 시드가 선택지마다 `extra_json.emotionShift` = 히로인마다 `rules.score` 행(`score_table.shift_rows`: 들어온 감정 × 기본 점수 → 실제 준 점수·나가는 감정, 질투처럼 호감에 기대는 결과는 `minAffection` 행으로 나눔, 아무것도 안 바뀌는 쌍은 행 없음)을 쓴다. 런타임 `_shifted_effects`가 선택 직전 상태로 행을 찾아 효과를 바꾸고(규칙을 다시 구현하지 않음) `occurrence.track[cid].emotion`과 `reaction.given`을 남긴다. `rules` 아래가 아니라 선택지 아래(S)라 규칙 지문은 이 칸으로 바뀌지 않는다. 3월 b6(`@focus`)은 같이 걸은 히로인에게만(`when`) | 구현됨(PR 6, 변형 줄 글은 PR 4·5 생성과 사람 승격) | `score_table.shift_rows`·`reachable_emotions`, `choice_option.extra_json.emotionShift`, `p2_core._shifted_effects`·`_shift_row`, 세이브 판 7 | F138, F149, F150 |
| FS-MCX-08 | 단계 비트: 사건마다 여러 개. 승격 슬롯·시드·내보내기·런타임·세이브 분류·사이트에서 단계 줄이 지나간다. Q4는 A/B(권함: 같은 호출에서 관계 이름으로 이름 붙인 단계 갈래) **PR 6**: 사건마다 단계 비트가 여러 개여도 되는지 코드·검사를 살폈다: 계산기(`ranges`·`reach`·`count`)와 시드(`stage_split`)는 비트마다 따로 세고, 하나로 가정한 곳은 `scene_seed` 설명뿐이었다(고침). 시험이 7월 b3·b5를 함께 단계 비트로 두고 시드·F168·내보내기·계산기를 돈다. F168은 (선택지, 히로인)마다 키의 단계가 20 간격으로 빠짐없는지 본다(기본 줄이 가장 낮은 단계). 첫 만남 사건(그 히로인이 이 사건에서 처음 소개됨)에는 단계 변형을 거절한다(F151) | 구현됨(PR 6) | `gate.manuscript_slot`, `scene_seed._variant_lines`, `yeardb/core.py` F168·F169, `p2_core.variant_for`, `save_contract.FIELD_CLASSES` | F139, F154 |
| FS-MCX-09 | 변형 키: `축=값\|축=값`(등록 순서: `stage`, `given`, 나중 축), 기본 `''`, 말투 판은 키 밖. 생성·agent DB·사이트·승격·원고·시드·내보내기·런타임이 같은 글을 쓴다. 런타임 `variant_for`: 모든 축이 지금 상태와 같은 변형 중 가장 구체적인 것 → 없으면 기본 줄 → 말투 판. **PR 2**: 축 등록부와 키 읽기·쓰기(`variants.parse`·`key`·`validate`, 순서·값·중복 거절), agent DB `candidate.variant_key`(기본 `''`)·`slot_id`, `stage` 열은 키의 거울(CHECK), 승인 하나는 (단위 종류, 사건, 비트, 자리, 배역, 변형 키)마다 **PR 6**: 원고 반응 항목 `variants: [{key, text, generated?}]` → 시드 키 줄(`event_line.variant_key`, `stage`는 거울 CHECK, 줄 ID `<기본 줄>.v.<키>`, 같은 위치·조건 없음) → 내보내기가 기본 줄의 `variants`로 접음(노드 ID 그대로) → 판 5 `nodes[].variants[{key, textKey}]`(말투 판은 글 표) → 런타임 `variant_for`(단계 = `reaction.before`, 실제 점수 = `reaction.given`, 모든 축이 같은 것 중 축이 많은 것, 같으면 등록 순서, 없으면 기본 줄) → `line_view` → 말투 판. 대화 기록 행은 `variant` 키를 남겨 같은 글을 보인다. 승격 슬롯은 (단위 종류, 자리, 변형 키): 키 있는 반응은 기본 항목의 `variants`로, `beat_line`은 `turn`이 같은 본문 줄로 | 구현됨(PR 6, 사이트 표시는 PR 7) | `db/tools/agentq/variants.py`, `gate.cell_key`·`manuscript_slot`, `event_line.variant_key`, `yeardb/core.py` 접기·`variant_order`, `format5.py`, `p2_core.variant_for`·`line_view`·`parse_variant_key`, `p2_presentation.current_text` | F140, F157 |
| FS-MCX-10 | 관문이 같은 맥락: `manuscript_gate.v4`·`editor_reading.v8`이 생성과 같은 `contextHash`를 읽고(다르면 `CONTEXT_MISMATCH`) 상황·관계 축과 같은 반응 형태 목록을 쓴다. 관계 축은 F134 이름과 그 실행의 `relationRead`에 줄이 맞는지 본다. 읽기 A/B(후보마다 vs 히로인 × 사건) | 미구현(설계) | `gate.py`, `gate_review.context_hash`, `gate_reading.context_hash` | F141 |
| FS-MCX-11 | 카드 저장: 초안 agent DB `card_candidate`, 승인본 **시드 표 `event_card`·`option_card`**(마이그레이션, 다음 시드 판, 구조 표, 내보내지 않음, DB-10이 production-only로 분류). 시드 쓰기는 `card promote` job 하나. `extra_json`·원고 파일·카드 파일에는 두지 않는다. **PR 2**: 마이그레이션 016(시드 판 16 → 17)이 빈 표 둘을 만든다(행이 있으면 거절). `card_candidate`(초안·검사 결과·결정·판 `revision_of`), 결정(`card decide`: 승인은 검사 `fail`이면 거절, 선택지 카드는 승인된 사건 카드와 같은 해시일 때만, 새 사건 카드 승인은 옛 선택지 카드를 `stale`로), `card promote`(미리 보기 → 사본 시드 검사 → `approval_job` kind `card_promote`: 이전 바이트 백업 → 교체 → 대기열 커밋과 job 끝이 한 커밋, 멈추면 `recover`가 되돌림, 저장소 시드는 `MIYEONSI_SEED_AUTHORITY=db-seed` 필요, 바뀐 사건 카드에 묶이지 않는 시드 선택지 카드는 빼고 `stale`). `yeardb check`가 시드 카드 행을 다시 검사한다(계약·묶음 실패, 뼈대 바뀜은 경고 C011). 카드가 차 있어도 내보내기 바이트·세이브 지문이 같다 | 구현됨(PR 2: 저장·검사·승격. 사이트 op `card.set`·`card.decision`은 PR 7) | `db/schema.sql` `event_card`·`option_card`, `db/migrations/016_card_tables.py`, `db/seed/event_card.jsonl`·`option_card.jsonl`, `db/tools/agentq/cards.py`, `db/tools/yeardb/cards.py` `check_seed_cards`, `agentq.py card add·list·show·decide·check·promote` | F142, F152 |
| FS-MCX-12 | 협업 사이트: 카드 블록, 관계 이름·단계·변형 키·실제 점수 항목, 그녀의 줄 옆 `relationRead`(보기만), op `card.set`·`card.decision`(Supabase 마이그레이션). 배포는 따로 승인. **PR 7**: `collab card-export`가 카드 대기열(`card_candidate`, 대기·승인)을 읽기 전용으로 `miyeonsi.card_queue.v1`에 내보내고 `collab site --card-queue`가 장마다 `eventCard`(물려받는 맥락·목적·감각·진행·히로인 상태와 바람·발화 계획), 선택 비트 장면마다 `optionCard`(`leadIn`·선택지마다 플레이어 행동·맞는가·히로인마다 묻는 것·이유와 규칙이 켜는 감정, 사건 카드와 묶였는지)를 싣는다. 감정(F173, `option_card.v2`)은 한국어 이름 `emotionKo`(삐짐·질투·서운함·실망·경계·설렘·감동·없음)와, 닿는 감정이 둘 이상일 때 `reachableEmotionsKo`로만 나가고 고치지 못한다. F173 전의 v1 초안은 `feelKo`(편함·보통·부담)를 읽기 전용으로 보이고 카드에 `oldVersion`(「옛 판(v1)」)이 붙는다. 규칙 값·해시·출처·차례 ID·기억 키는 빼고 `guard`가 카드 칸 허용 목록과 값 모양(글·수·참거짓·글 목록)을 본다. 검토 항목은 `unitKind`·`slot`·`variantKey`·`stage`·`given`·`relationNameKo`·`variantKo`(「관계: 편한 친구 · 실제 0」)·`relationRead`·`scriptChanged`를 더한다(대기열에 없으면 반응·없음·표시 없음). 사람은 모델이 쓴 칸만 `card.set`으로 고치고(`card_ops.EDITABLE`; 선택지 카드는 `playerAct`·`fit`·`fitReason`·`asks`·`why`) `card.decision`으로 승인·거절한다. 규칙 칸(`ruleDelta`·`closedByFocus`·`reachableGiven`·`emotion`·`reachableEmotions`)은 점수처럼 규칙이 정하므로 「규칙이 정하는 칸이라 읽기 전용」으로, 옛 `feel`은 「옛 판 칸이라 읽기 전용」으로 거절한다(`card_ops.read_only_reason`). 카드 변경은 자기 묶음으로만, `cardHash`가 다르거나 이미 결정된 카드는 `CARD_STALE`. `collab pull --accept-cards`가 고친 카드마다 새 판 하나(`revision_of`, 같은 검사, 보인 대기 초안은 `superseded`)를 넣고 결정한 뒤 승인 카드를 `card promote` job으로 시드에 쓴다. 플래그가 없으면 목록만. 원고의 PR 6 모양: 본문 줄 `turn`은 고칠 줄이 아니라 표시(`[차례 t100]`), 변형 줄은 키를 F134 이름으로(`[변형 관계: 편한 친구]`), 승격된 변형은 잠김(`text_rows`, 줄 `turn`·`variantKey`·`variantKo`) | 구현됨(PR 7, 배포·마이그레이션 적용은 별도 승인. PR 6 모양은 고정 자료로 시험) | `db/tools/collab/site_cards.py`·`card_ops.py`·`site.py`(`cell_view`, `CELL_KEYS`, `public_row`)·`common.py`(`text_rows`)·`site_guard.py`·`pull.py`(`card_batch`)·`__main__.py`(`CHANGESET_OPS` `card.set`·`card.decision`, `card-export`, `apply_card_changeset`), `tools/collab-site/app.js`, `supabase/migrations/20261130000000_card_ops.sql`, `agentq/gate.py` `queue`(칸 필드) | F143, F173 |
| FS-MCX-13 | 본문 생성기: 사건 본문 계획(사건 1회)이 서술·선택지 글·발화 계획(차례 ID·말할 자리·요지, 히로인 말 글 없음)을 쓴다. 히로인의 본문 줄(`beat_line`, 대화 선택 답 포함)·도입 첫마디·반응·결론 줄은 그 히로인의 히로인 × 사건 호출 안. 한마디는 히로인 1회. `unit_kind`에 `beat_line`·`entry_line`·`aside`. **PR 2**: agent DB 판 4가 `candidate`를 다시 만들어 새 단위 종류와 칸 모양 CHECK를 둔다(반응은 선택지·배역·점수 칸 필수, `beat_line`은 비트·배역, `entry_line` 자리 `entry`, `conclusion` 자리 good·same·bad, 서술·선택지 글은 배역 없음, `aside`는 사건 없어도 됨. 점수 승인 규칙은 반응에만). 옛 판의 행·ID는 그대로(`.v3.bak` 백업) | 부분(PR 2: 저장 모양. 생성은 PR 3·4·8) | `candidate.unit_kind`·`slot_id`(`db/agent_schema.sql` 판 4, `store.upgrade_v4`), 사건 카드 `speechPlan` | F144, F155, F159 |
| FS-MCX-14 | DB-10: 콘텐츠 열 → `year.json` 경로 표(`EXPORT_PATHS`) × `FIELD_CLASSES`로 S·T·D·production-only를 내고, 미분류는 `db.tools.verify` 실패. DB-09: 손으로 맞추는 플레이 거울 표 은퇴(F153). **PR 2**: DB-10의 첫 행 — `impact`에 `production-only` 묶음을 두고 `event_card`·`option_card`·`stage_meaning`을 거기로 분류(전에는 「미분류」). 전체 `EXPORT_PATHS` × `FIELD_CLASSES`와 미분류 실패는 PR 6 **PR 6**: `db/tools/yeardb/export_paths.py`의 `EXPORT_PATHS`가 77표 457열 전부를 내보내는 경로로 잇고 `FIELD_CLASSES`로 분류한다(S 137 · T 59 · D 42 · 배우 파일 47 · production-only 172). JSON 열(`extra_json`)은 시드에 있는 키마다 분류한다. 열이 빠지거나 분류 안 되는 경로가 있으면 `yeardb export-paths --check`가 D001로 실패하고 `db.tools.verify` 단계가 된다. `impact`는 ID·FK 일치를 그 열의 분류(structure · text · note · production-only)로 낸다(전에는 「미분류」) **PR 9**: DB-09 — 마이그레이션 018(시드 판 18 → 19)이 플레이 거울 16표와 뷰 `v_casanova_eye`를 스키마에서 뺐다(시드 파일 없음, 있으면 거절, 내보내기 바이트 같음). 세이브 정의는 `save_contract.py`·`p2_core.validate_state` 한 곳. 코드가 그 표를 부르지 않음을 시험이 훑어 확인 | 구현됨(PR 6: DB-10, PR 9: DB-09) | `db/tools/yeardb/export_paths.py`, `yeardb.py export-paths`, `impact.py` `_column_category`, `db/migrations/018_retire_play_mirror.py`, `db/schema.sql`(Part B 은퇴), `save_contract.py` | F145, F153 |
| FS-MCX-16 | F175 감정 고침: 시드 표 `emotion_override`(마이그레이션 019, 시드 판 20)의 칸(option_id × cast_id → 감정 또는 none)을 `emotion_override.annotate`가 계산기 사건에 붙이고 `rules.score`가 함정·성격 표·기본값보다 먼저 읽는다. 명시 none은 기본값을 막고 점수는 그대로다. `seed-scenes`의 `emotionShift`가 같은 규칙을 거쳐 게임에 간다. **PR 10**: 표·마이그레이션·규칙·내보내기. **PR 11**: 묶은 검토 `manuscript_gate.v5`(히로인 × 사건 1회)가 칸마다 `keep`·`change`를 내고, 고침은 바로 이 표에 쓰이며 agent DB `emotion_correction`에 run·이전 → 새·이유·상태(applied·rejected·founder·reverted)가 남는다. `agentq emotion list|revert|redo`. redo는 고친 비트의 선택지 카드를 다시 쓰고(`emotion-review`가 승인) 고친 칸의 줄만 다시 만든 뒤 한 번 더 검토한다. 두 번째도 다르면 Founder. 카드 검토 v3의 감정 맞음 지적은 막지 않는 메모(K102) | F175 | 구현됨(PR 10 규칙 · PR 11 검토) |
| FS-MCX-17 | F176 검토 한 번: v10 줄은 `manuscript_gate.v6`(히로인 × 사건 1회)이 줄마다 pass·fail + 고친 줄(판마다 통째, 의미·감정·점수 방향 그대로) + 칸마다 감정 판정. 고친 줄은 `gate_reading`(prompt v6, read_unit event)에 원래 줄과 함께, 모양(E009~E011)·말투 검사 결과와 함께 남는다. `gate read`는 v10에서 `READ_SKIPPED`(한 줄 다시 읽기는 `--unit candidate`). −5 v10 줄은 두 번째 경로가 필요 없다. 감정 다시 하기는 다시 쓴 비트의 모든 히로인 반응 줄을 다시 만든다 | F176 | 구현됨(PR 12) |
| FS-MCX-15 | 기존 원고 줄: 지금은 빈칸(그 히로인의 원고 줄도 승격 줄도 없는 칸 × 변형 키)만 만든다 | 미구현(설계) | 줄 그래프 요청 칸 | F147 |
| FS-MCX-16 | 한 사건 안의 히로인 순서: 자리 순서 `@main` → `@a` → `@b` → 등장 순위. 뒤 히로인의 대본에 앞 히로인의 검사 통과 최신 초안이 들어가고 아직 안 쓴 차례는 발화 계획의 요지. 앞 줄이 바뀌면 뒤 히로인의 `scriptHash`가 바뀌어 사이트에 「대본 바뀜」 표시(자동으로 다시 부르지 않음). 사건끼리는 나란히 **PR 4**: 순서는 자리 → 묶음 순서. 앞 히로인의 이번 실행 초안이 뒤 히로인 대본에서 원고 줄을 대신한다. 대본이 바뀌면 `scriptHash`가 바뀌어 새 호출(입력 해시에 들어감). **PR 7**: 사이트 쪽 표시 — 검토 대기열 항목의 `scriptHash`와 `currentScriptHash`가 둘 다 있고 다르면 「대본 바뀜」 | 구현됨(PR 4, 사이트 표시 PR 7) | `linegen.event_frame`(순서), `script_text`(앞 초안 넣기), `collab/site.py` `cell_view` | F159 |
| FS-MCX-17 | 선배·조교 고려는 생성한다(`relationRead`): 블록 3에 그 히로인의 관계 종류(`peer`·`senior`·`ta`)·달·단계 범위를 데이터로만 넣고, 그녀의 줄을 쓰는 같은 히로인 × 사건 호출이 「이 사건에서 그녀가 플레이어 앞에 어떻게 서 있나」를 `relationRead` 한 줄로 낸 뒤 줄로 표현한다. 실행과 함께 저장(`agent_run.relation_read`), 사이트가 줄 옆에 보이고, 검토·읽기가 본다. 결정적 검사: 비어 있지 않음·한 줄·점수·숫자·유형 글자 없음. 한 칸 다시 쓰기는 같은 값을 입력으로 받는다. 고정 표 글이 아니고 내보내지 않는다 **PR 4**: 결정적 검사(비어 있지 않음, 한 줄, 160자 이하, 숫자·점수 말·유형 글자 없음, 어기면 L101로 그 호출 실패). **PR 7**: `gate export`가 열이 생기면 그 실행의 `relation_read`를 항목에 담고, 사이트가 후보 줄 위에 「그녀의 자리 (이 사건)」로 보인다(고치지 않음) | 부분(PR 4: 생성·저장·검사. 사이트 표시 PR 7. 관문 PR 5) | 출력 판 5 `relationRead`, `agent_run.relation_read`(열기만 하면 생김), `linegen.check_relation_read`, `collab/site.py` `cell_view` | F151 |
| FS-MCX-18 | 계산기가 카드의 읽기 전용 칸을 낸다(PR 2): `eventsys reach`가 한 히로인이 한 사건 안에서 닿는 값을 모두 센다(비트마다 켜져 들어올 수 있는 감정, 사건 끝의 결론·끝 감정; `ranges.beat_deltas`와 같은 넓힘: 모든 선택지·다른 히로인 등장 조합·흐름 자리·기억 켬/끔·미정 입력 양끝·입구 호감 양끝). `ranges`의 입구 행에 `carry_in`(앞 공통 사건, 거기 있었는지, 닿는 결론·끝 감정; 첫 사건·첫 만남은 비어 있음)이 붙는다(입력 해시·`calc_version`·CSV 그대로, 패킷은 이 칸을 읽지 않음). `count`가 반응 칸을 축별로 낸다(기본 + `given` + `stage` + 둘 다; `given`은 감정만 닿게 하는 값, 칸마다 최대 1) | 구현됨(PR 2) | `db/tools/eventsys/reach.py` `event_reach`·`option_facts`·`cells`·`axis_counts`·`carry_in`, `ranges.add_carry_in`, `count.axis_cells` | F150, F158, 설계서 9.3 |

### 동작 흐름
1. 뼈대(사건 표·계산기 템플릿)와 물려받는 맥락(`carryIn`) → 사건 카드(모델) → 사건 본문 계획(서술·선택지 글·발화 계획) → 선택지 카드(모델, `leadIn`) → 카드 검사 → 사람 승인(협업 사이트) → `card promote`가 시드 `event_card`·`option_card`에 쓴다.
2. `context` 노드가 줄 맥락 블록을 조립하고 `contextHash`를 고정한다.
3. 히로인마다 사건 전체를 한 번 부른다(한 사건 안은 자리 순서대로, 뒤 히로인은 앞 히로인의 줄을 대본으로) → 칸마다 `checks`(그대로) → 검토 v4 · 읽기 v8(같은 해시) → `export` → 사이트 → `collab pull` → 승격 → 시드 → 내보내기.
4. 런타임은 반응 노드의 `variants`에서 지금 상태(단계, 실제 준 점수)에 맞는 줄을 고른다.
설계도 그래프: [model-context](../design-book/parts/model-context.md) 「한눈에」·「감정 이동과 변형 키」.

### 경계와 예외
- 카드는 점수도 감정도 정하지 않는다. 카드의 감정이 규칙의 꼬리표와 다르면(C012) 승인되지 않는다(v1 초안은 편함/부담이 `ruleDelta`와 어긋나면).
- `fit`이 ok가 아닌 선택지, 승인되지 않은 카드, 다른 `contextHash`는 그래프를 멈춘다(`GraphHold`, `CONTEXT_MISMATCH`). 다른 `scriptHash`는 멈추지 않고 표시만 한다.
- `carryIn`의 지난 결론·끝 감정은 닿는 값의 집합이다. 카드의 상태·바람은 닿는 값 모두에 맞아야 하고, 특정 결과에만 맞는 말은 조건 붙은 한마디의 몫이다(F16).
- 카드 표는 내보내지 않는다: `year.json`·판 5 파일·세이브 계약·내보내기 바이트가 그대로다.
- 변형 줄은 같은 노드 안의 글(T)이라 세이브 커서와 구조 지문이 그대로다. 런타임 상태의 켜진 감정·`given`은 세이브 판 7에 더하기만 하고, 옛 세이브는 기본 줄을 고른다.
- 다시 그리기·불러오기·회상은 기록된 `before`·`given`·`tiersBefore`로 같은 변형을 고른다(표시는 보상이 아님).

### 확인한 것
- 문서와 설계도 장만 썼다. 모델 호출·코드·시드·게임 실행은 안 함.
- `python3 -m db.tools.modelctx check`(마스터 플랜·결정 색인을 고친 뒤 색인 다시 만듦)와 `python3 -m db.tools.verify` 결과는 PR 본문 「확인」에 있다.
- PR 4(줄 맥락 v10, 2026-11-30): `db/tests/test_line_context.py`(가짜 모델 길: 빈칸만·보류·기억 선택지·단계와 given 변형·첫 만남, 히로인 순서와 앞 초안이 든 대본, 블록과 해시, 단계 칸의 말단 하나, 칸 행과 `relation_read`, 캐시, A/B 묶음, `relationRead` 검사), `test_scriptgen`(옮겨 온 v9 그리기). 실제 A/B(시험 승인한 카드 사본)는 PR 본문과 [포트폴리오](../portfolio/2026-11-30-frame-generation.md).
- PR 5(같은 맥락의 관문, 2026-11-30): `db/tests/test_gate_context.py`(가짜 모델 길: 히로인 × 사건마다 검토 1회와 검토 프롬프트의 블록이 생성과 같음, 검토·읽기 행의 해시가 생성 해시와 같음, 맥락이 바뀌면 `CONTEXT_MISMATCH`로 부르지 않음, 앞 히로인 줄을 고치면 「대본 바뀜」이지만 검토는 함, 읽기 두 단위와 현재 읽기, 답 검사, 옛 대기열의 해시 채우기). 실제 검토·읽기 A/B는 [포트폴리오](../portfolio/2026-11-30-gate-context.md).
- PR 8(한마디, 2026-11-30): `db/tests/test_aside.py`(가짜 모델 길: 한마디 목록과 말투 판, 블록과 해시, 히로인 1회 호출과 후보 행, 말투 검사 맥락, 캐시, 같은 검토 · 읽기 길과 같은 해시, 페르소나가 바뀌면 `CONTEXT_MISMATCH`, 답 검사, 대기열 항목). 실제 실행은 [포트폴리오](../portfolio/2026-11-30-frame-aside.md).
- PR 3(카드 단계, 2026-11-30): `db/tests/test_card_stage.py`(가짜 모델 길로 두 사건 나란히, 입력 해시 캐시, 답 검사 실패 뒤 다시 부르기, 7월 b3 b 보류와 검토 보류, 7월 b2 `leadIn`에 새얀의 사진 차례, 새 차례·서술, 줄 그래프 카드 멈춤과 승인 뒤 보류 선택지 빼기). 실제 실행(grok-4.6 xhigh)은 PR 본문과 설계도 장 [card-stage](../design-book/parts/card-stage.md).
- PR 9(DB-09 닫기, 2026-11-30): `db/tests/test_retire_play_mirror.py` 4건(마이그레이션 018 거절·실제 시드 내리기·올리기와 내보내기 해시, 스키마에 거울 표·뷰 없음, 코드에서 그 이름을 부르는 곳 없음), `yeardb check`, `migrate --check`(판 19), `db.tools.verify`
- PR 6(변형과 본문 줄을 게임까지, 2026-11-30): `db/tests/test_generation_frame_game.py` 21건(마이그레이션 017 내리기·올리기와 내보내기 해시, 반응 줄 표시, `emotionShift` = 점수표 행, 시험 변형 줄 → 키 줄 → 접힌 `variants`, 승격된 변형의 말투 판·출처, 거절 5가지, 첫 만남 단계 거절, 히로인 한 명당 반응 줄 하나, 세 히로인 반응, `reactionSpeakers`는 반응 줄이 있을 때만, F168·F169, 단계 비트 둘, DB-10 4건, 승격 슬롯 4건), 런타임 `tests/phase9/test_variant_lines.py` 9건(실제 7월 경로에서 켜진 설렘이 −5를 0으로, 내보낸 찾기 표 = `rules.score` 1만여 경우, 가장 구체적인 키, 다시 그리기·불러오기 같은 줄, 잘못된 키 거절, 반응 노드·`present` 가림, 세이브 6 → 7, 변형·감정 이동 부분은 `additive_compatible`·EV35는 검토된 이전 줄). Ren'Py 8.5.3 lint 통과, 걷기 한 번(7월 b1~b4 a, b5 b: 새얀 `given=0`·루아 `stage=20` 시험 변형 줄이 이야기 화면에 나옴, 시험 줄은 메모리에만). 계산기 R1~R13 결과 JSON이 PR 2 기준과 바이트까지 같다
- PR 2(저장 기초 + 결정적 검사, 2026-11-30): `db/tests/test_generation_frame_storage.py`(마이그레이션 016 내리기·올리기·되돌림과 내보내기 해시, 카드가 찬 시드의 내보내기 파일 전부와 세이브 지문(`fingerprints`·`rules_fingerprint`)이 바이트까지 같음, 시드 카드 검사 C003·C005·C011, 계약 검사, `impact` production-only, agent DB 판 3 → 4 다시 만들기의 행·ID·외래 키·백업, 새 칸 CHECK, 옛 쓰기 길, 변형 키, 카드 결정·승격·멈춤 복구·시드 권한, 계산기 `carry_in`·축별 칸 수), 기존 시험의 판 고정을 `store.SCHEMA_VERSION`·`fx.MIGRATION_STEPS`로 바꿈, `python3 -m db.tools.verify` 23단계 PASS. 실제 `agent.db`의 사본에서 판 4 다시 만들기를 돌려 259행·모든 표 행 수·외래 키가 그대로임을 봤다(실제 대기열은 열지 않음). 모델 호출 없음.
| FS-MCX-18 | F177 낱말 고르기: 모델 맥락 원본 `word-choice`(그룹 `rules.wording`, `modelctx.rule`)를 카드 호출 네 개(사건 카드 v2 · 본문 계획 v2 · 선택지 카드 v3 · 카드 검토 v4, 묶음에 sha256 고정)와 대사 v11(블록 1, contextHash) · 검토 v7(블록 1)이 `wordChoice`로 받는다. 편집 규칙 E6은 이 원본을 가리키고, 그 규칙을 읽는 옛 읽기(v3 · v4)도 같은 그룹을 받는다. `heroine_reaction.v10` 줄은 v6 검토가 계속 유효하다 | 구현됨 | `db/tools/modelctx.py`, `agentq/cardgen.py` · `linegen.py` · `gatectx.py` · `gate.py` | F177 |
| FS-MCX-19 | F178 감정 스위치: 시드 `emotion.enabled`(마이그레이션 020, 시드 판 21). `rules.enabled_emotions`가 켜진 감정을 내고, `rules.score`는 꺼진 감정 태그를 none으로, `score_table.shift_rows`는 켜진 감정만 들어오는 감정으로, `emotion_review.allowed` · `cardgen.emotion_definitions` · 한마디 감정 칸은 켜진 감정만 쓴다. 지금 켬: `hurt` · `flutter` | 구현됨 | `eventsys/rules.py` · `score_table.py`, `agentq/emotion_review.py` · `cardgen.py` · `asidegen.py` | F178 |
