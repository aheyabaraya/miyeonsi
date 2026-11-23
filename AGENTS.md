## 2026-10-20 저장소 반영 대상 정정

사용자가 기존 비공개 `aheyabaraya/miyeonsi` 저장소 사용을 확인했다. 새 저장소를 만들지 않고 기존 이력을 보존한 개발 브랜치에 Phase8 / 앱 0.6.1을 반영한다. 아래 새 전용 저장소 또는 loomhq-miyeonsi-game 대상 설명은 과거 준비 기록이며 현재 업로드 대상으로 해석하지 않는다. main 병합·공개 배포·Steam 출시는 이번 작업에 포함하지 않는다.

# 현재 가져오기 범위와 규칙

이 새 전용 게임 저장소만 수정한다. 최신 범위는 PROJECT_CONTEXT.md와 docs/INDEX.md다. 아래 보존 지침의2026-10-10 데모 상태/옛 문서 경로는 역사적 맥락이며 현재 구현은 renpy/phase3-year-runtime, 원고는 형제 phase3-saeyan-year다. Drive와 사용자 Mac은 접근하지 않는다. 승인된 게임 원본·창작 자산 외 다른 프로젝트의 코드를 반입하지 않는다.

역할별 코드·데이터·화면·저장 책임, 중앙 명령 처리, 안정된 ID, 조건/효과 분리, 결정/검증/이력 구분은 계속 적용한다. 새 저장소 업로드는 사용자 요청 범위지만 공개 배포·Steam·main 병합·새 권한 확대를 자동 승인하지 않는다. 아래 지침과 최신 사용자 지시가 충돌하면 최신 명시 지시와 안전 제약을 따른다.

## 보존한 기존 프로젝트 거버넌스

# miyeonsi Agent Instructions

이 저장소만 만진다. AHEYA, IDOL, Company Bus, Loom, axapp, 다른 창작·레거시
레포의 스킬·스키마·용어·코드·연속성을 가져오지 않는다.

2026-10-10 사용자 요청으로 허용된 좁은 예외: 기존 창작 멤버의 프로필·이미지를
읽고 출처를 기록해 이 게임 초안에 사용하는 것은 허용한다. IDOL 원본 저장소는
수정하지 않는다. 관계없는 제품 코드·스키마·운영 규칙을 가져오는 허가는 아니다.
현재 구현 범위는 Ren’Py PC 데모이며, 확정 범위는 [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md)와
현재 결정 정본 [docs/DECISIONS.md](docs/DECISIONS.md)를 함께 본다.
[2026-10-10 결정 스냅샷](docs/history/2026-10-10-remote/docs/DECISIONS.md)은 당시 문서다. 지우거나 현재 상태처럼 고치지 않는다. Drive는 읽거나 수정하지 않는다.

상위 HQ `AGENTS.md`의 워크스페이스 격리, 비밀, 출처 읽기, 주장 경계는
그대로 따른다. 이 파일은 그 위에 **이 게임 저장소** 규칙을 둔다.

## 역할

`miyeonsi`는 창작 게임 **두근두근 새내기**의 문서·구현·결정 소유 저장소다.
폴더 이름 `miyeonsi`는 레포 이름이다. 작품 제목은 기획서의
`<두근두근 새내기>`다. `캠퍼스로망`은 같은 기획서 게임명 칸에 함께 적혀
있으며, 제목을 하나로 고정하려면 결정 로그에 남긴다.

## Read this first

Read these before any task. Do not start from an index, a session note, or a chat summary.

1. Planning document: [docs/sources/임유진_창작게임_기획서_두근두근새내기.pdf](docs/sources/임유진_창작게임_기획서_두근두근새내기.pdf). Use [docs/internal/10-design-proposal-index.md](docs/internal/10-design-proposal-index.md) only to find a page. The index does not replace the PDF.
2. Design document: [docs/DESIGN.md](docs/DESIGN.md). It turns the planning document into a play order. Sentences marked as proposals are not approved rules.
3. Approved rules: [docs/DECISIONS.md](docs/DECISIONS.md).
4. The game the player sees now: screens in `renpy/phase3-year-runtime` and the matching scene in `game/data/year.json`. Separate what is only in a document from what is already on screen.
5. Then use [README.md](README.md), [docs/CORE.md](docs/CORE.md), and [docs/INDEX.md](docs/INDEX.md) to find paths.

If you change a hub (`docs/README.md`, `docs/CORE.md`, `docs/INDEX.md`) or an authority rule, update the hub in the same change.

Do not reopen a scene that is already on screen as if it still needs to be written. Stay inside the goal the user stated for this task. Copying the story to 16 heroines, a Steam release, and a new summary document happen only when that goal includes them. When you talk to the user, say what the player does and what the game does. Do not rename the goal with a slogan.

## 원본과 요약

- 들어온 기획·설정·프롬프트 원본은 `docs/sources/**`에 모은다.
- 원본 바이트를 고쳐 쓰지 않는다. 개정은 새 날짜 원본을 추가하거나
  `docs/decisions/DECISION_LOG.md`와 후속 스펙으로 남긴다.
- 요약·인덱스는 원본을 찾는 안내일 뿐, 원본을 대체하지 않는다.
- 원본과 작업 노트가 충돌하면 원본을 다시 연다. 추측으로 메우지 않는다.
- 프롬프트 파일을 옮기거나 넘길 때는 원문을 그대로 복사한다.

The current planning original is
[docs/sources/임유진_창작게임_기획서_두근두근새내기.pdf](docs/sources/임유진_창작게임_기획서_두근두근새내기.pdf).
The page finder is
[docs/internal/10-design-proposal-index.md](docs/internal/10-design-proposal-index.md).
Copies under `docs/history/` are the 2026-10-10 snapshot. Do not read them as the current planning document.

## 권위 순서

1. 현재 코드와 실행 결과 (구현이 생긴 뒤)
2. 이 파일
3. `docs/sources/**` 원본
4. `docs/INDEX.md`가 가리키는 정규 문서
5. 결정 로그, 핸드오프, 내부 인덱스, 파생 추출문

기획서에 없는 히로인 이름·외형·루트, 엔진, 스택, 수치를 조용히 만들지
않는다. 필요한 빈칸은 빈칸으로 적고 결정을 요청한다.

## 작업 방법

1. **Orient** — Follow **Read this first**: planning document, design document, approved rules, then the screen the player sees. Write this task's goal and what the player does, in one sentence each.
2. **Bound** — 한 덩어리만 바꾼다. 공개 동작, 내부 도구, 비밀을 섞지 않는다.
3. **Verify** — 좁은 검증을 먼저 하고, 계약·저장·엔딩 분기를 건드리면 넓힌다.
4. **Explain** — 동작이나 계약이 바뀌면 같은 작업에서 문서를 맞춘다.
5. **Preserve** — 남는 결정은 결정 로그에, 이어갈 상태는 핸드오프에 적는다.

중요한 주장은 로컬에서 본 것, 이번 작업에서 바깥을 확인한 것, 증거로 추론한
것, 아직 모름으로 나눈다. 혁신적·프리미엄 같은 칭찬 단어는 수락 조건으로
쓰지 않는다.

## 파일 소유

| 종류 | 위치 | 하지 말 것 |
|---|---|---|
| 원본 기획·첨부 | `docs/sources/**` | 원본 덮어쓰기, 타사 참고 이미지를 에셋으로 승격 |
| 문서 허브 | `docs/README.md`, `docs/CORE.md`, `docs/INDEX.md` | 허브 없이 문서 흩뿌리기 |
| 내부 작업 문서 | `docs/internal/**` | 페르소나 폴더, 원본 대체 요약 |
| 결정 | `docs/decisions/DECISION_LOG.md` | HQ나 다른 레포에 게임 결정을 옮기기 |
| 핸드오프 | `docs/handoff/**` | 핸드오프로 새 창작 잠금 만들기 |
| 구현 | 이후 엔진이 정해진 경로 | 형제 레포 코드 복사 |

`docs/internal/**`은 이 저장소 안 참고다. 공개 페이지나 스토어 카피로
올리지 않는다. 올리려면 명시 요청이 필요하다.

## 구현이 시작되면

우선순위: `Security > Maintainability > Consistency > Observability > Testability > DX > Performance/Cost > Scalability > Release Safety > Meaning Integrity`

- 게임 상태의 정본은 서버 또는 로컬 세이브 권위 한곳이다. UI는 표시만 한다.
- 호감도·유대감·엔딩·타임라인 전이는 한 경계에서, 한 방향으로 처리한다.
- 저장·로드·선택지 재시도는 멱등으로 둔다.
- 비밀, 실제 키, 실계정, 실결제 설정을 커밋하거나 로그에 남기지 않는다.
- `.env` 실파일은 고치지 않는다. `*.example`만 고친다.

## 문서 거버넌스

분류·이름·아카이브 규칙은 루트 [docs/internal/DOC_GOVERNANCE.md](docs/internal/DOC_GOVERNANCE.md)를 따른다.
내부 마크다운을 추가하면 루트 [docs/internal/PROJECT_INDEX.md](docs/internal/PROJECT_INDEX.md)에 한 줄을 넣는다.
아래 이력 링크는 2026-10-10 스냅샷이다. 현재 목록을 스냅샷 쪽에 쓰지 않는다.
[스냅샷 거버넌스](docs/history/2026-10-10-remote/docs/internal/DOC_GOVERNANCE.md),
[스냅샷 인덱스](docs/history/2026-10-10-remote/docs/internal/PROJECT_INDEX.md).

## 커밋

제목만 봐도 무엇이 생겼는지 알게 쓴다. `update` 같은 제목은 쓰지 않는다.
큰 커밋에는 본문으로 무엇을 바꿨는지, 플레이어에게 보이는지, 남은 빈칸을 적는다.


## 서사 게임 공통 개발 지침

아래는 이 저장소 규칙에 병합한 공통 개발 지침이다. 프로젝트 사실과 결정은 [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md)에 연결된 문서를 따른다. 다른 프로젝트에서 재사용할 때는 공통 지침과 필요한 스킬을 유지하고 프로젝트 맥락을 교체한다. 기존 AGENTS.md가 있으면 관련 항목만 병합하며 덮어쓰지 않는다.

## 시작할 때

1. Follow **Read this first**. Do not implement or write a new plan before you have read the planning document and the design document.
2. Check the requested output, the edit scope, and which sources you may open. Keep the planning original, design proposals, approved decisions, and the current screen separate.
3. 작업에 필요한 스킬만 읽는다. 자동으로 발견되지 않으면 아래 SKILL.md를 직접 연다.

| 작업 | 스킬 |
|---|---|
| 전체 진행, 달력, 루트, 사건의 연결과 계약 | [.agents/skills/narrative-graph-design/SKILL.md](.agents/skills/narrative-graph-design/SKILL.md) |
| 대사·선택·조건·효과와 자산 요구 집필 | [.agents/skills/narrative-content-authoring/SKILL.md](.agents/skills/narrative-content-authoring/SKILL.md) |
| 저장·복원·되돌리기·기존 저장 호환 변경 | [.agents/skills/game-save-migration/SKILL.md](.agents/skills/game-save-migration/SKILL.md) |
| 검수 계획, 결함 재현, 빌드와 출시 준비 | [.agents/skills/game-qa-release/SKILL.md](.agents/skills/game-qa-release/SKILL.md) |
| 문서 정본, 결정·개발 이력, 변경 영향과 스킬 유지관리 | [.agents/skills/game-project-maintenance/SKILL.md](.agents/skills/game-project-maintenance/SKILL.md) |

## 공통 설계 원칙

- **규칙의 정본은 하나:** 같은 호감·시간·자격·엔딩 규칙을 UI, 장면, 개별 루트마다 복제하지 않는다. 규칙 ID와 담당 시스템을 정한다.
- **콘텐츠와 진행 상태를 분리:** 집필 데이터는 콘텐츠 목록, 현재 회차는 RunState, 로컬 해금·환경설정도 필요한 경우 별도 영역에 둔다. 화면은 상태를 읽고 명령을 보낸다.
- **ID는 의미를 보존:** 인물·배역·사건·노드·선택·자산에 안정된 ID를 쓴다. 이름, 번역문, 배열 순서, 실제 파일 경로를 저장 식별자로 쓰지 않는다. 공개한 ID를 다른 의미에 재사용하지 않는다.
- **조건은 읽기, 효과는 변경:** 조건은 같은 입력에 같은 결과를 내고 상태를 바꾸지 않는다. 허용된 효과만 중앙 명령 처리기로 적용하며, 콘텐츠에 임의 코드 실행이나 임의 필드 덮어쓰기를 넣지 않는다.
- **한 선택은 한 묶음:** 효과, 비용, 다음 커서, 처리 기록을 함께 확정하거나 함께 거절한다. 같은 결정의 재시도는 추가 보상을 만들지 않는다. 새로운 사건 발생과 같은 입력의 재전송을 구별한다.
- **표시와 복원은 보상이 아님:** 재렌더링, 음성 종료, 대화 기록, 로드, 회상은 이미 적용된 진행 효과를 재실행하지 않는다. 회상은 진행 회차를 변경하지 않는다.
- **엔진은 계약을 구현:** 엔진의 씬 트리와 서사 진행 그래프를 혼동하지 않는다. 이미 정한 도구는 존중하되, 미선정 도구나 미검증 기능을 확정한 것처럼 쓰지 않는다.

## 수정과 버전 관리

- 요청에 필요한 파일만 바꾸고 사용자의 변경을 보존한다. 외부 원본 IP·원본 기획은 참조하며, 게임용 각색과 변경 제안을 별도 데이터에 둔다.
- 충돌한 자료는 출처와 영향을 기록한다. 임시값은 제안으로 표시하고 배포 대상 확정 데이터에 섞지 않는다. 구조 검토를 계속할 수 있으면 미정을 명시한 채 진행한다.
- 개발·엔지니어링 변경이 있으면 기능명세/요구사항/아키텍처 문서도 항상 같은 PR에서 함께 갱신한다. 저장소 경로는 `docs/specs/FUNCTIONAL_SPEC.md`, `docs/specs/REQUIREMENTS.md`, `docs/ARCHITECTURE.md`이고, `docs/ARCHITECTURE_FLOW.md`가 있으면 아키텍처 문서에 포함한다. 영향받는 계약·데이터 사전·결정 기록·테스트도 함께 갱신한다. 관계없는 문서를 일괄 재작성하지 않는다.
- 저장 구조, 콘텐츠, 규칙, 배역 연결, 앱 빌드의 버전을 구분한다. 호환성에 영향을 주는 변경은 이전 저장 처리 방침을 포함한다. 문서 버전 증가만으로 게임 호환성을 보장하지 않는다.
- 자산에는 제작자·출처·이용 조건·변형 이력·권리 확인 상태를 남긴다. 참고 자료를 자동으로 배포 자산으로 취급하지 않는다. 확인되지 않은 인물 설정이나 권리를 만들어내지 않는다.
- 기본 작업은 요청된 로컬 변경과 검토다. 원격 push, PR 공개, 병합, 외부 업로드·배포, 유료 구매, 엔진 설치를 작업 완료의 자동 후속 단계로 실행하지 않는다. 필요한 범위는 해당 요청으로 확인한다.

## 문서와 개발 이력 유지관리

- 영역별 정본과 갱신 계기는 프로젝트 문서 인덱스에서 확인한다. 현재 계약, 결정 이유, 실제 검증 결과의 역할을 구분하고 서로 연결한다.
- 정본을 먼저 수정하고 요약·예시·핸드북 같은 파생본을 갱신한다. 재생성하지 못한 파생본은 기준 버전과 차이가 남은 범위를 표시한다.
- 영향이 큰 설계 결정은 ADR로 남긴다. 기존 결정을 뒤집을 때는 새 기록에서 대체 이유를 설명하고 이전 기록을 superseded로 연결한다. 과거 이유를 삭제하지 않는다.
- 변경 영향은 실제 관련된 규칙·노드·저장·배역·자산·테스트·문서·스킬에 한정해 추적한다. 작은 문구 수정마다 전체 문서나 ADR을 늘리지 않는다.
- CHANGELOG에는 의미 있는 버전 차이, 작업 기록에는 날짜·실제 행동·증거·결과·미실행 범위를 적는다. 템플릿·계획을 완료 이력으로 기록하지 않는다.
- 스킬은 실제 사용에서 확인한 문제와 계약 변경에 맞춰 고친다. 입력·발동 범위·출력·예시를 검토하고, 일회성 사례를 보편 규칙으로 추가하지 않는다. 중요한 변경은 형식 검사와 작은 독립 적용 사례로 확인한다.

## 완료 보고

변경 요약, 수정 파일, 실제 확인한 결과, 미실행·차단 항목, 남은 결정을 짧게 보고한다. 검증은 해당 최종 버전에서 수행한다. 실행한 명령·환경·입력·관찰 결과를 남기고, 문서 검토나 스킬 형식 검사만으로 게임 실행 테스트가 통과했다고 말하지 않는다.

새 기능마다 최소한 정상 흐름과 영향을 받는 경계·반복·복원 흐름을 검토한다. 데모, 테스트용 상태, 미완성 대본은 완성판 콘텐츠와 구별한다. 완료 조건을 충족하지 못했으면 빠진 범위를 숨기지 않는다.

