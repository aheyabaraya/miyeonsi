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
| FR-01 | 약 1년의 대학 생활과 나인기 줄기를 한 카탈로그로 진행한다 | [DECISIONS.md](../DECISIONS.md) 「원본에서 가져온 규칙」. 원고 [01_STORY_ARC.md](../../renpy/phase3-saeyan-year/docs/01_STORY_ARC.md) | 본편 `story.json` + `text.ko.json`(2026-11-26 판 5 전환, 사건 81). `p2_core.execute` | 부분. 동작은 `main`에 있다. 날짜는 ADAPT-TIME으로 열려 있다 |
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
| NFR-04 | 구조가 다르고 옮길 길이 없는 세이브, 다른 배역 MBTI, 손상 snapshot은 거절하고 슬롯을 지우지 않는다 | [런타임·세이브 계약](../design/runtime-save-contract/README.md) 4절 | `save_contract.prepare_load`, `validate_state`, `load_native` | 충족. `claude/runtime-contract-ee66ec`. 옮긴 세이브는 원본을 숨은 칸에 복사 |
| NFR-05 | 앱에 비밀·실계정·실결제를 넣지 않는다 | `AGENTS.md` | 이 트리의 게임 설정은 버전 문자열과 로컬 저장 폴더 | 충족으로 볼 코드 경로는 `options.rpy`. 키 파일 검색을 출시 검수로 세지는 않는다 |
| NFR-06 | 한글 대사와 조작 글꼴 | 데모 계획. SIL OFL 1.1 | `game/fonts/GowunBatang-Regular.ttf`, `GowunDodum-Regular.ttf` | 충족. 글꼴 파일의 출처는 `000d25f` |
| NFR-07 | 빌드는 테스트·세이브·`content.json`을 패키지에서 뺀다 | `options.rpy` `build.classify` | 같은 파일 | 충족. 묶음 실행은 이 문서 작업에서 하지 않음 |
| NFR-08 | Ren'Py 8.5.3 PC. SDK는 저장소 밖. 묶음 스크립트의 Python 선행 검사는 phase3 두 파일 | [ADR-0001](../adr/0001-renpy-pc-demo.md). README 실행 절. `scripts/build_pc.sh` | `compile_year.py` 다음 `test_presentation.py`, `test_year_paths.py`, 그다음 lint와 distribute. phase5·phase7·shell은 이 스크립트에 없음 | 부분. 스크립트는 `main`에 있다. 이 환경에서 SDK를 실행하지 않음 |
| NFR-09 | Steam 출시와 공개 배포 | U01. `approved-rules.json` `notApproved`에 `publicRelease`, `SteamRelease` | 출시 파이프라인 없음 | 미충족. 목표로 남아 있고 이 브랜치의 일이 아니다 |
| NFR-10 | 저장 정책, 데모 저장의 완성판 승계, 첫 배포 OS | D06과 「아직 정하지 않은 사항」 | 칸 구성과 세이브 호환 계약(NFR-12, 13)이 있다 | 부분. 칸 개수 정책(D06)과 첫 배포 OS는 열려 있다 |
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

## 말투 설계 · PR 4

| ID | 요구 | 출처 | 대응 | 상태 | 확인 방법 |
|---|---|---|---|---|---|
| FR-VOICE-01 | 히로인 말투는 배역 MBTI의 유형 문서에서만 정한다. 멤버 설정·기존 대사는 근거가 아니다 | F14 | FS-VOICE-01, FS-VOICE-11 | 충족(초안 3유형) | 유형 말투 문서의 [조사]/[초안] 표시 검토 |
| FR-VOICE-02 | 어미·높임·문장부호·이모티콘·길이·호칭·금지 표현을 한국어 문법 기준으로 검사한다 | F7·F11 | FS-VOICE-02 | 충족(초안 규칙) | 제작 단계 단위 시험 |
| FR-VOICE-03 | 히로인은 관계(선배·동기·조교)와 시간에 따라 해요체에서 반말로 넘어가고 되돌아가지 않는다 | 기획서 3쪽, F20·F22(확장) | FS-VOICE-03 | 충족(검사) | 전환 표 시험 |
| FR-VOICE-04 | 이야기는 한 갈래, 말투만 해요체·반말 변형(최대 2) | F20·F22 | FS-VOICE-03 | 충족(검사) | `VARIANT_*` 시험 |
| FR-VOICE-05 | 애교는 호감 80 이상 반말 대사의 선택 꾸밈이며 금지 자리만 검사한다 | F22(확장) | FS-VOICE-04 | 충족(검사) | `CUTE_FORBIDDEN` 시험 |
| FR-VOICE-06 | 감정 꼬리표와 호감 단계로 검사 기준을 덮어쓴다. 단계별 문장은 단계 비트에서만 | F15·F16·F21 | FS-VOICE-05, FS-VOICE-06 | 충족(검사) | 단계 목록 검사 시험 |
| FR-VOICE-07 | 감정 이동 한마디는 히로인 × 감정 × 이동 종류마다 한 줄, 짧고 다른 인물 이름·점수 말이 없다 | F19(EV34) | FS-VOICE-05 | 충족(검사, 줄 없음) | `SHIFT_*` 시험 |
| FR-VOICE-08 | 이름이 바뀌어도 말투 규칙과 판정이 그대로다 | 변경 관리 C2 | FS-VOICE-07 | 충족 | 이름 바꿔 같은 판정 시험 |
| FR-VOICE-09 | 플레이어 이름은 유형에 따라 주로 개인 사건에서 가끔 부른다 | V6(Founder) | FS-VOICE-01 `reference.playerName` | 부분(프로필 값만, 사건당 횟수 검사 없음) | 사건당 횟수 검사 |
| NFR-VOICE-01 | 검사기는 표준 라이브러리만 쓰고 결정적이다. 게임 배포물에 들어가지 않는다 | F3, README 6.1 | FS-VOICE-02 | 미충족(설계) | 의존성 목록 확인 |
| NFR-VOICE-02 | 프로필·말투 문서·검사기 판의 해시로 오래된 칸을 찾는다 | 변경 관리 R1 | FS-VOICE-09 | 미충족(설계) | 해시 바꿔 R1 목록 시험 |
| NFR-VOICE-03 | 대사가 바뀌면 그 음성 자산이 낡음으로 표시된다 | 변경 관리 C1 | FS-VOICE-10 | 미충족(설계) | 원문 해시 비교 시험 |

## 성격 연구 (PR 2)

| ID | 요구 | 출처 | 대응 | 상태 | 확인 방법 |
|---|---|---|---|---|---|
| FR-MBTI-01 | 선택지 3개, 히로인 MBTI에 따라 +5/0/−5 (기획서 15쪽 E/I 예시를 4축으로 넓힘) | 기획서 14·15쪽, F1 | FS-MBTI-01 | 충족(설계) | 03 문서 검토 |
| FR-MBTI-02 | 히로인의 성격·말투 근거는 배역 MBTI의 유형 문서 하나. 멤버 프로필을 쓰지 않는다 | F14 | FS-MBTI-02 | 충족 | 유형 문서에 멤버 프로필 내용 없음(검사) |
| FR-MBTI-03 | 감정은 반응 한 줄의 꼬리표, 허용 점수 안에서만. 감정 7 + 표시 전용 2 | 확장. F15·F16·F20 | FS-MBTI-03, FS-MBTI-06 | 충족(설계) | 꼬리표↔점수 검사 |
| FR-MBTI-04 | 서운함은 다음 선택 1번만, 다른 감정은 사건 안 유지 | 확장. F17 | FS-MBTI-03 | 충족(설계) | 04 1.4, 유형 문서 7.7.2 |
| FR-MBTI-05 | 함정은 관계 품질 선택지의 유형별 미리 정한 값, 이길 길 보장, 유형당 0~4개 | 확장. F23, T6 | FS-MBTI-04, FS-MBTI-05 | 충족(표) | 함정 표 검사 |
| FR-MBTI-06 | 함정 힌트는 나인기 조언과 수첩 | 기획서 5·6쪽(나인기 조언), T3 | FS-MBTI-04 | 충족(설계) | 유형 문서 7.5 힌트 표 |
| NFR-MBTI-01 | 웹 원자료(CC BY-NC-SA)를 저장소에 옮기지 않는다 | 라이선스, 2026-11-24 세션 합의 | 원자료는 git 밖 | 충족 | 원문 5어절 겹침 검사 0 |
| NFR-MBTI-02 | 유형 문서 판(`version`)과 바뀐 이유를 남겨 반응 「오래됨」을 잡는다 | 변경 관리 권장안 | 머리말 | 충족 | 16개 머리말 확인 |
| NFR-MBTI-03 | 기계 표는 유형 문서에서 만든다(정본 하나) | 정본 지도 G2 | `docs/research/mbti/tools/` | 충족 | 다시 만들기 후 차이 없음 |

## 사건 시스템 · PR 3 (2026-11-25, 설계)

| ID | 요구 | 출처 | 대응 | 상태 | 확인 방법 |
|---|---|---|---|---|---|
| FR-EVT-01 | 공통 사건은 도입 → 비트 5~7 → 마무리, 점수가 붙는 결정의 선택지는 언제나 3개. 다른 사건 종류의 비트 수는 README 2.4 기준표 | F4·F21, 기획서 14쪽 3번 | FS-EVT-01·02 | 미충족(설계) | 계산기 `model.py` 검사 |
| FR-EVT-02 | 대사는 사건 안에서 한 갈래. 호감·감정·기억은 결론으로만 다음 길을 정함 | F16 | FS-EVT-02·04 | 미충족(설계) | 컴파일 결과에 상태로 갈리는 반응이 단계 비트 밖에 없음 |
| FR-EVT-03 | 한 선택의 호감 변화는 −5·0·+5 | 기획서 14쪽 3번 | FS-EVT-03 | 미충족(설계) | 모든 (감정, 기본값) 조합 시험 |
| FR-EVT-04 | 호감에 따라 열리는 사건이 달라진다(사다리 층) | 기획서 14쪽 4번 | FS-EVT-05 | 미충족(설계) | 시험 경로 Q1·Q2 |
| FR-EVT-05 | 5·7월 점검에서 문턱 미만은 탈락, 7월 60 이상은 유력 | **확장**, F17 | FS-EVT-07 | 미충족(설계) | 시험 경로 Q3·Q4 |
| FR-EVT-06 | 나쁨 결론 2번 연속 또는 20 찍은 뒤 0이면 이탈, 되돌리지 않음 | **확장**, EV21 | FS-EVT-07 | 미충족(설계) | 시험 경로 Q5 |
| FR-EVT-07 | 한 사건 등장 최대 5명, 등장 하한 5월 20·7월 40·10월 75 | **확장**, EV2·F18 | FS-EVT-06 | 미충족(설계) | 계산기 등장 검사 |
| FR-EVT-08 | 감정·대사·표정이 같은 호감 단계로 함께 간다 | Founder 2026-11-25, EV30 | FS-EVT-08 | 미충족(설계) | 말투 검사 단계별 금지 표현 |
| FR-EVT-09 | 함정은 교차 주의 상황의 관계 품질 선택지에서 유형별로 미리 정한 값, 등장 히로인마다 +5 하나 이상 | **확장**, F23 | FS-EVT-03 | 미충족(설계) | 내보내기 「이길 길」 검사 |
| FR-EVT-10 | MBTI 글자만 보고 집중하는 플레이어도 10월 경계에서 80에 닿는다 | 기획서 14쪽 5번, F6 | FS-EVT-10 | 미충족(설계) | 예산 검사 R1·R8 |
| NFR-EVT-01 | 대사 칸은 경로 수가 아니라 히로인·비트 수에 1차로만 는다 | F16 | FS-EVT-10 | 충족(설계 계산) | `formulas.md` 2절, `data/cell_counts.csv` |
| NFR-EVT-02 | 정본 한 곳: 점수 규칙·감정·함정·결론 값은 각자 한 표에서만 고친다 | 정본 지도 | event-system `backend-review.md` 2절 | 부분 | 검토 G2(유형 반응표) 해결 전까지 부분 |
| NFR-EVT-03 | 히로인·비트를 늘려도 단계 범위·대사 칸·예산을 계산기가 다시 낸다 | EV37 | FS-EVT-10 | 부분(단계 범위 `ranges`·기본 칸 `count`·예산 `budget`. 단계 맞춤 뒤 칸 수는 아직) | `test_eventsys_ranges` 등 |
| NFR-EVT-04 | 점수는 시드에 저장하지 않는다 | 변경 관리 R4 | FS-EVT-03 | 미충족(설계) | 내보내기 검사 |

## 런타임·세이브 (PR 6)

| ID | 요구 | 출처 | 대응 | 상태 | 확인 방법 |
|---|---|---|---|---|---|
| FR-RT-01 | 점수·감정·기억은 사건 끝 결론으로만 다음 길을 정한다(열림, 등장, 이탈, 점검, 10월 고백 후보) | 마스터 플랜 F16, J1·J2·J3, RC8~RC12 | FS-RT-07 | 부분(런타임 충족, 콘텐츠 대기) | `tests/phase9/test_event_flow.py` |
| FR-RT-02 | 한 선택에 말로 반응하는 히로인은 최대 2명, 단계 오름 순간은 직전 표정 | F19 EV35·EV36, RC13~RC15 | FS-RT-08 | 부분(그림 대기) | `test_event_flow.py` 반응 8건 |
| FR-RT-03 | 히로인 말투가 해요체 → 반말 → 애교로 오르고 내려가지 않는다. 변형은 해요체·반말 둘 | F20·F22, RC16~RC19 | FS-RT-09 | 부분(변형 대사 대기) | `tests/phase9/test_speech_tiers.py` |
| FR-RT-04 | 결론 표기는 좋음·보통·나쁨 | F21 T-G | FS-RT-12 | 충족 | `test_speech_tiers.py` Labels |
| NFR-RT-01 | 문장·이름·멤버·그림·버전 라벨만 바뀐 업데이트는 세이브와 회상을 그대로 연다 | Founder 2026-11-25(Steam 패치마다 세이브 유지), RC1 | FS-RT-01·02 | 충족 | `test_save_contract.py` 문장 변이 시험, `tests/phase9/native_old_saves.rpy` |
| NFR-RT-02 | 구조가 바뀌면 옮기고, 못 옮기면 원본을 보존하고 이유를 보인다 | C9, RC2·RC5 | FS-RT-03 | 충족 | `test_save_contract.py` LoadPreparation |
| NFR-RT-03 | 출시한 구조의 세이브는 다음 빌드에서 옮길 길이 있어야 빌드가 나간다 | 설계 4.2절 | FS-RT-05 | 충족 | `scripts/save_compat.py check` |
| NFR-RT-04 | 스크립트가 바뀌어도 불러온 진행이 옛 체크포인트로 되돌아가지 않는다 | K10(구현 중 발견) | FS-RT-04 | 충족 | Ren'Py 실기 `p9_native_old_saves` |
| NFR-RT-05 | 회차 안 사건별 호감 기록(사건, 히로인, 시작·점수 합·끝·결론)이 세이브에 남는다 | 커맨더 요청, RC9·RC10 | FS-RT-07 | 충족 | `test_event_flow.py` ConclusionAndRecord, Schema5To6 |
| NFR-RT-06 | 대사는 한 곳(글 표)에만 있고 출시판에 집필 메모가 없다 | year.json 검토 2·3, RC20·RC21 | FS-RT-11 | 충족(본편, 2026-11-26 FS-F5) | `tests/phase9/test_format5.py` |
| NFR-RT-07 | 콘텐츠 형식을 바꿀 때 두 형식이 같은 결과를 내야만 전환하고 세이브는 자동으로 옮긴다 | RC22 | FS-RT-11 | 충족(내보낸 파일로 관문 통과 뒤 전환, FS-F5-07) | `test_format5.py` SameGame |
| NFR-RT-08 | 이전 빌드의 실제 세이브를 시험 자료로 보관하고 매 검사에서 불러온다 | C10 | FS-RT-13 | 충족 | `test_save_contract.py` OldBuildFixtures |
| NFR-RT-09 | 이름 토큰 문법은 제작 DB와 하나 | 용어 사전, db-schema CHANGE_MGMT_SPEC 4절 | FS-RT-10 | 충족 | `test_save_contract.py` NameTokens |
| NFR-RT-10 | 1년 내내 플레이해도 세이브의 회차 상태가 명령 수에 비례해 끝없이 자라지 않는다(처리 기록 64개·대화 기록 200줄 상한) | Founder PR 6 검토, RC24·RC25 | FS-RT-14 | 충족(Python 실측 378 KB → 76 KB, Ren'Py 파일 크기 미측정) | `test_save_contract.py` BoundedHistory |
| NFR-RT-11 | 불러오기가 실패하면 플레이어에게 묻지 않고 같은 회차 최근 정상 세이브로 가며, 원본은 지우지 않고 숨은 사본은 칸마다 하나 | Founder PR 6 검토, RC26·RC27 | FS-RT-03 | 부분(코드 구현, Ren'Py 실기 미실행) | `tests/phase3/test_presentation.py` |

## 카사노바의 눈 · PR 7

| ID | 요구 | 출처 | 대응 | 상태 | 확인 방법 |
|---|---|---|---|---|---|
| FR-EYE-01 | 히로인의 호감과 MBTI는 나인기를 만난 뒤, 그 히로인과 인사한 뒤에만 보인다 | 기획서 6쪽. 히로인별 조건은 확장(Founder 검토 대상) | FS-EYE-01 | 충족 | `test_casanova_eye` 잠김 3건, 캡처 eye1 |
| FR-EYE-02 | 보이는 정보는 호감 숫자·막대, 호감 단계, MBTI 네 글자 전부 | 기획서 5·6·15쪽 | FS-EYE-02, FS-EYE-03 | 충족 | `test_visible_affection_stage_and_mbti`, 캡처 eye2 |
| FR-EYE-03 | 호감 단계 이름은 기획서 15쪽에 있는 것만 쓴다. 60은 비운다 | 기획서 15쪽, 용어 사전 | FS-EYE-03 | 부분(60 이름·표정 그림 없음) | `test_stage_text_labels` |
| FR-EYE-04 | 밤 요약과 수첩에 보인다. 인물 상세는 같은 조건을 따른다. 대화창에는 숫자를 붙이지 않는다 | Founder 지시 2026-11-24 | FS-EYE-04~06 | 충족 | 화면 원본 검사 3건, 캡처 |
| FR-EYE-05 | 방 허브에서 호감이 높을수록 더 많은 정보 | 기획서 17쪽 | FS-EYE-07 | 미충족 | 방 허브 PR에서 |
| NFR-EYE-01 | 공개 여부는 저장하지 않고 회차 상태에서 계산한다. 화면은 읽기만 하고 상태 변경은 `p2_core.execute`만 한다 | AGENTS.md 공통 설계 원칙 | `p2_core.casanova_eye` | 충족 | 상태 불변 시험, 화면 원본 검사 |
| NFR-EYE-02 | 세이브 구조를 바꾸지 않는다 | game-save-migration 스킬 | — | 충족 | `validate_state` 통과, `schemaVersion` 4 그대로 |
| NFR-EYE-03 | 호감 단계 규칙은 한 곳. 런타임 PR 6의 `stage_of`를 그대로 부른다(100은 80) | 정본 지도 1절 | `casanova_eye` → `p2_core.stage_of` | 충족 | `test_visible_affection_stage_and_mbti` |

검사 `tests/phase8/test_casanova_eye.py`는 `local_verify.sh`와 `build_pc.sh`에 들어 있다.

## 제작 DB · PR 5

| ID | 요구 | 출처 | 대응 | 상태 | 확인 방법 |
|---|---|---|---|---|---|
| FR-db-01 | 콘텐츠의 부모-자식 관계(멤버 → 배역 → 루트 → 사건 → 비트 → 선택 → 선택지 → 대사·효과·조건)를 FK로 지킨다 | Founder 2026-11-24 | FS-db-01, `db/schema.sql` | 충족 | `yeardb.py build` FK 검사, `db/tests` |
| FR-db-02 | 기획서 규칙을 CHECK로 막는다: 호감 0~100, 변화 −5/0/+5, 호감 단계 0·20·40·60·80, 시작 호감 0·10·20·30·40, 배역 MBTI 하나씩 | 기획서 14쪽, 5–6쪽 | FS-db-01 | 충족 | 스키마 CHECK, 거부 시험 |
| FR-db-03 | 호감이 바뀌는 선택은 선택지 3개 | 기획서 14쪽, Founder 2026-11-25 | 뷰 `v_check_affection_choice_three`, `pending_rule_exceptions.json` | 부분(기존 9건 예외) | `yeardb.py check` |
| FR-db-04 | 시드에서 `year.json`과 actor JSON을 바이트까지 같게 다시 만든다 | F2, K1 | FS-db-01 | 충족 | `yeardb.py check`, `scripts/local_verify.sh` |
| FR-db-05 | 표 모양은 마이그레이션으로만 바꾸고, 실패하면 되돌린다 | M3 | FS-db-02 | 충족 | `test_change_migrate`, `test_f16_migrations` |
| FR-db-06 | 이름·그림은 멤버가 가지고, 대사 속 이름은 조사 토큰으로 바뀐다 | H1~H3 | FS-db-03 | 충족 | `test_change_mgmt`, 바이트 일치 |
| FR-db-07 | 출시 빌드는 권리 미확인 자산을 막는다 | H4 | FS-db-04 | 충족 | `--channel release` A003 시험 |
| FR-db-08 | 결론·이탈·점검·사다리·등장·감정·단계 맞춤 표를 둔다(행은 데이터 단계) | 확장: F16, F17, J1~J4 | FS-db-05 | 부분(표만) | `test_f16_*` |
| FR-db-09 | 함정은 유형 × 상황 태그 × 하는 일의 미리 정한 값이고, 등장 히로인마다 +5 선택지가 하나 이상 있다 | 확장: F23, J7 | FS-db-06 | 충족 | `test_f23_traps` |
| FR-db-10 | 말투 변형은 해요체·반말 두 단계 | 확장: F20, F22, J6 | FS-db-07 | 부분(표만) | `test_f20_*` |
| FR-db-11 | 에이전트 반응은 검사 뒤 사람이 승인한 것만 시드로 가고, 승인 점수는 규칙 점수다 | F3, G1~G4 | FS-db-08 | 충족 | `test_agentq_*` |
| FR-db-12 | 설계 CSV를 시드에서 Founder가 읽기 쉽게 만든다 | J5 | FS-db-09 | 충족 | `test_f16_stage_csv`, `test_f23_traps` |
| NFR-db-01 | 게임은 SQLite를 열지 않고, 세이브 구조를 바꾸지 않는다 | Ren'Py 8.5.3에 sqlite3 없음 | FS-db-01 | 충족 | 바이트 일치 |
| NFR-db-02 | 표준 라이브러리만, Python 3.12+·SQLite 3.45+ | C7 | `yeardb` V001·V002 | 충족 | build 판 검사 |
| NFR-db-03 | 같은 입력이면 같은 결과: 시드 정렬, 정규형 JSON, 입력 해시 캐시 | F3 | `write_seed`, `hashing.py` | 충족 | `test_agentq_hash`, NOOP 재실행 |
| NFR-db-04 | 옛 마이그레이션은 자기 판의 동작을 유지한다(얼린 판 1 시드에서 끝까지 시험) | M3 | `db/tests/fixtures/seed_v1`, `TOKEN_FIELDS_V003` | 충족 | `test_*_migrations` |
| NFR-db-06 | 콘텐츠 PR(시드·게임 파일 변경)이 마이그레이션 시험을 깨지 않는다: 판 1 시드는 얼린 판 1 출력과 비교하고, 지금 시드 시험은 오늘의 개수가 아니라 불변식을 본다 | 커맨더 요청 2026-11-25(PR 8 차단) | FS-db-02 | 충족 | ref-cast 상태를 합친 임시 브랜치에서 7개 시험 파일 60개 통과 |
| FR-db-13 | 게임 파일을 바꾸는 마이그레이션도 들일 수 있다: 모듈이 `OUTPUT_CHANGE = True`를 적으면 바이트 비교 대신 안내를 내고, 개발자가 내보낸 게임 파일을 같은 PR에 올린다. 표시가 없으면 판 5 파일까지 바이트 비교 | 아키텍처 검토 DB-08, F77(제안) | FS-db-02 | 충족 | `test_migration_output` |
| NFR-db-05 | 검사가 실제로 막는다: 빈 값이 CHECK를 빠져나가지 않고, 바이트 일치는 바이트로 비교하고, 승인 점수는 승인 직전 규칙으로 다시 계산한다 | 아키텍처 검토 DB-04·05·07·12 (Codex Sol high, 2026-11-25) | FS-db-01, FS-db-08 | 충족 | `test_review_fixes` |

## 루아 등장 요구사항 · PR 8

| ID | 요구 | 출처 | 대응 | 상태 | 확인 방법 |
|---|---|---|---|---|---|
| FR-RC-01 | 새얀과 엮었을 때 극적인 히로인을 레퍼런스를 보고 새얀 사건에 등장시킨다 | F9, F10 | FS-RC-01·03·04 | 충족(루아). 레나는 제작 단계 | 추천안·Founder 승인 기록 |
| FR-RC-02 | 한 사건에 등장한 히로인만 그 사건 선택지로 호감이 바뀐다 | 확장(Founder 승인 2026-11-25) | FS-RC-02, `p2_core.py` | 충족 | `local_verify.sh`(compile_catalog 검사), `tests/phase3/test_presentation.py` |
| FR-RC-03 | 같이 있는 히로인에게도 기획서 15쪽 E/I 규칙을 적용한다 | 기획서 15쪽 + 확장(Founder 승인 2026-11-25) | FS-RC-03 | 충족 | `year.json` 선택지 효과, `tests/phase3/test_year_paths.py` |
| FR-RC-04 | 선택지는 3개를 유지하고 새얀의 점수·선택 ID를 바꾸지 않는다 | F1, 기획서 14쪽 | FS-RC-03·04 | 충족 | `yeardb.py check`(3지선다 검사), 경로 시험 |
| FR-RC-05 | 루트 없는 히로인은 10월 고백 후보에 나오지 않는다 | 기획서 14쪽(확장 판단) | FS-RC-06 | 충족 | `tests/phase3/test_presentation.py` `test_saeyan_route_and_lua_guest_enabled` |
| FR-RC-06 | 루아의 성격·말투 근거는 INFP 유형 문서뿐이고 멤버 프로필을 쓰지 않는다 | F14 | 시드 대사 15줄 | 부분(말투 검사 전 초안) | 말투 검사기(PR 4 제작 단계) |
| NFR-RC-01 | 배역 추가로 구조 지문이 바뀌어도 출시한 세이브가 열린다. 추가된 히로인은 그 세이브의 시작 프로필 값으로 채운다 | 런타임·세이브 계약 4.3, `game-save-migration` 스킬 | FS-RC-07, `save_migrations.json` | 충족 | `scripts/save_compat.py check`, `tests/phase9/test_save_contract.py` `test_released_saeyan_save_gains_lua_at_initial_value`, 옛 세이브 고정 자료 10개 |
| NFR-RC-02 | 대사 속 이름은 이름 토큰(`{cast:…|조사}`)으로 쓴다 | 변경 관리 C2 | 시드 대사 15줄 | 충족 | `yeardb.py check` |
| NFR-RC-03 | 원고 정본은 시드다. `year.json`은 손으로 고치지 않는다 | F2 | `local_verify.sh`·`build_pc.sh`가 `yeardb.py` 사용 | 충족 | `yeardb.py check` |

## 계산기·예산 검사 · 제작 1단계

| ID | 요구 | 출처 | 대응 | 상태 | 확인 방법 |
|---|---|---|---|---|---|
| FR-CALC-01 | 프로토타입 대사 칸·에이전트 실행 수를 계산식대로 센다(360·79·90) | formulas 3.1, 마스터 플랜 제작 순서 | FS-CALC-06, `count.py` | 충족 | `test_eventsys_model_count` |
| FR-CALC-02 | 80점 예산 R1~R8을 시작 호감 묶음마다 판정한다 | formulas 4.2, 기획서 14쪽 5·6번, 15쪽 10번 | FS-CALC-07, `budget.py` | 충족(R1~R8 PASS. R3은 EV10이 정해져 시작 0·10에서 재고 20~40은 정보: F83·F93~F95, F26·F27 반영) | `test_eventsys_budget` |
| FR-CALC-03 | 사건 데이터의 구조 위반(선택지 수·기억·등장·함정·열림 조건)을 막는다 | formulas 5절 | FS-CALC-01 | 충족 | `test_eventsys_model_count` 실패 사례 5종 |
| FR-CALC-04 | 정해지지 않은 값을 지어내지 않고 범위로 판정한다 | AGENTS.md(빈칸은 빈칸으로), F16 | FS-CALC-07 | 충족 | `test_eventsys_budget` 합성 사건 |
| FR-CALC-05 | 히로인이 말하는 장면 × 히로인마다 선택 직전에 닿을 수 있는 호감 범위·단계를 실제 규칙(궁합표 시작 호감, 점수 규칙, 등장 하한, 점검, 사건 순서)으로 계산해 파일로 낸다. 말투 검사·대사 생성은 달별 어림표 대신 이 파일을 읽는다 | F43, formulas 5.2½, stage-matching 2절 | FS-CALC-08, `ranges.py` | 충족 | `test_eventsys_ranges` |
| FR-CALC-06 | 범위 파일의 말투 수준은 관계가 없으면 둘 다, 관계가 있으면 말투 검사기 규칙으로 정한다(계산기에 말투 규칙 사본 없음) | F20·F22·F39·F42, formulas 5.2½ | FS-CALC-08 `speech_rule` | 충족(새얀 동기·루아 선배는 말투 검사기 규칙, 관계가 빈 나츠는 둘 다) | `test_eventsys_ranges`, `ranges` 실행 |
| NFR-CALC-01 | 점수 규칙은 `rules.py` 한 곳에만 있다. 규칙 값은 시드에서 읽는다 | formulas 5절, 정본 하나 원칙 | FS-CALC-02 | 충족 | 코드 검토, `test_eventsys_rules` |
| NFR-CALC-02 | 사건 끝 처리는 런타임 `p2_core.py`와 같은 결과를 낸다 | F16, 런타임·세이브 계약 | FS-CALC-03 | 충족 | `test_eventsys_parity` |
| NFR-CALC-03 | 같은 입력이면 같은 바이트를 낸다 | formulas 5절 | `__main__.py --json`, `ranges --json` | 충족 | `test_eventsys_cli`, `test_eventsys_budget`, `test_eventsys_ranges` |
| NFR-CALC-04 | 범위 파일은 입력이 바뀌면 다시 만들어야 한다고 알린다(대사 글만 바뀌면 그대로) | formulas 5.2½ `input_hash` | `ranges --check` | 충족 | `test_eventsys_ranges` |

## 장면 채우기 · 제작 2단계

| ID | 요구 | 출처 | 대응 | 상태 | 확인 방법 |
|---|---|---|---|---|---|
| FR-SCN-01 | 프로토타입 사건의 모든 비트(와 도입·마무리)에 상황·시각·계절·날씨·장소·등장·배경이 있다 | Founder 2026-11-26(PR #27 검토), F15 (6) | FS-SCN-01 | 충족(초안) | `scenes` 검사 S002·S006·S008, `test_eventsys_scenes` |
| FR-SCN-02 | 장면과 빈값은 비트 하나씩이 아니라 앞 사건 흐름에서 정한다 | F28 | FS-SCN-01·02, 사건별 `flowBasis` | 충족 | README 2.1·3절 검토 |
| FR-SCN-03 | 기획서에 없는 것은 각색으로 표시하고, 성격은 MBTI 유형 문서에서만 가져온다 | AGENTS.md, F14 | 장면 `adaptation`, 쓰기 규칙 R3·R5 | 충족 | 문서 검토 |
| FR-SCN-04 | 줄 생성 에이전트가 장면에 맞는 대사를 쓰도록 장면 맥락을 데이터로 넘긴다 | Founder 2026-11-26 | FS-SCN-04 | 부분(계약·함수. 묶음 연결은 대사 생성 단계) | `test_eventsys_scenes` `test_scene_block_contract` |
| FR-SCN-05 | 배경은 하나의 스타일로 통일하고 사건(계절·시각·날씨)에 맞춘다 | Founder 2026-11-26 | FS-SCN-05, 26장 | 충족(Founder 화면 확인 전) | 등록표, 목업 |
| NFR-SCN-01 | 새 그림마다 경로·sha256·크기·프롬프트·참고·생성기/모델/노력·권리 상태를 남긴다 | AGENTS.md 자산 이력, 과제 3번 | FS-SCN-05 | 충족 | `scenes --storage`(S007) |
| NFR-SCN-02 | 큰 생성 원본은 git 밖에 둔다 | Founder 2026-11-26, loom 초상 방식 | `storageRoot` | 충족 | 등록표 `storageRoot` |
| NFR-SCN-03 | 장면 데이터는 계산기 비트 데이터와 어긋나지 않는다(비트·자리·선택 축·장소) | 정본 하나 원칙 | FS-SCN-03 | 충족 | `scenes` 검사 S002~S005 |
| FR-SCN-06 | 게임 화면이 목업과 같다(정보 띠·이름표·대사 상자·초상 세 명 배치) | Founder 2026-11-26 PR #29 검토 | FS-SCN-07·09 | 부분(코드·좌표 반영. Ren'Py 화면 확인 전) | `tests/phase8/test_pr12_ui_contract.py`, Ren'Py 스크린숏(허락 대기) |
| FR-SCN-07 | 정보 띠는 장면 데이터를 읽는다(하드코딩 아님) | Founder 2026-11-26 | FS-SCN-08 | 충족 | `scenes` 검사 S010 |
| FR-SCN-08 | 예시 대사는 「(자리 표시 대사)」 없이 시드 → 내보내기로 게임에 들어간다 | Founder 2026-11-26 | FS-SCN-11 | 충족 | `yeardb.py check`(바이트 일치) |
| FR-SCN-09 | 배경 게임 사본은 장면 ID로 연결되고 원본은 git 밖이다 | F30 | FS-SCN-10, 등록표 `gameCopy` | 충족 | `scenes` 검사 S011 |
| NFR-SCN-04 | 배역 추가는 세이브 계약대로: 구조 지문 스냅숏 + 이전 줄, 옛 세이브는 열린다 | 런타임·세이브 계약 4.3 | `save_migrations.json` 이전 3줄 | 충족 | `scripts/save_compat.py check`, `tests/phase9/test_save_contract.py` |
| FR-SCN-10 | 4개 사건의 모든 대사(도입·본문·선택지 3개·반응·결론)가 게임에 있다(초안 표시) | Founder 2026-11-26 「대사들 모두 써넣어주고」 | FS-SCN-12 | 충족(말투 검사 전) | `test_scene_fill_flow`, `yeardb.py check` |
| FR-SCN-11 | 같이 걸은 사람·기억·달 결론이 대사와 점수를 바르게 고른다 | F16 | FS-SCN-13 | 충족 | `test_scene_fill_flow` 3건 |
| FR-SCN-12 | 모든 말하는 사람이 서로 다른 이름표 색을 갖고, 색은 데이터에서 읽는다 | Founder 2026-11-26 | FS-SCN-14 | 충족 | `test_name_colors`(대비·거리) |
| FR-SCN-13 | 고를 때 인물이 가려지지 않고 대사 상자 안에서 고른다. 글자 28·34·38에서 잘리지 않는다 | Founder 2026-11-26 | FS-SCN-16 | 충족(34·38 Ren'Py 스크린숏, 28은 계산만) | `test_pr12_ui_contract`, 스크린숏 |
| NFR-SCN-05 | 10/25 등 기존 날짜에 저장된 세이브가 새 사건 때문에 위치가 밀리지 않는다 | 런타임·세이브 계약 | 10월 새 달력 날 | 충족 | `test_save_contract` 옛 세이브 고정 자료 |


## 말투 검사기 · 제작 3단계

| ID | 요구 | 출처 | 대응 | 상태 | 확인 방법 |
|---|---|---|---|---|---|
| FR-VCHK-01 | 프로토타입 세 유형의 말투 프로필을 유형 문서에서만 만들고 항목마다 [조사]/[초안]을 단다 | F14, TEMPLATE | FS-VCHK-01·02 | 충족(초안) | 문서 검토, 프로필 `basis` |
| FR-VCHK-02 | 대사 한 줄마다 통과·경고·실패와 사유 코드를 낸다 | README 4절 | FS-VCHK-03 | 충족 | `test_voice_check` |
| FR-VCHK-03 | 여러 호감 단계에 보이는 줄은 단계마다 검사한다 | F16·F21 T-A | FS-VCHK-04 | 충족 | `test_player_name_by_stage`, `test_intimacy_needs_stage` |
| FR-VCHK-04 | 해요체·반말 변형이 닿는 수준과 맞는지 본다 | F20·F22 | FS-VCHK-05 | 충족 | `Variants` 시험 |
| FR-VCHK-05 | ingest가 형식 → 말투 → 점수 순으로 검사기를 부르고 기존 검사를 깨지 않는다 | INGEST_SPEC, 과제 2번 | FS-VCHK-07 | 충족 | db 시험 전부 통과, `test_agentq_defaults_to_repo_checker` |
| FR-VCHK-06 | 현재 초안 대사 전부의 결과를 히로인·코드별로 세고 고쳐 쓸 줄 목록을 낸다(대사는 고치지 않음) | 과제 3번 | FS-VCHK-08 | 충족 | `scene-report --check` |
| FR-VCHK-07 | 히로인은 첫 만남 사건이 끝날 때까지 플레이어에게 해요체만 쓴다. 첫 만남은 사건 데이터(`introduced`)에서 읽는다(달·배역 특례 없음) | F39 | FS-VCHK-10 | 충족 | `test_first_meeting_is_polite_only`, 보고 「가정」 표 |
| FR-VCHK-08 | 줄임말은 문자·단체방 화면에서만 유형이 허용할 때 쓴다. 화면은 장면 데이터에서 읽는다 | F40 | FS-VCHK-11 | 충족 | `test_istp_chat_abbreviation_only_on_message_screen` |
| FR-VCHK-09 | 닿는 호감 단계는 계산기 범위(실행 안에서 계산, 새 사본에서도 따로 할 일 없음)에서 얻고, 근사값을 쓴 결과는 「어림」으로 표시한다. 판 없음은 콘텐츠 할 일로, 말투 실패와 나눈다 | F43 | FS-VCHK-12 | 충족 | `SceneReportF43` 시험(기본값이 `build/` 파일이 아닌 `ranges.rows()`인지 포함), 보고 「콘텐츠 할 일」 표 |
| NFR-VCHK-01 | 표준 라이브러리만, 같은 입력·프로필·판이면 같은 결과, 게임 실행에 안 들어감 | README 6.1 | `db/tools/voice/` | 충족 | `test_deterministic`, 보고 `--check` |

## 후속 정리 · 나츠 첫 만남 · 단계 비트 · 범위 열쇠 (2026-11-26)

| ID | 요구 | 출처 | 대응 | 상태 | 확인 방법 |
|---|---|---|---|---|---|
| FR-FU-01 | 게임이 나츠를 만난 것을 기록하고, 카사노바의 눈이 그 뒤 나츠의 호감·단계·MBTI를 연다 | Founder 2026-11-26, 기획서 6쪽 | FS-FU-01 | 충족 | `test_scene_fill_flow` `test_casanova_eye_opens_for_natsu_after_march_wrap_up`, Ren'Py 화면 |
| FR-FU-02 | 만난 히로인마다 밤 요약·수첩·인물 상세에 호감 숫자·막대·호감 단계 이름·MBTI가 보인다(새얀·루아·나츠) | Founder 2026-11-26, 카사노바의 눈 설계 | FS-EYE-02·05, FS-FU-02 | 충족 | `test_casanova_eye` `test_candidate_details_reads_snapshot_eye`, Ren'Py 화면 세 장 |
| FR-FU-03 | 효과를 더한 구조 변경에도 옛 세이브가 열리고, 이미 첫 만남을 지난 세이브는 만남이 기록된다 | 런타임·세이브 계약 4.2·4.3 | FS-FU-03 | 충족 | `test_save_contract` `test_natsu_introduced_backfill_on_load`, `save_compat.py check` |
| FR-FU-04 | 단계 비트의 `stage_split`은 계산기 값을 따르고 0으로 남을 수 없다 | EV30·EV31, Founder 2026-11-26 | FS-FU-04·05 | 충족 | `test_eventsys_ranges` `test_seed_stage_split_matches_fixture`·`test_stage_beat_left_at_zero_fails_check` |
| FR-FU-05 | 대사 묶음 도구가 범위 파일의 바른 열쇠(시드 ID 칸)로 줄을 찾는다 | F44 | FS-FU-07 | 충족 | `test_agentq_packet` `test_range_rows_keyed_by_game_ids` |
| NFR-FU-01 | 시드에서만 고친다(시드 → 내보내기). `year.json`을 손으로 고치지 않는다 | AGENTS.md, F2 | `seed-scenes` → `yeardb.py export` | 충족 | `yeardb.py check` 바이트 일치 |
| NFR-FU-02 | 이전 줄은 플래그만 채운다. 이미 내린 판정(점수·점검·결론)은 다시 계산하지 않는다 | 런타임·세이브 계약 4.3 「규칙 변경」과 같은 원칙 | `_backfill_flag` | 충족 | 같은 시험(다른 상태 칸이 그대로) |

## 판 5 내보내기·게임 연결 · 제작 5단계

| ID | 요구 | 출처 | 기능 | 상태 | 확인 |
|---|---|---|---|---|---|
| FR-F5-01 | 게임 콘텐츠 파일을 만드는 곳은 제작 DB 내보내기 하나다. 다른 도구(Unity 협업 맞춤 등)는 이 명령을 부른다 | RC20, 설계 18.2 | FS-F5-01·02 | 충족 | `test_format5_export`, `yeardb.py check` |
| FR-F5-02 | 구조 파일에 대사가 없고, 모든 글은 글 표 한 곳에 있다. 쓰지 않는 열쇠·빠진 열쇠가 없다 | RC20, year.json 검토 2 | FS-F5-03 | 충족 | `test_format5` TextTable, `content_loader` 검사 |
| FR-F5-03 | 출시판에는 집필 메모가 없다 | RC21 | FS-F5-04 | 충족 | `test_format5_export` release 채널 |
| FR-F5-04 | 게임과 말투 검사기는 같은 말투 수준 규칙(관계·호감·달·첫 만남)을 읽는다 | F20, F43, 이번 작업 목표 | FS-F5-05 | 충족 | `test_format5_export` 말투 수준 같음(히로인 × 단계 × 달) |
| FR-F5-05 | 같은 결과 시험을 내보낸 파일로 통과한 뒤에만 게임이 판 5를 읽는다 | RC22 | FS-F5-06·07 | 충족 | `test_format5` ExportedSameGame |
| FR-F5-06 | main 빌드 세이브와 이전 빌드 세이브가 새 게임에서 열린다(자동 이전) | RC22, 설계 18.4 | FS-F5-07 | 충족 | `test_main_build_saves_open_in_game`, 옛 세이브 시험 자료 |
| NFR-F5-01 | 내보내기는 전부 쓰거나 아무것도 안 쓴다 | Unity 협업 「실패하면 게임 그대로」 | FS-F5-01 | 충족 | `test_format5_export` 실패 주입 |
| NFR-F5-02 | 내보내기는 결정적이다(두 번 돌려 같은 바이트) | K1 | FS-F5-02 | 충족 | `test_format5_export` |
| NFR-F5-03 | 플레이어에게 보이는 것은 바뀌지 않는다(정보 띠 포함) | RC22 | FS-F5-03·07 | 충족 | 사건 S·T 칸 비교, Ren'Py 화면 |

## 협업 도구(웹) · 백엔드 코드 반영 (배포·브라우저 검증 대기)

Unity 요구(FR-UCOL)는 Founder 결정(2026-11-26: Unity 폐기)으로 이 표로 바뀌었다.

| ID | 요구 | 출처 | 대응 | 상태 | 확인 방법 |
|---|---|---|---|---|---|
| FR-COLW-01 | 그림·기획·작가·소리 담당이 설치·계정 없이 네 사건을 장별로 고친다 | Founder 2026-11-26 | FS-COLW-02·05 | 로컬 구현·배포 검증 전 | 배포 뒤 브라우저 확인 |
| FR-COLW-02 | 파트끼리 서로의 파일을 쓰지 않는다(파일 하나 = 파트 하나) | Unity 설계 유지 | FS-COLW-01 | 구현됨 | `test_collab` 변경 묶음 파트 시험 |
| FR-COLW-03 | 고친 것은 이미 있는 검사(원고 모양, 말투, 장면, 범위, 내보내기, 세이브)를 거쳐서만 게임에 들어가고, 실패하면 아무 파일도 바뀌지 않는다 | 공통 원칙 | FS-COLW-03 | 구현됨 | `test_changeset_all_or_nothing_restores_when_third_op_fails`, 실행 확인 |
| FR-COLW-04 | 변경 묶음 연산은 배열 순서대로 적용한다(앞 연산 뒤 상태 기준) | 화면 계약 | FS-COLW-03 | 구현됨 | `test_changeset_ops_apply_in_array_order` |
| FR-COLW-05 | 작가는 대사 줄마다 공통 말투 규칙을 끌 수 있고, 끈 규칙은 보고에 「작가 예외」로 보인다 | Founder 2026-11-26 | FS-COLW-07 | 구현됨 | `test_voice_author_exception_severity`, `voice scene-report --check` |
| FR-COLW-06 | 선택한 줄을 배경·초상·이름표·글 상자가 있는 정적 장면 화면으로 본다 | Founder 2026-11-26 v2 | FS-COLW-08 | 로컬 구현·브라우저 검증 전 | 1600×900 축소 화면 확인 |
| FR-COLW-07 | 모든 올린 그림·영상·소리에 출처와 권리 상태가 남고, 출시 허가는 Founder만 준다 | AGENTS 자산 규칙 | FS-COLW-04·10 | 구현됨 | `test_changeset_validation_refuses_unknown_op_bad_path_and_release_rights` |
| NFR-COLW-01 | 규칙과 쓰기는 한 곳(Python 명령). 화면·저장 함수는 미리 거르기만 | 공통 원칙 「규칙의 정본은 하나」 | FS-COLW-03·05 | 구현됨 | 문서 검토 |
| NFR-COLW-02 | 공개 사이트에는 Python·Ren'Py·시드·규칙표·점수·서비스 키가 없고, 익명 사용자는 새 변경 삽입과 보낸 변경 조회만 한다 | 보안 | FS-COLW-02·05·11 | 로컬 가드 통과·DB 실검증 전 | `collab guard`, Supabase RLS 확인 |
| NFR-COLW-03 | 사이트 만들기는 시드 쪽 원본을 읽어 표시용 `collab.site.v2`만 만든다. `game/data`는 열지 않는다 | 화면 계약 | FS-COLW-02 | 로컬 구현 | `collab site` 스모크 |
| NFR-COLW-04 | 배포용 협업 사이트는 공개 Supabase 주소·anon 키가 비어 있으면 만들어지지 않고, 배포된 `config.js`도 같은 기준으로 확인한다. 어떤 검사도 키 값을 출력하지 않는다 | 빈 설정 배포 사고 2026-11-28 | FS-COLW-12 | 충족(실제 배포는 이 PR에서 안 함) | `test_collab_pull`(`SiteConfigGuardTest`) |
| FR-COLW-08 | 개발자 가져오기는 배치별 변경 묶음을 쓰고, 검사 성공 뒤에만 delivered로 바꾼다 | Founder 2026-11-26 | FS-COLW-06 | 로컬 구현·원격 검증 전 | 가짜 HTTP 단위 시험·실연결 확인 |
| FR-COLW-10 | 협업 사이트에서 1년 전체(달 → 날짜 → 사건 → 장면 → 선택지)를 노드 그래프로 한눈에 보고, 노드를 눌러 그 장면을 편집기에서 연다. 그래프 자료는 제목과 연결만 담는다 | Founder 2026-11-26(ADR-0003), 2026-12-01 복원 | FS-COLW-13 | 로컬 구현·배포 전 | `test_site_builder_schema_and_never_opens_game_data`, `test_guard_forbidden_files_and_schema`, 브라우저 미리보기 |
| FR-COLW-09 | 한 장의 지원이 바뀌면 설계도의 해당 장 블록도 같은 PR에서 고친다 | Founder 2026-11-26 | FS-COLW-02 | 문서 반영 | 장별 건수와 현황 대조 |

## F16 사건 런타임 · 여러 비트 사건

| ID | 요구 | 출처 | 기능 | 상태 | 확인 |
|---|---|---|---|---|---|
| FR-F16R-01 | 프로토타입 공통 사건은 게임에서 사건 하나(도입 → 비트 → 마무리)로 돈다. 우회(장면 사건 30, `groupOutcome`)가 없다 | Founder 2026-11-26 「f16 우회하지 않게」 | FS-F16R-01·02 | 충족 | `test_scene_fill_flow`, `test_format5` |
| FR-F16R-02 | 사건 끝 결론(히로인별 합)이 결론 플래그·이탈·점검·다음 등장을 정한다 | F16, 사건 시스템 3~5절 | FS-F16R-03·04·05 | 충족 | `test_scene_fill_flow` 결론·점검·7월 부재 |
| FR-F16R-03 | main 빌드 세이브가 열린다. 사건 안 세이브는 RC2대로(고르기 전 사건 처음부터, 고른 뒤 안전한 세이브) | 세이브 계약 4절, RC2 | FS-F16R-07 | 충족 | `test_event_merge`, `save_compat.py check` |
| FR-F16R-04 | 공통 사건 새얀 +5 기회는 3월 3·5월 1·7월 2·10월 2 = 한 해 8개이고(F106) 누가 +를 받는지는 점수 초점 규칙 하나(`rules.plan`, F102)가 정하며, 점수는 계산기 자료 → 규칙 → 점수 표 → 시드 길로만 바뀐다 | EV16, F102, F106, 커맨더 2026-11-27, R4 | FS-F16R-08 | 충족 | `score-table --check`, `budget` |
| FR-F16R-05 | 나츠 관계는 동기 | EV38 | FS-F16R-09 | 충족 | 내보내기, `ranges --check`, 말투 장면 보고 |
| NFR-F16R-01 | 비트 하나짜리 옛 사건의 내보내기는 바이트 그대로다 | K1 | FS-F16R-01 | 충족 | `yeardb.py check`, `test_format5` |
| NFR-F16R-02 | 비트·선택·대사 ID는 안정(옛 장면 사건 ID = 새 비트 ID) | 11.3 C8 | FS-F16R-02 | 충족 | `test_event_merge` |


## 화면 정리 · 하나의 디자인 (2026-11-27)

| ID | 요구 | 출처 | 대응 | 상태 | 확인 방법 |
|---|---|---|---|---|---|
| FR-UI-01 | 플레이어 화면에 옛 남색 판이 남지 않고, 모두 장면 채우기 디자인 하나로 보인다 | Founder 2026-11-26 | FS-UI-01·02·03 | 충족 | 전·후 그림 20장 |
| FR-UI-02 | 출시 빌드 플레이어 화면에 개발용 문구(배역·원본 ID, 그림 상태, 개발 후보, QA, 앱 버전, 예외 원문, 자리표시 제목)가 보이지 않는다 | Founder 2026-11-26 | FS-UI-04·05·06·08 | 충족 | 그림(`config.developer = False`), 화면 원본 검토 |
| FR-UI-03 | 카사노바의 눈이 연 호감·단계·MBTI는 새 디자인으로 그대로 보인다 | 카사노바의 눈 설계 | FS-UI-02 | 충족 | `test_casanova_eye` 12 OK, 그림 06·07·15 |
| NFR-UI-01 | 화면만 바꾼다. 입력·초점·되돌리기·저장·선택 ID·명령 길은 그대로 | Founder 2026-11-26 | 화면 ID·동작 유지 | 충족 | `test_pr12_ui_contract` 6 OK, 저장 필드·라벨 무변경 |
| NFR-UI-02 | 디자인 값은 한 곳(UI 토큰)에서만 정한다 | 공통 원칙 「규칙의 정본은 하나」 | FS-UI-01 | 충족 | `screens.rpy` 검토(옛 남색 값 없음) |
| NFR-UI-03 | 개발 화면은 지우지 않고 `config.developer` 뒤에 둔다 | 같은 지시 | FS-UI-04 | 충족 | 화면 원본 검토 |

## 호감 속도 (F83)

| ID | 요구 | 출처 | 기능 | 상태 | 확인 |
|---|---|---|---|---|---|
| FR-CAP-01 | 게임에 호감 천장이 없다 | Founder 리뷰 2026-11-27 | FS-CAP-01 | 충족 | `test_eventsys_window` 게임 코드 검사, `budget` 달력 실행(시작 40 루아 7월 100) |
| FR-CAP-02 | 시작 호감 0·10의 히로인은 처음 만난 날 + 6개월(늦어도 9/20) 전에 80이 되지 않는다(배분으로). 20~40은 의도한 앞서 출발 | F83, Founder 결정 안 가 | FS-CAP-02~05·07 | 충족 | 계산기 R3(0·10 PASS, 20~40 INFO) |
| FR-CAP-03 | 히로인마다 10월 경계까지 80에 닿는 길이 하나 이상 있다 | F83 | FS-CAP-05 | 충족 | 계산기 R9 |
| FR-CAP-04 | 히로인이 나오는 점수 기회는 일정한 스펙트럼의 간격을 가진다(7일 안 한 묶음, 63일 넘는 빈 구간 없음, 간격 3가지 이상, 앞쪽 60% 이하) | Founder 리뷰 2026-11-27 | FS-CAP-02·03·05 | 충족 | 계산기 R10 |
| FR-CAP-05 | 옛 새얀 검수 일정을 지금 게임에 맞게 다시 짠다 | Founder 리뷰 2026-11-27 | FS-CAP-06·07 | 충족 | 증인 생성기 검사, `test_year_paths` |
| NFR-CAP-01 | 속도는 데이터(계산기 자료 → 시드 → 내보내기)로만 바꾸고, 게임과 계산기 점수가 같다 | F83 | FS-CAP-02 | 충족 | `score-table --check`, `yeardb.py check` |

## 지는 선택만 남은 비트 없애기 · 선택으로 정해지는 등장 (2026-11-27)

| ID | 요구 | 출처 | 기능 | 상태 | 확인 |
|---|---|---|---|---|---|
| FR-NLB-01 | 보이는 어느 비트도 그 비트에 선 모든 히로인에게 0·−5만 남기지 않는다(모든 배정·등장 결과) | Founder 플레이 점검 2026-11-27, PR #50 검토 | FS-NLB-01·06·07 | 충족 | 계산기 R11 PASS(184경우), `test_eventsys_budget`, `test_scene_fill_flow` 혼자 5월 |
| FR-NLB-02 | 이른 80은 비트를 막지 않고 사건 사이 배분으로 맞춘다. R1~R10(R3 시작 0·10, R9·R10 포함)이 계속 통과한다 | Founder 같은 점검, F83 | FS-NLB-02 | 충족 | `eventsys budget`(R3 시작 0·10 모두 9/20 이후) |
| FR-NLB-05 | 누가 +를 받는지는 규칙 하나가 정하고 데이터는 정책만 가진다(생성기·최종 게임과 같은 계약) | PR #50 검토 | FS-NLB-02 | 충족 | `ScoreFocusRuleTests`, `E_CAP_SLOTS` |
| FR-NLB-06 | 어떤 등장 결과에서도 사건이 결정 비트 2개 이상 + 마무리를 보인다. 새얀만 등장하면 1개 이상 | PR #50 검토, Founder 안 나 | FS-NLB-06 | 충족 | 계산기 R12 |
| FR-NLB-03 | 앞선 선택으로 정해지는 등장 히로인이 화면에 선다(3월 b6) | Founder 같은 점검 | FS-NLB-03·04 | 충족 | `test_present_roles`, Ren'Py 3월 걷기 화면 |
| FR-NLB-04 | 풀리지 않는 장면 등장 역할은 내보내기에서 조용히 사라지지 않는다 | 같음 | FS-NLB-05 | 충족 | `test_present_roles`, `yeardb.py check` |
| NFR-NLB-01 | 등장 해석은 데이터로만(시드 → 내보내기 → 비트 메타). 화면 코드에 캐스트 ID를 쓰지 않는다 | 공통 원칙 | FS-NLB-03·04 | 충족 | 코드 검토 |


## 자동 생성 파이프라인 · 대사와 장면 (2026-11-27)

| ID | 요구 | 출처 | 기능 | 상태 | 확인 |
|---|---|---|---|---|---|
| FR-GEN-01 | 반응 대사를 스크립트 + 모델로 만들고, 장면 채우기 작가와 같은 입력(장면·점수 표·유형 문서·말투 프로필·단계 범위)을 쓴다 | Founder 2026-11-27 | FS-GEN-01·03·04 | 충족 | `test_generation_pipeline` 패킷 v3, 설계도 7절 |
| FR-GEN-02 | 모델 출력은 우리 스키마로 검사하고 말투 검사기·점수 규칙을 통과한 것만 승인할 수 있다 | 같음, INGEST_DESIGN | FS-GEN-02·03 | 충족 | F021·G001 시험, 기존 agentq 시험 |
| FR-GEN-03 | 승인한 대사가 시드 → 내보내기 → 게임 파일에 들어가고, 시드를 다시 만들어도 남는다 | 같음 | FS-GEN-05 | 충족 | `test_lines_only_write_seed_and_rebuild`, 내보내기 차이(설계도 7절) |
| FR-GEN-04 | 승인 중 중단되어도 시드·원본·대기열이 어긋난 채 남지 않는다 | 커맨더(DB-06) | FS-GEN-06 | 충족 | `test_job_crash_then_recover`, `test_job_recover_refuses_foreign_edit` |
| FR-GEN-05 | 사건 템플릿에서 장면 초안을 만들고 장면 검사·계산기로 확인한 뒤 검토 대기열에 넣는다 | Founder 2026-11-27 | FS-GEN-07 | 충족 | `SceneDraft` 시험 4개, 설계도 7절 |
| FR-GEN-06 | 기존 350줄을 만든 기준(장면 분위기·단계 범위·말투)으로 자동 검토한 보고가 있다 | 같음 | FS-GEN-08 | 충족(모델 축은 실행 기록대로) | `line-review.md`, `LineReview` 시험 |
| FR-GEN-07 | 시험·시연은 녹음 재생으로 오프라인에서 돈다 | 커맨더 | FS-GEN-04 | 충족 | `--canned` 시험 |
| NFR-GEN-01 | 한 행에 쓰는 쪽은 하나, 점수 규칙은 한 곳, 새 작업 흐름 없음 | AGENTS.md, 공통 원칙 | FS-GEN-02·05 | 충족 | `test_rule_adapter_equals_seed_effects`, 코드 검토 |
| NFR-GEN-02 | 모델 binding(공급자·모델·노력)은 등록부 그대로, 몰래 바꾸지 않음. 영수증 기록 | AGENTS.md | FS-GEN-04 | 충족 | `ROUTE_ERROR`, F018 |

## 짧은 결말 (2026-11-27)

| ID | 요구 | 출처 | 대응 | 상태 | 확인 |
|---|---|---|---|---|---|
| FR-QUICK-01 | 루트 히로인이 모두 떠난 그 자리에서 남은 히로인 호감 80 이상이면 짧은 결말, 없으면 공통 조기 종료 | Founder 2026-11-27, RC12 | FS-QUICK-01·02 | 구현됨 | `test_quick_ending`, R13 |
| FR-QUICK-02 | 최고 호감이 우선이고 동점은 엔딩 표 순서. 미등장·이탈·탈락은 제외 | Founder 2026-11-27 | FS-QUICK-02 | 구현됨 | 계산기 8사례와 런타임 동등성 |
| FR-QUICK-03 | 건너뛸 수 있는 비트 뒤 대사는 앞 비트가 보였든 아니든 맞게 읽힌다. 해금일이 옮겨진 활동은 그 날짜 어느 때나 맞는 계절이다 | Founder 2026-11-27 | FS-QUICK-05 | 충족 | 원고 대조, Ren'Py 새얀 혼자 5월 걷기 화면, `scene-report --check` |
| FR-QUICK-04 | 예외 길은 계산기로 덮인다: 시나리오 갈래와 「모두 떠남」 날짜·갈래 수를 보고한다 | Founder 2026-11-27, 커맨더 | FS-QUICK-04 | 충족 | `budget` R13 PASS, `test_eventsys_quick_ending` |
| NFR-QUICK-01 | 예전 새얀 세이브는 상태를 유지하고 다음 사건 완료에서 새 규칙을 적용한다. Lua 슬라이스는 구조를 유지한다 | 저장 계약 | `save_migrations.json`, `lua_loader` | Python 검증됨 | `save_compat.py check`, 구조 지문, `test_quick_ending` |

## 원고 검토 관문 · 관계 원본 · 협업 검토 (2026-11-28)

| ID | 요구 | 출처 | 기능 | 상태 | 확인 |
|---|---|---|---|---|---|
| FR-GATE-01 | 생성 대사는 자동 검토 노드를 거쳐야 원고에 들어간다. 기준은 기존 대사 검토 기준(분위기·흐름, 규칙 점수·꼬리표에 맞는 어조, 관계·단계에 맞는 말투)이고 구현은 하나다 | Founder 2026-11-27 | FS-GATE-03 | 충족 | `GateOutput` 시험, 검토 비교 보고 |
| FR-GATE-02 | 통과한 후보는 원고로 승격되고(같은 줄 ID·등장 조건·`beat_id`), 생성·검토·결정 출처가 남고, 시드는 원고만으로 만들어진다 | 같음 | FS-GATE-05 | 충족 | `test_review_decide_promote_verify_revert` |
| FR-GATE-03 | 승격은 DB-06 job으로 하고 중단되면 되돌린다. 한 칸에 쓰는 쪽은 하나이고 `review verify`가 이를 본다 | 같음, DB-03·DB-06 | FS-GATE-05·06 | 충족 | `test_edit_pass_and_crash_rollback`, `test_override_row_moves_into_manuscript` |
| FR-GATE-04 | 협업 사이트에서 후보를 지금 원고·선택지·규칙 점수와 꼬리표·관계와 말투·자동 검토 옆에 보고 통과/거절/고쳐서 통과할 수 있고, 개발자 `collab pull`이 같은 승격 길로 반영한다 | 같음 | FS-GATE-07 | 충족(배포·실제 Supabase 왕복은 병합 뒤) | `CollabSide` 시험, 로컬 사이트·guard |
| FR-GATE-05 | 히로인마다 관계와 말투 수준 시간표를 미리 데이터로 정하고, 생성·검토·말투 검사가 그 한 곳을 읽는다. 빈칸은 질문으로 둔다 | 같음 | FS-GATE-01·02 | 부분 충족: 16명 중 3명 확정, 13명은 미정(`pendingCasts`, 질문으로 둠) | `RelationSource`·`PacketRelation` 시험, `voice relations --check` |
| FR-GATE-09 | 사람이 결정하기 전에 모델이 흐름 속에서 한 줄을 읽고, 읽기 결과와 제안 수정을 사이트에 보인다. 읽기가 통과하지 않은 줄은 사이트에 가지 않는다. 제안 수정은 국소 수정이어야 한다(FR-LED-01) | 같음 | FS-GATE-12 | 부분 충족 | `test_gate_reading`, `test_local_edit`, 실행 기록 `docs/portfolio/2026-11-28-editor-reading-cycle.md`, `docs/portfolio/2026-11-28-local-edit-revisions.md`. 캐시 기록 시험은 아직 없음 |
| FR-GATE-10 | 관계를 아직 정하지 않은 히로인도 같은 규칙 원본에서 관계와 말투 시간표를 제안받고, 제안은 출처와 함께 생성 표시로 남는다. 시드·사건·말투 프로필은 배우 배치 뒤에 붙인다 | 부분 충족 | FS-GATE-13 | 관계 검사 OK(생성 배역 예외 2개 명시), `test_relgen` 8개, 실행 기록 `docs/portfolio/2026-11-28-relation-proposals.md` |
| FR-GATE-11 | 생성 배역의 말투·초상·시드는 같은 방식으로 만들고 출처와 권리 상태를 남긴다. 게임 행동은 새 배역의 사건이 올라갈 때까지 바뀌지 않는다 | 부분 충족 | FS-GATE-14 | `yeardb check`·`relations --check`·Ren'Py lint 통과, 내보내기 시험 통과. 사건 주기 시험은 아직 없음 |
| FR-GATE-06 | 같은 패킷으로 여러 모델(Grok 4.6·4.7, Claude Opus·Sonnet·Haiku)을 같은 검사·검토에 돌려 비교하고 녹음으로 다시 돈다 | 같음 | FS-GATE-08·09 | 충족 | 시험 보고 두 개 |
| NFR-GATE-01 | 공개 사이트에 코드·비밀이 없다(`collab guard`). 로그인 없는 결정은 개발자 확인(`--accept-reviews`) 전에는 반영되지 않는다 | Founder 2026-11-26·27 | FS-GATE-07 | 충족 | guard 통과, `test_pull_lists_review_decisions_until_accepted` |
| NFR-GATE-02 | 등록부 기본 binding(`grok-4.6`·`xhigh`)은 바뀌지 않고, 경로는 명시할 때만, 대체 없음 | AGENTS.md, Founder | FS-GATE-08 | 충족 | `db/agent_registry.json` 변경 없음 |
| FR-GATE-07 | 규칙 점수 −5 반응은 Grok 경로와 Claude 경로가 모두 통과해야 자동 통과로 센다. 한 경로만 있으면 `needs_second_review`로 보이고 승격되지 않는다. 이 판정은 한 곳에서 계산해 목록·내보내기·결정·승격·검증이 같은 값을 읽는다 | F127 | FS-GATE-10 | 충족 | `test_review_gate`(`TwoRouteReview`) |
| FR-GATE-08 | 빠진 두 번째 경로는 그 후보에만 돌릴 수 있다(`gate review --needs-second`) | F127 | FS-GATE-11 | 충족 | `test_needs_second_runs_exactly_the_waiting_candidates` |\n

## 사건 표 · 새 히로인 한 바퀴 (2026-11-28)

| ID | 요구 | 출처 | 기능 | 상태 | 확인 |
|---|---|---|---|---|---|
| FR-EVT-01 | 파이프라인이 다루는 사건은 데이터(사건 표)이고, 도구는 사건 ID·접두사를 코드에 두지 않는다. 사건을 더하는 일이 표 한 줄과 사건 자료다 | Founder 2026-11-28 | FS-EVT-01·02 | 충족 | `test_event_table`, 기존 네 사건 출력 비교(설계도 확인 절) |
| FR-EVT-02 | 기존 네 사건의 출력(시드·`ranges`·`score-table`·계산기 R1~R13·패킷 해시·말투 보고)은 표로 옮긴 뒤에도 바이트 그대로다 | 같음 | FS-EVT-02 | 충족 | 기준 커밋과 같은 명령 출력 비교 |
| FR-EVT-03 | 새 히로인 한 명의 사건이 관계 → 사건 → 대사 → 편집자 읽기 → 협업 검토 → 원고 → 게임으로 한 번 이어진다 | 같음 | FS-EVT-03~07 | 충족(실행 기록) | `docs/portfolio/2026-11-28-new-heroine-cycle.md`, `test_new_heroine_cycle` |
| FR-EVT-04 | 계산기 규칙이 깨지면 숫자를 꾸미지 않고 배분으로 고친다. 새 사건이 기존 R1~R13 숫자를 바꾸지 않는다 | 같음 | FS-EVT-05 | 충족 | `eventsys budget` 전체 출력이 기준과 같음, `budget --heroines` |
| NFR-EVT-01 | 모델 경로·binding은 그대로(`grok-4.6`·`xhigh`, −5 둘째 경로 Claude), 대체 없음 | AGENTS.md | FS-EVT-06 | 충족 | 영수증 |

| FR-GATE-08 | 빠진 두 번째 경로는 그 후보에만 돌릴 수 있다(`gate review --needs-second`) | F127 | FS-GATE-11 | 충족 | `test_needs_second_runs_exactly_the_waiting_candidates` |

## main 복구 · #59 뒤 (2026-11-28)

| ID | 요구 | 출처 | 상태 | 확인 |
|---|---|---|---|---|
| FR-FIX-01 | 카탈로그에 배역이 더해지면 저장 호환 검사(`save_compat.py check`)가 통과하도록 인벤토리와 검토한 이전 줄(`castChanges` `add`)을 둔다. 순수 추가형임을 인벤토리 비교로 확인한다 | 런타임 저장 계약 4.3, FS-GATE-14 | 충족 | `save_compat.py check` exit 0, `test_save_contract`·`test_format5`·`test_event_merge` |
| FR-FIX-02 | 시험의 기대값은 현재 데이터(16명, 57사건, 179선택, 16 배우)와 같고, 합성 카탈로그는 진짜 배역·멤버 ID와 겹치지 않는다 | 같음 | 충족 | phase3·7·8·9 시험 exit 0 |
| FR-FIX-03 | 원고 관문 시험은 승격되지 않은 원고에서 시작하고, `review approve`는 원고 폴더를 시드 준비에 넘긴다 | F127, DB-03 | 충족 | `test_review_gate`·`test_generation_pipeline` OK(재녹음이 필요한 1건 건너뜀) |
| FR-FIX-04 | 화자는 멤버 색을 따르고 자기 `name_color`를 갖지 않는다 | scene-fill 이름표 규칙 | 충족 | `test_name_colors` |

## 국소 수정 읽기 · 모든 판 함께 · −5 서운함 · 승인 줄 거절 (2026-11-28)

| ID | 요구 | 출처 | 기능 | 상태 | 확인 |
|---|---|---|---|---|---|
| FR-LED-01 | 읽기의 수정은 읽기가 짚은 낱말·조사·구절만 고친다. 뜻·행동·대상·나머지 낱말·문장 순서·문장 수·되묻는 말의 종류를 바꾸거나 작은 수정 한도를 넘으면 수정을 버리고 초안을 둔다(`revise_rejected_overedit`). 확실하지 않으면 초안 | Founder 2026-11-28 (#3·#5·#12) | FS-LED-01·02 | 충족 | `test_local_edit`(받음 9, 막음 3), `test_gate_reading` |
| FR-LED-02 | 수정은 후보가 가진 모든 판에 같은 국소 수정으로 적용된다. 한 판이 빠지거나 판마다 다르면 수정을 버린다 | Founder 2026-11-28 (#4·#5·#6) | FS-LED-03 | 충족 | `test_local_edit.Tiers`, `test_gate_reading` |
| FR-LED-03 | 읽기는 명사·동사가 장면의 대상·행동에 맞는 구체적인 낱말인지, 높임이 관계·첫 만남 거리에 맞는지 본다. 고침도 국소이고 초안이 자연스러우면 초안을 고른다 | Founder 2026-11-28 (#12) | FS-LED-05 | 충족(규칙 글 + 프롬프트) | `docs/design/model-context/editing-rules.md`(E6), `db/prompts/editor_reading.v3.md`, 실행 기록 |
| FR-LED-04 | 생성은 규칙 점수 −5(`hurt`)에서 서운함이 줄 안에 보이게 쓰되 성격·말투 프로필을 지킨다. 검토의 −5 두 경로 규칙(F127)은 그대로 | Founder 2026-11-28 (#1·#8) | FS-LED-07 | 부분 충족: 프롬프트와 표본 생성 넷으로 확인(두 경로 자동 통과, 읽는 쪽 점수 3~4와 `tone:weak`가 남음), 표본이 작아 비율은 말하지 않는다 | `heroine_reaction.v6`, `test_new_heroine_cycle`(모아 재녹음), 실행 기록 |
| FR-LED-05 | 사람이 거절한 승인 줄(검토 관문 이전 승인)은 시드에서 빠진다. 한 칸에 쓰는 쪽은 하나이고 `review verify`가 이를 본다 | Founder 2026-11-28 (#1) | FS-LED-08 | 충족 | `test_review_gate` withdraw 둘 |
| FR-LED-06 | 모델이 지키는 편집 규칙(국소 수정, 행동·대상·뜻·문장 순서 유지, 같은 행동의 낱말로만, 모든 판 같은 수정, 초안 우선, 낱말 고르기, −5 서운함)은 모델 맥락 묶음의 한 글(`editing-rules`)에 있고 sha256으로 고정된다. 편집자 읽기와 반응 생성이 같은 글을 패킷으로 읽고 프롬프트는 규칙을 되풀이하지 않는다. 예시는 지어낸 줄이다 | Founder 2026-11-28 (구문 검사가 못 보는 동사 바꿈은 모델 맥락으로 통제) | FS-LED-09 | 충족 | `test_model_context`, `test_generation_pipeline`, `test_review_gate.ReadFlow`, `modelctx check` |
| FR-LED-07 | 읽기는 수정마다 span의 동사, 바꾼 동사, 같은 행동인지(`sameAction`)를 진술한다. 진술이 false이거나 글에 묶이지 않았거나 서로 맞지 않으면 수정을 버리고 초안을 둔다. 진술이 거짓인 true는 이 검사가 잡지 못한다(모델의 진술이지 검증이 아니다) | Founder 2026-11-28 (「줍다→던지다」류) | FS-LED-10 | 부분 충족: 형식은 강제, 진술의 참은 모델에 맡김 | `test_local_edit.Action`, `test_gate_reading`, 실행 기록 |
| NFR-LED-01 | 읽기 표 개정은 행을 지우지 않는다(옛 읽기는 `prompt_id` v1로 남는다). 사이트 공개 항목은 늘지 않는다(`reviewReading` 키 그대로) | AGENTS.md 비밀·공개 규칙 | FS-LED-06 | 충족 | `MigrateReadingTable`, `collab guard` |

## 등록 명령 · 사전 점검 · 협업 장 규칙 (2026-11-28)

| ID | 요구 | 출처 | 기능 | 상태 | 확인 |
|---|---|---|---|---|---|
| FR-REG-01 | 새 히로인과 새 히로인 사건은 한 명령(`db.tools.register`)이 한 거래로 더한다: ID 대조 → 정본 쓰기 길 → 파생 파일 재생성 → 저장 호환 초안 → 사전 점검 → 바뀐 파일만 한꺼번에 쓰기. 점검이 실패하면 아무것도 쓰지 않는다 | Founder 2026-11-28 | FS-REG-01·02·04 | 충족 | `db/tests/test_register.py`, 껍데기 사건 드라이런 21단계(PASS 20 + 무관한 공유 대기열 단계 HOLD) |
| FR-REG-02 | ID는 모든 등록부(시드, 사건 표, 템플릿, 관계 원본, 에이전트 등록부, 폐기 ID)와 대조하고 겹치면 어디인지 적고 멈춘다 | 같음(#59 `cast.02` 중복) | FS-REG-03 | 충족 | `test_register.Ids`, `register ids --check` |
| FR-REG-03 | 등록한 배역의 시드 행은 생성 배역의 시드 행과 같다(같은 쓰기 코드) | 같음 | FS-REG-02 | 충족 | `test_registering_cast_14_again_reproduces_her_seed_rows` |
| FR-REG-04 | 배역이 더해지면 저장 호환 인벤토리와 승인 줄 초안을 쓰고, 승인 근거는 사람이 적을 때까지 점검이 실패한다 | 같음(빠진 인벤토리), 런타임 계약 4.3 | FS-REG-05 | 충족 | `save_compat.py draft`·`check`, `HOLD` 규칙 `test_verify` |
| FR-REG-05 | 병합 전 점검은 한 줄이고 한 표다(21단계, 종료 코드, 초). 시드·등록부·내용을 건드린 PR은 그 표를 붙인다. Ren'Py 없이 끝나고 시험이 다시 쓴 증거 파일을 되돌린다 | 같음(넓은 점검 없는 병합), `DESIGN_REVIEW_PROCESS.md` 4절 | FS-REG-06 | 충족 | `scripts/premerge.sh`(21단계, 약 60초, #63 병합 뒤 21 PASS; 공유 검토 대기열을 다른 세션이 바꾸는 동안은 `review verify` 한 단계가 FAIL일 수 있다) |
| FR-REG-06 | 시험의 기대값은 개수를 새로 박지 않고 데이터(사건 표·시드·짧은 결말 원본)에서 나온다. 옛 연간 모듈 묶음 시험의 원본 지문은 현재 `year.json`에 맞춰 다시 박는다 | 같음(개수를 박은 시험) | FS-REG-08 | 충족 | phase3·5·7 시험 exit 0 |
| FR-REG-07 | 협업 변경함의 장·장면 규칙은 사건 표에서 만든 조회표가 정한다. 새 사건에 마이그레이션이 필요 없고, 배포된 조회표와 표의 차이를 읽기만 해서 보고한다. 익명 권한은 변경함 삽입·조회, 조회표 조회뿐이다 | 같음(제약이 네 사건을 박아 HTTP 400) | FS-REG-09 | 충족(원격 적용 대기) | `test_collab_chapters.py`, `collab chapters check` |
| FR-REG-08 | 껍데기로 등록된 사건은 장면 초안이 없어도 원고 관문·말투 보고·사이트·관계 검사를 깨지 않는다 | 같음 | FS-REG-10 | 충족 | 껍데기 상태 사본에서 원고 관문·생성 파이프라인 시험 통과 |
| NFR-REG-01 | 등록 명령은 모델을 부르지 않고 원격에 쓰지 않으며 `.env`를 열지 않는다. `collab chapters sync --apply`·마이그레이션 적용은 명시한 사람 몫이다 | AGENTS.md, Founder | FS-REG-04·09 | 충족 | 코드 읽기, 시험의 가짜 클라이언트 |

## 줄 그래프 · 사건 하나에서 반응 대사 전부 (2026-11-29)

| ID | 요구 | 출처 | 기능 | 상태 | 확인 |
|---|---|---|---|---|---|
| FR-LGR-01 | 사건 표의 사건 하나를 주면 그 사건의 모든 비트 · 모든 선택지(규칙 점수 +5·0·−5) · 나오는 모든 히로인의 반응 대사 후보가 한 번의 실행으로 대기열에 들어간다. 만들지 않는 칸(스테이지 분할 비트, 규칙 점수가 없는 선택지)은 보고에 이유와 함께 적는다 | Founder 2026-11-29 | FS-LGR-01·03 | 충족 | `test_line_graph`(모아 6줄, 7월 33줄), 실제 실행 두 사건 |
| FR-LGR-02 | 기존 검사는 하나의 구현으로 남는다: 형식 파서(`validate_parsed`), 말투 검사, 점수·꼬리표 검사, 두 경로 검토(`review_state`), 내보내기 필터, 승격 job. 그래프는 이것들을 부르기만 한다 | Founder 2026-11-29 | FS-LGR-04·06·08·12 | 충족 | `test_line_batch`, 기존 `test_agentq_*`·`test_review_gate`·`test_gate_reading` |
| FR-LGR-03 | 생성과 읽기는 **묶지 않는다**(Founder 2026-11-29): 생성은 히로인 × 비트마다 1회(초안 하나), 검토는 사건당 1회(걸러내기), −5가 있을 때만 Claude 1회, 읽기는 후보마다 1회. 형식 오류·길 실패 재시도는 호출마다 최대 1회, 다시 쓰기는 칸마다 최대 1회. 호출 수·시간·토큰은 노드별로 기록되어 보고에 나온다 | Founder 2026-11-29 | FS-LGR-03·05·06·10·11·13·18 | 충족 | `test_line_graph`(호출 수·재시도·재생성 예산), 실행 보고 |
| FR-LGR-04 | 같은 입력의 재실행은 모델을 부르지 않고(입력 해시 캐시), 멈춘 실행은 멈춘 노드에서 이어 간다 | AGENTIC_WORKFLOW_REFERENCE §5(멱등) | FS-LGR-01 | 충족 | `test_line_graph.test_a_rerun…`, `…resumed_at_that_node` |
| FR-LGR-05 | 사람이 결정하기 전에는 승인·승격·결정이 일어나지 않는다. 중단 지점(`human`)에서 사이트 결정을 기다리고, 승격은 기존 job으로만 한다 | 원고 검토 관문(F127~F133) | FS-LGR-12 | 충족 | `test_line_graph.HumanAndPromotion` |
| FR-LGR-06 | 모든 실행·노드는 모델·effort·입력/출력 해시·시간·판정 개수·모델 실행 ID·승격 job과 함께 `agent.db`에 남고 `review verify`가 읽는다 | Founder 2026-11-29 | FS-LGR-13 | 충족 | `test_line_batch.GraphRecords`, `review verify` |
| FR-LGR-07 | 사이트와 내보내기는 현재 읽기 프롬프트(`editor_reading.v7`)로 읽은 후보만 쓴다 | 감사 5번 | FS-LGR-12 | 충족 | `test_line_batch.SiteExport`, `test_review_gate.ReadFlow` |
| FR-LGR-08 | 사이트 결정은 검토자 이름(변경함 `author`)을 남기고 `collab pull`을 돌린 계정은 따로 남긴다 | 감사 8번 | FS-LGR-14 | 충족 | `test_line_batch.SiteExport` |
| FR-LGR-09 | 후보는 본문 단위 종류(`unit_kind`)를 갖는다. 지금은 `reaction`만 만든다 | Founder 2026-11-29 | FS-LGR-15 | 충족(자리만) | `test_line_batch.QueueSchema` |
| FR-LGR-10 | 자동 검토는 한국어가 말로 자연스러운지(`natural` 축)를 본다: 어색한 낱말·동사, 틀린 조사·어미, 번역투, 서술이 말에 샘, 이유 없이 끼운 장면 사물, 억지 비유. misfit는 fail이다 | Founder 2026-11-29 | FS-LGR-07 | 충족 | `test_line_batch.ReviewV2`·`GenerationInputs`, 실제 실행 |
| FR-LGR-11 | 현재 프롬프트의 검토 점수가 3 이하(−5는 두 경로 중 낮은 점수)이면 자동 상태는 `needs_human`(「사람 확인」)이다. 한 곳(`review_state`)에서 계산하고 `list`·`export`·`decide`·`promote`·`review verify`가 같이 읽는다. 기계 거절이나 다시 쓰기가 아니고, 사람의 결정이 해소다 | Founder 2026-11-29, F127 | FS-LGR-08·09 | 충족 | `test_line_batch.ReviewV2`, `test_line_graph` |
| FR-LGR-12 | 생성은 `heroine_reaction.v5` 프롬프트 그대로(−5 문장을 더한 v8을 쓰지 않는다)이고 **기본은 한 (히로인, 비트)마다 초안 하나**다(v5 때의 길). 독립 초안 N개(`--drafts N`, `sample_index`)와 검토 점수로 칸마다 고르기(best of N)는 선택이며, 그때 나머지는 `superseded`(사유를 `review_log`에), 고름은 `graph_step`에 기록된다 | Founder 2026-11-29(최종) | FS-LGR-03·17 | 충족 | `test_line_graph.BestOfThree`·`FinalChain`, `test_line_batch.GenerationInputs`, 실제 실행 |
| FR-LGR-13 | 자동 검토는 점수 계급마다 다른 기준을 갖는다(`manuscript_gate.v3`의 `tone` 축): +5는 그녀의 목소리로 정말 기쁘고 플레이어가 한 말에 반응하며 과장·일반 감사가 아니다, 0은 담담하고 장면을 이어 가며 차갑지도 몰래 상처받지도 않는다, −5는 서운함이 주저·물러남·작은 반박·바뀐 계획으로 드러나며 감정을 이름으로 말하지 않는다(말하면 적어도 weak, 그냥 받아들임은 misfit). 두 길(grok·Claude)이 같은 프롬프트를 쓰고 −5는 둘 다 필요하다(F127). **검토는 걸러내기만 한다**: fail은 한 번 다시 쓰고 점수 3 이하는 사람 확인이며 초안 사이의 선택에는 쓰지 않는다 | Founder 2026-11-29(최종) | FS-LGR-06·07·11 | 충족 | `test_line_graph.FinalChain`, `test_line_batch.GenerationInputs`, 실제 실행 |
| FR-LGR-14 | 기본 읽기는 `editor_reading.v7`: `editor_reading.v1`의 글 그대로이고 답을 설명하는 줄만 바뀌어 말투 판이 둘인 후보도 판마다 고친 줄을 받는다(가이드 문장을 더하지 않는다). 읽기의 수정은 사이트에 제안 줄로 가고 사람이 결정한다 | Founder 2026-11-29(최종) | FS-LGR-10 | 충족 | `test_line_batch.GenerationInputs`(v1과의 차이), `test_line_graph.FinalChain` |
| FR-LGR-15 | 규칙 점수가 없는 선택지는 생성 패킷에 넣지 않는다(F005가 날 수 없다). 보고에 `NOT_GENERATED`와 이유로 적는다 | Founder 2026-11-29(최종) | FS-LGR-03 | 충족 | `test_line_graph.UnscoredOptions`, `test_line_batch.GenerationInputs` |
| FR-LGR-16 | 길 실패(네트워크·재시도 기한·종료 코드 0이 아님·완료되지 않은 실행)와 형식 실패를 가른다: 길 실패는 같은 입력(정정 문단 없음, 같은 입력 해시)으로 한 번 다시 부르고 형식 실패는 정정 문단과 함께 한 번 다시 부른다. 보고에 따로 센다 | Founder 2026-11-29(최종) | FS-LGR-05 | 충족 | `test_line_graph.FinalChain` |
| FR-LGR-17 | 실행은 노드마다·호출마다 벽시계 시간, 모델 시간, 길이 알리는 토큰(모르면 null), 캐시 적중, 답이 실패해 같은 입력으로 다시 부른 읽기(`reReads`)를 기록하고 보고한다. 모델 입력 글을 바꾸지 않는다 | Founder 2026-11-29(최종) | FS-LGR-13·18 | 충족 | `test_line_graph.FinalChain`, `HeroineShortEvent`(읽기 재호출) |
| NFR-LGR-01 | 변경은 더하기만 한다: 새 표 셋, 후보·읽기·결정·검토 열 하나씩, 새 프롬프트(`heroine_reaction.v7`·`v8`(v8은 기록), `editor_reading.v4`·`v5`·`v6`·`v7`(v7 = v1의 글), `manuscript_gate.v2`·`v3`; 옛 파일은 그대로). 옛 큐는 열기만 해도 올라가고 옛 코드가 읽고 써도 깨지지 않는다 | Founder 2026-11-29 | FS-LGR-09·13·14·15 | 충족 | `test_line_batch.QueueSchema`·`ReviewV2`, `test_agentq_review`·`test_f20_queue` |
| NFR-LGR-02 | LangGraph는 그래프 실행 진입(`python3.14`)에만 필요하다. 나머지 `agentq` 도구와 노드 코드는 어느 Python에서도 돈다. `db.tools.verify`가 두 시험 묶음을 모두 돈다 | Founder 2026-11-29 | FS-LGR-01 | 충족 | `db.tools.verify` 표 |

## 공유 모델 맥락 · 확장 생성 틀 (설계 PR 0, 2026-11-30, Founder 검토 반영)

설계만 있는 요구다. 상태는 모두 「미충족(설계)」이고 확인 방법 칸이 그 요구를 증명할 구현 PR을 적는다(설계서 17절).

| ID | 요구 | 출처 | 기능 | 상태 | 확인 |
|---|---|---|---|---|---|
| FR-MCX-01 | 관계 이름은 F134 표 하나(모두 같은 5행)에서 나오고 패킷·검토·읽기·사이트가 같은 함수(`relations.spec`)로 읽는다. 말투 수준 판정은 바뀌지 않는다 | F134 | FS-MCX-01 | 충족(PR 1: 표와 제공 함수. 읽는 쪽은 PR 4·5·7) | `db/tests/test_relation_table.py`(마이그레이션 내리기·올리기와 내보내기 해시, 시드 CHECK, `spec`·첫 만남 전, `stages.csv`, 지금 패킷의 관계 블록, 말투 보고 바이트 같음), `voice relations --check` |
| FR-MCX-02 | 카드는 모델이 초안하고 사람이 승인한다. 카드는 점수도 감정도 정하지 않는다: 히로인별 감정은 규칙이 계산한 읽기 전용 칸이고(F173) 규칙 꼬리표와 다르면 승인되지 않는다 | F135, F173 | FS-MCX-02·03 | 충족(PR 2: 검사·승인 길, PR 3: 모델 초안·사람 결정에서 멈춤, option_card.v2 감정 칸) | `db/tests/test_generation_frame_storage.py` `CardContract`(`test_emotion_is_the_rules_fact`, v1 초안의 C005·C006)·`CardQueueAndPromote`(검사 실패 카드 승인 거절 K005, 옛 대기열 넓히기), PR 3 실제 7월 · 2026-12-01 Grok v2 실행 |
| FR-MCX-03 | 엉킨 선택지(7월 b3 선택지 b)는 선택지 카드에서 `tangled`로 걸리고 그 선택지의 줄 생성이 멈춘다 | F135, F148 | FS-MCX-03 | 충족(PR 3) | `test_card_stage`(보류 선택지는 줄 그래프 계획에서 빠짐), PR 3 7월 실제 실행 |
| FR-MCX-04 | 줄 생성 입력은 상황(카드·대본·관계)과 성격(페르소나 요약·말투) 두 가지이고, 반응 형태 목록은 지침 문장이 아니라 계약 칸이다 | F135 | FS-MCX-04 | 충족(PR 4) | `test_line_context.test_blocks_and_hashes`(블록 3은 관계 종류·달·단계 범위만, 블록 1~5 해시는 대본과 따로), 프롬프트 `heroine_reaction.v10` |
| FR-MCX-05 | 한 호출은 히로인 하나 × 사건 전체이고 히로인을 섞지 않는다. 저장은 칸마다다 | F136 | FS-MCX-05 | 충족(PR 4) | `test_line_context.test_cells_order_and_candidates`, A/B 보고(포트폴리오) |
| FR-MCX-06 | 비트에 선 히로인 모두의 줄을 만들고, 말로 반응할 2명은 런타임이 고른다 | F137, EV35 | FS-MCX-06 | 미충족(설계) | PR 6 `test_scene_fill_flow`, 런타임 시험 |
| FR-MCX-07 | 감정 이동으로 실제 준 점수가 기본 점수와 다른 칸은 그 값에 맞는 변형 줄이 있고, 런타임이 실제 준 점수로 고른다 | F138, F149, F150 | FS-MCX-07 | 미충족(설계) | PR 4 생성, PR 6 런타임 걷기 |
| FR-MCX-08 | 단계 비트의 단계 줄이 승격·시드·내보내기·런타임까지 지나가고 사건마다 여러 단계 비트를 둘 수 있다 | F139 | FS-MCX-08 | 미충족(설계) | PR 6 `save_compat check`, 걷기 |
| FR-MCX-09 | 변형 키 하나의 글이 생성부터 런타임까지 같은 칸을 가리키고, 런타임은 가장 구체적인 키 → 기본 줄 순으로 고른다 | F140, F157 | FS-MCX-09 | 부분(PR 2: 키와 agent DB) | `test_generation_frame_storage` `QueueV4.test_variant_keys`·`test_one_approved_per_cell_counts_the_variant_key`, PR 6 런타임 시험 |
| FR-MCX-10 | 검토와 읽기는 생성과 같은 `contextHash`를 읽고 같은 반응 형태 목록을 쓴다 | F141 | FS-MCX-10 | 충족(PR 5) | `test_gate_context`(해시 일치·`CONTEXT_MISMATCH`·「대본 바뀜」), 실제 실행의 생성·검토·읽기 해시 표 |
| FR-MCX-02 | 카드는 모델이 초안하고 사람이 승인한다. 카드는 점수를 정하지 않으며 편함/부담 방향이 `ruleDelta`와 어긋나면 사람에게 간다 | F135 | FS-MCX-02·03 | 부분(PR 2: 방향 검사·승인 길. 모델 초안은 PR 3) | `db/tests/test_generation_frame_storage.py` `CardContract`·`CardQueueAndPromote`(C005·C006, 검사 실패 카드 승인 거절 K005), PR 3 실제 7월 |
| FR-MCX-03 | 엉킨 선택지(7월 b3 선택지 b)는 선택지 카드에서 `tangled`로 걸리고 그 선택지의 줄 생성이 멈춘다 | F135, F148 | FS-MCX-03 | 미충족(설계) | PR 3 7월 실행 |
| FR-MCX-04 | 줄 생성 입력은 상황(카드·대본·관계)과 성격(페르소나 요약·말투) 두 가지이고, 반응 형태 목록은 지침 문장이 아니라 계약 칸이다 | F135 | FS-MCX-04 | 미충족(설계) | PR 4 프롬프트·패킷 시험 |
| FR-MCX-05 | 한 호출은 히로인 하나 × 사건 전체이고 히로인을 섞지 않는다. 저장은 칸마다다 | F136 | FS-MCX-05 | 미충족(설계) | PR 4 `test_line_graph`, A/B 보고 |
| FR-MCX-06 | 비트에 선 히로인 모두의 줄을 만들고, 말로 반응할 2명은 런타임이 고른다 | F137, EV35 | FS-MCX-06 | 충족(PR 6) | `test_generation_frame_game` `test_three_heroines_may_react_and_all_are_reaction_lines`·`test_one_reaction_line_per_option_and_heroine`, `test_variant_lines` `test_every_reaction_line_is_a_reaction_node`, `test_event_flow`(EV35) |
| FR-MCX-07 | 감정 이동으로 실제 준 점수가 기본 점수와 다른 칸은 그 값에 맞는 변형 줄이 있고, 런타임이 실제 준 점수로 고른다 | F138, F149, F150 | FS-MCX-07 | 부분(PR 6: 런타임 적용·고르기. 변형 줄 글은 PR 4·5) | `test_variant_lines` `EmotionShift`·`Variants`, `test_generation_frame_game` 거절(닿지 않는 `given`), Ren'Py 걷기(7월 b5 b 새얀 `given=0`) |
| FR-MCX-08 | 단계 비트의 단계 줄이 승격·시드·내보내기·런타임까지 지나가고 사건마다 여러 단계 비트를 둘 수 있다 | F139 | FS-MCX-08 | 충족(PR 6) | `test_generation_frame_game` `TwoStageBeats`·`test_variants_become_keyed_lines_folded_into_the_base_line`·`test_f168_interior_stage_and_f169_base`, `save_compat check`, Ren'Py 걷기(루아 `stage=20`) |
| FR-MCX-09 | 변형 키 하나의 글이 생성부터 런타임까지 같은 칸을 가리키고, 런타임은 가장 구체적인 키 → 기본 줄 순으로 고른다 | F140, F157 | FS-MCX-09 | 충족(PR 6: 원고 → 시드 → 내보내기 → 런타임. 사이트 표시는 PR 7) | `test_generation_frame_storage` 변형 키, `test_generation_frame_game` `PromotionSlot`, `test_variant_lines` `test_most_specific_key_wins` |
| FR-MCX-10 | 검토와 읽기는 생성과 같은 `contextHash`를 읽고 같은 반응 형태 목록을 쓴다 | F141 | FS-MCX-10 | 미충족(설계) | PR 5 해시 일치 시험 |
| FR-MCX-11 | 협업 사이트에서 줄 옆에 카드·관계·단계·변형이 보이고 카드를 고치고 승인할 수 있다. 선택지 카드의 감정은 규칙이 정한 이름으로 보이기만 한다(F173) | F143, F173 | FS-MCX-12 | 충족(PR 7 로컬 미리보기·시험. 배포·Supabase 마이그레이션 적용·실제 왕복은 별도 승인 뒤) | `db/tests/test_collab_cards.py`(카드 블록·감정 이름과 옛 v1 느낌 표시·guard·변형 이름·op 검사와 규칙 칸 읽기 전용·`pull --accept-cards`·변경함 op 목록), `test_review_gate` `test_export_queue`, 오프라인 `collab site --allow-empty-config` + `collab guard`, 로컬 화면 `docs/design/generation-frame/evidence/pr7-site/` |
| FR-MCX-12 | 서술·선택지 글·도입 첫마디·결론 줄·한마디가 같은 검사·검토·읽기 길로 후보가 된다 | F144 | FS-MCX-13 | 부분(PR 4: 도입 첫마디 · 결론 줄, PR 8: 한마디. 서술 · 선택지 글은 아직) | `test_aside`, `test_gate_context` |
| FR-MCX-13 | 지금은 빈칸만 만든다. 손으로 쓴 줄이 있는 칸의 후보는 만들지 않는다 | F147 | FS-MCX-15 | 충족(PR 4) | `linegen` 보고 `NOT_GENERATED … manuscript line`, `test_line_context` |
| FR-MCX-14 | 사건 카드는 앞 맥락을 물려받는다(`carryIn`: 앞 사건이 끝난 모습, 히로인별 닿는 지난 결론·끝 감정·꺼낼 수 있는 기억·관계 범위). 상태·바람은 `carryIn`과 상황에서 쓰고, 진행은 비트마다 다음 비트에 넘기는 것을 적는다. 선택지 카드와 줄 맥락이 이 칸을 읽는다 | F158 | FS-MCX-02·03·04·18 | 부분(PR 2: 계산기 `carry_in`과 결정적 칸 검사 C012. 카드 글은 PR 3) | `test_generation_frame_storage` `Calculator.test_carry_in_on_entry_rows`·`CardContract.test_repository_checks_catch_stale_and_changed_fields`, PR 3 카드 검사 |
| FR-MCX-15 | 비트 본문의 히로인 말과 대화 선택 답도 틀이 만든다. 사건 1회는 발화 계획(요지)만 쓰고, 히로인의 말은 그 히로인의 호출이 쓴다. 한 사건 안은 자리 순서대로 부르고 뒤 히로인은 앞 히로인의 줄을 본다. 선택지 카드는 선택 앞 발화를 담는다 | F155, F159 | FS-MCX-03·13·16 | 부분(PR 3 `leadIn`, PR 4 대본·순서. 대화 선택 답은 아직) | `test_card_stage`, `test_line_context.test_later_heroine_reads_the_earlier_drafts` |
| FR-MCX-16 | 선배·조교라는 것이 이 사건에서 그녀의 자리를 어떻게 바꾸는지는 고정 문장이 아니라 그녀의 히로인 × 사건 호출이 생성한다. 관계 종류는 데이터로만 들어가고, 같은 호출이 `relationRead` 한 줄을 내 실행과 함께 저장되며, 사이트와 검토·읽기가 그것을 보고 줄을 판단한다 | F151 | FS-MCX-17 | 부분(PR 4 생성·저장·검사, PR 7 사이트 표시. 관문 PR 5) | `test_line_context.test_reply_checks`, `agent_run.relation_read`, `test_collab_cards` `CellView`(시험용 값) |
| NFR-MCX-01 | 점수 계산은 `rules.score` 하나다. 카드·런타임은 점수 규칙을 다시 구현하지 않는다 | 원칙(규칙의 정본은 하나), F138 | FS-MCX-03·07 | 부분(PR 2: 카드의 `ruleDelta`·`closedByFocus`·`reachableGiven`은 `rules.score`에서 복사하고 검사가 비교) | `test_eventsys_rules`, `test_eventsys_parity`, `test_generation_frame_storage` C012 |
| NFR-MCX-02 | 승인 카드는 시드 표가 정본이고(시드 → 콘텐츠 DB → 검사 → 내보내기), `extra_json`·원고 파일·`year.json`에 들어가지 않는다. 카드 표는 내보내지 않고 DB-10에서 production-only다 | F142, F152 | FS-MCX-11 | 충족(PR 2) | `test_generation_frame_storage` `FilledCardsAreNotExported`(카드가 찬 시드의 내보내기 파일 전부·세이브 지문 같음), `Migration016`(보고 `outputChange: false`), `yeardb check`, `migrate --check` |
| NFR-MCX-03 | 변형은 더하기만 한다: 노드 ID 그대로, 변형 글은 T, 런타임 상태는 세이브 판 7에 더하기만 | F139, F140 | FS-MCX-08·09 | 미충족(설계) | PR 6 `additive_compatible`, 옛 세이브 열기 |
| NFR-MCX-04 | 모든 콘텐츠 열은 `year.json` 경로(S·T·D) 또는 production-only로 분류되고 미분류는 사전 점검이 막는다 | F145, F153 | FS-MCX-14 | 부분(PR 2: 카드·관계 표가 production-only. 전체 경로 표와 미분류 실패는 PR 6) | `test_generation_frame_storage.test_impact_names_card_tables_production_only`, PR 6 `db.tools.verify` |
| NFR-MCX-05 | 프롬프트 블록은 캐시에 유리한 순서(바깥 → 안)이고, 검토는 걸러내기만 하며 초안은 하나다 | F146 | FS-MCX-04 | 부분(PR 4: 블록 순서·초안 하나. 캐시 적중은 A/B 보고) | A/B 보고의 `cache_read_input_tokens`(포트폴리오) |
| FR-MCX-15 | 비트 본문의 히로인 말과 대화 선택 답도 틀이 만든다. 사건 1회는 발화 계획(요지)만 쓰고, 히로인의 말은 그 히로인의 호출이 쓴다. 한 사건 안은 자리 순서대로 부르고 뒤 히로인은 앞 히로인의 줄을 본다. 선택지 카드는 선택 앞 발화를 담는다 | F155, F159 | FS-MCX-03·13·16 | 미충족(설계) | PR 3 `leadIn`(7월 b2), PR 4 대본 시험 |
| FR-MCX-16 | 선배·조교라는 것이 이 사건에서 그녀의 자리를 어떻게 바꾸는지는 고정 문장이 아니라 그녀의 히로인 × 사건 호출이 생성한다. 관계 종류는 데이터로만 들어가고, 같은 호출이 `relationRead` 한 줄을 내 실행과 함께 저장되며, 사이트와 검토·읽기가 그것을 보고 줄을 판단한다 | F151 | FS-MCX-17 | 미충족(설계) | PR 4 출력 검사·저장, PR 5 관문 패킷, PR 7 사이트 |
| NFR-MCX-01 | 점수 계산은 `rules.score` 하나다. 카드·런타임은 점수 규칙을 다시 구현하지 않는다 | 원칙(규칙의 정본은 하나), F138 | FS-MCX-03·07 | 충족(PR 6: 게임의 감정 이동도 `rules.score`가 낸 행을 찾기만 한다) | `test_variant_lines` `test_table_is_the_rule`(모든 칸 × 감정 × 기본 점수 × 호감 = `rules.score`), `test_generation_frame_game` `test_emotion_shift_tables_are_the_score_table_rows`, 계산기 R1~R13 바이트 같음 |
| NFR-MCX-02 | 승인 카드는 시드 표가 정본이고(시드 → 콘텐츠 DB → 검사 → 내보내기), `extra_json`·원고 파일·`year.json`에 들어가지 않는다. 카드 표는 내보내지 않고 DB-10에서 production-only다 | F142, F152 | FS-MCX-11 | 충족(PR 2) | `test_generation_frame_storage` `FilledCardsAreNotExported`(카드가 찬 시드의 내보내기 파일 전부·세이브 지문 같음), `Migration016`(보고 `outputChange: false`), `yeardb check`, `migrate --check` |
| NFR-MCX-03 | 변형은 더하기만 한다: 노드 ID 그대로, 변형 글은 T, 런타임 상태는 세이브 판 7에 더하기만 | F139, F140 | FS-MCX-08·09 | 충족(PR 6: 변형·감정 이동·판 7은 더하기만. EV35를 켠 `rules.reactionSpeakers`는 규칙 지문을 바꿔 검토된 `mapped`·`applyForward` 이전 줄로 옮김) | `test_variant_lines` `test_variant_and_shift_part_is_additive`·`test_schema_6_save_loads_as_7`, `test_save_contract`, `save_compat check` |
| NFR-MCX-04 | 모든 콘텐츠 열은 `year.json` 경로(S·T·D) 또는 production-only로 분류되고 미분류는 사전 점검이 막는다 | F145, F153 | FS-MCX-14 | 충족(PR 6) | `yeardb export-paths --check`(verify 단계), `test_generation_frame_game` `ExportPathsDB10`, `test_change_mgmt` 8 |
| NFR-MCX-05 | 프롬프트 블록은 캐시에 유리한 순서(바깥 → 안)이고, 검토는 걸러내기만 하며 초안은 하나다 | F146 | FS-MCX-04 | 미충족(설계) | PR 4 `graph_step` 캐시 적중 |
| NFR-MCX-06 | agent DB 판이 올라가도 옛 대기열의 행·ID·검토·읽기·결정·그래프 기록이 그대로이고, 다시 만들기 전 바이트가 백업에 남는다. 옛 판의 쓰기 길(슬롯 열을 모르는 줄 넣기)도 깨지지 않는다 | 원칙(저장 호환), F157 | FS-MCX-09·13 | 충족(PR 2) | `test_generation_frame_storage` `QueueV4`(행·ID·외래 키·`.v3.bak` 바이트, 옛 쓰기 길), 실제 `agent.db` 사본 다시 만들기 |
| NFR-MCX-07 | 세이브의 정의는 런타임 세이브 계약 한 곳이다. 손으로 맞추는 두 번째 정의(플레이 거울 표)를 두지 않는다 | F145, F153 | FS-MCX-14 | 충족(PR 9) | `db/tests/test_retire_play_mirror.py`(스키마에 없음·코드가 부르지 않음·마이그레이션 018 바이트 같음), `migrate --check` |
| NFR-MCX-08 | 감정이 장면에 맞는지는 모델 검토가 판단하고 고친다. 코드는 값과 허용 점수만 본다. 고침은 규칙이 읽는 데이터 한 곳(`emotion_override`)에 있고, 게임 실행 중에는 모델을 부르지 않는다. 고침마다 run · 이유 · 되돌리기가 남는다 | F175 | FS-MCX-16 | 충족(PR 10 규칙 · PR 11 검토) | `db/tests/test_emotion_override.py`(우선순위·none·점수 그대로·내보내기 행·남은 행·마이그레이션 019), `db/tests/test_emotion_review.py`(카드 사실이 고침을 따름 · v5 답 모양 · 반영·거절·Founder·되돌리기 · 저장소 시드 거절 · 카드 메모 K102) |
| NFR-MCX-09 | v10 줄의 자동 검토는 한 번(히로인 × 사건)이고, 편집자의 고친 줄은 원래 줄과 함께 기록된다. 코드는 고친 줄의 모양과 말투 검사만 하고, 걸리면 원래 줄을 쓴다 | F176 | FS-MCX-17 | 충족(PR 12) | `db/tests/test_emotion_review.py`(OneReviewTest), `test_gate_context`(v6 · 읽기 생략), `test_aside` |
| NFR-MCX-10 | 공개 사이트의 카드 칸은 허용 목록만 지난다(규칙 값·해시·출처·차례 ID 없음). 카드 글은 원고(lines) 파일에 들어가지 않고, 카드 변경은 카드 대기열과 `card promote` job만 쓴다. 사이트를 만든 뒤 바뀐 카드는 결정되지 않는다 | F143, F152 | FS-MCX-12 | 충족(PR 7) | `test_collab_cards`(`test_guard_refuses_rule_values_and_nested_structure_in_cards`, `test_accept_revises_decides_and_promotes`의 lines 바이트 같음, `test_stale_and_refused_cards_leave_the_queue_alone`) |
| NFR-MCX-11 | 모델이 읽는 규칙 하나는 모델 맥락 묶음의 원본 한 곳에만 있다. 프롬프트는 그 글을 받고 되풀이하지 않으며, 규칙이 바뀌면 그 절을 다시 쓰고(덧붙이지 않음) 묶음을 다시 고정한다. 규칙이 바뀌면 입력 해시가 바뀌어 새 호출이 된다 | F177 | FS-MCX-18 | 충족 | `test_model_context.WordChoice` |
| NFR-MCX-12 | 켜는 감정은 데이터 한 열(`emotion.enabled`)로 정한다. 감정을 다시 켜는 데 코드 고침이 필요 없고, 꺼진 감정의 정의 · 이동 규칙 · 줄은 남는다 | F178 | FS-MCX-19 | 충족 | `test_eventsys_rules.SwitchTests`, `test_emotion_review.SwitchTest` |
