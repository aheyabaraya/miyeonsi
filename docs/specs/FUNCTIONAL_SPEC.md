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
| schema 4, 콘텐츠·규칙·배역·buildID, `contractFingerprint`가 다르면 거절. 슬롯 원본은 유지. schema3와 루아 옛 schema는 옮기지 않음 | 구현됨 | `main` | `p2_core.VERSIONS`, `validate_state`, `script.rpy` `load_native` |
| 수동 6, 자동 3(`auto-night`, `auto-ending`, `auto-lua-complete`), 퀵 4. 자동 칸은 저장 버튼 대상이 아님 | 부분 | `main`. 칸은 있고 저장 정책 승인은 없다 | `reading_ux.rpy` `reading_save_slots`. 결정 ID D06 |
| 불러오기 실패 시 복구 슬롯 | 구현됨 | `main` | `script.rpy` `recover_failed_load` |
| 껍데기 칸 `shell-saeyan-1`은 연간 칸과 분리 | 구현됨 | 칸 이름은 PR #4부터. 51칸 목록과 재개 조건의 현재 코드는 `e9dff13`과 `000d25f` | `shell_frame.SHELL_SLOT`, `year_save_resumes_year` |
| 데모 저장을 완성판이 이어 받음 | 미구현 | 결정이 열려 있다 | [DECISIONS.md](../DECISIONS.md) 「아직 정하지 않은 사항」 |

버전 문자열은 `0.6.1-private-development`, 저장 폴더는 `MiyeonsiSaeyanYear-050-private-development`다 (`options.rpy`). `buildID`는 `miyeonsi-annual-0.5.0-private`다 (`p2_core.VERSIONS`). 앱 버전 문자열과 카탈로그 buildID는 다른 축이다.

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

## 2026-11-25 · Authoring DB round trip (design candidate, branch `claude/db-schema-design-43edee`)

A thin SQLite authoring DB now sits beside the existing generator. `db/seed/*.jsonl` (one file per table) is imported once from the current `game/data/year.json`; `db/tools/yeardb.py check` rebuilds an in-memory DB from `db/schema.sql` + seed, runs FK/CHECK and rule views, runs `p2_core.compile_catalog`, exports `year.json` and requires a byte-identical match. `scripts/local_verify.sh` runs this check right after `compile_year.py --check`.

Player-visible behaviour, game code, `year.json`, save schema (`schemaVersion` 4) and `annual-bundle.json` are unchanged. The game never opens SQLite (the Ren'Py 8.5.3 SDK Python has no `sqlite3`). Rule gate: affection choices must have exactly 3 options; the 9 existing violations are listed in `db/pending_rule_exceptions.json` and any new violation fails export. **Status:** local run on 2026-11-25 — byte-identical export, `local_verify.sh` default mode passed; Ren'Py lint/launch not run. Schema details: [db/README.md](../../db/README.md).

## 2026-11-25 · Authoring DB change management (branch `claude/db-change-grok-impl`)

Seed format moves from 1 (no `seed_meta.jsonl`) to 5 through `db/tools/migrate.py` and `db/migrations/001`–`004`. After migrate, `yeardb.py check` must still reproduce `game/data/year.json` and every actor JSON (`saeyan_actor.json`, `lua_actor.json`, `actors.json`) byte-for-byte. Tokens such as `{cast:cast.01|은}` live in seed display fields and resolve to Hangul at phase-1 export. Cast names and the current member come from `member_name` / `cast_member_assignment`; identity portraits M01–M16 are imported as highlight-storage assets without `cast_asset` wiring. `yeardb.py impact` lists seed rows that reference an ID. `agentq.py review stale` and `review revert` land on the ingest queue; the final affection score remains the rule-table delta. `yeardb.py import` is retired. Tool floor: Python 3.12+, SQLite 3.45+.

Player-visible behaviour, runtime code under `renpy/**`, and `pending_rule_exceptions.json` are unchanged by this implementation. Seed JSONL in `db/seed/` stays at format 1 until the reviewer runs `migrate.py` and commits the result. **Status:** code and tests 1–13 added in this worktree; migrate and the test suite were not executed in this session (no shell). Spec: [db/CHANGE_MGMT_SPEC.md](../../db/CHANGE_MGMT_SPEC.md).

## 2026-11-25 · Authoring DB F16/F17 content tables (branch `claude/db-f16-grok-impl`)

Seed format moves from 5 to 10 through `db/migrations/005`–`009` (the full chain from frozen v1 is 1→10). Every legacy event gets beat `<event_id>.b0`. A choice lives on a beat. `choice_option.appeal` holds the MBTI pole. Seven emotion IDs, one outcome-threshold row, one dropout-rule row, empty ladder/checkpoint/stage-meaning tables, and `runtime_ready=0` progression flags are added. Phase-1 export still reproduces `year.json` and the three actor JSON files byte-for-byte; not-ready flags stay out of `relationshipFlags`. `yeardb.py export-csv` writes four Korean CSV files plus README. The agent queue is schema version 2 (`heroine_reaction.v2`, outputSchemaVersion 2, five-coordinate candidate slots, `review edit-tag`). The approved affection score remains the rule-table delta.

Player-visible behaviour, runtime code under `renpy/**`, and `pending_rule_exceptions.json` are unchanged. The live seed in `db/seed/` is still format 5 until the reviewer runs `migrate.py` and commits the result. **Status:** code and tests added in this worktree; migrate and the test suite were not executed in this session (no shell). Spec: [db/F16_SCHEMA_SPEC.md](../../db/F16_SCHEMA_SPEC.md).

## 2026-11-25 · Authoring DB F23 trap tables (branch `claude/db-f23-grok-impl`)

Seed format moves from 10 to 11 through `db/migrations/010_type_trap.py` (the full chain from frozen v1 is 1→11). Migration 010 reads the read-only mbti-criteria snapshots in `db/imports/mbti-registry/` and seeds `registry_import`, `situation_tag` (21), `option_intent` (63), and `type_trap` (44). `choice_option.intent_id` is added after `appeal` as NULL. `template_beat.situation_tag_id` becomes an FK. The trap value is a table lookup; `yeardb.trap_value` returns `(delta, trap_id)` or `None`. Export checks F169–F172 run after F160–F168. `yeardb.py export-csv` adds `함정.csv` after `감정.csv`. `yeardb.py sync-registry --dir PATH [--check] [--source-commit COMMIT]` replaces the four registry tables. Phase-1 export still reproduces `year.json` and the three actor JSON files byte-for-byte. Real `choice_option.intent_id` values are left NULL until event-system authors trap beats.

Player-visible behaviour, runtime code under `renpy/**`, and `pending_rule_exceptions.json` are unchanged. The live seed in `db/seed/` is format 10 until the reviewer runs `migrate.py` and commits the result. **Status:** code and tests added in this worktree; migrate and the test suite were not executed in this session (no shell). Spec: [db/F23_TRAP_SPEC.md](../../db/F23_TRAP_SPEC.md).

## 2026-11-25 · Authoring DB F20 speech-tier variants (branch `claude/db-f20-grok-impl`)

Seed format moves from 11 to 12 through `db/migrations/011_line_variant.py` (the full chain from frozen v1 is 1→12). `line_variant` stores extra wording for `polite`/`casual` on an `event_line`, `stage_tail_line`, or `emotion_shift_line`. `base_tier` on those line tables is NULL for legacy rows. `cast.relation` is added empty. `event_line.emotion_tag` is an FK to `emotion`. `emotion.allowed_deltas` is a JSON list ⊆ [-5,0,5] for the seven published tags. Variants are never exported to `year.json`. Build checks V003 then V001 then V002. Packet schema stays 1 and adds `month`, `relation`, `speechTiers`, and `affectionStage` from the event-system range line (`speech_tiers`, `event_month`). Output schema 3 replaces `line` with a `lines` object. `agent.db` user_version 3 stores `lines_json` / `edited_lines_json`. Prompt `heroine_reaction.v3`. `review edit ID --tier polite|casual --text TEXT` re-runs `check_variants`. Template events (`choice.choice_family=='personality'`) write no effect row. The approved affection score remains the rule-table delta.

Player-visible behaviour, runtime code under `renpy/**`, and `pending_rule_exceptions.json` are unchanged. The live seed in `db/seed/` is format 11 until the reviewer runs `migrate.py` and commits the result. **Status:** code and tests added in this worktree; migrate and the test suite were not executed in this session (no shell). Spec: [db/F20_VARIANT_SPEC.md](../../db/F20_VARIANT_SPEC.md).
