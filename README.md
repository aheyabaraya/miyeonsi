# miyeonsi

창작 게임 **두근두근 새내기** 저장소.

공동기획자 개인 기획서를 첫 원본으로 보존한다. 현재 사용자 요청에 따라 기존 창작
멤버 자산을 사용하는 Ren’Py PC 데모를 개발한다. Steam 완성판 빌드 검증과 배포는 별도다.

## 읽기

1. [docs/CORE.md](docs/CORE.md) — 최소 읽기
2. [docs/INDEX.md](docs/INDEX.md) — 권위와 분류
3. [docs/sources/공동기획자_창작게임_기획서_두근두근새내기.pdf](docs/sources/공동기획자_창작게임_기획서_두근두근새내기.pdf) — 기획 원본
4. [docs/internal/10-design-proposal-index.md](docs/internal/10-design-proposal-index.md) — 원본 페이지 인덱스

에이전트 규칙은 [AGENTS.md](AGENTS.md)다.

## 상태

- 원본·기존 문서 허브를 보존하면서 개발 설계와 공통 스킬 5개를 병합했다.
- 엔진: Ren’Py PC 데모로 선택. 실행 검증과 구현 결과는 [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md)에 기록한다.
- 16배역 최종 배치·전체 루트·완성판 출시 규칙은 아직 미정인 항목이 있다.
- GitHub: `aheyabaraya/miyeonsi` (private)

## 개발 설계 패키지와 스킬

v0.3 설계 기준 · 2026-10-10 · Steam 완성판 목표 · 전체 구조 우선

현재 추가 결정: Ren’Py PC 데모를 개발한다. v0.3 핸드북은 엔진 선택 전 설계 스냅샷이며, 현재 결정과 실행 결과는 Markdown 결정 기록·개발 일지를 따른다.

완성판의 진행과 16개 배역 구조를 먼저 정하고, 같은 구조에서 대표 데모를 추출하기 위한 문서 묶음입니다. 원본 기획, 현재 결정, 데이터와 저장 설계, 공식 자료를 참고한 개발 기준, 재사용할 작업 지침, 문서·결정·개발 이력과 변경 영향 관리 방법을 담았습니다.

## 먼저 읽기

1. **통합 핸드북:** [편집 가능한 DOCX](handbook/Miyeonsi_Development_Handbook_v0.3.docx) (PDF 원격 반영은 승인 대기). 전체 흐름과 구체적인 게임 예시를 한 번에 읽을 수 있습니다.
2. **현재 결정:** [DECISIONS.md](docs/DECISIONS.md). 사용자 방향, 원본 규칙, 제안과 미정을 구분합니다.
3. **전체 구조:** [ARCHITECTURE.md](docs/ARCHITECTURE.md). 진행 그래프, 시스템 책임, 배역·데이터·저장 계약입니다.
4. **제작 순서:** [DEVELOPMENT_PLAN.md](docs/DEVELOPMENT_PLAN.md). 각 단계의 결과와 완료 기준을 정리했습니다.
5. **원본 규칙의 상세 참고:** [DESIGN.md](docs/DESIGN.md). 호감·달력·엔딩의 근거와 충돌을 설명합니다.

문서의 기준 위치와 갱신 관계는 [docs/INDEX.md](docs/INDEX.md), 운영 방법은 [프로젝트 관리 기준](docs/PROJECT_GOVERNANCE.md)과 [관리 관행의 출처](docs/GOVERNANCE_SOURCES.md)에서 확인합니다.

구현을 준비할 때는 [데모 데이터와 서버 설계](docs/DEMO_DATA_AND_SERVICES.md), [개발 기준](docs/ENGINEERING_STANDARDS.md), [출시 체크리스트](docs/RELEASE_CHECKLIST.md), [공식 출처 등록부](docs/SOURCE_REGISTER.md)를 이어서 읽습니다.

## 핵심 방향

- 전체 진행, 연간 일정, 루트, 개별 사건의 연결을 먼저 설계합니다. 그래프는 엔진의 화면 오브젝트 트리와 다릅니다.
- 16개 게임 배역에 기존 창작 멤버 13명과 임시 중복 3자리를 연결하는 방향입니다. 실제 배치와 중복 대상은 미정입니다.
- 원본 멤버 ID와 원본 MBTI, 게임 배역 ID와 배역 MBTI를 분리합니다. 같은 멤버를 재사용해도 호감과 루트는 배역별로 독립입니다.
- 데모 기본안은 로컬 싱글플레이와 엔진 네이티브 저장입니다. 별도 운영 서버와 클라우드 DB를 필수로 두지 않습니다.
- Ren’Py PC 데모 개발이 승인되었습니다. 실제 실행·패키징 결과, 목표 OS 지원, Steam Cloud·업적과 데모 저장 승계는 별도 검증·결정 대상입니다.

## 작업 지침과 스킬 사용법

[AGENTS.md](AGENTS.md)는 기존 저장소 규칙에 공통 개발 지침을 병합한 파일이고, [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md)는 이 게임의 현재 맥락과 정본 문서를 안내합니다.

| 작업 | 파일 |
|---|---|
| 전체 진행·달력·루트·사건 설계 | [.agents/skills/narrative-graph-design/SKILL.md](.agents/skills/narrative-graph-design/SKILL.md) |
| 대사·선택·조건·효과 집필 | [.agents/skills/narrative-content-authoring/SKILL.md](.agents/skills/narrative-content-authoring/SKILL.md) |
| 저장·복원·버전 변환 | [.agents/skills/game-save-migration/SKILL.md](.agents/skills/game-save-migration/SKILL.md) |
| 검수·재현·출시 준비 | [.agents/skills/game-qa-release/SKILL.md](.agents/skills/game-qa-release/SKILL.md) |
| 변경 영향·문서·개발 이력·스킬 관리 | [.agents/skills/game-project-maintenance/SKILL.md](.agents/skills/game-project-maintenance/SKILL.md) |

호출 예시:

> $narrative-graph-design으로 전체 사건 연결표와 16개 루트 계약을 작성해줘. docs/DECISIONS.md의 미정은 확정하지 말고 표시해줘.

> $game-save-migration으로 배역 매핑을 바꿀 때 기존 세이브를 보존하는 정책과 검증 사례를 작성해줘.

> $game-project-maintenance로 이번 규칙 변경이 영향주는 문서·세이브·테스트·스킬을 추적하고, 실제 수행 이력만 기록해줘.

도구가 스킬을 자동으로 인식하지 않으면 해당 SKILL.md를 직접 읽도록 요청할 수 있습니다. 저장소의 `.agents/skills`에 배치한 파일형 지침입니다. 전역 설치나 특정 실행 환경에서의 자동 인식·실행 검증을 완료한 상태는 아닙니다.

다른 프로젝트에서는 공통 AGENTS.md와 필요한 스킬을 가져오고 PROJECT_CONTEXT.md를 새 프로젝트에 맞게 교체합니다. 기존 AGENTS.md가 있다면 관련 항목만 병합하고 통째로 덮어쓰지 않습니다. 이 게임만의 16배역·호감 수치·Steam 목표를 범용 규칙으로 적용하지 않습니다.

## 문서와 개발 이력 관리

- [docs/INDEX.md](docs/INDEX.md): 어떤 사실의 기준이 어디에 있고 무엇을 바꾸면 함께 확인해야 하는지 안내합니다.
- [docs/adr/](docs/adr/README.md): 엔진·저장·ID 등 장기 영향이 큰 결정의 이유를 남길 양식과 등록 목록입니다. 승인된 ADR을 임의로 만든 상태가 아닙니다.
- [CHANGELOG.md](CHANGELOG.md): 설계 문서 패키지의 버전별 주요 변화입니다. 출시 게임 버전과 구분합니다.
- [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md): 실제 수행한 작업과 검사, 증거, 차단·미실행 범위를 기록합니다.
- [.github/](.github): 향후 사용할 버그·기능 요청과 PR 양식입니다. 실제 Issue·PR 생성 기록이 아닙니다.
- [변경 영향 양식](.agents/skills/game-project-maintenance/assets/change-impact.md)과 [스킬 검토 양식](.agents/skills/game-project-maintenance/assets/skill-review.md): 필요한 항목만 선택해 변경·검토 증거를 남깁니다.

현재 동작은 설계 정본, 결정 이유는 ADR, 실제 수행 결과는 개발 일지와 검수 기록에 둡니다. Markdown 정본이 바뀌면 핸드북도 갱신하고 다시 렌더링해 확인합니다. 지침을 수정한 것과 그 지침이 실제 게임 제작에서 검증된 것을 구분합니다.

## 데이터 계약 예제

- [content-catalog.example.json](contracts/content-catalog.example.json): 원본 멤버 참조, 미배치 16자리, 명시적으로 구분한 사건 형태 예시
- [save-state.example.json](contracts/save-state.example.json): 선택 효과, 커서와 결정 기록을 함께 보관하는 논리 스냅샷

JSON은 설명용 계약 예제입니다. 실행 가능한 콘텐츠, 최종 JSON Schema 또는 Ren’Py가 그대로 불러올 수 있는 네이티브 세이브가 아닙니다. 숫자와 배역 예시는 확정된 캐스팅이나 원본 궁합표 전사를 대신하지 않습니다.

## 다음 작업

전체 사건·루트 연결표와 데이터 사전을 작성하고, 각 전이의 진입 조건·변경 상태·종료·복귀 위치를 추적합니다. 구조 검토 뒤 대표 데모의 실제 배역과 콘텐츠, 엔진 검증 범위를 선정합니다.

호감 80점 경계, 히든 범위, 달력과 행동 예산, 나인기 유대·기억 규칙, 임시 중복 배치 등은 [결정 기록](docs/DECISIONS.md)에 미정으로 남겨두었습니다.

## 범위와 근거

v0.3 패키지는 설계와 작업 지침으로 작성되었습니다. 이후 저장소 통합과 Ren’Py 데모 작업의 실제 결과는 [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md)에 계속 기록합니다. 테스트 명세와 실제 통과 결과를 구분하며, 설계 패키지 자체의 검수 범위는 [VALIDATION.md](docs/VALIDATION.md)에 남깁니다. Steam 업로드·공개 배포는 이번 작업 범위가 아닙니다.

- [게임 원본의 기준 커밋](https://github.com/aheyabaraya/miyeonsi/commit/80d0d44767caeee2a5c9f41bfab521e898869519)
- [원본 창작 멤버 레지스트리](https://github.com/aheyabaraya/idol/blob/9f35dc3154b6ebbf1afc377129712334500442d8/assets/member-registry.yaml)
- [공식 기술·출시 조사 출처](docs/SOURCE_REGISTER.md)

기준 게임 커밋은 2026-09-14 UTC, 저장소 문서 표기는 2026-09-15입니다. 이번 작업에서는 Drive를 읽거나 수정하지 않았습니다. Drive 최신본과의 대조도 수행하지 않았습니다. 변경 가능한 플랫폼 조건은 엔진 선정과 실제 출시 전에 다시 확인합니다.
