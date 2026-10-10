# Docs Index

Status: canonical
Last reviewed: 2026-10-10

어떤 문서가 정본이고 어떤 문서가 참고인지 적는다.

## Authority order

1. 코드와 실행 결과 (구현이 생긴 뒤)
2. [../AGENTS.md](../AGENTS.md)
3. `docs/sources/**` 원본
4. 아래 정규 문서
5. 결정 로그, 핸드오프, 내부 문서, 파생 추출문

## Canonical docs

- 루트 진입: [../README.md](../README.md)
- 에이전트 규칙: [../AGENTS.md](../AGENTS.md)
- 문서 진입: [README.md](README.md)
- 최소 읽기: [CORE.md](CORE.md)
- 작업 방법: [WORKING-METHOD.md](WORKING-METHOD.md)
- 원본 목록: [sources/MANIFEST.md](sources/MANIFEST.md)
- 첫 기획 원본: [sources/공동기획자_창작게임_기획서_두근두근새내기.pdf](sources/공동기획자_창작게임_기획서_두근두근새내기.pdf)
- 내부 분류 규칙: [internal/DOC_GOVERNANCE.md](internal/DOC_GOVERNANCE.md)
- 내부 파일 지도: [internal/PROJECT_INDEX.md](internal/PROJECT_INDEX.md)

## Active reference docs

- 기획서 작업 인덱스: [internal/10-design-proposal-index.md](internal/10-design-proposal-index.md)
- 결정: [decisions/DECISION_LOG.md](decisions/DECISION_LOG.md)
- 핸드오프: [handoff/](handoff/)
- 파생 추출: [sources/derived/README.md](sources/derived/README.md)

## 구현·흐름·계획 진입

- 시스템·코드 스펙: [specs/README.md](specs/README.md)
- 플레이어 흐름: [flows/README.md](flows/README.md)
- 이후 작업: [plans/README.md](plans/README.md)

## Known conflicts

- 기획서 표지·본문 제목은 `<두근두근 새내기>`다. 3쪽 게임명 칸에는 `캠퍼스로망, 두근두근새내기`가 같이 있다. 어느 쪽을 스토어 제목으로 쓸지는 미결정.
- 나인기 눈 색은 7쪽에 `호박빛`과 `검정색`이 한 칸에 같이 있다.
- 14쪽 히든 엔딩은 일반 규칙과 예시가 한 경우만 겹친다. 인덱스의 빈칸을 본다.
- 파생 추출문은 띄어쓰기가 깨져 있다. 검색용이며 정본이 아니다.

## Whole-flow reading path

1. [README.md](README.md)
2. [WORKING-METHOD.md](WORKING-METHOD.md)
3. 기획서 PDF 1–20쪽
4. [internal/10-design-proposal-index.md](internal/10-design-proposal-index.md)
5. [decisions/DECISION_LOG.md](decisions/DECISION_LOG.md)


## 2026-10-10 개발 설계 통합

원본 PDF와 기존 문서 위치를 유지한다. 현재 사용자 변경은 [DECISIONS.md](DECISIONS.md),
변경 이유는 기존 [결정 로그](decisions/DECISION_LOG.md)와 [ADR](adr/README.md)에 남긴다.
원본 사실과 현재 승인된 각색·구현 범위를 구분하며, 아래 설계 초안이 원본 바이트를 대체하지 않는다.

### 문서 정본과 갱신 지도

v0.3 문서 패키지 · 2026-10-10 · 설계 통합 및 Ren’Py PC 데모 개발 단계

**무엇을 고치면 어디를 함께 고칠지** 찾는 입구다. 아래 담당은 책임 역할의 제안이며 실제 팀원을 지정한 것이 아니다. 한 사람이 여러 역할을 맡아도 정본은 영역별 한 곳으로 유지한다. 파일에 적힌 초안·제안 상태는 이 목록에 있다고 승인된 상태가 되지 않는다.

## 빠른 시작

- 처음 읽기: [README](../README.md) → [프로젝트 맥락](../PROJECT_CONTEXT.md) → [현재 결정](DECISIONS.md) → [전체 구조](ARCHITECTURE.md).
- 작업 방법: [AGENTS.md](../AGENTS.md)와 해당 [작업 스킬](../.agents/skills).
- 문서를 바꾸기: [프로젝트 관리 기준](PROJECT_GOVERNANCE.md) → 아래 영향표 → 필요한 경우 [ADR](adr/README.md).
- 실제로 무엇을 했는지 확인: [개발 작업 기록](../DEVELOPMENT_LOG.md)와 [검수 근거](VALIDATION.md). 버전별 주요 차이는 [CHANGELOG](../CHANGELOG.md).

## 영역별 정본

| 영역 | 정본 또는 관리 파일 | 상태·역할 | 담당 역할 | 갱신하는 때 |
|---|---|---|---|---|
| 현재 사용자 방향·미정 | [DECISIONS.md](DECISIONS.md) | 결정 상태 정본. 제안과 확정 분리 | 프로젝트 책임자 | 승인·보류·취소·요구 변경 |
| 전체 진행·시스템 계약 | [ARCHITECTURE.md](ARCHITECTURE.md) | 전체 구조 설계 초안 | 시스템 설계 | 상태·전이·책임·ID·저장 계약 변경 |
| 원본 규칙 해석·상세 기획 | [DESIGN.md](DESIGN.md) | 원본 사실과 상세 제안 구분 | 게임·서사 설계 | 수치·달력·엔딩·인물·표현 변경 |
| 제작 단계·완료 조건 | [DEVELOPMENT_PLAN.md](DEVELOPMENT_PLAN.md) | 계획, 실행 이력 아님 | 제작 관리 | 작업 순서·범위·종료 기준 변경 |
| 데모의 데이터·저장·서버 경계 | [DEMO_DATA_AND_SERVICES.md](DEMO_DATA_AND_SERVICES.md) | 구현 검토 제안 | 클라이언트·시스템 설계 | 저장 구현 후보·데모 범위·서비스 채택 변경 |
| 설명용 데이터 계약 | [contracts/](../contracts) | JSON 예시. 실행 데이터·JSON Schema 아님 | 데이터 설계 | 필드·참조·효과·버전 계약 변경 |
| 기술·품질 제안 | [ENGINEERING_STANDARDS.md](ENGINEERING_STANDARDS.md) | 프로젝트 권고와 플랫폼 조건 분리 | 기술·QA | 엔진 선정·품질 목표·공식 요구 변경 |
| 기술 조사 근거 | [SOURCE_REGISTER.md](SOURCE_REGISTER.md) | 공식 출처·조회일·적용 범위 | 기술 조사 | 근거 추가·내용 변경·출시 전 재확인 |
| 문서·이력 관리 방법 | [PROJECT_GOVERNANCE.md](PROJECT_GOVERNANCE.md) | 팀 운영을 위한 제안 | 제작 관리 | 정본·검토·버전·기록 방식 변경 |
| 관리 방법의 근거 | [GOVERNANCE_SOURCES.md](GOVERNANCE_SOURCES.md) | 실제 프로젝트의 1차 자료 | 제작 관리 | 외부 관행의 인용·해석 변경 |
| 중요한 결정 이유 | [adr/README.md](adr/README.md) | 등록 인덱스. Ren’Py PC 데모 선택 결정 포함 | 결정 제안자·결정권자 | 장기 영향 결정·기존 결정 대체 |
| 출시 점검 | [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) | 미실행 점검 항목과 실제 결과 구분 | 출시·QA | 후보 빌드·OS·지원 기능·권리·심사 상태 변경 |
| 검수 증거 | [VALIDATION.md](VALIDATION.md) | 현재 문서 패키지 검수 범위 | 검수 담당 | 최종 파일 변경 후 재검사 |
| 작업 지침·스킬 | [AGENTS.md](../AGENTS.md), [.agents/skills/](../.agents/skills) | 재사용 절차. 게임 규칙 정본은 아님 | 개발 도구 관리 | 반복 작업의 실제 실패·계약 변경 |
| 프로젝트 맥락 | [PROJECT_CONTEXT.md](../PROJECT_CONTEXT.md) | 위 정본으로 가는 짧은 안내 | 프로젝트 책임자 | 방향·접근 범위·참고 경로 변경 |
| 변경 요약 | [CHANGELOG.md](../CHANGELOG.md) | 문서 패키지의 의미 있는 버전 차이 | 배포 문서 관리 | 검토 가능한 변경 묶음 완료 |
| 실제 수행 이력 | [DEVELOPMENT_LOG.md](../DEVELOPMENT_LOG.md) | 일자·행동·증거·결과·미실행 기록 | 해당 작업자 | 의미 있는 작업·검증·차단 발생 |
| 향후 작업 양식 | [.github/](../.github) | 로컬 템플릿. 실제 Issue·PR 아님 | 개발 도구 관리 | 필요한 보고 항목·검토 방식 변경 |
| 배포용 읽기 문서 | [handbook/](../handbook) | 위 Markdown을 요약한 파생본 | 문서 편집 | 원고 변경 후 재생성·시각 검수 |

원본 설정과 기획의 사실은 [PROJECT_CONTEXT.md의 기준 자료](../PROJECT_CONTEXT.md#기준-자료)에서 확인한다. 현재 사용자 결정은 DECISIONS.md, 과거 결정의 이유는 ADR, 실행 결과는 검수·작업 기록이 각각 정본이다. 같은 사실을 여러 파일에 복제하기보다 정본에 링크한다.

## 변경 영향의 최소 확인표

| 바뀌는 것 | 함께 확인할 것 |
|---|---|
| 후보 임계값·엔딩·시간 비용 | 결정 상태 → 규칙표 → 조건·효과 참조 → rulesetVersion·기존 회차 정책 → 경계 테스트 |
| 사건·노드 ID와 연결 | 그래프 → 대본·달력 참조 → contentVersion → 저장 재개 매핑 → 정상경로·복원 검수 |
| 원본 멤버와 게임 배역 연결 | 원본 참조 보존 → CastDefinition → castMappingVersion → 이전 저장의 정체성 → 배역 독립성 검수 |
| 저장 필드·엔진 | 스키마·호환 지원 범위 → 변환·복구 → 구버전 fixture → 실제 종료·재실행·로드 |
| 대사·자산 | 서사 지식·분기 → 번역·음성·자막 → 자산 출처·이용 범위 → 콘텐츠 검수 |
| 작업 스킬 | 범용 절차인지 프로젝트 사실인지 구분 → 관련 예시·템플릿 → 형식·실제 적용 검토 |
| Markdown 정본 | 내부 링크 → 요약/핸드북 파생본 → 검수 기록·변경 요약. 파생본만 고쳐 정본과 다르게 두지 않음 |

모든 변경에 모든 문서를 고치라는 뜻은 아니다. 해당하지 않는 항목은 이유를 적고 제외한다. 공개·업로드가 필요하면 대상 저장소·경로·브랜치와 요청 범위를 먼저 확인한다.

이 패키지의 `.github/ISSUE_TEMPLATE`은 저장소 루트의 해당 경로와 기본 브랜치에 반영되어야 GitHub 폼으로 사용할 수 있다. 패키지 하위 폴더에 보관하는 것은 템플릿 파일 제공이며 활성화 확인이 아니다. 스킬의 자동 인식도 실제 배치 위치와 실행 환경에서 별도로 확인한다.
