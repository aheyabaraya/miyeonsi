# 요구 추적

Domain: runtime
Type: spec
Status: supporting
Audience: internal
Last reviewed: 2026-11-22
Code baseline: `shell/saeyan-playable-demo` `000d25f1957ae335edec49a3d6f30973381cba17`

이 표의 FR, NFR 번호는 이 파일 안의 추적 번호다. 규칙 정본 ID는 [DECISIONS.md](../DECISIONS.md)의 D01, ADAPT-TIME 같은 기존 ID다. 새 규칙을 여기서 승인하지 않는다. 기능이 코드에 있는지는 [FUNCTIONAL_SPEC.md](FUNCTIONAL_SPEC.md)와 같고, 만족은 그 코드를 요구에 대응시킨 결과다.

상태 단어는 **충족**, **부분**, **미충족**이다. 타이틀 입구·껍데기·글꼴의 출처 커밋은 `000d25f`다. 연간 reducer는 그 이전 `main` `03c84c0`과 같다. 2026-11-22에 그 main(PR #7 포함)을 이 트리에 병합했다. 게임 파일을 그 병합에서 고르지 않았다.

PR #7이 이 경로를 규칙에 적었고 `140ce52`로 main에 들어왔다. 규칙 문장 자체는 그 PR의 다섯 파일이 가진다. 이 파일은 그 문장을 복사하지 않는다.

## 기능 요구

| ID | 요구 | 출처 | 대응 코드 | 상태 |
|---|---|---|---|---|
| FR-01 | 약 1년의 대학 생활과 나인기 줄기를 한 카탈로그로 진행한다 | [DECISIONS.md](../DECISIONS.md) 「원본에서 가져온 규칙」. 원고 [01_STORY_ARC.md](../../renpy/phase3-saeyan-year/docs/01_STORY_ARC.md) | `year.json` 14날짜, 사건 51. `p2_core.execute` | 부분. 동작은 `main`에 있다. 날짜는 ADAPT-TIME으로 열려 있다 |
| FR-02 | 호감은 0에서 100, 선택 변화는 +5, 0, -5 | 같은 절. 기획 인덱스 [10-design-proposal-index.md](../internal/10-design-proposal-index.md) | `p2_core.apply_effect`, `affectionDeltas` | 충족. `main` |
| FR-03 | 초기 호감은 플레이어 MBTI 행, 상대 MBTI 열의 256칸 | D「궁합표 축과 256칸」. `approved-rules.json` | `narrative_rules.affinity`. 로더가 `approved.mbti.<유형>`을 만든다 | 충족. `main`. 셀을 새 창작 수치로 다시 승인한 기록은 결정 문서가 범위 밖이라고 적는다 |
| FR-04 | 10월 후보는 호감 80 이상. 한 명을 고른 뒤에 루트가 잠긴다 | D01. 경계는 시험 사건 다음 | `query_route_candidates`, `lock_route`. 경계 ID `p3.boundary.exam.completed` | 충족. `main`. 실행 루트는 `route.01` 하나 |
| FR-05 | 엔딩은 해피, 히든, 배드 순의 `approved-narrow-B` | D02, D03 | `resolve_ending` | 충족. `main`. 정식 완료 플래그는 0 |
| FR-06 | 정체 공개는 필수 단서와 현재 관찰이 있을 때만 | ADAPT-D07. D07은 열려 있다 | `apply_effect`의 `identity_revealed` 검사. 단서 `clue.ledger`, `clue.recording`, `clue.current_comparison` | 부분. 코드는 `main`에 있고 뜻풀이 승인은 없다 |
| FR-07 | 나인기 유대는 허용 변화량만 적용한다 | ADAPT-BOND. D09는 열려 있다 | `bondDeltas` `-10,-5,0,5,10` | 부분. `main` |
| FR-08 | 선택은 화면이 ID를 보내고 중앙 명령이 효과·커서·영수증을 함께 확정한다. 같은 입력의 재전송은 보상을 더하지 않는다 | [DESIGN.md](../DESIGN.md) 11절은 설계 제안. 구현 계약은 [CAPABILITIES_AND_SAVES.md](../../renpy/phase3-year-runtime/docs/CAPABILITIES_AND_SAVES.md) | `commit_captured`, `execute`의 `AlreadyApplied` | 충족. `main` |
| FR-17 | 연간 Q2 선택과 점수는 Q1 선택에 따라 갈린다. 호감은 -5, 0, +5만 | [세 질문 플레이 계획](../plans/2026-11-22-year-three-question-playable.md) §6 | `year.json` `p3.saeyan.project` `requires.choiceMade`. `tests/shell/test_shell_frame.py` `Q1Q2MatrixTests` | 충족. 합법 쌍 9. 자리표시 질문은 연간에 없다 |
| FR-09 | 받은 사람은 타이틀의 새얀 1년으로 연간 51사건을 연다. 자리표시 51문항은 그 이야기가 아니다 | [2026-11-22 데모 계획](../plans/2026-11-22-saeyan-playable-demo.md). PR #6 본문 | `screens.rpy` `start_game`. 껍데기는 `developer_access` → `shell_entry` | 충족. 타이틀 입구는 `000d25f`. 연간 런타임은 그 이전 main과 같다 |
| FR-10 | 자리표시 목록은 질문 하나, 답 세 개, 점수는 데이터 칸. 길이는 파일의 행 수 | [SHELL_FRAME.md](../../renpy/phase3-year-runtime/docs/SHELL_FRAME.md). PR #5 | `saeyan-shell-table.json`, `shell_frame.load_score_table` | 부분. 출처 `e9dff13`. 개발 검수 문 뒤에 있다 |
| FR-11 | 껍데기 저장 칸은 `shell-saeyan-1`이고 연간 칸과 섞지 않는다 | SHELL_FRAME, D06은 정책이 열려 있다 | `shell_frame.year_save_resumes_year` | 부분. 분리 코드는 이 브랜치. 승인된 저장 정책은 아니다 |
| FR-12 | 루아 4사건은 개발 슬라이스이고 연간 본편으로 새지 않는다 | [LUA_SLICE.md](../../renpy/phase3-year-runtime/docs/phase7/LUA_SLICE.md). D08은 첫 히로인 승인이 없다 | `lua_loader.py`, `narrative_slice.py` `slice_complete` | 부분. `main`. 기본 경로는 새얀 |
| FR-13 | 회상은 당시 기록을 읽고 현재 회차의 호감·단서·날짜를 바꾸지 않는다 | phase7 구조의 회상 절. CAPABILITIES 저장 경계 | `get_ending_replay`, `label replay_ending` | 충족. `main` |
| FR-14 | 16명 방 허브, 퀘스트, 인벤토리 | 기획서 16–17쪽. 데모 계획이 이번 빌드에서 빼 둠 | 해당 화면 없음 | 미충족 |
| FR-15 | 정식 엔딩과 생산 활성화 | `manifest.officialEndingsComplete`, `productionActivated` | 컴파일이 0과 false를 요구 | 미충족. 개발 엔딩 판정은 FR-05 |
| FR-16 | 두 번째 히로인의 연간 | D08, 데모 계획의 하지 말 것 | 루아 슬라이스만 있다 | 미충족 |

## 비기능 요구

| ID | 요구 | 출처 | 대응 | 상태 |
|---|---|---|---|---|
| NFR-01 | 로컬 싱글플레이와 로컬 저장. 운영 서버를 두지 않는다 | [DECISIONS.md](../DECISIONS.md) P01은 권장안 | Ren'Py 로컬 슬롯. 서버 코드 없음 | 충족. 권장안이며 별도 승인 문장은 P01 상태 칸을 본다 |
| NFR-02 | 조건은 상태를 쓰지 않고, 효과만 중앙에서 쓴다 | 저장소 `AGENTS.md` 공통 설계. 구현은 `evaluate`와 `apply_effect`의 분리 | `p2_core.py` | 충족. `main` |
| NFR-03 | 화면 파일은 호감 숫자를 더하지 않는다 | 데모 계획 3번. `tests/shell/test_shell_frame.py`의 수신 화면 검사 | `screens.rpy`에 `apply_effect` 호출이 없게 테스트가 확인 | 충족. 이 브랜치 테스트 8건 OK |
| NFR-04 | 다른 fingerprint, 다른 배역, 손상 snapshot은 거절하고 슬롯을 지우지 않는다 | CAPABILITIES 저장 경계. phase7 저장 호환 | `validate_state`, `load_native` | 충족. `main`. 자동 마이그레이션은 없다 |
| NFR-05 | 앱에 비밀·실계정·실결제를 넣지 않는다 | `AGENTS.md` | 이 트리의 게임 설정은 버전 문자열과 로컬 저장 폴더 | 충족으로 볼 코드 경로는 `options.rpy`. 키 파일 검색을 출시 검수로 세지는 않는다 |
| NFR-06 | 한글 대사와 조작 글꼴 | 데모 계획. SIL OFL 1.1 | `game/fonts/GowunBatang-Regular.ttf`, `GowunDodum-Regular.ttf` | 충족. 글꼴 파일의 출처는 `000d25f` |
| NFR-07 | 빌드는 테스트·세이브·`content.json`을 패키지에서 뺀다 | `options.rpy` `build.classify` | 같은 파일 | 충족. 묶음 실행은 이 문서 작업에서 하지 않음 |
| NFR-08 | Ren'Py 8.5.3 PC. SDK는 저장소 밖. 묶음 스크립트의 Python 선행 검사는 phase3 두 파일 | [ADR-0001](../adr/0001-renpy-pc-demo.md). README 실행 절. `scripts/build_pc.sh` | `compile_year.py` 다음 `test_presentation.py`, `test_year_paths.py`, 그다음 lint와 distribute. phase5·phase7·shell은 이 스크립트에 없음 | 부분. 스크립트는 `main`에 있다. 이 환경에서 SDK를 실행하지 않음 |
| NFR-09 | Steam 출시와 공개 배포 | U01. `approved-rules.json` `notApproved`에 `publicRelease`, `SteamRelease` | 출시 파이프라인 없음 | 미충족. 목표로 남아 있고 이 브랜치의 일이 아니다 |
| NFR-10 | 저장 정책, 데모 저장의 완성판 승계, 첫 배포 OS | D06과 「아직 정하지 않은 사항」 | 칸 구성만 있다 | 미충족 |
| NFR-11 | Python 검사로 회귀를 본다. 그 검사를 실기 플레이와 같은 증거로 세지 않는다 | phase7 문서의 검증 한계. 기능 상태의 재실행 표 | `renpy/phase3-year-runtime/tests/` | 부분. 2026-11-22 재실행은 기능 상태에 있다. 해시 고정 2건 실패 |

## 빈칸

결정이 열린 항목은 [DECISIONS.md](../DECISIONS.md) 2026-10-20 표와 [결정 대기열](../plans/2026-10-20-min-decision-queue.md)이 정본이다. 여기 다시 승인하지 않는다.

- ADAPT-TIME, D04, D05. 달력 14날짜와 예산 2는 코드에 있다.
- ADAPT-D07, D07. 단서 조건은 코드에 있고 뜻풀이는 각색이다.
- ADAPT-BOND, D09. 허용 변화량은 코드에 있다.
- D06 저장 정책. D08 첫 히로인. D10 우클릭과 화면 선택. 현재 코드는 선택을 화면에 바로 둔다 (`route_choice`).
- cast.14–16 미배정. 연간 `year.json`에는 없다. `content.json`은 로더가 읽지 않는다.
- 제목 `캠퍼스로망`과 `두근두근 새내기`를 하나로 정한 기록은 없다. 창 이름은 `options.rpy`의 `두근두근 새내기 · Phase8 개발 후보`다.
- 나인기 눈 색, 연령 등급, 자산 상업 권리.
- 껍데기 답의 나인기 유대 칸. `shell_frame.py`가 거절한다.
- 공개 배포와 Steam. 2026-11-22 병합 지시는 PR #5·#6·#7·#8에 한정된다. 기록은 [결정 로그](../decisions/DECISION_LOG.md)의 같은 날짜 병합 절이다.

## 대응해서 읽기

기능 상태의 「구현됨」이 요구의 「충족」과 항상 같지는 않다. 10월 80 이상은 코드가 구현돼 있고 D01도 충족이다. 14날짜 달력은 코드가 구현돼 있고 요구 FR-01은 부분이다. 정식 엔딩은 개발 판정이 구현돼 있고 FR-15는 미충족이다.

## PR #10 authoring-source reconciliation

FR-17's Q2/Q3 implementation is now backed by a versioned authored overlay under `phase3-saeyan-year/data/saeyan-year-v2-overlay.json`. The old source is intentionally immutable. Build order: compile year → compile annual bundle → tests → Ren'Py lint → package. A successful source-level generator check does not count as a manual full playthrough.

## PR #11 regression trace

FR-01, FR-04, FR-05 and FR-17 gain `tests/phase3/test_annual_continuity.py` coverage: 51 registered annual events, 14 days, 101 option IDs, Q1/Q2 9 conditional combinations with actual reducer commands, Q3 memory lines, and 4 legal ending categories. NFR-08 includes this new suite and phase7 all-event/player-profile tests in the packaging preflight. Execution is PENDING; code presence is not proof of a passing test.

## PR #12 PC-first visual-novel UI requirements

UI-12A: Visual theme consistent across title, setup, dialogue, choice, pause, and ending while keeping existing 1600×900 PC layout. UI-12B: preserve `say` window/what/who IDs, past-choice enabled/disabled logic, keyboard debounce, save/load behavior and approved MBTI setup. UI-12C: developer diagnostic entry hidden when `config.developer` is off, and end-policy numerical formulas not exposed in normal result screen. UI-12D: retain full gameplay reducer IDs, rules, story data, and persisted save structures. Acceptance requires static contract tests, Ren'Py lint and manual on-screen review; the latter two are pending and may require adjustments before merge. This is a PC/Steam direction, not an HTML5 deployment.

## PR12 QA handoff trace · 2026-11-23

NFR-08/UI-12A–D: `scripts/local_verify.sh` is the local reproducibility entrypoint. It checks compiler and annual bundle without rewriting artifacts; then phase3/7 annual, presentation, MBTI and PR12 UI contracts. A separate `--lint` and `--launch` path covers native QA after the user supplies an external SDK. Actual native screenshot/keyboard/save evidence is still **NOT_RUN** from this connector session. Detailed test IDs UI-01–UI-10 are in `docs/handoff/2026-11-23-pr12-local-handoff.md`.

## 2026-11-25 · Authoring DB requirements (design candidate)

- DB-01: Content parent-child relations (member → cast → route → event → beat → line/choice → option → effect/condition, calendar, boundary, ending, MBTI affinity, expression stage) are enforced by FK in `db/schema.sql`.
- DB-02: Planning-doc rules enforced by CHECK: affection 0–100, affection delta +5/0/−5, bond delta −10…+10 step 5, expression stages 0/20/40/60/80, affinity values 0/10/20/30/40, one role MBTI per cast.
- DB-03: Affection choices have exactly 3 options (export gate view `v_check_affection_choice_three`, still event-level). Newly authored beats with a choice must also have 3 options (export gate F161). Legacy `*.b0` beats and the nine IDs in `db/pending_rule_exceptions.json` stay excepted. The exception list must shrink as fixes land.
- DB-04: `yeardb.py check` reproduces `game/data/year.json` and every generated actor JSON (`game/data/*_actor.json`, `actors.json`) byte-for-byte from seed; it is part of `scripts/local_verify.sh`. After each migration 005–011 the same four files stay byte-identical (K1). Variants are not exported in this change.
- DB-05: No runtime SQLite, no save-structure change; RunState stays a dict in the Ren'Py save. Part B tables are a shape contract for QA only.
- DB-06: Seed shape changes only through `db/tools/migrate.py`. Format 1 (missing `seed_meta.jsonl`) migrates 1→12 via `db/migrations/001`–`011`. A failed migrate restores original seed bytes. `catalog_meta.schema_version` stays the game save schema (4). The live repository seed is still format 11 until the reviewer runs migrate 011.
- DB-07: Display names resolve from `cast_name_override` else the current approved member's `member_name`. Seed display fields store `{cast:<id>[.kind][|particle]}`; phase-1 export writes resolved text. Unexpanded `{slot:` in seed fails T002; leftover `{slot:` or `{cast:` in exported files fails T003.
- DB-08: Member-owned art lives in `asset` / `asset_revision` / `cast_asset` / `actor_layout`. Used assets on `--channel release` must be `cleared_for_release`. Identity portraits stay in `highlight_storage` and must not appear in exported `cast_asset` in this change. Casts with any emotion-use asset get A105 (5×7 grid fill) and skip A102.
- DB-09: Retired IDs in `retired_id` cannot be reused as live PKs. Ending event IDs cannot be retired.
- DB-10: `yeardb.py impact ID` lists referencing seed rows. `agentq.py review stale` / `review revert` operate on the ingest queue. The approved affection score is always the rule-table delta; there is no template-event approval branch until event-system supplies a marker.
- DB-11: Authoring tools require Python ≥ 3.12 and SQLite ≥ 3.45.
- DB-12: `yeardb.py export-csv` writes five Founder-readable Korean CSV files plus README (감정, 함정, 단계, 점검, 사건 목록). Empty new tables stay empty. Beat titles, stage-meaning notes, ladder rungs, and checkpoint rows are not invented.
- DB-13: Agent queue schema version 3 uses prompt `heroine_reaction.v3` and outputSchemaVersion 3. Each reaction carries a `lines` object keyed by packet `speechTiers`. Candidates stay five-coordinate (event, beat, option, cast, stage). `review edit ID --tier polite|casual --text TEXT` replaces one tier and re-runs `check_variants`. `review edit-tag` writes emotion tags against the content `emotion` table. Packet stages, `speech_tiers`, and `event_month` come from `build/eventsys/stage_ranges.jsonl`. The approved affection score is always the rule-table delta, including any predefined `type_trap` table value.
- DB-14: Trap rows live in `type_trap` (MBTI × situation tag × option intent). The value is a table lookup, never a computed swap. `yeardb.py sync-registry` re-imports later mbti-criteria snapshots without editing `db/imports/mbti-registry/`. Export checks F169–F172 run after F160–F168. New relationship flags stay `runtime_ready=0` and stay out of `year.json`.
- DB-15: Speech-tier wording lives in `line_variant` plus `base_tier` on `event_line` / `stage_tail_line` / `emotion_shift_line`. `cast.relation` is NULL until EV38. `emotion.allowed_deltas` is the tag-status table. Missing range `speech_tiers`/`event_month` is P015. Voice-rules is called as `check_variants` with test stubs only.
