# 설계 검토와 PR 진행 방식

Status: current · 2026-11-25 (Founder 지시)
Owner: 커맨더 세션

Founder 지시 요지: 구현할 것을 다 한 뒤 테스트 전에 설계와 구현을 검토한다. PR을 하나씩 열고, 그래프 단위로 시각화한 설계도로 Founder가 이해하고 검토한 뒤 main에 하나씩 병합한다. 설계서는 양식으로 고정하고, 설계를 바꿀 때 설계서·위키·설계도를 같이 바꾼다. 설계가 모두 병합된 뒤 순차적으로 제작한다(에이전트 말투 실행 포함). 된 것부터 진행한다.

## 1. PR 하나에 들어가는 것 (설계 PR 꾸러미)

PR 하나는 「한 파트」다. 꾸러미가 다 있어야 PR을 연다.

| 구성 | 위치 | 양식 |
|---|---|---|
| 바뀐 설계·코드 | 각 파트 폴더 | — |
| 기능명세 | `docs/specs/FUNCTIONAL_SPEC.md`의 그 파트 절 | [templates/FUNCTIONAL_SPEC_SECTION.md](../templates/FUNCTIONAL_SPEC_SECTION.md) |
| 요구사항 | `docs/specs/REQUIREMENTS.md`의 그 파트 행 | [templates/REQUIREMENTS_ROWS.md](../templates/REQUIREMENTS_ROWS.md) |
| 아키텍처 | `docs/ARCHITECTURE.md`의 그 파트 절 | [templates/ARCHITECTURE_SECTION.md](../templates/ARCHITECTURE_SECTION.md) |
| DB 아키텍처 (DB를 건드리면) | `docs/DB_ARCHITECTURE.md`의 그 파트 절 | [templates/DB_ARCHITECTURE_SECTION.md](../templates/DB_ARCHITECTURE_SECTION.md) |
| 결정 기록 | 마스터 플랜 F표 + 필요하면 `docs/adr/` | [adr/0000-template.md](../adr/0000-template.md) |
| 위키 페이지 | `docs/wiki/` (용어·규칙·표 한 장씩) | [templates/WIKI_PAGE.md](../templates/WIKI_PAGE.md) |
| **설계도 (시각화)** | `docs/design-book/parts/<범위>.md` **한 장**(지도에서 그 범위를 누르면 펼쳐짐). `index.html`은 커맨더만 고친다 | [templates/DESIGN_BOOK_SECTION.md](../templates/DESIGN_BOOK_SECTION.md) |
| PR 본문 (설계도 링크·대표 그래프·**알아야 할 것** 포함) | GitHub | [templates/PR_BODY.md](../templates/PR_BODY.md) |
| **제작 지도** (전체 흐름 노드 그래프·사건과 비트 구조·DB 아키텍처·항상 확인할 것) | 페이지 [design-book/db-graph.html](../design-book/db-graph.html). 자료: 흐름 노드·선 `docs/design-book/data/db-flow.json`, 사건·비트 `docs/design-book/data/event-flow.json`, 표는 `docs/DB_ARCHITECTURE.md`를 페이지가 직접 읽음, 규칙 `docs/design-book/data/db-must-check.md` | 같은 파일 형식을 따른다 |

설계도는 장 파일을 계속 쌓는다. 앞 PR의 장은 지우지 않고, 바뀌면 그 장을 고치고 「이번에 바뀐 점」을 남긴다. 커맨더는 PR마다 설계도를 비공개 페이지로 올려 PR 본문에 링크를 단다(GitHub은 HTML을 그려 주지 않기 때문). PR 본문에는 대표 그래프를 mermaid로 붙여 GitHub에서도 바로 보이게 한다.

## 2. 진행 순서

1. 파트 세션이 꾸러미를 만든다. 사용자 용어는 [용어 사전](../plans/2026-11-25-term-dictionary-draft.md) 2절을 쓴다.
2. 파트 세션은 꾸러미가 준비되면 PR을 연다(Founder 지시 2026-11-25: 준비된 PR은 모두 연다). 기준(base)은 앞 순서의 PR 브랜치다. 앞 PR이 병합되면 GitHub이 기준을 main으로 바꾸거나, 파트 세션이 main 위로 리베이스한다.
3. Founder가 설계도 절을 보고 검토한다. 고칠 점은 그 파트 세션이 같은 PR에서 고친다.
4. Founder가 순서대로 하나씩 병합한다. 다음 파트는 새 main 위로 리베이스한다.
5. 설계 PR이 모두 병합되면 제작(사건 대사 생성, 에이전트 말투 실행, 그림 연결, 실제 플레이 확인)을 순서대로 한다.

PR을 여는 것은 Founder 지시(2026-11-25)에 따른다. 병합은 PR마다 Founder 지시가 있어야 한다.

## 3. PR 순서 (커맨더 지정)

넓은 범위부터, 다른 PR이 기대는 것부터 연다.

| 순서 | PR | 브랜치 | 내용 | 기대는 것 | 상태 (2026-11-25) |
|---|---|---|---|---|---|
| 1 | 설계 기반 | `design/pr1-foundation` (커맨더) | 용어집·용어 사전, 마스터 플랜(F1~F23), 정본 지도, 변경 관리, 프로토타입 규모, 이 진행 방식, 설계서 양식, 설계도 첫 절(전체 지도) | — | 병합 #16 |
| 2 | 성격 연구 | `claude/mbti-trait-criteria-7e168f` | 판단 틀, 유형 문서 16개, 감정(04), 함정 44행, 상황 태그 목록 | 1 | 병합 #18 |
| 3 | 사건 시스템 설계 | `claude/event-system-design-b31e13` | 사건 틀·비트·결론·사다리·점검·이탈·등장·함정·단계 맞춤, 계산식, CSV 대장 | 1, 2 | 병합 #20 |
| 4 | 말투 설계 | `claude/voice-rules-da9141` | 말투 프로필, 한국어 검사 규칙, 말투 수준, 한마디 | 1, 2 | 병합 #19 |
| 5 | 제작 DB | `claude/db-schema-design-43edee` | 스키마, 시드 판 5, 변경 관리, ingest, F16·F20·F23 표 | 1~4 | 병합 #23 |
| 6 | 런타임·세이브 | `claude/runtime-contract-ee66ec` | 세이브 지문 분리, 사건 흐름, 말할 사람·표정 시점, 말투 수준, 판 5 읽기 | 1, 3, 5 | 병합 #17 |
| 7 | 카사노바의 눈 | `claude/casanova-eye-564f3d` | 호감·MBTI 표시 | 6 (같은 화면 파일) | 병합 #21 |
| 8 | 루아 등장 | `claude/ref-cast-b45cc1` | 새얀 사건 2곳 루아 등장 | 5 | 병합 #25 |

설계 병합 뒤 제작 순서: 계산기 → **장면 채우기**(비트마다 상황·시간·날씨·배경, 배경 그림 생성) → 말투 검사기 → 판 5 내보내기·게임 연결 → 그림(초상) 연결 → 프로토타입 사건 4개 대사 생성(에이전트, 장면 채우기의 상황 설명을 입력으로) → 실제 플레이 확인. 장면 채우기는 Founder 지시(2026-11-26)로 더했다.

> 2026-11-26 Founder(F70): 프로토타입 범위에서 「초상 연결」·「사건 대사 생성」을 뺀다. 지금 순서: F16 다중 비트 실행·EV16 → 화면 정리 → EV10 조절 → 실제 플레이 확인. 2026-11-27 앞의 셋 병합(#47·#45·#48), 남은 것은 실제 플레이 확인. 2026-11-28 실제 플레이 확인(걷기 5개 통과)까지 끝나 프로토타입 단계는 마무리됐다.

| 제작 | 내용 | 브랜치 | 상태 |
|---|---|---|---|
| 1 | 계산기·예산 검사 (`db/tools/eventsys/`, Codex Sol medium 구현) | `claude/calculator-e50929` | 병합 #27 |
| 2 | 장면 채우기: 프로토타입 사건 4개의 비트마다 상황 설명·계절·날씨·시간·배경, 대사 에이전트 입력 계약, 배경 그림 생성(Codex gpt-6-luna medium. 기존 게임 배경은 쓰지 않고 기획서 VN 배경 그림체로 모두 새로 만든다, F29·F31) | `claude/scene-fill-3d2ed7` | 병합 #29 (게임 화면·대사 350줄·배경 26장·선택지 창 포함) |
| 3 | 말투 검사기(`db/tools/voice/`, 프로필 `db/voice/profiles/`, ENFP·INFP·ISTP 말투 문서), 대사 350줄 검사 보고 | `claude/voice-checker-041541` | 병합 #31 (실제 말투 실패 0, 콘텐츠 할 일 20: 판 필요) |
| 4 | 호감 범위: 계산기 `ranges.py`(비트 × 히로인이 될 수 있는 호감 범위, F43), 말투 검사기가 읽음 | `claude/stage-ranges-247463` | 병합 #33 |
| 5 | 판 5 내보내기·게임 연결: `yeardb.py export` 하나가 `story.json`·`text.ko.json`(·개발 `story.notes.json`)까지 쓰고, 같은 결과 시험 뒤 게임 본편이 판 5를 읽음. 배역 관계·말투 수준 규칙을 말투 프로필에서(검사기와 같은 값) | `claude/format5-export-50085d` | 병합 #39 |
| 6 | F16 다중 비트 실행: 공통 사건 4개 = 사건 하나(도입 → 비트 → 마무리), 결론·이탈·점검·등장, EV16, 세이브 `eventMerge` (F84~F92) | `claude/f16-multibeat-1d4a0b` | 병합 #47 |
| 7 | 화면 정리: 모든 플레이어 화면을 새 디자인 하나로, 개발용 문구는 `config.developer` 뒤로 (F79~F82) | `claude/ui-cleanup-9bed20` | 병합 #45 |
| 8 | EV10 호감 속도: 천장 없이 사건 배분 + 계산기 R3·R9·R10, 새얀 활동 날짜 재배치 (F83, F93~F101) | `claude/f83-affection-cap` | 병합 #48 |
| 9 | 지는 비트 없애기: 규칙 기반 점수 초점(`rules.plan`), 비트 건너뛰기, 계산기 R11·R12, 3월 b6 같이 걸은 사람 등장 (F102~F107) | `claude/no-lose-beats-b6-focus` | 병합 #50 |
| 10 | 시험 정리: main에서 실패하던 시험 3묶음은 낡은 시험이었고 코드 버그는 없었다 (F108) | `claude/test-cleanup-3groups` | 병합 #51 |
| 11 | 프로토타입 마무리: 건너뛴 비트 뒤 대사 고침, 조기 종료 예외 길(짧은 결말) (F109~F117) | `claude/prototype-finish` | 병합 #52 |
| 12 | 자동 생성 파이프라인: 대사·장면을 스크립트 + Grok으로 만들고 검사·승인·시드·내보내기까지, DB-03·DB-06 (F118~F126) | `claude/generation-pipeline` | 병합 #53 |
| 13 | 원고 검토 관문: 자동 검토 → 사람 결정 → 원고 승격, 관계 원본, 협업 검토 화면, 다중 모델 시험 (F127~F133) | `claude/review-gate` | 병합 #54 |
| 14 | 옛 세이브 불러오기 오류 고침: 스크립트 위치 없는 세이브의 `last_audio_event` | `fix/old-save-last-audio` | 병합 #55 |
| 15 | 줄 그래프: 사건 하나에서 반응 대사 전부(LangGraph, 호출·시간·토큰 노드별 기록; v5 때의 길: v5 프롬프트·초안 하나·검토는 걸러내기·읽기 v7 = v1의 글), 검토 v3(점수 계급마다 기준·자연스러움 축·점수 ≤ 3은 사람 확인), 읽기 필터·`decidedBy`·`unit_kind`, 모아·7월 사건 실제 실행 | `feat/line-graph` | PR #66 열림(Founder 검토 대기) |
| 16 | 공유 모델 맥락·확장 생성 틀 설계(PR 0, 코드 없음): F134 관계 표, 사건 카드 → 선택지 카드 → 대사(F135), 히로인 × 사건 단위, 감정 이동·단계 비트·변형 키, 관문 같은 맥락, 카드 저장, DB-09·10, 구현 PR 1~9 순서; Founder 검토로 F149~F157 확인·고침, 물려받는 맥락(F158)·비트 안 히로인 말(F159) (F134~F159) | `claude/model-context-frame-403fda` (기준 `feat/line-graph`) | PR #67 열림(검토 반영, 병합 대기) |

프로토타입 단계는 끝났다(F70 순서: F16 다중 비트 실행 → 화면 정리 → EV10 조절 → 실제 플레이 확인, 마지막 걷기 확인은 [핸드오프](../handoff/2026-11-28-prototype-sessions.md)). 9~11행은 그 마무리이고, 12·13행부터는 생성 작업이다. PR #46(F78, DB-09·10 미루기)은 F145(2026-11-30)로 쓸모가 없어져 Founder가 닫는다. 다음 일은 핸드오프 「남은 일」에 모았다.

## 4. 바꿀 때 지킬 것

- **모든 PR(설계 PR이 끝난 뒤 제작 PR 포함)은 이 진행 방식과 PR 본문 양식을 따른다.** 설계도 장, 대표 그래프, 「알아야 할 것」이 없는 PR은 열지 않는다(Founder 지시 2026-11-25).

- 설계를 바꾸면 같은 PR에서 설계서 양식 네 가지(기능명세 · 요구사항 · 아키텍처 · 결정 기록), 위키 페이지, 설계도 장을 함께 바꾼다. 모델이 읽는 규칙이나 생성 · 검토 흐름이 바뀌면 그 규칙의 모델 맥락 원본(`docs/design/model-context/`, 고친 뒤 `python3 -m db.tools.modelctx build`)과 그 규칙을 읽는 프롬프트(`db/prompts/`, 새 판)도 같은 PR에서 고친다. 규칙을 바꿀 때는 그 절의 지금 글을 읽고 다시 쓴다. 옛 문장 옆에 새 문장을 덧붙이지 않고, 프롬프트는 규칙을 되풀이하지 않고 원본을 가리킨다(Founder 2026-12-01). 설계도와 문서가 어긋나면 PR을 열지 않는다.
- **변경이 끝난 PR은 항상 제작 지도를 같은 PR에서 갱신한다(Founder 지시 2026-11-25). 그림은 이 페이지의 노드 그래프 형식으로 그린다.** 도구·파일·데이터 길·검사 코드가 바뀌면 `db-flow.json`, 사건 틀·비트·선택·흐름·결론·열림·점검·이탈 규칙이 바뀌면 `event-flow.json`, 표가 바뀌면 `DB_ARCHITECTURE.md`, 대사·점수·검사 규칙이나 남은 일이 바뀌면 `db-must-check.md`를 고친다. 바뀐 것이 없으면 PR 본문 「알아야 할 것」에 「제작 지도 변경 없음」이라고 적는다.
- **시드·등록부·내용(사건 표, 배역, 관계 원본, 대사 원고, 저장 호환)을 건드린 PR은 `python3 -m db.tools.verify`(같은 일을 하는 `scripts/premerge.sh`) 출력 표를 PR 본문 「확인」에 붙인다**(Founder 지시 2026-11-28: #59가 넓은 점검 없이 병합돼 main이 깨졌다). 표는 한 줄이 한 단계다: `yeardb check`, `migrate --check`, `save_compat check`, 계산기 R1~R13·`budget --heroines`, `ranges`·`score-table`, `voice relations`·`scene-report`, `modelctx`, `persona`, `review verify`(읽기 전용), 사건 표 일관성, 협업 장 규칙, 실행 시험 6개(phase9 `scene_fill_flow`·`event_flow`·`save_contract`·`format5`, phase7 `all_event_modules`, phase5 `annual_module`). Ren'Py는 필요 없고 약 45초이며, 시험이 다시 쓴 증거 파일은 되돌려 준다. 한 단계라도 FAIL이면 병합하지 않는다. 저장 호환 승인 줄이 `NEEDS-APPROVAL-REFERENCE`로 남아 있으면 `save_compat check`가 실패한다(사람이 근거를 적어야 한다).
- **새 히로인·새 히로인 사건은 파일을 손으로 고치지 않고 `python3 -m db.tools.register heroine|event`로 더한다.** ID를 모든 등록부와 대조하고, 정본 쓰기 길로 쓰고, 파생 파일을 다시 만들고, 사전 점검을 통과해야 바뀐 파일을 쓴다(`--dry-run`은 diff와 체크리스트만). 같은 변경에서 개수를 박은 시험을 고치지 않는다: 시험의 기대값은 데이터에서 나온다(`renpy/phase3-year-runtime/tests/phase3/derived.py`).
- 정본은 [정본 지도](../plans/2026-11-25-canon-map-draft.md)대로 한 곳만 고친다.
- 결정은 마스터 플랜 F표에 먼저 적는다.
