# 개발 작업 기록

현재는 설계·문서 작업 단계다. 이 파일은 **실제로 수행한 행동과 확인 범위**를 남긴다. 예정 작업·검수 명세·실행 결과를 섞지 않는다. 공개 저장소에는 비밀값·개인 저장 원본·비공개 대화 전문을 넣지 않는다.

## 2026-10-10 — v0.3 문서·지침 패키지 정리

### 완료한 작업

- 기존 DESIGN·DEVELOPMENT_PLAN과 전체 ARCHITECTURE를 읽고, 전체 구조 우선·Steam 목표·16배역과 13명 원본 참조를 문서별로 대조했다.
- 공통 AGENTS.md와 프로젝트별 PROJECT_CONTEXT.md를 분리했다.
- 진행 그래프, 분기 콘텐츠, 저장·마이그레이션, QA·출시의 네 가지 스킬을 작성했다.
- 네 스킬에 포함된 YAML 형식·호출 설명을 검사했고, 문서 상대 링크·JSON 예시 구문과 예시 내부 노드 참조를 확인했다.
- 구버전 저장의 삭제 노드·새 플래그·배역 변경·자격 규칙 변경 사례를 **문서 기반으로 적용 검토**했다. 실제 엔진 실행이나 저장 변환 실험은 아니었다.
- 그 검토 후 저장 스킬에 명령 식별 정보·결과 참조 보존, 로드·되돌리기 시 이전 대기 입력 폐기 항목을 보강하고 형식 검사를 다시 수행했다.

### 이번 확장의 방향과 작업

- 사용자가 문서·설계·스킬 관리, 개발 이력, 유지보수·확장성 검토를 추가 요청했다.
- 현재 작업에서 **Drive를 읽거나 수정하지 않는다**는 범위를 확인했다. 로컬 자료와 허용된 GitHub를 사용한다.
- 문서 정본 인덱스, ADR 양식·인덱스, 변경 요약·작업 기록과 프로젝트 유지관리 스킬을 추가했다. 템플릿은 앞으로 사용할 양식이며 실제 승인이나 Issue·PR로 기록하지 않는다.
- 프로젝트 유지관리 스킬과 변경 영향·스킬 검토 양식을 작성했고, 기존 네 스킬을 유지했다.
- GitHub 공식 문법을 확인해 버그·기능 제안 Issue 폼과 PR 양식을 만들었다. 저장소에 Issue·PR을 만들거나 GitHub Actions를 구성한 작업은 아니다.

### 확장 검수

- 상태: 추가 문서·스킬·양식의 로컬 검사 완료. 통합 핸드북을 포함한 최종 묶음 검수와 원격 반영은 별도다.
- 대상: 추가 스킬·양식·문서 인덱스 및 기존 지침의 변경 부분.
- 수행한 검사: 다섯 스킬에 quick_validate.py를 실행해 모두 형식 검사 통과. 작성한 Markdown 15개의 상대 링크와 JSON 예시 구문, 스킬 UI YAML 5개를 확인했다.
- Issue 폼: 두 YAML의 구문·필수 키·고유 영문 ID·필드형·드롭다운 선택지를 확인했다. 실제 GitHub 화면·서버 검사와 템플릿 활성화는 미실행이다.
- 관련 관리 문서는 [정본 인덱스](docs/INDEX.md), [관리 기준](docs/PROJECT_GOVERNANCE.md), [관리 출처](docs/GOVERNANCE_SOURCES.md)에 연결했다. [VALIDATION.md](docs/VALIDATION.md)에 기록된 전체 문서 검사 범위는 Markdown 27개, 로컬 파일·섹션 링크 144개, 스킬 호출 YAML 5개, Issue 폼 YAML 2개다. 이는 문서 검수이며 게임 실행이나 GitHub 활성화 검증이 아니다.
- 교차 문서 검토 후 스킬 갱신 계기에 반복 오류뿐 아니라 요구·계약·도구 변경과 프로젝트 단계 전환도 명시했다. 해당 스킬과 검토 양식을 함께 수정하고 형식·참조 검사를 다시 수행했다.

### 수행하지 않은 작업

게임 코드 구현, 엔진 설치·실행, 게임 저장/로드·되돌리기 실행, 전체 플레이 도달성, 목표 OS 빌드, Steam 업로드·심사·출시는 수행하지 않았다. MBTI 궁합표 256칸과 미집필 대본을 검수 완료로 처리하지 않았다.

GitHub 반영은 요청됐으나 이 기록 시점에는 대상 저장소·브랜치·경로 확인과 원격 반영 결과가 없다. 반영 후 실제 대상·커밋·검증 결과를 추가한다. 전역 스킬 설치도 수행하지 않았다.

## 이전 설계 단계의 확인된 이력

아래는 이전 문서의 작성일·버전 설명을 바탕으로 재구성한 요약이다. 당시 명령 실행 로그나 게임 테스트 기록이 새로 확인됐다는 뜻은 아니다.

- 2026-10-09, v0.1: 원본 규칙과 미정을 DESIGN·제작 계획 초안으로 정리. 대표 하루 우선 제안 포함.
- 2026-10-10, v0.2: 전체 구조·시스템·데이터·저장 계약을 먼저 정하고 데모를 추출하는 순서로 변경. 13명 원본과 임시 중복 3자리의 16배역 구성을 반영.
- 과거 엔진 확인의 사실과 한계는 [DECISIONS.md의 실행 이력](docs/DECISIONS.md#확인된-실행-이력)을 참조한다. 이번 문서 작성에서 그 실행을 재현하지 않았다.

## 앞으로 추가할 작업 항목의 양식

다음은 복사할 양식이며 완료된 작업이 아니다.

```text
날짜 / 작업 ID:
요청·목표 / 수정 범위:
실제로 변경한 파일·ID:
근거·관련 결정·PR:
수행한 검사: 명령·환경·대상 버전·입력
결과: PASS / FAIL / BLOCKED / NOT_RUN
증거: 로그·재현 절차·스크린샷·커밋 등 확인 가능한 위치
수행하지 않은 범위 / 남은 결정:
후속 작업 / 종료 조건:
```

새 결론이 생겨도 과거 기록을 통과한 것처럼 고쳐 쓰지 않는다. 정정 날짜와 이유, 새 검증 결과를 덧붙인다.

### 최종 묶음 검수 · 2026-10-10

링크 추가 이후 최종 로컬 파일·섹션 링크 147개를 재검사했다. 핸드북 최종 17쪽의 시각 검수와 패키지 38개 파일을 확인했다. 이는 문서 묶음 검수이며 게임 실행·원격 GitHub 반영 검증은 아니다.

## 2026-10-10 — 기존 저장소 통합 준비

- 원격 main `80d0d44767caeee2a5c9f41bfab521e898869519`의 AGENTS, README, CORE, INDEX와 관련 거버넌스를 확인했다.
- 원본 소스와 기존 문서 경로를 보존하고 지침·문서 허브·결정 이력을 병합했다.
- `dev/playable-member-draft-20261010` 브랜치를 기존 main에서 생성했다.
- 스킬 5개와 Issue/PR 양식을 루트 경로에 배치했다. 기본 브랜치 병합이나 폼 UI 활성화 검증은 하지 않았다.
- 현재 사용자 승인인 멤버 이미지·프로필 사용과 Ren’Py PC 데모 선택을 기록했다.
- 핸드북 v0.3 원본 바이트는 보존했고, 이후 결정과의 차이를 handbook/README.md에 명시했다.
- 구현·런타임 검수·원격 최종 커밋 검증 결과는 수행 뒤 별도 항목으로 추가한다.

## 2026-10-20 — 결정 정본을 0.6.1 런타임과 대조

### 완료한 작업

- 브랜치 `utaha/decisions-sync-0.6.1`. 기준은 `dev/phase8-0.6.1-20261020`의 `38f78b112b9f232d1a0672b81fd05c4e6b54bb1c`. 초안 PR: https://github.com/aheyabaraya/miyeonsi/pull/2 (베이스 `dev/phase8-0.6.1-20261020`). main에는 푸시하지 않았다.
- 읽은 정본: 루트 `AGENTS.md`, `docs/DECISIONS.md`, `docs/decisions/DECISION_LOG.md`, `docs/DESIGN.md` 15절, `docs/DEVELOPMENT_PLAN.md`, `docs/INDEX.md`, `PROJECT_CONTEXT.md`, `CHANGELOG.md`, 이 일지, `docs/history/2026-10-10-remote/docs/DECISIONS.md`.
- 읽은 런타임·원고: `renpy/phase3-year-runtime/docs/phase7/ARCHITECTURE.ko.md`, `docs/phase7/LUA_SLICE.md`, `docs/phase8/CHANGELOG.md`, `game/data/narrative/approved-rules.json`, `game/data/content.json`, 런타임 README, `renpy/phase3-saeyan-year/docs/01_STORY_ARC.md`, `02_CONTENT_BUDGET.md`, `04_REVIEW_GATE.md`.
- 확인한 승인: 메시지 `Sentinel_31b10954fb1481918b01c46dc8650972`, 범위 `mbtiAxis` · `candidateComparison` · `newSaeyanEndingPolicy`. D01은 80 `gte`. 엔딩은 `approved-narrow-B`. 256칸은 축 승인과 함께 복원된 표이며 불일치 0. `productionActivated=false`.
- 정본을 고친 뒤 파생 문서를 맞췄다. `docs/plans/2026-10-20-min-decision-queue.md`를 추가하고 `docs/plans/README.md`, `docs/internal/PROJECT_INDEX.md`에 등록했다.
- 루트 `AGENTS.md`가 history 스냅샷만 결정 정본처럼 가리키던 문장을, 루트 `docs/DECISIONS.md`와 스냅샷을 함께 보이도록 고쳤다. 스냅샷 파일은 수정하지 않았다.
- 0.5.0 README 절, 런타임 `PROJECT_CONTEXT.md`의 0.5.0 문단, `01_STORY_ARC.md`, `02_CONTENT_BUDGET.md`, `04_REVIEW_GATE.md`에는 상태 표식만 붙였다. 당시 본문은 유지했다.
- 핸드북 DOCX는 열어서 「80 이상은 권장안이며 미확정」, 「256칸 전사와 대조가 아직 필요」, 「히든과 겹치는 조건을 정리해야 한다」가 남아 있음을 확인했다. 파일을 다시 만들지 않고 `handbook/README.md`에 차이를 적었다.

### 수행한 검사

문서 대조와 인용 확인이다. 게임을 실행하지 않았다. `content.json` 적재 여부는 `game` 아래 `.py`·`.rpy` 검색과 `options.rpy`의 `build.classify(..., None)`, `narrative_loader.py`가 `year.json`과 `annual-bundle.json`의 `approvedRules`를 읽는 코드로 확인했다.

### 수행하지 않은 범위

코드·데이터 JSON·이미지·폰트·`docs/sources/**`·history 스냅샷 본문·핸드북 DOCX 재생성·main 병합. `content.json`의 `playable` 불일치는 고치지 않았다. Adapter 기억 저장소는 이 환경에서 인증이 필요해 읽지 못했다.

### 원격 반영 중 확인된 제한

DOCX blob 생성은 성공했다(`356ab1bc7e22bdc6e98f28cfadf203f12973ce87`). PDF blob 업로드는 추가 승인 대기로 확정되지 않았고, 예상 SHA의 원격 조회가 404여서 이번 브랜치에서 제외했다. 승인 대기 중인 PDF를 다른 경로로 재시도하지 않았다. 다른 문서·코드·자산의 원격 반영은 별도로 검증한다.

## 2026-11-23 — PR12 remote state audit and local development handoff

- Through the authorized GitHub connector, inspected PR10/#11/#12 metadata and refs. All three were **open/unmerged**; #11 and #12 draft; PR12 head at start of audit was `cf0b028c7422b7505a472898ad6680c720e7e0e2` with base `test/annual-51-continuity` (head SHA changes with this documentation commit).
- Confirmed `screens.rpy` code/test/build script and existing authored assets; no workflows or Actions runs found. The four chat-produced visual mock screenshots/HTML were not in the repository and are **not native game captures**.
- Added PR12 local verification wrapper, delivery roadmap, screen-style reference and detailed worktree/SDK manual QA handoff; linked from README, documents index, plans index, functional specification, requirements and architecture.
- Actual GitHub connector source inspection only. **NOT_RUN:** Python tests in a complete local repo, Ren'Py lint and live GUI, Windows build/install, full 51-event human click-through, Steam upload. User will record local evidence through the handoff.
- No main merge, third-party artwork imports, official rules change, public publishing or user save modifications.
