# 프로젝트 운영 조사: 공식 출처와 적용 범위

확인일: **2026-10-10**. [PROJECT_GOVERNANCE.md](PROJECT_GOVERNANCE.md)의 근거다. 게임·엔진 개발팀의 공개 저장소/공식 문서, GitHub 공식 문서, ADR 제안자의 원문을 확인했다. Google Drive는 조회하거나 수정하지 않았다.

## 읽는 방법과 한계

- **관찰 사실:** 해당 출처가 실제로 명시한 절차와 구조다.
- **프로젝트 적용:** 이 소규모 서사 게임에 맞춰 추가·축소한 제안이다. 원문이 이 게임의 규칙이나 AI 사용을 승인한 것은 아니다.
- 공개된 운영 지침은 팀 내부의 모든 실제 행위를 관찰했다는 뜻이 아니다. 대형 공개 프로젝트 몇 곳을 전체 게임 산업의 통계나 보편 표준으로 일반화하지 않는다.
- `master`, `stable`, `latest` 링크는 바뀔 수 있다. 아래 확인일의 열람 근거이며 향후 기여·출시·도구 변경 시 다시 확인한다. 영구적인 외부 정책 증빙이 필요하면 당시 커밋 또는 문서 이력 URL을 추가한다.
- GitHub 기능을 설명하는 자료와 게임 제작 관행의 근거를 구분했다. 특정 기능이 이 저장소에 설정됐다는 증거로 사용하지 않는다.
- 게임 엔진의 기여 정책은 그 엔진으로 게임을 만드는 정책과 다르다. 여기서는 어떤 상위 프로젝트에도 기여를 제출하지 않았다.

## G01 OpenTTD contributing

- 문서: [OpenTTD CONTRIBUTING.md](https://github.com/OpenTTD/OpenTTD/blob/master/CONTRIBUTING.md)
- 성격: 실제 오픈소스 게임 개발팀의 기여 지침. 확인일: 2026-10-10.
- 확인한 부분: Bug reports, Pull requests, Pull request validation, Are there any development docs?, Use of AI, Project goals.
- 뒷받침하는 사실: 최소 재현·세이브·스크린샷·환경을 요청하고, 좁은 PR 범위·작업 브랜치·논리적 커밋·CI를 안내한다. 개발 문서는 여러 곳에 분산돼 있으며 진입 링크를 제공한다. 핵심과 확장 콘텐츠 API의 범위를 구분한다.
- 적용: 게임 재현 양식, 작은 변경 묶음, 문서 색인, 핵심·콘텐츠 경계.
- 적용 한계: OpenTTD의 게임 목표·브랜치 이름·규칙을 복사하지 않는다. 확인일 기준 LLM 생성 이슈/PR에 제한을 두므로 이 사례를 AI 개발의 보편적 승인 근거로 사용할 수 없다.

## G02 OpenTTD release

- 문서: [Releasing OpenTTD](https://github.com/OpenTTD/OpenTTD/blob/master/docs/releasing_openttd.md)
- 성격: 게임 유지관리자의 실제 출시 절차. 확인일: 2026-10-10.
- 확인한 부분: Branch or Backport, Prepare changelog documentation, Prepare website release announcement, Make the actual OpenTTD release, Tell the world.
- 뒷받침하는 사실: RC 단계의 release 브랜치, 버전·API·savegame 관련 준비, changelog 검토, 태그·릴리스, 빌드 워크플로 완료, 상점 공개·공지를 구분한다. 변경 기록은 독자가 문맥 없이 이해할 수 있도록 편집하며 미출시 기능의 중간 수정을 모두 담지 않는다.
- 적용: 이력 종류 분리, 배포 단계 구분, 정확한 릴리스 식별과 검증.
- 적용 한계: 소규모 프로젝트에 동일한 브랜치·스토어·승인자 체계가 필요하다는 근거는 아니다. 원문의 배포 계정·인증 절차를 실행하지 않는다.

## G03 OpenTTD savegame format

- 문서: [OpenTTD's Savegame Format](https://github.com/OpenTTD/OpenTTD/blob/master/docs/savegame_format.md)
- 성격: 게임 저장 형식 문서. 확인일: 2026-10-10.
- 확인한 부분: Outer container, Chunks, Guidelines for network-compatible patch-packs.
- 뒷받침하는 사실: 저장 형식에 별도 버전이 있고, 기능 영역별 데이터 구조·호환 목적의 필드 네이밍을 문서화한다.
- 적용: 앱 버전만으로 저장 구조를 설명하지 않고 schemaVersion과 변환 계약을 따로 기록한다.
- 적용 한계: OpenTTD의 바이너리 압축·청크·네트워크 설계를 이 서사 게임에 채택한다는 뜻이 아니다. 문서 본문에 오래된 갱신일 표기가 있으므로 구체 구현을 옮기려면 현재 코드도 확인해야 한다. 이번에는 원리만 참고했다.

## G04 Wesnoth contributing

- 문서: [Wesnoth CONTRIBUTING.md](https://github.com/wesnoth/wesnoth/blob/master/CONTRIBUTING.md)
- 성격: 실제 게임의 코드·콘텐츠 기여 지침. 확인일: 2026-10-10.
- 확인한 부분: Code Formatting, Bug Reports, Information to Include, Pull Requests.
- 뒷받침하는 사실: WML 형식을 CI로 검사하고, 버그 종류에 맞는 증거를 요청한다. 가능한 변경에 단위 테스트를 추가하도록 안내하며 회귀 탐지 목적을 설명한다. 생성/보조 코드도 제출자가 이해·설명·검증할 책임을 두고, 주로 생성된 PR에는 표시 조건을 둔다.
- 적용: 콘텐츠 검사, 필요한 만큼의 재현 증거, 수정과 회귀 테스트의 결합, AI 산출물 검수 책임.
- 적용 한계: Wesnoth 정책은 다른 팀의 정책을 대표하지 않는다. 이 프로젝트의 테스트 명령·WML 채택·엔진을 결정하지 않는다.

## G05 Wesnoth maintenance tools

- 문서: [Maintenance tools](https://wiki.wesnoth.org/Maintenance_tools)
- 성격: 게임 팀 공식 위키의 콘텐츠 유지보수 도구 설명. 확인일: 2026-10-10.
- 확인한 부분: wmlscope, wmllint, wmlindent 및 권장 변환 순서.
- 뒷받침하는 사실: 없는 매크로·자산 참조 검사, 콘텐츠 문법·전환 검사, 형식 정리 도구가 있다. 변환은 dry-run, 백업을 남기는 실행, diff 확인, 참조 검사, 테스트, 정리 또는 되돌리기 순서로 안내된다.
- 적용: 콘텐츠 ID·자산 링크 검사, 변환 전후 비교·백업·회귀 검증.
- 적용 한계: 도구의 설치·실행은 하지 않았다. 이 게임의 세이브 변환기나 콘텐츠 검사기가 이미 존재한다고 주장하지 않는다.

## G06 Wesnoth compatibility

- 문서: [CompatibilityStandards](https://wiki.wesnoth.org/CompatibilityStandards)
- 성격: 게임 팀 공식 위키의 콘텐츠 API 호환 정책. 확인일: 2026-10-10.
- 확인한 부분: When NOT to deprecate, Documentation, How to deprecate, Deprecation levels.
- 뒷받침하는 사실: 단순 스타일·개명을 위한 불필요한 API 폐기를 경계한다. 폐기·제거의 이유와 대체 방법을 변경 기록에 남기며, 간단한 호환 래퍼를 별도 모듈에 모으고 가능하면 변환 도구를 지원하도록 안내한다. 폐기와 제거를 구분한다.
- 적용: 호환 정책·변환 계획·지원 종료 조건, 경계 어댑터, ID 의미 보존.
- 적용 한계: 원문은 소프트웨어 API 정책이며 그래픽·설정 서사의 영구 호환을 요구하지 않는다. 이 게임의 캐스팅 정체성과 저장 의미에 대한 보존 정책은 프로젝트 특성에서 도출한 별도 제안이다. Wesnoth의 정확한 유예 기간을 강제하지 않는다.

## G07 Godot proposals

- 문서: [Godot Improvement Proposals README](https://github.com/godotengine/godot-proposals/blob/master/README.md)
- 성격: 실제 게임 엔진 팀의 기능 제안 절차. 확인일: 2026-10-10.
- 확인한 부분: How to suggest improvements, Rules for proposal issues, How we evaluate proposals.
- 뒷받침하는 사실: 버그와 기능 제안을 구분하며, 구체화된 제안과 초기 논의를 구분한다. 문제 맥락·대안·구체 설계와 한 제안당 한 이슈를 요구하고, 핵심 변경의 필요성·복잡성과 확장 수단으로 해결할 수 있는지를 평가한다.
- 적용: 작은 기능 제안, 문제부터 적기, 범위·유지보수 비용 확인.
- 적용 한계: 별도 제안 저장소까지 만들 필요는 없다. 원문은 AI로 제안문을 작성하지 말도록 규정하므로, 작성된 패키지를 Godot에 제출할 수 있다는 뜻이 아니다.

## G08 Godot class reference

- 문서: [The class reference](https://contributing.godotengine.org/en/latest/development/documentation/class_reference.html)
- 성격: 게임 엔진의 문서 기여 절차. 확인일: 2026-10-10.
- 확인한 부분: The source of the class reference, Updating class reference when working on the engine.
- 뒷받침하는 사실: 웹과 에디터 문서를 맞추기 위해 메인 저장소를 정본으로 삼고 생성된 문서 사본을 직접 수정하지 않게 한다. API 변경 때 문서도 갱신하고 관련된 변경만 커밋하도록 안내한다.
- 적용: Markdown 정본과 읽기용 핸드북 분리, 변경과 문서의 동시 검토.
- 적용 한계: 모든 종류의 문서를 코드에서 생성해야 한다는 의미가 아니다. 이 패키지의 PDF/DOCX 자동 생성기가 설치·동작한다는 증거도 아니다.

## G09 Godot release policy

- 문서: [Godot release policy](https://docs.godotengine.org/en/stable/about/release_policy.html)
- 성격: 게임 엔진의 버전·호환·업그레이드 정책. 확인일: 2026-10-10.
- 확인한 부분: Godot versioning, Should I upgrade my project to use new engine versions?, What are the criteria for compatibility across engine versions?
- 뒷받침하는 사실: Godot는 자체 해석을 둔 major/minor/patch를 사용하고, 업데이트 종류별 호환 위험을 구분한다. 엔진 업그레이드의 버전 관리·백업·검증 필요성과 허용할 변경 범위를 설명한다.
- 적용: 숫자보다 실제 호환 계약을 우선하고 엔진 업데이트를 검증된 작업으로 관리한다.
- 적용 한계: 특정 Godot 버전 채택을 권고하거나 이 게임에 동일한 버전 정책을 강제하지 않는다. 현재 지원 버전 목록·예상 출시일은 변하기 쉬우므로 본 패키지의 영구 규칙으로 복사하지 않았다.

## G10 Godot doc checklist

- 문서: [Documentation contribution checklist](https://contributing.godotengine.org/en/latest/development/documentation/docs_contribution_checklist.html)
- 성격: 게임 엔진의 문서 PR 품질 체크리스트. 확인일: 2026-10-10.
- 뒷받침하는 사실: 코드만이 아니라 문서에도 별도의 작성·링크·표현·PR 확인 항목을 둔다.
- 적용: 문서 링크·상태·예제·표현·배포본 검수 목록을 운영한다.
- 적용 한계: 이 프로젝트의 체크리스트 전체를 해당 원문이 요구하는 것은 아니다. 스킬 형식·게임 데이터·한국어 조판 검수는 패키지 특성에 맞춘 추가 항목이다.

## G11 ADR original

- 문서: [Michael Nygard, Documenting Architecture Decisions](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions)
- 성격: ADR 방식을 제안한 저자의 원문, 2011-11-15. 확인일: 2026-10-10.
- 확인한 부분: Decision, Status, Consequences.
- 뒷받침하는 사실: 중요한 결정마다 짧은 텍스트 기록을 저장소에 두고, 상황·결정·상태·결과를 적는다. 번호를 재사용하지 않으며 변경된 결정은 삭제하지 않고 대체 상태와 후속 기록을 남긴다.
- 적용: ADR 양식·색인·상태 전환·대체 연결.
- 적용 한계: 게임 개발 전체의 의무 표준이 아니다. 승인 증거·저장 영향·재검토 조건은 이 프로젝트가 추가한 필드다.

## G12 GitHub templates

- 문서: [About issue and pull request templates](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/about-issue-and-pull-request-templates)
- 성격: 저장소 플랫폼 공식 기능 설명. 확인일: 2026-10-10.
- 뒷받침하는 사실: 이슈·PR에 필요한 입력을 템플릿으로 안내할 수 있다. 이슈 양식은 `.github/ISSUE_TEMPLATE` 아래에 두며, 템플릿이 기본 브랜치에 있어야 사용 가능하다. PR 템플릿의 지원 위치도 설명한다.
- 적용: 버그·기능 제안·변경 검토 템플릿.
- 적용 한계: 파일을 로컬에 작성한 것은 GitHub에서 양식이 활성화됐다는 의미가 아니다. 형식과 기본 브랜치 반영을 별도로 검증해야 한다.

## G13 GitHub issue linking

- 문서: [Linking a pull request to an issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue)
- 성격: 저장소 플랫폼 공식 기능 설명. 확인일: 2026-10-10.
- 뒷받침하는 사실: PR과 이슈를 수동 또는 지원 키워드로 연결할 수 있다. 닫기 키워드는 기본 브랜치 대상 등의 조건을 따르며 병합 시 이슈가 닫힐 수 있다.
- 적용: 이슈→PR의 추적과 코드 병합/실제 출시 완료의 구분.
- 적용 한계: 커밋에 번호를 적는 것만으로 테스트·출시의 증거까지 자동 생기는 것은 아니다.

## G14 GitHub CODEOWNERS

- 문서: [About code owners](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)
- 성격: 저장소 플랫폼 공식 기능 설명. 확인일: 2026-10-10.
- 뒷받침하는 사실: 파일 패턴별 개인·팀을 지정할 수 있고 해당 계정의 쓰기 권한이 필요하다. 자동 검토 요청과 병합 전 필수 승인은 다르며 후자는 관련 설정이 필요하다. 초안 PR은 자동 소유자 검토 요청 대상이 아니다.
- 적용: 향후 담당자가 정해지면 선택적으로 검토 라우팅 도입.
- 적용 한계: 이 패키지는 실제 계정 지정·협업자 초대·권한 변경·브랜치 보호 설정을 수행하지 않았다.

## G15 GitHub releases

- 문서: [About releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)
- 성격: 저장소 플랫폼 공식 기능 설명. 확인일: 2026-10-10.
- 뒷받침하는 사실: 릴리스는 저장소 이력의 한 지점을 가리키는 태그에 기반하며, 릴리스 노트와 배포 파일을 연결할 수 있다. 태그 날짜와 공개 날짜는 다를 수 있다.
- 적용: 릴리스·커밋·산출물·검증의 연결.
- 적용 한계: GitHub 태그 또는 소스 아카이브는 플레이 가능한 게임, Steam 검수, 실제 상점 공개를 증명하지 않는다.

## 이번 프로젝트에 독자적으로 제안한 내용

다음 항목은 위 자료들을 참고했지만, 조사 대상 전체의 공통 규칙으로 확인한 내용은 아니다.

- 분야별 문서 정본 색인의 구체 파일 배치와 관리 역할
- 서사 노드·규칙·저장 스키마·배역 매핑의 버전을 분리하는 정책
- 원본 13명과 게임 배역 16개의 관계를 바꿀 때 이전 회차 정체성을 보존하는 요구
- 현재 단계에서 전체 구조·계약을 먼저 검토한 뒤 대표 데모를 추출하는 제작 순서
- 문서·스킬의 대표 성공/실패 사례 검토와 변경 이력 관리
- 1인 제작에 맞춘 짧은 브랜치·자기 점검·단계별 기준선과 범위 관리

게임의 확정 방향은 [DECISIONS.md](DECISIONS.md)를 따른다. 이번 조사로 엔진·캐스팅·임계값·저장 지원 기간을 새로 확정하지 않았다.
