# 두근두근 새내기 데모 데이터와 서버 설계

작성일 2026-10-10 · 설계 검토본 · 범위 Miyeonsi · Ren’Py PC 데모 선택

> 2026-10-10 구현 단계 추가: [ADR-0001](adr/0001-renpy-pc-demo.md)에 따라 Ren’Py PC 데모를 선택했다. 아래 계약·검수안은 설계 기준이며 실제 실행 결과는 [개발 일지](../DEVELOPMENT_LOG.md)에서 확인한다. 문서의 조건부 엔진 설명은 후보 비교 당시의 참고이며 선택 상태를 뒤집지 않는다.

## 1 결론과 현재 상태

**데모는 별도 게임 서버와 클라우드 DB 없이 만든다.** 제작자가 관리하는 콘텐츠 목록은 게임에 포함하고, 플레이 중 상태는 하나의 회차 객체로 관리하며, 저장은 선정한 엔진의 로컬 저장 기능에 연결하는 안을 권한다. DB 설계는 필요하지만, 이를 위해 PostgreSQL 서버나 SQLite를 반드시 설치할 필요는 없다.

완성판의 전체 진행 구조와 16개 배역의 연결을 먼저 정하고, 그 구조에서 데모를 추출한다. 데모와 완성판이 서로 다른 호감도·시간·저장 엔진을 갖지 않게 한다. 이 문서는 현재 ARCHITECTURE.md와 DESIGN.md의 계약을 저장소와 운영 관점에서 구체화한다. 승인·제안·미정 상태의 기준은 [DECISIONS.md](DECISIONS.md)다.

- **현재 방향:** Steam 목표 PC 2D 오프라인 1인용. 기존 창작 AI 아이돌 13명과 임시 중복 3자리로 16개 MBTI 배역을 구성한다.
- **아직 미정:** 실제 배역 배치, 중복 3명의 대상, 엔진, 목표 OS, Steam Cloud·업적, 데모 저장의 완성판 승계.
- **PC 데모 선택:** Ren’Py. 공식 문서를 참고했고 사용자 선택을 기록했다. 설치·실행·저장 호환성·Steam 연동의 검증 상태는 개발 일지에서 각각 확인한다. Unity의 설치·버전 출력은 확인됐지만 이 클라우드의 빈 프로젝트 실행은 실패한 이력이 있다. 이 결과가 다른 환경의 Unity 실행 불가나 다른 엔진의 실행 성공을 뜻하지 않는다.
- **이번 산출물:** 데이터 사전, 저장 계약, 운영 경계와 문서용 JSON 예제다. 실행 게임, 실제 DB, 서버, Steam 앱이나 배포는 생성하지 않았다.

여기서 이름의 ‘AI 아이돌’은 기존 창작 캐릭터 IP를 가리킨다. 게임 안에 생성형 AI API나 실시간 대화 서버가 필요하다는 뜻은 아니다.

## 2 가장 단순한 실행 구조

```text
제작 단계
  콘텐츠 원본 → ID와 연결 검사 → 배포용 ContentCatalog → 게임 빌드

플레이어 PC
  게임에 포함된 ContentCatalog ─읽기→ 진행기와 규칙
  화면 입력 ─명령→ 진행기와 규칙 ─일괄 변경→ RunState
  RunState ←저장과 복원→ 엔진 네이티브 세이브
  완료 기록 → ProfileState              설정 화면 → Settings

선택 기능을 승인한 경우만
  로컬 저장 파일 ↔ Steam Cloud
  승인된 특정 온라인 기능 ↔ 별도 API와 해당 기능의 저장소
```

클라우드 개발 컴퓨터는 문서·코드·빌드 작업을 하는 제작 도구다. 플레이어가 접속하는 게임 서버가 아니다. 개발 컴퓨터가 꺼져 있어도 배포된 오프라인 게임의 시작·진행·저장은 가능해야 한다. Steam 배포를 선택했다고 자체 서버를 계속 켜 둘 필요가 생기지는 않는다.

## 3 데이터를 네 곳으로 나눈다

| 논리 저장소 | 내용과 정본 | 쓰는 주체 | 기본 물리 저장 제안 |
|---|---|---|---|
| ContentCatalog | 배역, 사건, 노드, 규칙, 텍스트·자산 참조 | 제작 과정만 변경 | 버전 관리한 JSON 또는 엔진 데이터 파일을 빌드에 포함 |
| RunState | 현재 회차의 날짜·호감·단서·루트·커서·결정 기록 | 단일 명령 처리기 | 실행 중 메모리, 저장 시 엔진 네이티브 슬롯 안의 게임 변수 |
| ProfileState | 회차에 걸친 본 장면·엔딩·해금 기록 | 완료 기록 처리기 | 엔진의 영구 데이터 기능 |
| Settings | 언어·음량·표시·접근성 설정 | 설정 어댑터 | 엔진 기본 환경설정 우선 |

‘별도 저장소’는 논리적 책임을 뜻한다. 반드시 파일 네 개, DB 네 개, 프로그램 네 개를 만들라는 뜻이 아니다. 실제 파일 구분은 엔진 선정 후 확인한다. 슬롯 목록·썸네일·최근 저장 표시는 가능한 한 엔진에서 얻고 별도 DB로 이중 관리하지 않는다.

**한 예:** 플레이어가 루아를 참조하는 배역과 도서관에 가서 호감이 오르면 RunState만 바뀐다. 원본 멤버 프로필이나 전체 배역 정의를 수정하지 않는다. 이전 회차를 불러와도 이미 본 엔딩의 ProfileState를 자동으로 지우지 않는다.

## 4 논리 DB의 엔터티와 관계

아래 표는 테이블로도 표현할 수 있는 **논리 데이터 모델**이다. 기본안에서는 콘텐츠 파일과 저장 객체의 레코드로 구현한다. PK는 고유 식별자, FK는 다른 레코드를 가리키는 참조다.

| 엔터티 | 키 | 핵심 관계와 제약 | 소유 |
|---|---|---|---|
| MemberReference | canonicalMemberID | 원본 13명. 설정 버전과 원본 MBTI 참조 | 콘텐츠 |
| CastDefinition | gameCastID | MemberReference를 참조. roleMBTI는 게임 배역 값 | 콘텐츠 |
| CastAssignment | gameCastID | 배역당 1개. 기본 배치 또는 임시 중복과 확정 여부 | 콘텐츠 |
| RouteDefinition | routeID | 공략 배역 1개에 연결. 현재 전체 계획은 배역별 1개 | 콘텐츠 |
| EventDefinition | eventID | 여러 노드, 진입 조건, 역할 바인딩, 반복 정책 | 콘텐츠 |
| DialogueNode | nodeID | eventID FK. 다음 노드·선택·끝 중 허용된 연결 | 콘텐츠 |
| ChoiceDefinition | choiceID | 소속 nodeID와 효과·다음 노드 | 콘텐츠 |
| CalendarEntry | boundaryID | 일차·시간대에서 eventID 또는 진행 경계 연결 | 콘텐츠 |
| EndingDefinition | endingID | routeID는 공통 결말이면 null. 조건과 우선순위 | 콘텐츠 |
| LocalProfile | profileID | 기본 1개. 인터넷 계정이 아님. 여러 회차와 해금 보유 | 로컬 |
| Run | runID | profileID와 콘텐츠·규칙·캐스팅 버전 참조 | 회차 |
| Relationship | runID + gameCastID | 회차당 배역별 최대 1개. 호감 0~100 | 회차 |
| EventOccurrence | runID + occurrenceID | 같은 eventID가 반복돼도 발생 ID가 다름 | 회차 |
| DecisionReceipt | runID + decisionToken | 한 선택 대기의 결과 한 번. 효과와 같은 상태에 저장 | 회차 |
| RunClue / RunItem | runID + clueID / itemID | 정의된 단서·아이템만 참조 | 회차 |
| ProfileUnlock | profileID + unlockID | 같은 해금을 두 번 추가하지 않음 | 영구 기록 |
| SaveSnapshot | profileID + slotID | 슬롯 하나는 한 회차의 한 시점. 여러 슬롯이 같은 runID 가능 | 저장 어댑터 |

관계의 중심은 `MemberReference 1 → 여러 CastDefinition`, `CastDefinition 1 → 여러 회차의 Relationship`, `LocalProfile 1 → 여러 Run`, `Run 1 → 여러 EventOccurrence와 DecisionReceipt`다. **같은 원본 멤버를 두 배역에 써도 Relationship의 키가 다르므로 호감이 합쳐지지 않는다.**

기획본에서는 미배치 canonicalMemberID를 null로 둘 수 있다. 실행 가능한 빌드에서는 실제 등장 배역의 참조가 모두 유효해야 한다. 완성판 검수는 16개 고유 gameCastID, 16개 roleMBTI, 13개 원본 멤버의 사용과 추가 3자리의 임시 중복 표시를 검사한다. 역할 번호나 임시 예제의 배열 순서는 캐스팅 확정이 아니다.

## 5 데이터 사전

ID는 이름·번역·배열 위치와 분리한 안정된 문자열이다. MBTI는 정해진 16유형의 열거형, 날짜 판정은 실제 PC 시각 대신 게임 일차를 쓴다. 아래 타입은 엔진에 독립적인 제안이다.

### 콘텐츠의 필드

| 레코드와 필드 | 타입 | 의미와 검사 |
|---|---|---|
| MemberReference.canonicalMemberID | string | M01~M13의 원본 ID. 게임용으로 원본 설정을 덮어쓰지 않음 |
| MemberReference.sourceVersion | string | 참조한 원본 레지스트리 버전 |
| MemberReference.canonicalMBTI | MBTI | 원본 설정. roleMBTI와 별개 |
| CastDefinition.gameCastID | string | 배역의 PK. 이름 변경 뒤에도 유지 |
| CastDefinition.canonicalMemberID | string 또는 null | 확정 빌드에서는 유효한 원본 FK |
| CastDefinition.roleMBTI | MBTI 또는 null | 기획 중 미정 허용. 완성판에서 16유형 각각 하나 |
| CastAssignment.kind | base / temporary_duplicate / unassigned | 임시 재사용과 미배치를 구분 |
| CastAssignment.status | proposed / approved / unassigned | 제작 확정 상태. proposed를 자동 승인 처리하지 않음 |
| RouteDefinition.gameCastID | string | 해당 배역만의 관계·결말 연결 |
| EventDefinition.repeatPolicy | once_per_run / once_per_occurrence 등 | 멱등성과 별개로 반복 보상의 허용 범위 제어 |
| DialogueNode.kind | say / choice / branch / end 등 | 허용된 노드 종류만 처리 |
| ChoiceDefinition.effects | Effect 목록 | 허용 효과만 사용. 임의 코드·필드 경로 실행 금지 |
| Condition | kind, 비교값, 자식 조건 | 제한된 비교와 AND/OR/NOT. 평가에 부작용 없음 |
| TextKey / AssetKey | string | 실제 문구·파일과 분리. 없는 참조는 빌드 검사에서 오류 |

### 회차 상태의 필드

| 필드 | 타입 | 의미와 검사 |
|---|---|---|
| schemaVersion | integer | 상태 구조 버전. 현재 예제 1은 문서용 |
| runID / profileID | string | 새 게임은 새 runID. profileID는 로컬 구분자 |
| revision | integer ≥ 0 | 같은 진행 가지에서 확정 명령마다 증가. 오래된 저장 로드는 과거 값 복원 |
| contentVersion / rulesetVersion / castMappingVersion | string | 내용·규칙·캐스팅을 각각 고정 |
| player.name / player.mbti | string / MBTI | 게임 표시용 입력. 이름의 길이·제어문자·텍스트 태그를 검증 |
| progress.macroState | 열 개 전체 진행 상태 중 하나 | Title~Replay의 승인된 전이만 허용 |
| progress.dayPhase | string 또는 null | 하루 안의 단계. 없는 단계는 null |
| progress.activeEventOccurrenceID / returnPoint | ID 또는 null / object 또는 null | 사건 종료 뒤 복귀 위치 |
| calendar.dayIndex / activitySpent | integer ≥ 0 | 임의의 현실 날짜 경과로 변화하지 않음 |
| calendar.processedBoundaryIDs | ID 집합 | 루트·종료 경계 중복 처리 방지 |
| relationships | map<gameCastID, object> | affection 정수 0~100, relationshipFlags 집합 |
| route | object | chosenRouteID·chosenGameCastID는 함께 null 또는 함께 유효 |
| buddy.bond / memoryFragmentIDs | integer / ID 집합 | 유대와 기억 획득을 별도로 관리 |
| mystery.clueStates / identityRevealed | map / boolean | 단서 진행과 정체 확인을 구분 |
| world | object | questFlags, inventory, completedEventOccurrences |
| cursor | object 또는 null | eventID·nodeID·visitIndex·waitKind·pendingDecisionToken |
| receipts.processedDecisionTokens | map<token, receipt> | choiceID·결과 revision 등. 호감·커서와 함께 복원 |
| ending | object | endingID는 미확정이면 null. 결말 확정 뒤 일반 진행 금지 |

시간·호감·유대의 구체 규칙, 하루 예산, 후보 80 경계와 엔딩 우선순위는 별도 결정표를 따른다. 타입 표나 테스트 숫자가 미정 규칙을 승인하지 않는다.

### 저장과 프로필의 필드

| 필드 | 타입 | 의미 |
|---|---|---|
| saveEnvelope.formatKind | string | 논리 예제와 네이티브 저장 형식을 구별 |
| productChannel | demo / full / test | 데모와 정식판 혼입 방지 |
| buildID / engineVersion | string 또는 null | 실제 생성 빌드와 엔진. 예제는 미구현임을 표시 |
| slotID / savedAtUtc | string / ISO 8601 문자열 | 표시·찾기용. 저장 시각으로 서사 판정하지 않음 |
| ProfileState.profileSchemaVersion | integer | 영구 기록의 별도 버전 |
| ProfileState.seenSceneIDs / unlockedEndingIDs | ID 집합 | 회차 로드로 되돌리지 않는 기록 |
| Settings.settingsSchemaVersion | integer | 엔진 기본값과 프로젝트 추가 설정의 변환 구분 |
| Settings.device / Settings.portable | object / object | 해상도 등 기기 설정과 이동 가능한 선호를 논리적으로 구분 |

## 6 콘텐츠 파일과 예제의 사용법

제안 폴더는 `content/members`, `content/cast`, `content/calendar`, `content/events`, `content/routes`, `content/endings`, `content/text`, `content/assets`다. 작은 데모는 이들을 한두 파일로 합쳐도 된다. Git에서 변경을 검토하기 쉬운 텍스트 파일을 정본으로 두고, 필요하면 빌드 시 엔진에 맞게 변환한다. 실행 중 원격 URL에서 사건이나 규칙을 받아 덮어쓰지 않는다.

첨부 계약 예제는 다음과 같다.

- [save-state.example.json](../contracts/save-state.example.json): 도서관 선택 뒤 호감·커서·결정 기록이 함께 저장되는 두 배역의 부분 예제. 실제 초기 호감표를 전사한 값이 아니며 완성판의 16개 관계를 모두 담은 저장도 아니다.
- [content-catalog.example.json](../contracts/content-catalog.example.json): 원본 13명 참조와 미배치 16자리, 명시적으로 구분한 사건 형태 예제. 16자리의 실제 캐스팅은 모두 미정으로 유지한다.

두 파일은 **구현 계약을 설명하는 JSON 문서**다. Ren’Py가 이 JSON을 그대로 읽어 게임을 재개하지 않는다. 실행 가능한 콘텐츠, 완성 대본, 최종 JSON Schema도 아니다. 정식 입력으로 사용하려면 캐스팅·텍스트·자산·규칙을 채우고 별도의 검증과 변환을 구현해야 한다. 파일의 fixtureNotice는 이런 한계를 설명하는 문서 메타데이터다.

## 7 선택한 Ren’Py의 연결 계약

Ren’Py 네이티브 저장은 Python 상태뿐 아니라 실행 문장과 화면·음악 등 엔진 상태를 보관한다. 따라서 게임 변수만 담은 JSON을 네이티브 세이브의 대체품으로 부르지 않는다. 변경 가능한 상태는 `default`로 초기화하는 방식을 우선 검토하고, 콘텐츠 상수와 분리한다. `default`는 누락 변수 초기화에 도움을 주지만 기존 중첩 딕셔너리의 모든 신규 필드를 자동 마이그레이션하는 계약은 아니다. [저장 공식 문서][S1] [default 공식 문서][S2]

| 논리 계약 | Ren’Py 후보 연결 | 구현 전 검증 |
|---|---|---|
| RunState | default로 초기화한 저장 대상 객체 | 중첩 값·참조·되돌리기 동작 |
| SaveSnapshot | 엔진 슬롯 저장과 보조 메타데이터 | 커서와 실행 문장이 같은 상태를 복원하는지 |
| ProfileState | persistent | 영구 해금과 회차 상태가 섞이지 않는지 |
| Settings | 엔진 preferences 우선 | 영구 데이터의 실제 파일 배치와 클라우드 영향 |
| Load migration | 저장 메타데이터 사전 검사와 after_load 단계 | 엔진 호환 확인, 변환 실패와 구버전 복구 |

엔진은 저장을 불러올 때 현재 문장을 다시 실행할 수 있다. 화면 평가·레이아웃·대사 표시 함수 안에서 호감이나 보상을 직접 변경하지 않는다. 선택 결과를 명시적 명령으로 받아 한 번 처리한다. 도메인 커서를 저장해도 Ren’Py의 문장 ID·호출 위치 호환성을 대신하지 못한다. 엔진 릴리스 간 저장 호환성도 보장되지 않으므로 엔진 버전 변경은 별도 회귀 검수 대상이다. [저장과 복원 공식 문서][S1]

기존 상세안은 롤백을 첫 검증 범위에서 제외한다. 이 방침을 채택하면 Ren’Py의 기본 롤백 UX와 충돌하지 않도록 명시적으로 구성·표시해야 한다. 나중에 허용한다면 호감·단서·커서·결정 기록을 함께 되돌려야 하며, 영구 해금은 별도 정책을 따른다. 단순히 receipts를 persistent에 넣으면 되돌린 선택을 다시 할 수 없거나 결과가 누락될 수 있다.

## 8 명령과 저장의 일관성

논리 처리 순서는 `토큰 확인 → 현재 버전과 조건 검사 → 후보 상태에 모든 효과와 커서 적용 → 불변 조건 검사 → 저장 정책의 보관 완료 → 정본 교체와 표시`다. 효과 일부만 먼저 쓰는 부분 성공은 허용하지 않는다.

**결정 토큰:** `runID + eventOccurrenceID + nodeID + visitIndex + choiceWaitIndex`를 구분할 수 있는 값이다. 선택지를 보여주기 전에 한 번 만들며 화면을 다시 그릴 때 바꾸지 않는다. 같은 대기의 다른 선택도 같은 결정 자리이므로 choiceID를 토큰의 독립성 기준으로 쓰지 않는다. 기존 토큰과 같은 payload면 AlreadyApplied, 같은 토큰에 다른 payload면 Rejected와 reason=DecisionPayloadConflict로 처리한다. 새로운 날에 허용한 만남은 새 occurrenceID를 쓴다.

**저장과 명령 성공을 구분한다:** 위 계약은 모든 대사 줄마다 파일을 쓰라는 뜻이 아니다. 데모에서 어떤 명령을 복구 체크포인트로 보관할지는 저장 정책으로 정한다. 일반 문장 진행은 엔진 메모리에 남을 수 있고, ‘저장됨’ 표시는 파일 저장 성공을 확인한 뒤에만 한다. 체크포인트 보관이 필요한 명령은 실패 시 확정하지 않고 이전 안정 상태 유지 또는 재시도를 제공한다. 네이티브 엔진에서 이 계약을 만족하는 실행 위치를 실제로 검증해야 한다.

수동 저장은 우선 기숙사에서 1슬롯, 직전 정상 사본, 자동 복구 체크포인트를 시험하는 제안이다. 최종 슬롯 수와 저장 가능 위치는 승인 전이다. 엔진의 자동저장 시점이 프로젝트의 안정 상태와 맞는지도 확인한다.

사용자 정의 파일 어댑터를 만들게 된다면 임시 기록·읽기 검증·정상본 보존·안전 교체 순서를 사용한다. Ren’Py 네이티브 파일에 임의 JSON 쓰기나 OS 파일 교체를 덧씌우지 않는다. 엔진 저장 API의 보장과 복구 방식을 먼저 확인하고, 강제 종료·디스크 부족에서 실제 결과를 시험한다. 현재 원자성이나 무손실이 검증됐다는 주장은 하지 않는다.

## 9 영구 해금과 회차 저장의 경계

ProfileState는 한 로컬 프로필의 해금 집합이다. 현재 회차의 선택 루트·호감·날짜는 여기에 넣지 않는다. 기본 데모에는 프로필 선택 화면이나 온라인 계정이 필요 없다. 구조상 profileID를 두되 단일 기본 프로필로 충분하다.

Ren’Py persistent는 특정 저장 지점과 분리되며 종료 시 또는 명시적인 저장 호출로 보관된다. 기본 병합은 필드별 최신 값을 사용하며, 집합 합집합 같은 별도 병합을 등록할 수 있다. 본 프로젝트에서는 해금의 합집합 여부를 명시적으로 정한다. 이 기능이 Steam Cloud의 파일 충돌을 자동으로 모두 해결한다고 가정하지 않는다. [persistent 공식 문서][S3]

엔딩 저장과 영구 해금은 서로 다른 보관 단위일 수 있다. 다음과 같은 **프로젝트 제안**으로 부분 실패를 복구한다.

1. 엔딩이 확정된 안정 상태와 `unlockID`를 회차에 기록한다.
2. 그 상태를 정상 저장한 뒤 같은 unlockID를 ProfileState 집합에 추가하고 보관한다.
3. 중간 종료 뒤 신뢰할 수 있는 해당 회차를 로드하면 아직 없는 해금만 다시 반영한다. 재실행해도 집합은 중복 증가하지 않는다.
4. 사용자가 명시적으로 해금을 초기화한 뒤 과거 저장이 복구에 의해 다시 해금시키는 문제는 초기화 정책을 별도로 정한다. 기본 데모에는 초기화 기능을 추가하지 않는다.

회상은 원래 회차를 변경하지 않는 별도 재생 상태를 사용한다. 데모 끝까지 봤다는 기록은 `demoCompleted`처럼 별도로 두고, 정식 배드 엔딩이나 미공개 결말 해금으로 취급하지 않는다.

## 10 저장 위치와 계정 구분

물리 경로는 엔진과 OS가 정해진 뒤 확정한다. 지금은 다음 추상 경로로 계약한다.

```text
<GameInstallRoot>/content/                   읽기 전용 배포 콘텐츠
<UserDataRoot>/<ProductNamespace>/<OwnerScope>/
    <EngineManagedSaveArea>                 엔진이 관리하는 슬롯
    <EngineManagedPersistentArea>           영구 해금과 엔진 영구 정보
    <DeviceSettingsArea>                    가능하면 기기별 설정
    <RecoveryArea>                          허용된 범위의 정상 사본
```

`ProductNamespace`는 데모·정식판·테스트의 충돌을 피한다. `OwnerScope`는 로컬 기본 프로필이며 Steam 기능을 채택할 때 사용자별 분리를 검토한다. 한 PC의 Steam 계정을 바꿨을 때 다른 사람의 세이브가 잘못 업로드되지 않아야 한다. 실제 사용자 ID·경로를 이 문서에서 정하거나 수집하지 않는다.

Ren’Py는 `config.save_directory`에서 OS별 사용자 저장 경로를 생성하고 실제 경로는 `config.savedir`로 확인한다. 설치 폴더에 저장하도록 바꾸는 기본안은 채택하지 않는다. 위 추상 경로를 그대로 Ren’Py에 복사하라는 뜻은 아니다. [저장 위치 공식 문서][S4]

Settings의 논리 구분이 물리 파일 분리를 보장하지는 않는다. 예를 들어 엔진 영구 파일에 환경설정도 들어 있다면 그 파일 전체를 동기화할 때 기기 설정까지 옮겨질 수 있다. 실제 엔진 저장 구성을 검사한 뒤 Cloud 대상과 설정 이동 정책을 정한다.

## 11 저장 버전과 마이그레이션

| 버전 | 바뀌는 대상 | 구버전 처리 원칙 |
|---|---|---|
| schemaVersion | RunState 필드와 타입 | 순차 변환, 명시적 기본값, 변환 뒤 전체 검사 |
| contentVersion | 사건·노드·텍스트·자산 연결 | 구 ID 유지 또는 명시적 안전 지점 매핑 |
| rulesetVersion | 호감·후보·엔딩 규칙 | 기존 회차의 규칙 유지 또는 승인된 변환 |
| castMappingVersion | 원본 멤버와 게임 배역 연결 | 저장 속 상대가 조용히 다른 인물로 바뀌지 않게 처리 |
| profileSchemaVersion | 해금·완료 기록 구조 | 회차 저장과 독립적으로 변환 |
| engineVersion / buildID | 엔진 저장 형식과 스크립트 위치 | 실제 구버전 네이티브 저장으로 호환 검수 |

변환 절차는 `원본 보존 → 형식과 지원 범위 확인 → 후보 복사 → v1→v2 등 필요한 변환만 → 참조·불변 조건 검사 → 성공한 새 사본 보관`이다. 예를 들어 새 `clueStates` 필드를 추가할 때는 기존 획득 기록에서 변환하는 규칙을 정한다. 근거 없이 빈 값이나 호감 0을 넣어 기존 진행을 삭제하지 않는다.

이미 v2인 상태에 v1→v2 변환을 다시 실행하지 않는다. 변환 함수는 외부 업적·네트워크 전송·보상 지급을 하지 않으며, 로드가 중단돼 재시도해도 중복 효과가 생기지 않게 한다. 엔진의 after_load는 변환 후보 연결점일 뿐, 모든 호환 문제를 해결하는 보증이 아니다. [특수 레이블 공식 문서][S5]

미지원 미래 버전, 손상, 삭제된 ID, 맞지 않는 캐스팅 버전은 원본을 남기고 오류를 구분한다. 자동 새 게임 초기화나 이벤트 처음부터 보상 재실행은 하지 않는다. 호환성을 제공하지 않기로 한 데모→완성판 이전은 사용자에게 명시하고 별도 저장 영역을 유지한다.

## 12 Steam Cloud는 나중에 선택한다

Steam Cloud는 저장 파일 동기화 기능이다. 로컬 게임 상태의 DB나 공략 규칙 서버가 아니다. 공식 문서는 경로 기반 Auto-Cloud와 API 방식, 사용자별 저장 경로, 바이트·파일 수 할당량, 여러 OS의 Root Overrides를 설명한다. 사용자는 동기화를 끌 수 있다. [Steam Cloud 공식 문서][S6]

선택한다면 우선 Auto-Cloud가 필요한 저장 파일만 안전하게 다룰 수 있는지 확인한다. 기본 데모 구현과 별도의 검수 항목이다.

- 슬롯과 필요한 영구 해금만 대상으로 검토한다. 로그, 임시 파일, 콘텐츠 원본, 불필요한 백업은 제외한다.
- 해상도 등 기기 의존 설정의 이동을 피한다. 실제 파일에 섞여 있으면 어댑터 정책부터 정한다.
- 두 기기에서 각각 진행한 회차를 호감 최대값이나 단서 합집합으로 합치지 않는다. 전체 스냅샷 단위의 충돌로 취급한다.
- 충돌 시 사용자가 구별할 수 있도록 회차·게임 일차·챕터·저장 시각 메타데이터를 제공한다. PC 시각만으로 더 올바른 서사를 판정하지 않는다.
- Steam에서 동기화를 실패·취소한 상태에서도 로컬 저장이 보존되는지 확인한다.
- 여러 OS, Steam 계정 변경, 두 기기의 오프라인 분기, Deck 일시정지는 채택한 범위에서 검수한다. Dynamic Cloud Sync는 기본안에 포함하지 않는다.

데모와 정식판의 클라우드 저장 공유는 가능한 배포 옵션이지만, 실제 세이브 호환성이 먼저 필요하다. 같은 폴더나 Cloud 설정만으로 호환성을 만들 수 없다. 현재는 승계를 약속하지 않는다. [Steam 데모 공식 문서][S7]

업적도 별도 선택 기능이다. Ren’Py의 Steam 지원과 업적 동기화 기능이 존재한다고 해서 이 프로젝트에서 설치·구성·검증됐다는 뜻은 아니다. Steam 연결 초기화에 실패한 경우를 처리하고 오프라인 진행을 막지 않는 경계를 둔다. [Ren’Py Steam 연동 공식 문서][S8]

## 13 SQLite와 자체 백엔드를 추가할 조건

### 로컬 SQLite

SQLite는 개별 애플리케이션의 로컬 저장에 사용할 수 있는 선택지다. 서버형 DB와 목적이 다르다. [SQLite 공식 설명][S9]

이 게임의 작은 콘텐츠 목록과 회차 스냅샷에는 **파일과 엔진 저장만으로 먼저 검증**한다. SQLite를 넣으면 세이브·롤백·백업과 또 하나의 쓰기 경계를 맞춰야 한다. 특히 호감은 SQLite, 대화 위치는 엔진 저장에 나눠 기록하지 않는다.

향후 방대한 회상 검색, 제작 도구의 교차 참조 질의, 여러 데이터 집계의 측정된 병목이 생기면 검토한다. 그 경우에도 제작용 콘텐츠 색인이나 재생성 가능한 읽기 전용 DB부터 고려한다. 이 문서의 엔터티 표를 CREATE TABLE로 구현하는 작업은 현재 범위가 아니다.

### 자체 온라인 서비스

Steam 외 플랫폼 사이의 저장 이동이나 별도 계정·분석 기능을 승인했을 때만 다음 경계를 다시 설계한다. **아래는 미구현 확장 예시이며 기본 데모의 작업 목록이 아니다.**

| 승인할 기능 | 작은 서비스 예시 | 최소 데이터 예시 | 지켜야 할 경계 |
|---|---|---|---|
| 별도 계정 연결 | 인증 검증 API | accountID, providerSubject, 연결 상태 | 클라이언트가 보낸 SteamID 문자열만 믿지 않음 |
| 자체 클라우드 저장 | 버전 있는 저장 객체 API | ownerID, productID, slotID, generation, schemaVersion, objectKey, checksum | 소유자 검사, 예상 generation 일치 시만 교체, 충돌 원본 보존 |
| 선택적 이용 통계 | 제한된 이벤트 수집 API | eventID, buildID, eventType, 동의 상태 | 이벤트 허용 목록, 중복 제거, 목적·보존 기간 설정 |

자체 클라우드의 저장 본문은 비공개 객체 저장소, 작은 소유권·버전 색인은 관리형 관계 DB로 나눌 수 있다. 통계만 필요하면 전체 세이브를 업로드할 이유가 없다. 어떤 공급자나 상품도 지금 선정하지 않는다.

Steam 인증을 사용한다면 검증 가능한 티켓을 서버 측에서 확인하는 공식 흐름을 따르며, 서버 비밀키를 게임 빌드에 넣지 않는다. [Steam 인증 공식 문서][S10] API·DB 접근은 계정별 권한으로 제한하고 클라이언트에 DB 관리자 자격 증명을 배포하지 않는다. 네트워크 장애는 로컬 플레이를 중단시키지 않도록 설계한다.

기본안은 플레이어 입력 이름·MBTI·선택 내역을 외부 전송하지 않는다. 통계를 추가할 때는 수집 목적·항목·동의·보존·삭제 방침과 운영 책임부터 결정한다. 광고·결제·생성형 AI 호출은 이 서버 설계에 포함하지 않는다.

## 14 보안과 비용의 최소 기준

Ren’Py 저장과 persistent 파일은 신뢰하지 않는 파일을 단순 데이터처럼 불러오면 안 된다. 공식 보안 문서는 해당 형식이 코드 실행 위험과 개인·컴퓨터 정보 노출을 가질 수 있다고 설명한다. 세이브 공유나 임의 업로드 가져오기를 기본 기능으로 만들지 않는다. JSON 예제 검사가 네이티브 세이브의 안전성을 보증하지도 않는다. [Ren’Py 보안 공식 문서][S11]

프로젝트 제안으로는 콘텐츠 조건에 임의 코드 실행을 금지하고, 사용자 입력을 텍스트로 안전하게 표시하며, 저장에 비밀키·로그인 정보·API 토큰을 넣지 않는다. 무결성 해시를 쓰더라도 손상 확인 수단일 뿐 출처 신뢰나 악성 코드 안전성의 증명이 아니다.

비용은 다음처럼 나눠 본다.

| 항목 | 기본 데모에서의 취급 |
|---|---|
| 자체 게임 서버·관리형 DB | 사용하지 않으므로 이 설계에서 구매·월 운영비 예산이 필요하지 않음 |
| 개발용 클라우드 컴퓨터 | 개발 도구 비용. 플레이어 수에 비례하는 게임 서버 비용과 별개 |
| Steam 배포 | 등록·배포 조건과 비용을 별도 확인. 무료 출시로 단정하지 않음 |
| 선택 Cloud·자체 백엔드 | 기능과 용량·전송량·지역·보존 기간을 결정한 뒤 산정 |
| 아트·음성·폰트·QA | 오프라인 구조여도 별도로 필요한 제작·권리 확인 비용 |

현재 공식 Steam Direct 안내에는 새 앱당 USD 100 또는 해당 통화 상당액과 적용 세금, 환불 불가 및 조건부 회수 기준이 제시돼 있다. 결제 시점의 실제 금액·약관을 다시 확인해야 하며, 이를 전체 개발비나 서버비로 해석하지 않는다. 이 문서로 등록·결제·약관 수락을 진행하지 않았다. [Steam Direct 공식 안내][S12]

## 15 구현 후 통과해야 할 검수

| 사례 | 기대 결과 |
|---|---|
| 인터넷을 끄고 새 게임·선택·저장·재실행 | 기본 플레이와 로컬 저장이 정상 |
| 같은 선택 연타와 동일 요청 재전송 | 호감·활동·단서·커서가 한 번만 변경 |
| 같은 토큰에 다른 선택 전달 | 두 효과를 적용하지 않고 Rejected와 DecisionPayloadConflict 이유 반환 |
| 선택 직전과 직후 각각 저장·로드 | 효과와 복원 커서가 같은 시점 |
| 다른 날짜에 같은 사건 재발생 | 새 occurrenceID로 반복 정책에 맞게 처리 |
| 원본 멤버를 두 배역에 바인딩 | 한 배역의 호감·완료가 다른 배역에 전파되지 않음 |
| 디스크 부족·쓰기 권한 오류·강제 종료 | 거짓 저장 성공 없음. 정상 사본 보존 확인 |
| 손상·미래 버전·누락 노드 | 원본 보존과 구체 오류. 새 게임 자동 초기화 없음 |
| 구버전 변환을 두 번 시도 | 상태·해금·보상이 추가 증가하지 않음 |
| 영구 해금 저장 직전 중단 | 회차의 완료 기록에서 중복 없이 복구 |
| 새 회차·과거 저장·회상 | 새 회차 초기화, 영구 해금 보존, 회상 부작용 없음 |
| 캐스팅·엔진·스크립트 버전 변경 | 실제 이전 네이티브 저장으로 호환 또는 명확한 차단 |
| Steam Cloud를 승인한 경우 | 계정·기기·OS·오프라인 충돌·해제 검수 |
| 데모 종료 | 정식 엔딩 오기록 없음. 승계 정책과 안내 일치 |

현재 완료된 것은 문서와 예제의 정적 검토다. 위 표는 아직 실행하지 않은 구현 후 인수 기준이다.

## 16 다음에 결정할 것

1. 전체 구조 검토 뒤 데모 추출 범위와 실제 등장 배역을 정한다.
2. 엔진과 첫 지원 OS를 정하고 네이티브 저장·복원·한글 표시를 시험한다.
3. 저장 위치·슬롯·안정 체크포인트·롤백 UX를 결정한다.
4. 실제 캐스팅과 규칙 버전을 확정한 뒤 실행 가능한 콘텐츠 검증기를 만든다.
5. 기본 오프라인 저장이 통과한 후 Steam Cloud·업적·저장 승계를 각각 선택한다.

자체 서버 구축은 이 순서의 선행 조건이 아니다.

## 근거와 확인일

공식 웹 자료 확인일은 모두 **2026-10-10 UTC**다. 온라인 문서는 변경될 수 있으므로 실제 엔진·Steam 배포를 결정할 때 다시 확인한다. 기술 기능의 존재와 이 프로젝트에서의 실행 검증을 구분했다.

- 프로젝트 기준: 제공된 ARCHITECTURE.md v0.2와 DESIGN.md v0.2. 최신 전체 구조의 로컬 설계본이며 원격 반영을 의미하지 않는다.
- 원본 멤버 참조: [13명 멤버 레지스트리 기준 커밋][M1]. 이 문서에서는 제공된 ARCHITECTURE.md의 확인 표를 인용했고 원본을 변경하지 않았다.
- S1 [Ren’Py Saving Loading and Rollback][S1]: 네이티브 저장 범위·문장 재실행·버전 호환성.
- S2 [Ren’Py Python Statements][S2]: default와 변경 상태 초기화.
- S3 [Ren’Py Persistent Data][S3]: 회차 독립 기록과 병합 동작.
- S4 [Ren’Py Configuration Variables][S4]: 저장 디렉터리.
- S5 [Ren’Py Labels and Control Flow][S5]: after_load 연결점.
- S6 [Steam Cloud][S6]: 파일 동기화·경로·OS·할당량.
- S7 [Steam Demos][S7]: 데모와 정식판의 선택적 저장 공유.
- S8 [Ren’Py Achievements and Steamworks API][S8]: 선택적 Steam 지원.
- S9 [SQLite Appropriate Uses][S9]: 로컬 애플리케이션 저장과 서버형 DB의 용도.
- S10 [Steam User Authentication and Ownership][S10]: 선택적 자체 서비스 인증.
- S11 [Ren’Py Security][S11]: 저장·persistent 파일의 신뢰 경계.
- S12 [Steam Direct Fee][S12]: 배포 등록 비용 안내.

[S1]: https://www.renpy.org/doc/html/save_load_rollback.html
[S2]: https://www.renpy.org/doc/html/python.html#default-statement
[S3]: https://www.renpy.org/doc/html/persistent.html
[S4]: https://www.renpy.org/doc/html/config.html#var-config.save_directory
[S5]: https://www.renpy.org/doc/html/label.html#special-labels
[S6]: https://partner.steamgames.com/doc/features/cloud?l=english
[S7]: https://partner.steamgames.com/doc/store/application/demos?l=english
[S8]: https://www.renpy.org/doc/html/achievement.html
[S9]: https://sqlite.org/whentouse.html
[S10]: https://partner.steamgames.com/doc/features/auth?l=english
[S11]: https://www.renpy.org/doc/html/security.html
[S12]: https://partner.steamgames.com/doc/gettingstarted/appfee
[M1]: https://github.com/aheyabaraya/idol/blob/9f35dc3154b6ebbf1afc377129712334500442d8/assets/member-registry.yaml
