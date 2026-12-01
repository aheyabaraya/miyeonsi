# 두근두근 새내기 완성판 전체 구조

버전 0.2 · 2026-10-10 · 설계 초안 · 목표 Steam 출시 · Ren’Py PC 데모 선택

> 2026-10-10 구현 단계 추가: [ADR-0001](adr/0001-renpy-pc-demo.md)에 따라 Ren’Py PC 데모를 선택했다. 아래 계약·검수안은 설계 기준이며 실제 실행 결과는 [개발 일지](../DEVELOPMENT_LOG.md)에서 확인한다. 문서의 조건부 엔진 설명은 후보 비교 당시의 참고이며 선택 상태를 뒤집지 않는다.

1–10절은 2026-10-10 설계 초안이다. 구현 여부는 적지 않는다. 2026-11-22에 코드에서 그린 흐름은 맨 아래 [코드 기준 구현 흐름](#impl-flow-2026-11-22)이다. 기능이 구현됐는지는 [기능 상태](specs/FUNCTIONAL_SPEC.md), 요구와 코드의 대응은 [요구 추적](specs/REQUIREMENTS.md)이다. 별도 `docs/ARCHITECTURE_FLOW.md`는 두지 않았다.

## 1 이번 설계의 기준

**완성판의 시작부터 16개 공략 역할과 모든 결말까지 연결되는 큰 구조를 먼저 정한다. 데모는 이 구조가 맞는지 확인하기 위해 나중에 잘라낸다.** 이전 초안의 데모 우선 제작 순서를 변경한다.

여기서 말하는 그래프는 **게임 진행 상태와 사건 사이의 연결**이다. 화면 오브젝트의 부모·자식 관계나 엔진의 씬 트리를 뜻하지 않는다. 기숙사 화면 하나를 여러 진행 상태에서 재사용할 수 있고, 하나의 사건이 여러 화면에서 이어질 수도 있다.

### 현재 요청과 원본과 제안을 구분한다

- **현재 사용자 방향 (2026-11-25):** Steam 완성판을 목표로 전체 구조부터 설계한다. 히로인 16명 모두 최종 초상이 있다(loom PR #29 highlight identity 초상, 코드 `M01`–`M16` ↔ 배역 `cast.01`–`cast.16`). 멤버에서는 **그림과 이름만** 쓰고, 성격·말투는 배역 MBTI의 유형 문서에서 온다(F14). 자세한 것은 3절 「현재」.
- (기록) 앞선 방향: 16개 MBTI 역할에는 기존 창작 AI 아이돌 멤버 13명을 사용하고, 부족한 3자리는 임시 중복으로 채운다. 중복 대상과 배역 배치는 아직 정하지 않았다.
- **원본 기획:** 대학에서 보내는 약 1년, 나인기와의 관계와 기억 회복, 10월 이후 한 사람 선택, 연애와 미스터리가 합쳐지는 결말, 호감 0~100과 선택 변화 +5/-5/0이다. [원본 기획서][source]
- **이 문서의 제안:** 아래 상태 이름, 책임 분리, 데이터 필드, 검증 절차다. 구현된 기능이나 승인된 세부 규칙을 뜻하지 않는다. 원본의 충돌은 규칙 결정표에 남긴다.

멤버는 사용자가 만든 창작 IP의 캐릭터다. 게임은 멤버의 그림과 이름만 쓰고 프로필(성격·말투 설정)은 쓰지 않는다(F14, 2026-11-25).

(기록) 기존 아이돌은 사용자가 만든 창작 IP의 캐릭터다. **원본 멤버 설정의 MBTI**와 **게임 배역의 MBTI**를 분리한다. 멤버 설정을 게임 편의에 맞춰 덮어쓰지 않는다. 임시 중복 3자리를 최종판에서 유지할지, 다른 캐릭터로 교체할지는 이후 콘텐츠 결정이다.

기준 자료는 GitHub [기준 커밋][commit]의 기획과 기존 [DESIGN.md](DESIGN.md)다. 2026-09-14 UTC 커밋의 문서는 2026-09-15로 표기돼 있다. Drive 최신본은 독립적으로 확인하지 못했다. 이번 문서는 게임 구현·엔진 설치·실행 검증을 포함하지 않는다. 이 문서와 [제작 계획](DEVELOPMENT_PLAN.md)이 전체 구조와 제작 순서의 최신 기준이며, DESIGN.md는 원본 규칙과 상세 제안의 참고 문서다.

## 2 완성판 전체 진행 그래프

### 큰 흐름

`타이틀 → 새 회차 설정 → 프롤로그 → 공통 대학 생활 → 루트 선택 → 선택한 루트와 조사 → 최종 사건 → 엔딩 → 회상 또는 새 회차`

불러오기는 타이틀에서 저장된 진행 위치로 돌아가는 별도 진입이다. 아무 단계로나 건너뛰는 기능이 아니다. 10월 자격 미달 등 승인된 조기 종료는 공통 진행에서 해당 엔딩으로 연결한다.

| 상태 | 하는 일 | 다음 상태와 조건 |
|---|---|---|
| `Title` | 새 게임·이어하기·설정·회상 | 새 게임은 Setup, 검증된 저장은 해당 저장 상태, 회상은 Replay |
| `Setup` | 이름·플레이어 MBTI와 회차 생성 | 입력 검증과 초기 호감 생성이 끝나면 Prologue |
| `Prologue` | 기숙사·펜던트·나인기·카사노바의 눈 도입 | 필수 도입 완료 후 CommonCalendar |
| `CommonCalendar` | 공통 학사일정, 여러 인물과의 만남, 나인기와 단서 진행 | 하루 반복. 승인된 10월 경계에 RouteSelection 또는 조기 Ending |
| `RouteSelection` | 후보와 선택 결과를 설명하고 한 배역 확정 | 자격을 다시 검사하고 한 명 확정하면 RouteCalendar. 단순 화면 열기는 확정 아님 |
| `RouteCalendar` | 기존 달력을 계속 쓰며 선택한 상대의 관계와 미스터리 진행 | 필수 루트 사건과 최종 경계를 처리하면 FinalSequence |
| `FinalSequence` | 고백·위협·진실 확인 등 승인된 최종 사건 | 마지막 선택 효과를 반영한 뒤 엔딩 판정 한 번 |
| `Ending` | 확정된 결말과 후일담, 완료 기록 | PostRun. 일반 활동으로 되돌아가지 않음 |
| `PostRun` | 결과·해금 확인, 회상·타이틀·새 회차 선택 | Replay 또는 Title. 새 회차는 새 runID 생성 |
| `Replay` | 이미 본 장면을 회상 전용 상태로 표시 | 종료 시 진입 화면으로 복귀. 원래 회차 호감·단서·날짜 변경 없음 |

공통 구간과 루트 구간에서 **같은 달력·사건 실행기·상태 규칙을 사용한다.** 루트를 정했다고 날짜를 다시 시작하거나 별도의 저장 체계로 옮기지 않는다. 바뀌는 것은 이용 가능한 사건과 대사, 적용할 루트 조건이다.

### 하루 안의 공통 하위 흐름

`DayStart → 필수 일정 → 자유 활동 선택 → 사건 진행 → 기숙사 밤 → DayClose → 다음 날짜 또는 주요 경계`

- 필수 일정은 현재 날짜와 진행 조건에 맞는 필수 사건을 처리한다.
- 자유 활동은 남은 행동 기회 안에서 관계·조사·대학 사건을 고른다. 하루 예산과 거절의 시간 소비는 아직 제안값이다.
- 사건은 완료 후 저장해 둔 복귀 지점으로 돌아간다. 사건 하나가 임의로 하루 종료와 루트 변경까지 처리하지 않는다.
- 밤의 나인기 대화와 저장은 같은 진행 상태를 사용한다. 정보 확인과 저장만으로 날짜가 넘어가지 않는 안을 제안한다.
- 필수 사건 완료가 주요 경계라면 다음 자유 활동을 보여주기 전에 그 경계를 처리한다. 모든 판정을 무조건 자정까지 미루지 않는다.
- 빈 날 요약은 가능하지만, 미처리 필수 사건·루트 선택·최종 판정 경계를 뛰어넘지 못한다.

**예시:** 10월 중간고사 종료 사건을 마치면 그 선택 효과까지 먼저 확정한다. 그 상태로 후보를 계산하고, 후보가 있으면 한 사람 선택 화면으로 간다. 아직 처리 중인 사건을 중간에 끊고 다른 화면이 독자적으로 루트를 고르지 않는다. 정확한 날짜와 판정 순서는 승인할 규칙이다.

### 네 크기의 그래프를 구분한다

| 크기 | 담는 내용 | 연결 방식 |
|---|---|---|
| 전체 진행 | 위 열 개 상태와 합법적 전이 | 전체 진행기가 관리 |
| 연간 일정 | 날짜·학사 경계·공통 사건·기한 | 현재 일차와 완료 기록으로 사건 선택 |
| 루트 | 관계 진전·갈등·회복·단서 확인·결말의 이정표 | 선택된 routeID와 공통 달력에 연결 |
| 개별 사건 | 대사·선택·분기·연출·완료 노드 | 사건 실행기가 커서를 이동하고 결과를 전체 진행기로 반환 |

전체 구조를 먼저 잡는다는 것은 모든 대사를 지금 다 쓴다는 뜻이 아니다. **각 구간의 진입 조건, 종료 조건, 바뀌는 상태, 이어질 곳을 먼저 정의한다.** 구체 대사는 이 연결을 채우는 콘텐츠다.

## 3 16개 배역과 멤버 그림

### 현재 (2026-11-25)

- 히로인 16명 모두 최종 초상이 있다. 출처는 loom PR #29 「highlight identity」 초상이다(`domains/highlight/identities.json`, `identity-portraits.json`). 파일은 git 밖 `loom_hq/storage/highlight/identity/final/M01…M16/`에 있고, 권리 상태는 출시 가능이다. 자세한 것은 [프로토타입 규모](plans/2026-11-25-prototype-scale.md) 7절.
- 코드: 멤버 `M01`–`M16` ↔ 배역 `cast.01`–`cast.16`. 배역 MBTI는 `content.json`과 같다.
- 새로 정한 세 자리: `cast.14` **미루**(INTP), `cast.15` **단아**(ESTJ), `cast.16` **모아**(ESFJ). 코드는 `M14`–`M16`이다. 옛 임시 코드 `N01`–`N03`은 묘비로 남기고 다시 쓰지 않는다.
- **멤버에서는 그림과 이름만 쓴다.** 성격·말투는 배역 MBTI의 유형 문서(`docs/research/mbti/types/<MBTI>.md`)에서 온다(F14). 초상의 외형 설명(`look`)은 그림 설명일 뿐 성격 근거가 아니다.
- 임시 중복 배역은 없어졌다. 아래 「(기록)」 절의 13명 + 임시 중복 3자리 구성과 미배정 설명은 당시 기록이다.
- 지금 게임 안에 들어간 그림은 새얀·루아·나츠의 옛 그림뿐이다. 16장을 넣는 것은 그림 연결 제작 단계에서 한다.

### (기록) 13명 원본 멤버와 임시 중복 3자리 (2026-11-25 이전)


#### (기록) 세 가지 식별자를 분리한다

| 식별자 | 무엇을 가리키는가 | 바뀌어도 안 되는 관계 |
|---|---|---|
| `canonicalMemberID` | 기존 창작 아이돌 설정의 멤버 | 원본 설정의 이름·MBTI·기본 외형을 참조하며 게임 저장값을 갖지 않음 |
| `gameCastID` | 이 게임 안의 공략 역할 한 자리 | 호감·개별 사건·루트·엔딩 기록이 이 ID를 기준으로 유지됨 |
| `roleMBTI` | 게임 배역이 맡은 16유형 중 하나 | 초기 궁합과 해당 게임 규칙에 사용. 원본 설정의 MBTI와 별도 |

`gameCastID`는 `cast.01`처럼 역할 번호에 기반한 안정된 ID를 제안한다. 이름이나 MBTI가 ID 자체가 되면 배역 수정 때 저장 연결까지 바뀌므로 피한다. 16개 역할의 `roleMBTI`는 전체 16유형을 하나씩 담당하도록 검증한다. 실제 배치는 아직 미정이다.

**가상 예시:** 같은 원본 멤버를 `cast.02`와 `cast.15`에서 임시 재사용할 수 있다. 하나가 INFP 역할, 다른 하나가 INTP 역할이라면 호감은 별도다. `cast.02`와 도서관에서 만났다고 `cast.15`의 호감이나 사건 완료가 오르지 않는다. 이 번호·배역 예시는 실제 배치를 지정하지 않는다.

#### (기록) 확인된 원본 멤버 참조

다음은 [기존 창작 멤버 레지스트리][members]의 ID와 설정값이다. 게임 배역을 새로 배정한 표가 아니다.

| 원본 ID | 멤버 | 원본 멤버 설정의 MBTI |
|---|---|---|
| M01 | 새얀 | ENFP |
| M02 | 서린 | INFJ |
| M03 | 여울 | ISFJ |
| M04 | 루아 | INFP |
| M05 | 화이 | ISFP |
| M06 | 이린 | ISTJ |
| M07 | 레나 | ENTJ |
| M08 | 나츠 | ISTP |
| M09 | 아리아 | ESFP |
| M10 | 카린 | ESTP |
| M11 | 유즈 | ENTP |
| M12 | 세이라 | ENFJ |
| M13 | 시온 | INTJ |

이 13개 설정 유형을 그대로 활용하는 안에서는 **INTP·ESTJ·ESFJ**가 남는다. 이 세 임시 역할에 재사용할 멤버는 미정이다. 예를 들어 대표 콘텐츠에서 `cast_demo_lua → M04`, `roleMBTI: INFP`를 참조하는 형태는 가능하다. 이것이 루아를 추가 임시 역할에도 배정한다는 뜻은 아니다. 연령·생일 등 확인되지 않은 설정은 추가하지 않는다.

#### (기록) 원본을 참조하고 게임용 설정을 덧붙인다

- `MemberReference`: 원본 멤버 ID, 참조 설정 버전, 원본 설정의 MBTI, 공통 자산 참조.
- `CastDefinition`: gameCastID, canonicalMemberID, roleMBTI, 게임 이름 표시 키, 게임 내 역할·말투·의상 변형, 연결 routeID.
- `CastAssignment`: 원본 13명 배치인지 임시 중복인지, 배치 상태, 중복 원본 참조, 확정 여부.
- 배역을 바꿀 때 원본 멤버 설정을 수정하지 않는다. 게임용 차이는 CastDefinition에 둔다.
- 임시 중복은 제작 화면과 검증판에서 구분해 표시한다. 최종 외형·설정 차별화는 콘텐츠 결정으로 남긴다.
- 기획 단계의 미배치 항목은 null과 미정 상태로 보존한다. 실행할 콘텐츠만 필요한 배치를 요구하고, 완성판 검수에서는 16개 모두 유효한 연결을 요구한다.

(기록) 13명과 3개 중복은 **당시 제작용 캐스팅 구성**이었다. 2026-11-25에 16명 고유 인물로 바뀌었다(위 「현재」). 중복 3자리가 어느 멤버인지, 최종판에서 16명이 모두 고유 인물이 되어야 하는지까지 자동으로 확정하지 않는다. 원안의 대학 인물 관계에 기존 IP를 어떻게 적용할지는 배역별 게임 설정으로 정리한다.

## 4 시스템의 책임과 연결

### 권장 층 구조

`화면과 입력 → 게임 명령 → 진행·규칙 → 단일 회차 상태`

콘텐츠 목록은 진행·규칙이 읽는다. 저장·그림·음성·플랫폼 연동은 교체 가능한 어댑터로 연결한다. **공략 역할마다 실행기를 복제하지 않고, 같은 실행기에 다른 콘텐츠와 배역 바인딩을 제공한다.**

| 시스템 | 자신이 책임지는 것 | 받는 것과 내보내는 것 |
|---|---|---|
| 전체 진행기 | 큰 상태, 현재 사건, 사건 종료 후 복귀 위치 | 명령·완료 결과를 받아 합법적 다음 진행 위치 결정 |
| 달력과 일정 | 일차, 시간대, 남은 활동, 예정 사건과 경계 | 현재 상태에서 이용 가능한 사건 목록 반환 |
| 대화와 사건 실행기 | 현재 노드·선택·분기·연출 지시 | 콘텐츠와 읽기 전용 상태를 받아 실행할 명령과 표시 정보 생성 |
| 관계와 루트 규칙 | 호감 계산, 후보, 단일 루트 확정 | 대상 gameCastID와 효과를 검증하여 변경안 반환 |
| 나인기와 조사 규칙 | 유대·기억 조각·단서·정체 규명 | 각 진행을 분리해 검증. 단서와 유대를 자동 합산하지 않음 |
| 엔딩 판정 | 승인된 판정 경계의 유일한 결말 | 선택 루트·호감·진실·유대에서 결과와 이유 반환 |
| 명령 처리기 | 위 변경안의 일괄 확정과 중복 방지 | 성공·거절·이미 처리됨 중 하나와 새 상태 버전 반환 |
| 화면과 음향 | 상태 표시, 대사·그림·음성 재생 | 입력을 명령으로 전달. 수치·날짜를 직접 쓰지 않음 |
| 저장 어댑터 | 안정된 스냅샷, 버전 변환, 복구 | 검증된 전체 상태를 보관·반환 |
| 플랫폼 어댑터 | 향후 Steam 연동 중 채택한 기능 | 로컬 규칙과 분리. 업적·클라우드 등의 채택 여부는 미정 |

시스템을 나눈다는 것은 서버나 별도 프로그램을 여러 개 만든다는 뜻이 아니다. 처음에는 같은 프로그램 안의 작은 모듈로 충분하다. 필요한 경계와 데이터 소유를 분명히 하는 것이 목적이다.

### 핵심 인터페이스 계약

| 계약 | 입력 | 출력과 보장 |
|---|---|---|
| `GetAvailableActions` | 상태 버전, 현재 진행 위치 | 선택 가능한 사건·행동과 불가 이유. 상태 변경 없음 |
| `ExecuteCommand` | 명령, 기대 상태 버전, 결정 토큰 | Committed / Rejected / AlreadyApplied. 수치·커서·처리 기록을 함께 반영 |
| `EvaluateCondition` | 조건식, 상태, 사건 바인딩 | 참/거짓. 파일 쓰기·수치 변경·실제 시각 조회 없음 |
| `GetPresentation` | 커서, 콘텐츠 버전, 상태 | 화자·본문·그림·선택 표시 정보. 반복 조회해도 보상 없음 |
| `SaveSnapshot / LoadSnapshot` | 슬롯과 안정된 상태 또는 슬롯 ID | 보관 성공 또는 오류 / 호환성을 확인한 전체 상태 |
| `ResolveBoundary` | 사건 완료 또는 달력 경계 ID, 상태 | 다음 진행 상태 또는 엔딩 후보. 화면에서 따로 판정하지 않음 |

예를 들어 “도서관에 같이 가자”는 버튼은 호감 값을 직접 올리지 않는다. 버튼은 선택 ID를 보낸다. 명령 처리기가 배역·조건·현재 노드를 확인하고 호감 변화와 장소 이동을 함께 반영한 결과를 화면에 돌려준다.

## 5 데이터 소유와 최소 스키마

### 세 종류의 데이터를 섞지 않는다

| 종류 | 주요 내용 | 소유와 변경 원칙 |
|---|---|---|
| `ContentCatalog` | 멤버 참조, 16개 배역, 달력, 사건, 루트, 노드, 조건·효과, 엔딩, 텍스트·자산 키 | 제작 데이터. 플레이 중 읽기 전용이며 버전으로 고정 |
| `RunState` | 회차 ID, 상태 버전, 플레이어 입력, 진행·시간·관계·단서·인벤토리·커서·처리 기록·결말 | 현재 플레이의 유일한 정본. 명령 처리기로만 변경 |
| `ProfileState / Settings` | 본 장면·해금·완료 기록 / 언어·음량·표시 설정 | 회차와 분리. 과거 저장 로드가 완료 기록을 몰래 지우지 않도록 정책 정의 |

원본 멤버 프로필은 ContentCatalog에서 특정 버전을 참조한다. 게임 도중 원본 프로필이 수정됐다는 이유만으로 배역 MBTI나 이미 계산한 초기 호감을 다시 설정하지 않는다.

### 콘텐츠 레코드

| 레코드 | 최소 필드 |
|---|---|
| `RouteDefinition` | routeID, gameCastID, entryCondition, milestoneIDs, finaleEventID, endingRuleIDs |
| `CalendarEntry` | boundaryID, 날짜 또는 일차, 시간대, eventID, 필수 여부, 기한·충돌 정책 |
| `EventDefinition` | eventID, entryNodeID, 진입 조건, 역할 바인딩, 가능 기간, 활동 비용, 반복 정책, 완료 효과 |
| `DialogueNode` | nodeID, eventID, kind, 화자·본문 키, 표시 자산 키, choices 또는 nextNodeID |
| `ChoiceDefinition` | choiceID, textKey, 노출·선택 조건, 효과 목록, 다음 노드 또는 조건부 분기 |
| `Condition` | kind, 대상 ID/바인딩, 연산과 값 또는 하위 조건 |
| `Effect` | effectID, kind, 대상 ID/바인딩, 값, 적용 시점 |
| `EndingDefinition` | endingID, 대상 routeID 또는 공통, 조건, 우선순위, 후일담 시작 노드 |

조건은 호감 비교·역할 MBTI 확인·플래그·날짜·단서·루트·AND/OR/NOT 같은 제한된 데이터 표현을 쓴다. 효과는 호감·유대·기억·단서·아이템·사건 완료 등 허용한 종류만 사용한다. 임의의 코드 문자열이나 임의의 상태 필드 덮어쓰기를 콘텐츠에 허용하지 않는다.

### 사건 재사용 예시

아래는 **필드 형태를 보여주는 검증용 예시**이며, 실제 캐스팅·대사·파일 포맷의 확정 데이터가 아니다.

```json
{
  "eventID": "example.afterclass",
  "bindings": {"targetCastID": "example.cast_a"},
  "entryNodeID": "example.offer",
  "repeatPolicy": "once_per_occurrence",
  "choices": [
    {"choiceID": "walk", "resultRuleID": "example.walk_by_role_ei"},
    {"choiceID": "library", "resultRuleID": "example.library_by_role_ei"},
    {"choiceID": "bye", "resultRuleID": "example.neutral"}
  ]
}
```

원본 예시의 결과 규칙은 `호수: E +5 / I -5`, `도서관: I +5 / E -5`, `인사: 0`이다. 이때 E/I는 targetCastID의 **roleMBTI**에서 읽는 제안이다. 수락·거절별 다음 노드까지 같은 결과 묶음에 둔다. 이벤트 틀을 공유하더라도 인물별 본문·반응·후속 사건은 데이터로 교체한다. [원본 14~15쪽][source]

### 현재 회차 상태의 형태

```text
RunState
  runID, revision, contentVersion, rulesetVersion, castMappingVersion
  player: name, mbti
  progress: macroState, dayPhase, activeEventOccurrenceID, returnPoint
  calendar: dayIndex, timeSlotID, activitySpent, processedBoundaryIDs
  relationships: gameCastID -> affection, relationshipFlags
  route: chosenRouteID 또는 null, chosenGameCastID 또는 null, lockedAt
  buddy: bond, memoryFragmentIDs
  mystery: clueStates, identityRevealed
  world: questFlags, inventory, completedEventOccurrences
  cursor: eventID, nodeID, visitIndex, waitKind, pendingDecisionToken
  receipts: processedDecisionTokens (최근 64개) + receiptBase(그 앞 이력 해시)
  choicesMade: 고른 선택지 ID 목록 (끝까지)
  ending: endingID 또는 null, reason, resolvedAt
```

`progress`는 어느 단계인지, `cursor`는 그 단계에서 재개할 대사가 어디인지 표현한다. 둘은 같은 트랜잭션으로 이동한다. 예를 들어 Ending인데 자유 활동 선택 커서가 남아 있는 상태는 오류다. 저장용 맵·목록의 실제 직렬화 방식은 선택한 도구에 맞추되 논리 ID와 의미는 유지한다.

## 6 반드시 지킬 상태 규칙

1. 모든 gameCastID의 호감은 0~100이다. 원본 +5/-5/0를 적용한 뒤 범위를 제한한다.
2. 확정 루트는 한 회차에 최대 하나이며 chosenRouteID와 chosenGameCastID가 같은 연결을 가리킨다.
3. 배역마다 호감·사건·결말은 gameCastID별로 독립이다. (기록: 이 줄은 원래 임시 중복 멤버를 가리켰다. 2026-11-25에 임시 중복이 없어졌다.)
4. 날짜와 진행은 승인된 사건·행동 명령으로만 바뀐다. 실제 컴퓨터 시각과 화면 재표시는 영향을 주지 않는다.
5. 후보 판정과 선택 확정은 다르다. 선택 순간 최신 조건을 다시 확인한다.
6. 나인기 유대·기억 회복·정체 규명은 다른 상태다. 같은 기억 조각을 다시 봐도 추가 획득하지 않는다.
7. 엔딩은 지정한 경계에서 한 번 확정된다. 호감이 100이 된 즉시 다른 진행을 끊고 재생하지 않는다.
8. 로드와 회상은 이미 적용한 효과를 다시 실행하지 않는다. 새 회차는 새 runID로 시작한다.

아래 확정 절차는 논리적 상태 변경의 계약이다. 모든 대사·선택마다 별도 파일을 직접 쓰라는 뜻은 아니다. 엔진의 실행 위치·변수·저장 API를 우선 활용하고 디스크 보관은 정해진 안정 체크포인트에서 수행한다.

명령 처리 순서는 `중복 토큰 확인 → 현재 버전·조건 확인 → 후보 상태에 효과와 커서 함께 적용 → 불변 조건 검사 → 안전한 보관과 확정 → 화면 갱신`을 권장한다. 실패하면 호감만 적용하거나 다음 노드만 넘어가는 부분 성공을 만들지 않는다.

결정 토큰은 회차·사건 발생 회차·노드 방문·선택 대기 상태에 묶는다. 같은 선택을 연타하면 같은 결정이고, 다음 날짜에 허용된 새로운 만남은 다른 발생 회차다. 무제한 반복 보상을 막는 콘텐츠 정책과 더블클릭을 막는 기술적 멱등성은 각각 필요하다.

## 7 저장과 회상과 버전 변화

### 저장 경계

수동 슬롯과 자동 체크포인트의 최종 개수는 미정이다. 어느 방식이든 **호감·시간·단서·루트·대화 위치·처리 기록을 한 스냅샷으로 저장**한다. 선택 전 커서에 선택 후 호감만 저장하지 않는다.

자체 파일 저장 어댑터를 채택할 때에는 임시 기록 → 재읽기·무결성 확인 → 이전 정상 사본 보존 → 새 저장 교체 → 성공 표시의 순서를 후보로 검토한다. Ren’Py처럼 실행 위치까지 저장하는 엔진을 채택하면 엔진의 기본 저장 API를 우선 사용하며, 이를 별도의 JSON 세이브로 대체하지 않는다. 엔진이 제공하는 원자성·복구 동작은 실제 실행 환경에서 검증한다. 실제 파일 교체와 복구 동작은 채택한 실행 환경에서 검증한다. 저장 실패 때 이전 정상본을 지우거나 성공한 것처럼 표시하지 않는다.

### 서로 다른 버전 (런타임·세이브 계약, 2026-11-25 구현)

정본 설계는 [런타임·세이브 계약](design/runtime-save-contract/README.md)이다. 세이브는 **구조 지문**만 비교한다.

- `schemaVersion`(세이브 5): 저장 필드의 형태. 게임 코드(`p2_core.SAVE_SCHEMA_VERSION`)가 정한다. schema 4 세이브는 알려진 콘텐츠로 만든 것만 변환한다(`save_migrations.json` `legacySchema4`).
- `structureFingerprint`: 진행·조건·효과·연결·규칙·배역 ID와 배역 MBTI만 모은 해시. 어느 필드가 들어가는지는 `game/save_contract.py` `FIELD_CLASSES`(S/T/D)가 정본이다. 분류 안 된 새 필드는 컴파일이 실패한다.
- `textFingerprint`: 대사·이름·그림·연출의 해시. 적기만 하고 비교하지 않는다. 문장·이름·멤버·그림만 바뀐 업데이트는 세이브를 그대로 연다.
- `castIdentity`: `{배역 ID: 배역 MBTI}`. 멤버 교체는 세이브와 무관하다. 배역 MBTI 변경은 구조 변경이다.
- `contentVersion`, `rulesetVersion`, `castMappingVersion`, `buildID`, 개발 표시(`scope`, `official`)는 라벨이고 비교하지 않는다.
- 구조가 바뀌면 `save_contract.prepare_load`가 사본 위에서 옮긴다: 옛 구조의 ID가 모두 남은 추가형 변경은 자동(이미 있는 ID의 효과·조건 변경은 앞으로의 선택에만 적용), 이름 바꿈·삭제는 검토된 `migrations` 대응표, 점수·문턱 규칙 변경은 검토된 항목이 있어야 한다. 사건 안 커서가 사라지면 그 사건에서 아직 선택하지 않았을 때만 사건 첫 줄로 되감는다. 옮길 수 없으면 같은 회차의 가장 최근 정상 세이브를 묻지 않고 열고 이유를 알린다(RC27). 출시한 구조(`releasedStructures`)마다 지금 구조로 가는 길이 없으면 `scripts/save_compat.py check`가 실패한다.

저장 검증과 필요한 변환을 모두 끝낸 뒤 현재 상태를 한 번에 교체한다. 미래 버전·손상·참조 누락이면 원본을 보존하고 이유를 설명한다. 불러올 수 없다고 새 게임으로 자동 초기화하지 않는다. 옮기기 전 원본 파일은 칸마다 하나인 숨은 사본 `_backup-<칸>`에 덮어쓰고, 그 칸에 새로 저장하면 지운다(RC26).

세이브에 쌓이는 이력은 상한이 있다(설계 20절): 처리 기록은 최근 64개, 그 앞은 이력 해시 `receiptBase` 한 줄로 접고, 대화 기록은 최근 200줄, 고른 선택지 ID는 `choicesMade`에 끝까지 둔다. 창 밖의 오래된 명령은 「낡은 명령」으로 거절해 보상이 두 번 들어가지 않는다. 옛 세이브도 불러올 때 같이 줄인다(`compact_history`). Ren'Py 되감기 기록은 40개(`rollback_length`). 처리기가 명령마다 만드는 상태 사본은 그 명령이 끝나면 버려지는 임시 사본이다.

사건 흐름(F16)은 같은 처리기 안의 규칙이다. 사건에 들어갈 때 등장을 정하고(순위 규칙, 무작위 없음) 등장한 히로인의 시작 호감과 점수 합을 발생 기록(`track`)에 둔다. 사건이 끝나는 명령 하나 안에서 결론 → 흐름·이탈 → 점검 → 작성된 완료 효과 → 기록 마감 → 이별 장면 → 경계 또는 모두 떠남 순서로 확정한다(설계 15.5절). 세이브 판은 6이다.

Ren’Py 네이티브 세이브는 「스크립트 몇째 문장」을 기준으로 재개한다. 패치로 그 문장 이름이 바뀌면 Ren’Py는 오류 없이 더 이른 체크포인트로 되돌아가 저장된 변수까지 옛 값으로 돌린다(2026-11-25 실측: 다른 프로세스에서 연 세이브가 첫날 상태로 열림). 그래서 불러오기의 진행 정본은 세이브 JSON의 `year_state_preflight`(저장 순간의 RunState)이고, 불러온 뒤에는 언제나 진행 루프를 RunState에서 다시 시작한다(`label year_resume`). 저장된 문장을 아예 찾지 못하면 `config.load_failed_label`이 같은 길로 보낸다. 루프는 화면을 다시 그리고 새 명령을 잡을 뿐 효과를 다시 주지 않는다.

회상은 별도의 읽기 전용 재생 상태를 사용한다. 분기가 필요한 회상은 기록된 당시 선택 또는 승인된 회상용 분기를 사용하고, 진행 중 회차를 임시로 조작해 장면을 재현하지 않는다. 회상에서 보지 못했던 엔딩을 새로 해금하는 기능은 기본값으로 넣지 않는다.

## 8 완성판 콘텐츠 경계와 Steam 연결

완성판은 `공통 도입 + 공통 연간 사건 + 나인기·미스터리 공통 줄기 + 16개 배역의 개별 관계·루트 + 루트별 결말 + 공통 조기 종료`로 나눈다. 16×3은 해피·배드·히든의 **결과 묶음 48개를 의도한 범위**다. 48개 대본이 완성됐다는 뜻은 아니다. 승인되는 엔딩 해석에 따라 실제 장면과 재사용 범위가 달라진다.

공통 사건의 실행 흐름은 재사용하고, 인물의 목표·선택 이유·반응·갈등·후일담은 개별 콘텐츠로 만든다. 텍스트 키, 초상·표정·의상 키, 음성 키, 번역 키를 배역과 분리해 관리한다. 원본 멤버 자산을 재사용해도 별도 게임 상태를 공유하지 않는다.

Steam은 현재 출시 목표다. 이를 위해 빌드 식별자, 저장 위치와 업그레이드 정책, 입력·화면·음향 설정, 종료와 재실행, 배포 후보 검수가 필요하다. 목표 운영체제의 정확한 범위는 별도 결정한다. Steam 업적·클라우드 저장 등은 자동으로 필수 기능으로 넣지 않고 채택할 항목만 플랫폼 어댑터에 연결한다.

클라우드 저장을 채택할 경우 충돌한 두 회차를 호감 최대값 등으로 합치지 않는다. 어느 저장을 사용할지 판단할 날짜·회차·진행 정보를 제공하는 별도 정책이 필요하다. 플랫폼 연결이나 선택한 부가 기능이 실패해도 로컬 게임 상태가 손상되지 않아야 한다.

배포할 이미지·글꼴·음악·음성의 출처와 이용 조건은 자산 목록으로 확인한다. 원본 PDF의 타사 참고 이미지는 게임 자산으로 자동 편입하지 않는다. 이 점검은 사용자가 보유한 창작 IP를 활용하는 현재 캐스팅 요청을 다시 승인받자는 뜻이 아니다.

## 9 구조를 먼저 검증하는 방법

### 구현 전에 확인할 네 가지

| 검증 | 확인할 결과 |
|---|---|
| 전체 도달성 | 새 회차에서 공통 진행·루트 선택·16개 루트·승인된 엔딩·회상으로 이어지는 경로가 있음 |
| 계약 완결성 | 모든 전이에 진입 조건, 상태 변경, 종료·복귀 위치, 저장 시점이 있음 |
| 데이터 일관성 | 16개 gameCastID, 16개 roleMBTI, 16개 멤버 그림 참조(M01–M16)가 충돌 없이 표현됨. (기록: 앞선 판은 13개 원본 참조와 임시 중복 표시) |
| 규칙의 위치 | 호감·시간·후보·엔딩 판정이 각각 한 책임 경계에 있으며 화면이나 루트별 코드에 복제되지 않음 |

빈 콘텐츠의 존재를 감추지 않는다. 전체 경로에 필요한 사건 ID와 계약을 먼저 등록하되, 집필·자산·검수 상태를 별도로 표시한다. “연결됨”과 “내용 완성”은 다른 완료 조건이다.

### 실제 제작 후 필요한 검증 축

- **그래프:** 중복 ID, 없는 다음 노드, 완료 경로 없는 사건, 진행 없이 반복되는 순환, 충돌하는 필수 일정을 검사한다.
- **배역:** 같은 canonicalMemberID를 두 배역에 연결해도 호감·완료·엔딩이 전파되지 않는다. 16유형과 플레이어 16유형의 초기표 256칸을 원본과 대조한다.
- **시간과 루트:** 경계 직전·직후, 후보 0/1/여러 명, 확정 후 호감 하락, 빈 날 건너뛰기, 최종일 순서를 확인한다.
- **엔딩:** 히로인 100 여부 × 정체 규명 × 나인기 100 여부의 여덟 조합을 승인된 판정표로 검증한다. 조기 배드는 별도다.
- **저장:** 선택 연타, 저장 실패, 종료 후 재실행, 손상 파일, 구버전, 배역 교체, 엔딩·회상 재진입에서 상태가 보존된다.
- **콘텐츠:** 인물이 아직 알 수 없는 사실을 말하지 않는지, 못 본 사건을 기억하지 않는지, 선택한 상대의 감정 변화가 결말까지 이어지는지 검수한다.

### 데모는 여기서 추출한다

전체 구조와 계약을 검토한 뒤, `공통 하루 + 대표 배역의 관계 사건 + 나인기·단서 연결 + 저장/복원`을 가져와 실제 경험을 확인한다. 루트 선택과 엔딩은 별도 검증용 상태로 시험한다. 그 상태를 정상 게임의 하루 안에 억지로 끼워 넣지 않는다.

데모도 동일한 ContentCatalog·RunState·규칙·저장 계약을 사용한다. 제공 콘텐츠 목록만 제한하며 데모 전용 호감 엔진을 따로 만들지 않는다. 데모 종료 표시는 정식 배드 엔딩으로 기록하지 않는다. 데모 저장을 완성판에서 이어받을지는 별도 호환 정책이다.

## 10 세부 규칙은 구조 안에서 결정한다

아래 미정은 확인 없이 확정하지 않는다. 그러나 모두 답할 때까지 큰 구조 작업을 멈출 필요는 없다. **바뀔 수 있는 규칙을 데이터로 분리하고, 영향을 받는 전이를 표시한 상태로 설계를 진행한다.**

| 묶음 | 남은 결정 | 현재 검토안 |
|---|---|---|
| 호감과 후보 | 원본의 >80와 >=80 충돌 | >=80 제안. 규칙값으로 보관하고 경계 테스트 분리 |
| 엔딩 | 배드와 히든 겹침, 히든의 일반식과 단일 예시 차이 | 해피→히든→배드 제안. 히든 두 경우 허용 여부는 미정 |
| 시간 | 시작·종료일, 중간고사 경계, 하루 예산, 마지막 효과와 판정 순서 | 달력 경계 ID와 활동 정책을 먼저 정의 |
| 조사 | 김집착의 과거 정체와 현재 위협 규명의 의미, 유대·기억 증가량 | 서로 다른 상태와 조건으로 표현하되 해석은 미정 |
| 캐스팅 | 16명 배치 확정(2026-11-25, M01–M16). (기록: 앞선 판은 13명 배치와 임시 중복 3자리) | canonicalMemberID / gameCastID / roleMBTI 분리. 멤버는 그림·이름만(F14) |
| 도구와 출시 | 엔진, 목표 OS, Steam 부가 기능, 데모 저장 승계 | 전체 계약을 만족하는지 검증 후 선정. 현재 설치·구현 없음 |

다음 산출물은 새 데모가 아니라 **전체 사건·루트 연결표와 데이터 사전의 검토본**이다. 이 문서에서 각 책임과 경로를 검토한 뒤 빈 사건 계약을 채우고, 그다음 구현 검증용 조각을 선정한다.

[source]: https://github.com/aheyabaraya/miyeonsi/blob/80d0d44767caeee2a5c9f41bfab521e898869519/docs/sources/공동기획자_창작게임_기획서_두근두근새내기.pdf
[commit]: https://github.com/aheyabaraya/miyeonsi/commit/80d0d44767caeee2a5c9f41bfab521e898869519

[members]: https://github.com/aheyabaraya/idol/blob/9f35dc3154b6ebbf1afc377129712334500442d8/assets/member-registry.yaml

<a id="impl-flow-2026-11-22"></a>

## 2026-11-22 코드 기준 구현 흐름

게임 코드 기준은 `000d25f`다. 2026-11-22에 main의 문서 이력(PR #7 포함)을 이 트리에 병합했다. 연간 reducer 파일은 그 이전 main과 같고, 타이틀이 그 reducer를 여는 화면은 `000d25f`에 있다. 비교는 [기능 상태](specs/FUNCTIONAL_SPEC.md)의 기준 커밋 절이다.

위 1–10절의 「현재 설치·구현 없음」은 2026-10-10 초안의 문장이다. 그 줄을 이 절로 덮어쓰지 않는다.

### 모듈

화면은 명령을 만들고, `p2_core.execute`만 회차 상태를 바꾼다. 껍데기도 `shell_frame.apply_choice`를 거쳐 같은 `apply_effect`를 쓴다.

```mermaid
flowchart LR
  title[main_menu]
  setup[player_setup]
  loop[narrative_loop]
  dev[developer_access]
  shell[shell_entry]
  commit[commit_captured]
  apply[shell_frame.apply_choice]
  core[p2_core.execute]
  effect[p2_core.apply_effect]
  title --> setup --> loop --> commit --> core --> effect
  title --> dev --> shell --> apply --> effect
```

받은 사람 화살표는 `새얀 1년`이다. `shell_entry`는 `개발 검수` 안에 있다. 파일은 `game/screens.rpy`, `game/script.rpy`, `game/shell_screens.rpy`, `game/shell_frame.py`, `game/p2_core.py`다.

### 데이터 적재

플레이를 켤 때 `compile_year.py`와 `build_annual_module.py`는 돌지 않는다. 그 둘은 이미 있는 JSON을 다시 만드는 도구다. 실행은 디스크의 JSON을 읽어 컴파일한다.

```mermaid
flowchart TD
  draft["saeyan-year.draft.json"]
  compileYear["scripts/compile_year.py"]
  year["game/data/year.json"]
  config["annual-config.json"]
  rules["approved-rules.json"]
  buildMod["scripts/build_annual_module.py"]
  bundle["annual-bundle.json"]
  load["narrative_loader.build_annual_catalog"]
  approved["narrative_rules.apply_approved_rules"]
  catalog["p2_core.compile_catalog"]
  graph["narrative_graph.install"]
  flow["narrative_flow.validate_catalog"]
  draft --> compileYear --> year
  year --> buildMod
  config --> buildMod
  rules --> buildMod
  buildMod --> bundle
  year --> load
  bundle --> load
  load --> approved --> catalog --> graph --> flow
```

`year.json` 바이트의 후보 비교는 `gt`이고 승인 세 키는 `pending`이다. `apply_approved_rules`가 메모리 카탈로그에서 80 `gte`와 `approved-narrow-B`로 바꾼다. 루아 경로는 `lua_loader.build_lua_catalog`가 `lua-slice.json`과 같은 승인 규칙 파일을 읽는다 (`route_catalogs.rpy`).

### 진행 루프

`narrative_loop`는 `mode`가 `ending`이 될 때까지 돈다. 루아 슬라이스는 `slice_complete`에서 `lua_slice_end`로 빠진다 (`script.rpy`, `route_catalogs.rpy`).

```mermaid
flowchart TD
  cal[calendar begin]
  story[story dialogue or choice]
  agenda[agenda activity or rest]
  night[night next_day]
  gate[boundary lock_route or decline]
  endScreen[ending_result]
  luaEnd[lua_slice_complete]
  cal --> story
  story --> story
  story --> agenda
  agenda --> story
  agenda --> night --> cal
  story --> gate
  gate --> cal
  gate --> endScreen
  story --> luaEnd
```

밤 진입 때 `auto-night`, 엔딩 화면 전에 `auto-ending`, 루아 종료 때 `auto-lua-complete`를 쓴다.

### 저장과 불러오기

```mermaid
sequenceDiagram
  participant UI as screen
  participant Save as save_native
  participant Core as validate_state
  participant Slot as renpy slot
  participant Load as after_load
  UI->>Save: slot id
  Save->>Core: validate_state
  Core-->>Save: ok
  Save->>Slot: renpy.save plus JSON callback
  UI->>Load: load_native
  Load->>Slot: slot_json year_state_preflight
  Load->>Core: prepare_load (same, converted, migrated, rewound)
  alt loadable
    Load->>Slot: hidden backup if migrated, recovery slot, renpy.load
    Slot->>Load: after_load
    Load->>Core: prepare_load on the JSON copy, validate_state
    Load->>UI: jump year_resume (loop redraws from RunState)
  else incompatible
    Load-->>UI: offer newest same-run safe-point slot, original kept
  else damaged or future
    Load-->>UI: operation_error and slot kept
  end
```

껍데기 칸 `shell-saeyan-1`은 `year_save_resumes_year`가 연간 이어하기로 받지 않는다. 연간 수동·자동·퀵 목록에도 그 칸을 넣지 않는다 (`shell_frame.py`, `reading_ux.rpy`).

### 빌드와 테스트

`scripts/build_pc.sh`가 묶음 전에 실행하는 Python 검사는 두 파일이다. `tests/phase3/test_presentation.py`, `tests/phase3/test_year_paths.py`. 그 앞에 `scripts/compile_year.py`가 있고, 그 뒤에 SDK lint와 win/mac/linux distribute가 있다. phase4, phase5, phase7, phase8, shell 스위트는 이 스크립트에 없다.

```mermaid
flowchart TD
  subgraph buildScript ["build_pc.sh"]
    compile["scripts/compile_year.py"]
    presentation["tests/phase3/test_presentation.py"]
    paths["tests/phase3/test_year_paths.py"]
    lint["renpy.sh lint"]
    dist["distribute win mac linux"]
    sdk["RENPY_SDK 8.5.3 outside the repo"]
    compile --> presentation --> paths --> lint --> dist
    sdk --> lint
  end
  review["별도 검수 phase4 phase5 phase7 phase8 shell"]
```

`review`는 묶음 스크립트와 연결되어 있지 않다. 이 문서 작업에서는 그 별도 검수와 스크립트 안의 두 phase3 파일을 실행했다. lint, distribute, `compile_year.py`는 실행하지 않았다. 결과는 [기능 상태](specs/FUNCTIONAL_SPEC.md)의 테스트 표다.

### PR #10 versioned authoring overlay

`phase3-saeyan-year/data/saeyan-year.draft.json` (SHA-locked baseline) + `phase3-saeyan-year/data/saeyan-year-v2-overlay.json` (Q2 choice / Q3 lines) → `scripts/compile_year.py` → `game/data/year.json` → `scripts/build_annual_module.py` → `game/data/narrative/annual-bundle.json` → runtime loader. Keep these generated files synchronized. The base original manuscript remains immutable. This is a narrow fix for branch-sensitive authored data, not a new engine or live AI authoring pipeline.

### PR #11 executable regression gate

`build_pc.sh` now runs `tests/phase3/test_annual_continuity.py`, `tests/phase7/test_all_event_modules.py`, and `tests/phase7/test_approved_player_paths.py` as well as the existing phase3 checks, after `compile_year.py` and `build_annual_module.py`, before Ren'Py lint and distribution. These checks exercise the centralized reducer; they cannot certify actual UI clicks, motion, audio, or native installation. The connected GitHub session has not executed this new gate.

### PR #12 · Render-only UI layer

`game/screens.rpy` now defines the PR12 visual styles and replaces the presentation of the main menu, menu backdrop, setup, story stage, say screen, choice screen, ending result and pause menu. No runtime reducer, story authored catalog, or native save/undo/skip system is changed. Existing `AnimatedActor`, `stage_background`, `situational_view`, choice `row['command']`, and `Function(save_native, slot)` remain the same integrations. Design reference sources (Cupid, Freak Circus, Dating Killmulator) inform the visual hierarchy only; their creative assets are not imported. Added source-level contract checks at `tests/phase8/test_pr12_ui_contract.py` and packaging preflight. Native UI rendering is still unverified until SDK lint and click-through run.

### PR12 local development and handoff · 2026-11-23

The local reproducibility wrapper `renpy/phase3-year-runtime/scripts/local_verify.sh` does not write game state: verify frozen source + versioned Q2/Q3 overlay → `year.json` → `annual-bundle.json` via `--check`, run phase3/7 reducer and PR12 UI source checks, optionally invoke the external Ren'Py SDK for lint/GUI. This does not alter the central reducer, scene screens, content/saves schema, or Steam deployment. Current implementation gate is [2026-11-23 handoff](handoff/2026-11-23-pr12-local-handoff.md), and current delivery order is [PR10–15 roadmap](plans/2026-11-23-pc-vn-roadmap.md).

## 말투 구조 · PR 4 · 브랜치 `claude/voice-rules-da9141`

### 책임
맡는 것: MBTI 유형별 말투 프로필의 형식과 상속, 한 줄·변형·배치 검사 규칙, 사유 코드, `ingest.py`와의 함수·결과 계약, 오래된 칸 찾기(R1)에 넘기는 판·해시, 음성 낡음 칸 모양.
맡지 않는 것: 유형의 성격 근거(mbti-criteria 유형 문서), 감정 목록과 점수 이동(04 문서), 사건·비트·한마디가 언제 나오는지(event-system), 대기 테이블 모양(db-schema), 화면에서 변형·토큰을 고르는 일(runtime-contract).

### 구성 요소 그래프

```mermaid
flowchart LR
  TD["유형 문서<br/>research/mbti/types/MBTI.md"] --> VD["유형 말투 문서<br/>design/voice/types/MBTI.voice.md"]
  VD --> VP["말투 프로필<br/>voice/profiles/type.MBTI.voice.json"]
  GP["공통 프로필 voice.global"] --> VP
  AG["히로인 에이전트 반응 초안"] --> IN["ingest.py"]
  VP --> CK["voice_check.py<br/>check_line · check_variants · check_batch"]
  IN --> CK
  CK --> Q["대기 테이블<br/>판정 · 사유 코드 · 프로필 해시"]
  CK --> FP["profile_fingerprint"] --> R1["R1 오래된 칸 찾기"]
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식·판 |
|---|---|---|---|
| 말투 프로필 | voice-rules(유형 말투 문서에서) | 검사기, 에이전트 입력 | `miyeonsi.voice_profile.v1` |
| `LineContext` | 장면 패킷(event-system)·ingest | 검사기 | README 3.1 |
| 한 줄 결과 | 검사기 | ingest·대기 테이블 | `miyeonsi.voice_check_result.v1` |
| 배치 결과 | 검사기 | ingest | `miyeonsi.voice_batch_result.v1` |
| 판·해시 | 검사기 | R1(db-schema) | `miyeonsi.voice_fingerprint.v1` |
| 음성 낡음 칸 | voice-rules(모양) | 자산 등록표 C1(db-schema) | README 9.3 |

### 정본과 다시 만드는 것
| 정보 | 정본 | 다시 만드는 것 | 바뀌면 | 담당 |
|---|---|---|---|---|
| 말투 | 기계용 voice 프로필(시드 또는 JSON) | 유형 말투 문서 표(생성) | 말투 검사기 재검사 | voice-rules |

(정본 지도 초안의 행을 그대로 옮겼다. 프로필을 JSON 파일로 둘지 시드로 둘지는 결정 후보 V3.)

### 확장할 때
- 히로인 추가: 배역 MBTI로 기존 유형 프로필을 쓴다. 새 파일이 필요 없다. 같은 MBTI가 둘이면 배역 덮어쓰기 파일(V10).
- 감정 추가: 04 문서에 감정이 생기면 프로필 `emotions`에 덮어쓰기 한 칸. 검사 순서는 그대로.
- 사건·비트 추가: 검사기는 바뀌지 않는다. `LineContext`의 단계 목록과 말투 수준이 사건의 달·문턱에서 자동으로 계산된다.
- 말투 수준 추가는 하지 않는다(F22: 어미로 가를 수 있는 두 수준만).

## 성격 연구 구조 · 내용 기준 커밋 `1d4e531`

### 책임
맡는 것: 유형별 성격 근거(유형 문서 16개), 감정 꼬리표 규칙(04 1절), 함정 정의와 유형별 함정 값(04 2절, 유형 문서 7.5), 상황 태그 등록부, 유형 반응표·함정 표 생성.
맡지 않는 것: 사건 구조·결론 문턱·사다리(PR 3), 말투 규칙(PR 4), 표 적재·검사기 코드(PR 5), 게임 안 계산과 세이브(PR 6).

### 구성 요소 그래프
```mermaid
flowchart LR
  W[웹 조사 원자료 · git 밖] --> C[02 기준표]
  C --> T[유형 문서 16개]
  T --> R1[type_reaction_tags.json]
  T --> R2[type_traps.json]
  ST[situation_tags.json] --> R2
  R1 --> AG[히로인 에이전트]
  R2 --> RULE[점수 규칙]
  R1 --> CHK[검사기]
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식·판 |
|---|---|---|---|
| 유형 문서 | mbti-criteria | 에이전트 입력, 작가 | Markdown, 머리말 `version` |
| `situation_tags.json` | mbti-criteria | db-schema (`situation_tag`, `option_intent`) | JSON, `registryVersion` 1 |
| `type_traps.json` | 유형 문서 7.5에서 생성 | db-schema (`type_trap`, J7), 점수 규칙 | JSON, 행마다 `type_doc_ref`에 문서 판 |
| `type_reaction_tags.json` | 유형 문서 7.1~7.3에서 생성 | db-schema (`type_reaction_tag`, G2), 검사기, 에이전트 | JSON, 행마다 `type_doc_ref`에 문서 판 |
| 감정 규칙 | 04 1절 | event-system 계산, 런타임 | 표 (`emotion` 9행) |

### 정본과 다시 만드는 것
정본 지도의 행: 「유형 반응표(G2)」 → 정본은 유형 문서 7절 표, 시드는 생성물. 「유형 설명」 → `docs/research/mbti/types/<MBTI>.md`. 함정 행은 유형 문서 7.5가 정본이고 `type_traps.json`은 생성물이다.

### 확장할 때
- 히로인이 늘어도 유형은 16개로 고정이라 문서는 그대로다. 배역 MBTI로 찾는다.
- 감정을 더하면 04 1.2 표, `emotion` 행, 유형 문서 7.4를 같이 고친다.
- 상황 태그나 하는 일을 더하면 `situation_tags.json`을 먼저 고치고 `registryVersion`을 올린 뒤 유형 문서 7.5를 고친다. 생성 스크립트를 다시 돌린다.

## 사건 시스템 구조 · 설계 (PR 3, 2026-11-25)

### 책임
맡는 것: 사건 틀·비트·선택지 태그, 점수 규칙의 계산 순서, 사건 결론과 열림 조건, 사다리·점검·이탈·등장 규칙, 단계 맞춤과 말투 변형의 범위, 대사 칸·예산 계산 설계. 맡지 않는 것: 유형별 성격·꼬리표·함정 값(성격 연구, PR 2), 말투 규칙과 검사기(말투, PR 4), 스키마와 시드 도구(제작 DB, PR 5), 처리기·세이브 구현(런타임, PR 6).

### 구성 요소 그래프
```mermaid
flowchart LR
  TPL[사건 틀<br/>비트·선택지 태그] --> COMP[사건 컴파일러<br/>펼치기]
  RULE[점수 규칙 표<br/>극·관계 품질·type_trap·감정] --> COMP
  OPEN[열림·등장·점검·이탈 표] --> COMP
  COMP --> YJ[year.json<br/>조건 붙은 효과·대사 노드]
  TPL --> CALC[계산기<br/>단계 범위·대사 칸·예산]
  RULE --> CALC
  OPEN --> CALC
  CALC --> PK[에이전트 패킷<br/>stages · 말투 수준]
  YJ --> RT[처리기 p2_core<br/>P1~P7 필요]
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식·판 |
|---|---|---|---|
| 사건 틀·비트·선택지 | 사건 시스템 설계 → 시드 | 컴파일러, 계산기 | `db-shapes.md` 5절 |
| 점수 규칙 | 03·04 문서, `type_trap` | 컴파일러, 계산기, ingest | `rule_delta → (delta, trap_id)` |
| 단계 범위 | 계산기 `ranges.py` | 에이전트 패킷 `stages` | `build/eventsys/stage_ranges.jsonl`, `eventsys.ranges.v1` |
| 결론·열림 효과 | 컴파일러 | 처리기 | 조건 붙은 `onComplete`·`onEnter` 효과(P1·P2) |

### 정본과 다시 만드는 것
| 정보 | 정본 | 다시 만드는 것 |
|---|---|---|
| 사건·비트 구조 | 시드 틀 표 | `year.json`, 계산기 출력 |
| 결론·점검·이탈 값 | 규칙 행 | 효과, 예산 검사 |
| 단계 범위·대사 칸 | 계산 결과(정본 아님) | `data/stage_ranges_*.csv`, `cell_counts.csv` |

### 확장할 때
히로인 추가: 배역·관계·사다리 사건·등장 후보 → 단계 범위·대사 칸·예산 자동 재계산. 비트 추가·삭제: 순서 키·묘비·ID 대응표(README 11.3). 감정·함정 값 변경: 04·`type_trap` → 효과·오래된 반응 표시. 자세한 표는 event-system `backend-review.md` 5절.

## 런타임·세이브 구조 · PR 6 · 브랜치 `claude/runtime-contract-ee66ec`

설계 정본: [런타임·세이브 계약](design/runtime-save-contract/README.md). 설계도: [`#runtime`](design-book/index.html#runtime).

### 책임

- **맡는 것:** 게임이 콘텐츠 파일을 읽고 검사하는 일(판 4·판 5), 한 명령을 한 묶음으로 확정하는 처리기(효과·커서·사건 흐름·말투 수준), 세이브 지문(구조/문장), 세이브 불러오기 준비(변환·이전·실패 시 같은 회차 최근 정상 세이브), 세이브 이력 상한, 출시 관문, 화면에 넘기는 읽기 전용 값(이름 토큰, 말투 변형, 표정 값, 결론 표기).
- **맡지 않는 것:** 콘텐츠 정본과 내보내기(제작 DB, PR 5), 사건·점수 규칙의 값과 뜻(사건 시스템, PR 3), 말투 검사(말투, PR 4), 그림 파일과 그리기(그림 파이프라인), 화면 배치(카사노바의 눈 등 화면 PR).

### 구성 요소 그래프

```mermaid
flowchart LR
  CONT["콘텐츠 파일<br/>판 4: year.json + 묶음<br/>판 5: story.json + text.ko.json"] --> LOAD["읽기<br/>narrative_loader / content_loader"]
  LOAD --> COMP["컴파일 compile_catalog<br/>검사 · 필드 분류 · 지문"]
  COMP --> CAT[("카탈로그<br/>구조 지문 · 문장 지문 · ID 목록")]
  UI["화면 screens.rpy"] -->|"명령(선택지 ID)"| EXE["처리기 execute<br/>한 명령 = 한 묶음"]
  CAT --> EXE
  EXE --> RS[("RunState")]
  RS --> SAVE["Ren'Py 세이브<br/>+ JSON 사본"]
  SAVE --> PREP["불러오기 준비 prepare_load<br/>변환 · 이전 · 검증"]
  COMPAT[("호환 데이터<br/>save_migrations.json<br/>save_structures/")] --> PREP
  PREP --> RES["year_resume<br/>진행 루프 다시 시작"] --> UI
  CAT --> PRES["표시 p2_presentation<br/>이름 토큰 · 말투 변형 · 표정 값"]
  RS --> PRES --> UI
```

### 입력과 출력 계약

| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식·판 |
|---|---|---|---|
| 콘텐츠 파일 | `yeardb.py export` 한 번 | 본편 `content_loader`; 루아 개발 슬라이스와 모듈 검토는 `year.json` | 판 5 `story.json` + `text.ko.json`; 개발 메모 `story.notes.json`은 게임에서 읽지 않음(설계 18절) |

판 5 내보내기는 사건의 S/T 필드 중 노드 그래프가 대체하지 않는 값을 유지한다. `sceneInfo.weather/clock/place`와 오디오 큐 `captionKo`는 글 표 열쇠로 내보내고 `content_loader`가 기존 카탈로그 필드로 복원한다.
| 필드 분류(S 구조/T 표시/D 설명) | `save_contract.FIELD_CLASSES` | 컴파일, 제작 DB 영향 명령(C5) | 분류 안 된 필드는 컴파일 실패 |
| RunState | 처리기 | 화면, 세이브 | 세이브 판 6(사건별 기록 `track`, 반응 기록, 말투 수준 플래그, 처리 기록 64·대화 기록 200 상한 + `receiptBase`·`choicesMade`) |
| 세이브 JSON 사본 | `script.rpy` `save_metadata` | 슬롯 검사, 불러오기 | `year_state_preflight`, 구조·문장 지문 |
| 호환 데이터 | `scripts/save_compat.py` | `prepare_load`, 출시 관문 | `save_migrations.json` schema 1, 구조별 ID 목록 |
| 이름 토큰 | 제작 DB(시드) | `name_tokens.py` | `{cast:배역[.종류][\|조사]}`, `{player[\|조사]}`. 문법 정본은 db-schema `tokens.py` |
| 표정 값 | `p2_core.face_for` | 화면 `active_faces` | `{배역: {stage: 0~80, emotion}}` |

### 정본과 다시 만드는 것

| 정보 | 정본 | 다시 만드는 것 | 확인 | 담당 |
|---|---|---|---|---|
| 세이브 구조 | `p2_core`·`save_contract` 지문 필드 표(`FIELD_CLASSES`) | 구조 지문 | 옛 세이브 실물 시험(`tests/save-fixtures/`) | runtime-contract |
| 출시한 구조 목록 | `game/data/save_migrations.json` | 구조별 ID 목록(`save_structures/`) | `save_compat.py check` | runtime-contract |

### 확장할 때

- **히로인·사건·비트·선택이 늘 때:** 처리기 코드는 그대로다. 새 ID는 자동 이전으로 세이브가 따라온다. 이름 바꾸기·지우기만 검토된 대응표가 필요하다.
- **사건 흐름 규칙 값(결론 문턱, 이탈, 점검, 등장 인원)이 바뀔 때:** 데이터만 바뀐다. 규칙 해시가 바뀌므로 출시 뒤라면 이전 항목이 필요하다.
- **새 콘텐츠 필드:** `FIELD_CLASSES`에 S/T/D 한 줄을 더해야 컴파일이 통과한다.
- **번역:** `text.<언어>.json`을 같은 열쇠로 더한다(지금 범위 밖).

## 카사노바의 눈 구조 · PR 7

### 책임
맡는 것: 히로인별로 호감·호감 단계·MBTI를 보여도 되는지 판정하고, 밤 요약·수첩·인물 상세에 그린다.
맡지 않는 것: 호감 변화, 플래그 켜기(기존 사건 효과가 한다), 세이브, 표정 그림 고르기(런타임 PR 6 `face_for`), 방 허브.

### 구성 요소 그래프
```mermaid
flowchart LR
  P[프롤로그 끝<br/>naingi_introduced] --> E{p2_core.casanova_eye}
  M[첫 만남 끝<br/>introduced] --> E
  A[호감 affection] --> E
  C[배역 roleMBTI] --> E
  E -->|공개| R[p2_presentation.eye_rows<br/>eye_stage_text]
  E -->|잠김| L[eye_lock_text]
  R --> N[밤 요약]
  R --> J[수첩]
  E --> D[인물 상세]
  L --> N
  L --> J
  L --> D
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식·판 |
|---|---|---|---|
| `casanova_eye(state, catalog, gameCastID)` | `p2_core` | `p2_presentation`, `screens.rpy` | `{gameCastID, visible, lockReason, affection, affectionStage, mbti}`. 잠김이면 값 칸 `None`. `lockReason`은 `eye_not_granted`·`not_introduced`. RunState `schemaVersion` 4 |
| `eye_rows(state, catalog)` | `p2_presentation` | `night_summary`, `journal` | 위 dict + `name`, 배역 순서 |

### 정본과 다시 만드는 것
| 정보 | 정본 | 다시 도는 검사 |
|---|---|---|
| 공개 조건 | `p2_core.casanova_eye` | `test_casanova_eye` |
| 호감 단계 값 | `p2_core.stage_of` (PR 6과 같은 정본. 100은 80) | `test_casanova_eye` |
| 단계 이름 | `p2_presentation.eye_stage_text` (기획서 15쪽) | `test_stage_text_labels` |
| MBTI | 배역 시드 `roleMBTI` | — |
DB 스키마에는 공개 상태 전용 필드가 필요 없다. 설계: [design/CASANOVA_EYE.md](design/CASANOVA_EYE.md).

### 확장할 때
- 히로인이 늘면: 배역과 `introduced` 효과만 있으면 자동으로 따라온다. 화면은 배역 순서대로 줄을 더한다. 16명이면 밤 요약 틀(1360×635)에 다 들어가지 않으므로 스크롤이나 「인사한 사람만」 표시가 필요하다.
- 탈락·이탈(PR 6 `dropped` 등) 히로인의 표시 방식은 아직 정하지 않았다.
- 방 허브의 정보 확장은 같은 함수 결과에 칸을 더한다.

## 제작 DB 구조 · 3656d08

### 책임
맡는 것: 콘텐츠 정본(시드)과 그 표 모양, 시드 판과 마이그레이션, 검사, 게임 파일·CSV 내보내기, 에이전트 반응 초안 대기열과 승인. 맡지 않는 것: 게임이 새 표를 읽는 일과 `year.json` 판 5(runtime-contract), 사건 내용·범위 계산(event-system), 말투 검사기(voice-rules), 유형 문서·함정 원본(mbti-criteria).

### 구성 요소 그래프

```mermaid
flowchart LR
  seed["db/seed (정본)"] -->|build| cdb["content.db"]
  mig["db/migrations"] --> seed
  cdb -->|export| year["year.json · actor JSON"]
  cdb -->|export-csv| csv["설계 CSV"]
  agent["agent.db"] -->|승인| seed
  reg["db/imports (mbti 등록부·초상)"] --> mig
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식·판 |
|---|---|---|---|
| 시드 JSONL | 사람·마이그레이션·`review approve --write-seed` | `yeardb.py` | 표별 JSONL, 시드 판 12 |
| `year.json` | `yeardb.py export` | `p2_core`, `build_annual_module.py` | schemaVersion 4, 바이트 일치 |
| actor JSON | `yeardb.py export` | Ren'Py 화면 | `miyeonsi.actor_asset.v1`, 바이트 일치 |
| 범위 산출물 `build/eventsys/stage_ranges.jsonl` (같은 줄을 `ranges.rows()`로도) | event-system 계산기 `ranges.py` | 말투 검사기(`ranges.rows()`, 파일 안 읽음), `agentq.py packet`(파일) | `eventsys.ranges.v1`(열쇠: 설계 사건 ID·장면 ID·배역, 게임 사건·틀 비트 ID, stages, speech_tiers, event_month, relation, input_hash). `agentq`는 (`game_event_id`, `game_beat_id`, `game_cast_id`)로 찾는다(2026-11-26 후속) |
| mbti 등록부 | mbti-criteria | migration 010, `sync-registry` | situation_tags v1, type_traps(커밋·sha256 기록) |
| 말투 검사 결과 | voice-rules 검사기 | `agentq.py ingest` | `miyeonsi.voice_check_result.v1` |
| 에이전트 출력 | 히로인 에이전트 | `agentq.py ingest` | 출력 판 3 |

### 정본과 다시 만드는 것
정본: `db/seed/*.jsonl`, `db/schema.sql`, `db/agent_schema.sql`, `db/migrations/*`, `db/imports/*`(외부 원본의 바이트 사본). 다시 만드는 것: `db/content.db`, `year.json`·actor JSON(내보내기), 설계 CSV. git 밖: `agent.db`(다시 만들지 않음).

### 확장할 때
- 히로인 추가: 배역·멤버·이름·자산 행. 점수 규칙과 함정은 MBTI 유형 기준이라 자동으로 따라온다.
- 사건·비트 추가: 비트·선택·선택지 행. 선택지 3개, 기억 ≤2/≤3, 이길 길 검사가 자동으로 붙는다. 여러 비트 사건의 내보내기는 runtime-contract의 판 5 뒤.
- 감정 추가: `emotion` 행(점수 이동, 지속, 허용 점수). 꼬리표 검사와 표정 빈칸 경고가 따라온다.
- 표 모양 변경: 새 마이그레이션 하나. 얼린 판 1 시드에서 끝까지 돌려 바이트 일치를 본다.

## 루아 등장 구조 · 기준 main `de8be73`

### 책임
맡는 것: 한 히로인의 사건에 다른 히로인을 「등장」으로 세우고, 그 사건 선택지가 등장한 히로인들의 호감을 한 번에 바꾸게 하는 규칙. 맡지 않는 것: 공통 사건 틀·사다리(PR 3), 말투 검사(PR 4), 시드 표 모양(PR 5), 세이브 지문 분리(PR 6), 초상 교체(제작 단계).

### 구성 요소 그래프
```mermaid
flowchart LR
  SEED[db/seed 판 12<br/>cast · event_cast_binding · effect · event_line] --> EXP[yeardb.py export]
  EXP --> YEAR[year.json]
  YEAR --> MOD[build_annual_module.py] --> BUNDLE[annual-bundle.json]
  YEAR --> CORE[p2_core.compile_catalog<br/>효과 대상 ⊆ 사건 주인 ∪ 등장]
  BUNDLE --> CORE
  CORE --> EXEC[execute 선택 한 번<br/>등장한 히로인 모두에 호감 변화]
  CORE --> STAGE[p4_composition<br/>두 명이면 two_shot]
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식·판 |
|---|---|---|---|
| 등장 히로인 | 시드 `event_cast_binding`(role active) | `year.json` `activeCastIDs` → 화면 | 시드 판 12 |
| 효과 대상 | 시드 `event_cast_binding`(role effect_target) | `p2_core` 검사 | 등장 ⊆ 조건 |
| 배역 계약 | 시드 `cast`, `cast_member_assignment` | 구조 지문(`casts[].gameCastID`·`roleMBTI`) | 새얀 구조 `22f92ba4…`. 라벨 `castMappingVersion` `phase3.provisional.2`, `contentVersion` `annual.pilot.2`는 적기만 함 |
| 옛 세이브 이전 | `game/data/save_migrations.json`(`bd270f7d…` → `22f92ba4…`, `castChanges cast.04 add`) | `save_contract.prepare_load` | 런타임·세이브 계약 4.2·4.3 |
| 멤버 MBTI | 시드 `member.canonical_mbti` → `members[].canonicalMBTI` | 읽지 않음 | `save_contract.FIELD_CLASSES`에 D(설명)로 분류 |

### 정본과 다시 만드는 것
정본: `db/seed/*.jsonl`. 다시 만드는 것: `game/data/year.json`, `game/data/*actor*.json`(`yeardb.py export`), `game/data/narrative/annual-bundle.json`(`build_annual_module.py`). `compile_year.py`와 잠긴 초안·오버레이는 출처로만 남는다.

### 확장할 때
히로인을 더 등장시키려면 시드에 배역·배정·그림 행과 사건의 `event_cast_binding` 두 줄(active, effect_target), 선택지별 `effect` 행을 더한다. 검사·화면 배치(최대 3명)·시작 호감은 자동으로 따라온다. 배역이 늘면 구조 지문이 바뀌므로 `scripts/save_compat.py snapshot` 뒤 `save_migrations.json`에 `castChanges add` 한 줄을 검토해 넣는다(추가만이면 자동 이전이 안 됨: 배역 집합이 같아야 자동). 줄 단위 등장·퇴장은 아직 없다(시드 열 필요, PR 5 소관).

## 계산기·예산 검사 구조 · 제작 1단계

### 책임
맡는 것: 사건 설계 데이터 검증, 선택 하나의 점수 규칙(유일한 구현), 사건 끝 처리의 런타임 대조, 대사 칸·실행 수, 80점 예산 R1~R8, 장면 × 히로인 단계 범위 파일(`ranges.py`, F43). 맡지 않는 것: 게임 실행 중 계산(런타임 `p2_core`), 시드 쓰기, 펼치기 미리보기(`expand.py`, 2단계), 말투 검사와 말투 수준 규칙(말투 검사기 몫. 범위 파일의 말투 수준은 관계가 있으면 그 규칙을 불러 쓴다).

### 구성 요소 그래프
```mermaid
flowchart LR
  FX[3월 first-month.event.json<br/>5·7·10월 fixtures/prototype.events.json] --> MODEL[model.py]
  SEED[db/seed 규칙 행] --> RULES[rules.py]
  TYPES[유형 문서 7절] --> RULES
  MODEL --> COUNT[count.py]
  MODEL --> SIM[simulate.py]
  RULES --> SIM
  YEAR[year.json 달력·새얀 51사건] --> SIM
  SIM --> CONC[conclude.py]
  SIM --> OPEN[open.py]
  SIM --> BUD[budget.py]
  SIM -->|사건 시작 호감 opt·min| RNG[ranges.py]
  RULES -->|비트마다 최소·최대 점수| RNG
  SCN[scenes.json 장면 ID<br/>시드 사건 sourceIDs] --> RNG
  VOICE[말투 검사기 tier_for<br/>관계가 있을 때만] -.-> RNG
  RNG --> OUT[build/eventsys/stage_ranges.jsonl<br/>data/stage_ranges_prototype.csv]
  CONC -. 같은 결과 시험 .- CORE[p2_core.py]
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식·판 |
|---|---|---|---|
| 사건 설계 데이터 | event-system 설계(3월), 이 도구의 fixture(5·7·10월) | `model.events()` | `eventsys.design.v1`, `developmentOnly` |
| 규칙 값 | 시드 `rule_pole_affection`·`emotion`·`type_trap`·`rule_event_outcome`·`rule_dropout`·`initial_profile_affection` | `rules`·`conclude` | 시드 판 12 |
| count 보고 | `count.calculate()` | 제작 계획, PR | JSON(정렬 키) |
| budget 보고 | `budget.calculate()` | Founder 검토, 대사 생성 전 점검 | JSON(정렬 키), R1~R8 × 묶음 0·10·20·30·40 |
| 단계 범위 | `ranges.calculate()` / `python3 -m db.tools.eventsys ranges` | 말투 검사기 `scene-report`, `agentq.py packet` | `eventsys.ranges.v1` jsonl(장면 × 히로인, formulas 5.2½) + 사람용 CSV |

### 정본과 다시 만드는 것
정본: 시드 규칙 행, `docs/design/event-system/*`, `year.json`(시드에서 내보낸 것). 이 도구의 출력은 모두 다시 만드는 산출물이다. 단계 범위의 사람용 CSV만 저장소에 넣고(`ranges --check`로 최신인지 본다) jsonl은 `build/`(git 밖)에 만든다. 달력 실행은 장면 채우기가 `year.json`에 넣은 공통 사건 사본(`p3.common.m03.*` 등)을 건너뛰고 설계 데이터로 한 번만 센다. 5·7·10월 fixture는 설계 표를 옮긴 사본이다. 사건이 시드로 들어가면 fixture 대신 시드를 읽게 바꾼다.

### 확장할 때
히로인·사건이 늘면 fixture(나중엔 시드)에 사건을 더하면 된다. 배역 MBTI는 `cast.jsonl`에서, A·B는 자리 `@a`·`@b`에서 읽는다. 규칙 값은 시드 행만 바꾼다. 점수 규칙을 바꿀 때는 `rules.py`만 고치고 `test_eventsys_rules`를 늘린다.

## 장면 채우기 구조 · 제작 2단계

### 책임
맡는 것: 프로토타입 사건 장면 데이터(상황·시간·날씨·장소·자리 역할·배경), 정해지지 않은 비트 값(F28), 장면 검사, 줄 생성 에이전트용 장면 맥락 v1, 배경 등록표, 그리고 게임 반영(목업 화면, 정보 띠, 최종 초상 세 장, 배경 26장 게임 사본, 3월 b5 사건, 나츠 배역). 맡지 않는 것: 대사 쓰기·에이전트 실행(다음 단계), 에이전트 묶음 코드(`agentq/packet.py`), F16 런타임(비트 여러 개·결정·기억 쓰기).

### 구성 요소 그래프
```mermaid
flowchart LR
  FLOW[앞 사건 흐름<br/>year.json 본편 · 결론 · 기억 · 등장 표] --> SC[scenes.json<br/>장면 30]
  FX[계산기 비트<br/>first-month · prototype fixture] --> CHK[scenes.py check<br/>S001~S009]
  SC --> CHK
  REG[backgrounds.json<br/>등록표 26] --> CHK
  GEN[Codex gpt-6-luna medium<br/>loom-agent] --> STORE[(git 밖 storage/miyeonsi/backgrounds)]
  STORE --> REG
  SC --> BLOCK[scene_block<br/>장면 맥락 v1]
  BLOCK -. 다음 단계 .-> PKT[agentq 묶음 v3]
  SC --> MOCK[화면 목업]
  STORE --> MOCK
  SC -. S010 대조 .-> SEED[(db/seed<br/>event · scene · cast.08)]
  STORE --> COPY[게임 사본<br/>images/backgrounds · portraits]
  SEED --> EXP[yeardb export] --> YEAR[year.json<br/>sceneInfo · scenes]
  YEAR --> UI[screens.rpy<br/>정보 띠 · 이름표 색 · 대사 상자]
  LINES[lines/*.json<br/>대사 원고 4] --> SEEDGEN[seed-scenes<br/>장면 하나 = 게임 사건 하나]
  SEEDGEN --> SEED
  YEAR --> CORE[p2_core<br/>when 효과 · groupOutcome]
  COPY --> UI
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식·판 |
|---|---|---|---|
| 장면 데이터 | 장면 채우기(작가) | 검사, 장면 맥락, 목업, 이후 시드 | `scenefill.v1` |
| 배경 등록표 | 장면 채우기 + 생성 실행 기록 | 검사(`--storage`), 그림 연결 단계 | `scenefill.backgrounds.v1` |
| 장면 맥락 | `scenes.scene_block()` | 줄 생성 에이전트 묶음(다음 단계) | `sceneContextVersion` 1 |
| 계산기 비트 값 | fixture(장면 채우기가 빈값을 채움) | 계산기 `budget`·`count` | `eventsys.design.v1` |

### 정본과 다시 만드는 것
정본: `scenes.json`, `backgrounds.json`, git 밖 배경 원본(해시로 고정). 다시 만드는 것: `line-agent-input.example.json`(`--block m03.b5`), 목업. 장면이 시드로 들어가면(`template_beat` 열 + 새 장면 표) 시드가 정본이 되고 이 JSON은 시드에서 다시 만든다.

### 확장할 때
사건을 더하면 `scenes.json`에 사건 하나(도입·비트·마무리)를 더하고 `scenes` 검사를 돌린다. 새 장소·시간이면 등록표에 배경 한 줄과 프롬프트를 더해 같은 경로(Codex `gpt-6-luna` medium, 같은 참고 그림 3장)로 만든다. 장면 맥락 칸을 바꾸면 `sceneContextVersion`을 올린다.


## 말투 검사기 구조 · 제작 3단계

### 책임
맡는 것: 말투 프로필 파일(공통·유형·플레이어), 한국어 어미·높임 규칙 판정, 변형·단계·배치 검사, ingest 기본 검사기, 장면 채우기 대사 보고.
맡지 않는 것: 대사 고쳐 쓰기(다음 단계), 서술·나인기 말투, 단계 범위 계산(`ranges.py`, 계산기), 대기 테이블 모양(db), 화면에서 변형 고르기(런타임).

### 구성 요소 그래프

```mermaid
flowchart LR
  TD["유형 문서<br/>ENFP · INFP · ISTP"] --> VD["유형 말투 문서<br/>types/*.voice.md"]
  VD --> VP["프로필 JSON<br/>db/voice/profiles/"]
  G["voice.global.json"] --> VP
  VP --> PR["profile.py<br/>상속 · 덮어쓰기 · 해시"]
  PR --> CK["check.py<br/>check_line · check_variants · check_batch"]
  KO["korean.py<br/>문장 분리 · 어미 표"] --> CK
  CK --> IN["agentq ingest<br/>(기본 검사기)"]
  SEED["시드 event_line · choice_option<br/>+ lines registers"] --> SR["scene_report.py"]
  CK --> SR
  SR --> REP["reports/scene-fill-draft<br/>.json · .md"]
```

### 정본과 다시 만드는 것
| 정보 | 정본 | 다시 만드는 것 | 바뀌면 |
|---|---|---|---|
| 말투 규칙 값 | `db/voice/profiles/*.json` | 유형 말투 문서 10절 설명, 보고서 | `scene-report` 다시, 프로필 판 올림 |
| 어미 분류 | `db/tools/voice/korean.py` | — | `CHECKER_VERSION` 올림, 시험 |
| 검사 보고 | 생성물 | `python3 -m db.tools.voice scene-report` | 대사·프로필·검사기가 바뀔 때 |

### 확장할 때
- 유형 추가: 유형 말투 문서 + `type.<MBTI>.voice.json` + 등록부 한 줄. 코드는 그대로.
- 형태소 분석기(V8)를 넣으면 `korean.classify`만 바꾼다. 결과 JSON은 그대로.
- 단계 범위는 `ranges.rows()`로 실행 안에서 얻는다(`build/` 파일 아님). `scene_report.STAGE_RANGE` 근사표는 범위 줄이 없는 장면에만 쓴다.

## 후속 정리 구조 · 나츠 첫 만남 · 단계 비트 · 범위 열쇠 (2026-11-26)

### 책임
맡는 것: 장면 채우기 사건의 첫 만남 효과(시드 생성), 단계 비트 표시, 그 표시를 지키는 검사, 옛 세이브의 플래그 채우기, `agentq` 범위 열쇠.
맡지 않는 것: 단계별 반응 대사(대사 생성 단계), 나츠 관계(EV38), 판 5 내보내기.

### 구성 요소 그래프
```mermaid
flowchart LR
  SC["scenes.json 등장<br/>+ 계산기 stageBeat"] --> SS["seed-scenes<br/>scene_seed.py"]
  PRE["앞 시드 효과<br/>p3.saeyan.meet: 새얀·루아"] --> SS
  SS --> EF["effect 10117<br/>m03.end → 나츠 introduced"]
  SS --> TB["template_beat.stage_split = 1<br/>단계 비트 4개"]
  EF --> EX["yeardb.py export<br/>year.json onComplete"]
  TB --> F168["check_f16_export<br/>모두 단계 없음 → WARN F168"]
  TB --> RC["ranges --check<br/>E_STAGE_SPLIT"]
  EX --> RT["p2_core 효과 → 카사노바의 눈"]
  EX --> SV["save_compat snapshot<br/>fc91d2b5…"]
  SV --> MG["이전 줄 + flagBackfill<br/>149614a0… → fc91d2b5…"]
  RNG["stage_ranges.jsonl"] -->|game_event_id · game_beat_id · game_cast_id| AQ["agentq packet · review"]
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식 |
|---|---|---|---|
| 이전 줄 `flagBackfill` | 사람(검토한 이전 줄) | `save_contract._apply_step` | `[{scope: relationship\|world, gameCastID?, flag, value: bool, whenCompletedEvent}]`. 그 사건이 완료 목록에 있으면 플래그만 켠다 |
| `WARN F168` | `yeardb` 내보내기 | 사람(콘텐츠 할 일) | `stage beat <beat_id>: stage variants not drafted` |
| `E_STAGE_SPLIT` | `ranges --check` | 사람·검증 | 시드 `stage_split`이 계산기 `stageBeat`와 다르면 실패 |

### 확장할 때
- 히로인을 더해 장면 채우기 사건에 처음 세우면, 앞 사건에 `introduced` 효과가 없을 때 `seed-scenes`가 그 사건 마무리에 자동으로 단다. 구조 지문이 바뀌므로 이전 줄을 하나 더한다(이미 그 사건을 지난 세이브는 `flagBackfill`).

## 판 5 내보내기·게임 연결 구조 · 제작 5단계 (2026-11-26)

### 책임
맡는 것: 게임 콘텐츠 파일을 만드는 하나의 입구(`yeardb.py export`·`check`), 연간 카탈로그 → 판 5(구조 파일·글 표·메모) 변환, 말투 프로필 → 런타임 `speechTiers` 변환, 게임 본편 전환, 같은 결과 시험.
맡지 않는 것: 말투 변형 대사 쓰기(대사 생성 단계), 나츠 관계(EV38), 옛 생성기 지우기(커맨더 결정), `events[].audio` 분류(Unity 협업 #37), 여러 비트 사건을 시드 비트에서 바로 내보내기(지금은 번들 그래프를 옮김).

### 구성 요소 그래프
```mermaid
flowchart LR
  SEED[(db/seed)] --> CORE["yeardb core<br/>db_to_year"]
  VP["db/voice/profiles"] --> TIERS["voice/tiers.py<br/>runtime_speech_tiers"]
  TIERS --> CORE
  CORE --> YEAR["year.json"]
  YEAR --> BB["build_annual_module<br/>build_bundle"]
  BB --> BUN["annual-bundle.json"]
  YEAR --> NL["narrative_loader<br/>연간 카탈로그"]
  BUN --> NL
  NL --> F5["yeardb/format5.py<br/>+ game/format5_event.py"]
  F5 --> STORY["story.json"]
  F5 --> TEXT["text.ko.json"]
  F5 -.개발만.-> NOTES["story.notes.json"]
  STORY --> CL["content_loader"]
  TEXT --> CL
  CL --> GAME["script.rpy 본편 catalog"]
  YEAR --> LUA["route_catalogs.rpy 루아 슬라이스<br/>module_review.rpy"]
  CHECK["voice/check.py tier_for"] --- VP
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식 |
|---|---|---|---|
| 공식 입구 | `yeardb.py export [--channel] [--list]` | 사람, Unity 협업 맞춤(#37) | 종료 0 = 모두 씀, 1 = 아무것도 안 씀(`FAIL:`/`ERROR <코드>:`) |
| `story.json` | `format5.convert` | `content_loader` | 설계 18.2 + 사건 S·T 칸 전부(`sceneInfo.*Key`), 배역 `relation`·`speechTiers` |
| `text.ko.json` | `format5.convert` | `content_loader`, `p2_presentation.line_text` | `{format:1, language:"ko", text:{열쇠:{base, baseTier?, variants?}}}` |
| `story.notes.json` | `format5.convert`(개발 채널) | 사람만 | `{format:1, events:{사건 ID:{D 칸}}}` |
| `speechTiers` | `voice/tiers.py` | `p2_core._raise_speech_tiers` | `{casual:{minAffection, notBefore, afterIntroduced}, close:{…}, politeInClass}` |

### 확장할 때
- 사건에 새 칸을 더하면 `save_contract.FIELD_CLASSES`에 분류를 넣는다. D가 아니면 판 5로 자동으로 옮겨지고, 같은 결과 시험이 두 카탈로그의 값을 비교한다. 칸 안에 화면 글이 있으면 `format5_event.encode_display`/`decode_display`에 열쇠 자리를 더한다.
- 말투 규칙을 바꾸면 말투 프로필만 고치고 내보낸다. 게임과 검사기가 같은 값을 읽는다.
- 다른 언어: 같은 열쇠의 `text.<언어>.json`을 더한다(범위 밖).

## 협업 도구(웹) 구조 · v2 로컬 구현 (배포·브라우저 검증 대기)

Unity 편집기 구조는 Founder 결정(2026-11-26: Unity 폐기)으로 이 구조로 바뀌었다. 정본: [협업 도구 설계](design/collab-tool/README.md), 결정: [ADR-0003 (proposed)](adr/0003-web-collab-tool.md).

### 책임
맡는 것: 장별 정적 웹 편집 화면, 표시용 사이트 데이터 만들기, Supabase 변경함, 개발자 가져오기와 변경 묶음 반영(검사·동기화), 장면 영상, 권리 칸.
맡지 않는 것: 계정·권한(없음), 점수·흐름·등장 규칙(사건 설계·계산기), 말투 판정(말투 검사기 그대로), 세이브 지문 계산(`save_contract.py`), 출시 권리 판단(Founder), 병합(Founder).

### 구성 요소 그래프

```mermaid
flowchart LR
  SRC["시드 · scene-fill"] --> SITEB["collab site + guard"]
  SITEB --> SJ["표시용 site.json · assets"]
  SJ --> UI["장별 정적 웹 화면"]
  UI -->|"변경 배치"| SUPA["Supabase 운송함"]
  SUPA --> PULL["collab pull"]
  PULL --> AC["collab apply-changeset"]
  AC --> SRC
  AC --> SYNC["sync: seed-scenes → 말투 보고 → 범위 →<br/>yeardb export → annual bundle → 검사"]
  SYNC --> YJ["game/data/year.json<br/>events[].audio · events[].video"]
  YJ --> RP["Ren'Py: 배경 · Movie · cut-in · 소리"]
```

### 공개 설정 가드 (빈 설정 배포 막기)

`config.js`(공개 Supabase 주소·anon 키)는 환경 변수 `COLLAB_SUPABASE_URL`·`COLLAB_SUPABASE_ANON_KEY` 또는 저장소 루트 `.env.local`에서 읽는다(Git에 없는 파일이라 새 작업 폴더에는 없다). `site.public_config`가 둘 중 하나라도 비면 `SITE_CONFIG_EMPTY`로 멈추고, `site.build`는 이 검사를 출력 폴더를 만들기 전에 한다. 미리보기·시험만 `--allow-empty-config`를 쓴다. `deploy.sh`는 이 플래그 없이 빌드하고, 배포 뒤 라이브 `config.js`를 `collab config-check`(`site.config_js_problems`, 값 없이 문제 이름만)로 확인한 뒤 실패하면 되돌린다.

```mermaid
flowchart LR
  ENV["환경 변수 · .env.local"] --> CFG["site.public_config"]
  CFG -->|"비어 있음"| STOP["SITE_CONFIG_EMPTY<br/>출력 폴더를 건드리지 않음"]
  CFG -->|"있음"| B["site.build → config.js"]
  B --> G["collab guard"] --> D["deploy.sh: vercel deploy"]
  D --> L["라이브 config.js<br/>collab config-check"]
  L -->|"비었거나 https 아님"| RB["rollback"]
```

### 정본과 다시 만드는 것

| 정보 | 정본 | 다시 만드는 것 | 바뀌면 |
|---|---|---|---|
| 대사·작가 예외 | `scene-fill/lines/<사건>.json`(`voiceOff`) | 시드 `event_line`·`choice_option`, 말투 보고(작가 예외 표) | `collab sync` |
| 장면 기획 칸 | `scene-fill/scenes.json` | 시드 사건 `sceneInfo`·제목, 범위 CSV | `collab sync` |
| 장면 배경·영상 | `scene-fill/art.json` | 시드 `event.scene_id`·`extra_json.video`, `year.json` | `collab sync` |
| 올린 배경 | `backgrounds.json` + 게임 사본 | 시드 `scene`·`asset`·`asset_revision` | `apply-changeset`(쓰기 시점) |
| 장면 소리 | `scene-fill/audio.json` | `extra_json.audio`, `year.json events[].audio` | `collab sync` |
| 사이트 데이터 | 위 원본 전부 | `data/site.json` | `collab site` |

`sync`의 `export_game_data`가 내보내기 한 곳이다: `yeardb export` 뒤 `build_annual_module.py`(annual bundle은 `year.json`의 sha256을 담아 함께 바뀌어야 게임이 연다).

### 확장할 때
- 연산을 더하면 `CHANGESET_OPS`(Python), Supabase SQL 허용 목록, 사이트 변경 행 변환을 함께 고친다.
- 말투 검사 코드가 늘면 `db/voice/rule_labels.json`과 시험이 같이 바뀐다.
- 파일 크기를 바꾸면 Storage 버킷과 SQL, 로컬 미디어 검사 제한을 함께 검토한다.

### 협업 사이트 v2 · 2026-11-26

`db.tools.collab.site`는 원본과 시드를 읽어 공개 표시 데이터 `collab.site.v2`와 정적 자산만 만든다. `site_guard.py`가 산출물의 파일·JSON 키·서비스 역할 JWT를 검사한다. 브라우저는 변경 연산과 업로드를 Supabase에 보낼 뿐 게임 규칙을 계산하지 않는다. `supabase_client.py`는 서비스 키를 로컬에서만 읽고 `pull.py`가 행을 배치별 변경 묶음으로 변환한다. 기존 `apply-changeset`이 검사·쓰기·동기화의 유일한 경계다. 성공한 배치만 전달 상태로 표시한다. 시드와 게임 데이터의 생성 방향은 유지한다.

v1 공개 번들의 Pyodide, Python 검사기, 말투 자료, GitHub `/api/propose`, `collab-inbox.yml`, Ren'Py 웹 게임 미리보기는 v2에서 사용하지 않는다. 사이트는 정적 HTML 미리보기다. Supabase와 Vercel 실제 운영 연결은 아직 검증하지 않았다. 상세 계약은 [협업 사이트 설계](design/collab-tool/README.md)와 [변경함 위키](wiki/data/collab-change-store.md)다.

**생성 틀 PR 7 (2026-11-30):** 같은 `collab.site.v2`에 카드가 실린다. `--card-queue`(카드 대기열 내보내기)가 있으면 장에 `eventCard`, 선택 비트 장면에 `optionCard`가 붙고(없으면 지금 모양 그대로), 검토 항목에 칸·변형 키·관계 이름·`relationRead`·「대본 바뀜」이 붙는다. 카드 고침·결정은 `card.set`·`card.decision` 묶음으로 변경함에 가고 `collab pull --accept-cards`가 카드 대기열과 `card promote` job으로 넣는다. 계약 표는 「공유 모델 맥락 · 확장 생성 틀 구조」의 PR 7 행. **F173(2026-12-01):** 선택지 카드 `option_card.v2`의 감정은 한국어 이름(`emotionKo`, 둘 이상이면 `reachableEmotionsKo`)으로만 사이트에 나가고 고치지 못한다. v1 초안의 `feel`은 `feelKo`로 읽기 전용, 카드에 `oldVersion`.

### 협업 사이트 노드 그래프 · 2026-12-01

`site_data()`의 내부 `graph`(노드 `data`에 효과·끌림·자리·목적·활동 횟수)는 그대로 비공개다. `site.node_map()`이 표시용 `nodeMap`(노드 `id·kind·title·sub·parent·chapter·scene`, 선 `flow·next·opens`)만 `public_data()`에 더하고, `site_guard`가 허용 키·종류 값을 검사한다. 화면은 `graph.js`(SVG `GraphView`, v1 `14e0605`에서 옮김)·`graph.css`이고 `app.js`는 노드를 누르면 기존 `choose(장, 장면)`를 부른다. 그래프는 상태를 바꾸지 않고(접기·숨기기는 브라우저 저장만) 변경 경로(편집기 → Supabase → `collab pull`)는 바뀌지 않는다. `init()`은 건드리지 않고, 장 목록이 그려진 뒤 그래프를 시작한다.

## F16 사건 런타임 구조 · 여러 비트 사건 (2026-11-27)

### 책임
맡는 것: 여러 비트 사건의 시드 모양(DB-01 `event_line.beat_id`, `template_beat` 화면 칸), 내보내기(`beatChain`, 판 5 `beats[]`, 결론·이탈·점검·등장 규칙), 런타임 펼치기, 비트 화면 값 읽기, 사건 합치기 세이브 이전, EV16 점수 표 생성.
맡지 않는 것: 사다리·화해·이른 판 장면 사건(콘텐츠 없음), 경고 한마디 대사, 화면 모양(`screens.rpy`·스타일은 UI 정리 세션), EV10 상한.

### 구성 요소 그래프
```mermaid
flowchart LR
  FX["계산기 자료<br/>first-month · prototype<br/>capSlots"] --> SC["eventsys score-table"]
  SC --> ST["score-table.json"]
  ST --> SS["eventsys seed-scenes"]
  LN["lines/*.json · scenes · art · audio"] --> SS
  CK["checkpoints.csv"] --> SS
  SS --> SEED[(db/seed 판 14)]
  SEED --> EXP["yeardb export"]
  EXP --> YEAR["year.json<br/>beatChain · rules"]
  YEAR --> F5["format5.py"] --> STORY["story.json<br/>beats[] · node.beat"]
  STORY --> CORE["p2_core<br/>노드 · 결론 · 이탈 · 점검 · 등장"]
  CORE --> META["beat_meta / beat_marker"] --> UI["motion.rpy 정보 띠·영상<br/>script.rpy 소리·컷인"]
  MIG["save_migrations.json<br/>eventMerge"] --> SAVE["save_contract._event_merge"] --> CORE
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식 |
|---|---|---|---|
| `events[].beatChain` (S) | `yeardb/core.py` | `p2_core.compile_catalog`, `format5.py` | `[{id, order, title, scene, sceneInfo?, audio?, video?, activeCastIDs, activeCastByChoice?, lines, choice?, after}]` |
| 판 5 `beats[]` (T) | `format5.py` | `content_loader`, `p2_core.beat_meta` | `{id, order, scene, sceneInfo?(열쇠), audio?, video?, activeCastIDs?, activeCastByChoice?}` |
| `eventMerge` | 이전 줄(사람 검토) | `save_contract._event_merge` | `{새 사건: [옛 사건, …]}` |
| ~~`capSlots`~~ | (PR #50 검토로 없앰) | — | 자리 목록 대신 `rules.plan`의 비트 `focus` `{mode, open}` |

### 확장할 때
- 공통 사건을 더하면 원고·장면을 넣고 `seed-scenes` → `export`. 등장 하한·점검은 `checkpoints.csv`.
- 사건 구조를 다시 바꾸면 세이브 계약 4절대로 이전 줄을 더한다. 여러 사건을 하나로 합치면 `eventMerge`.


## 화면 디자인 구조 · 화면 정리 (2026-11-27)

### 책임
맡는 것: 플레이어 화면의 색·판·버튼·글 색을 한 곳(UI 토큰)에서 정하고, 모든 화면이 기본 스타일로 그 토큰을 쓰게 한다. 개발 정보를 `config.developer` 뒤에 둔다.
맡지 않는 것: 진행 규칙·저장·콘텐츠 글(달력 제목 등 자리표시는 화면이 숨길 뿐), 초상·표정, 모바일 배치.

### 구성 요소 그래프
```mermaid
flowchart LR
  IMG["images/ui/<br/>scene-dialogue-box · scene-choice-row(-focus/-off)<br/>scene-nameplate · scene-badge"] --> TOK["UI 토큰<br/>screens.rpy init -2"]
  TOK --> STY["기본 스타일<br/>default · button · primary_button · frame · bar · slider"]
  STY --> PLAYER["플레이어 화면<br/>screens.rpy · reading_ux.rpy"]
  STY --> OLD["옛 스타일 이름<br/>p12_* · p4_* · shell_*<br/>(같은 토큰을 가리킴)"]
  TOK --> DEV["개발 화면<br/>module_review · route_catalogs · shell_screens"]
  DEVFLAG{"config.developer"} -.-> DEV
  DEVFLAG -.-> INFO["개발 정보 줄<br/>검수 옵션 · 안내 · 루아 칸 · 오류 원문"]
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식 |
|---|---|---|---|
| UI 토큰 | `screens.rpy` `init -2 python` | 모든 `.rpy` 화면·스타일 | 글 색 문자열, 판은 `Frame` |
| `ui_message(message)` | `screens.rpy` | 오류 창 | 개발 빌드는 전문, 아니면 첫 줄 |
| `calendar_title(entry)` | `screens.rpy` | 달력 카드·수첩 | 자리표시면 빈 글 |
| `player_ending_title(ending)` | `screens.rpy` | 결말 화면 | 「<히로인> · <결말 종류>」 |

### 확장할 때
- 새 화면은 `frame`·`button`·`primary_button`과 `UI_*` 글 색만 쓴다. 판 색을 직접 쓰지 않는다.
- 디자인을 바꾸려면 토큰과 `images/ui/` 그림만 바꾼다.
- 개발용 정보를 더하면 `if config.developer:` 뒤에 둔다.

## 호감 속도 구조 (F83, 2026-11-27)

게임에 호감 천장은 없다(Founder 리뷰 2026-11-27). 속도는 사건 배분 데이터로 정하고, 계산기가 설계 검사로 확인한다. 설계도: [`#affection-cap`](design-book/parts/affection-cap.md).

### 책임
맡는 것: 비트별 점수 가능 여부(계산기 자료 `capSlots` → 점수표 → 시드 → 게임 효과), 사다리 층 설계 자료(문턱·층 비트·가장 이른 날·층 사이 최소), 창 계산(`db/tools/eventsys/window.py`), 계산기 R3·R9·R10, 새얀 검수 일정 생성(`phase3-saeyan-year/qa/MBTI_BUDGET_calc.py`).
맡지 않는 것: 런타임 규칙(호감은 0~100 자르기만, F16 그대로), 세이브 형식(판 6 그대로), 새얀 51사건 원고(해금일은 시드에서 다시 짬, 원고는 그대로).

```mermaid
flowchart LR
  FIX["fixtures/prototype.events.json<br/>capSlots · ladder"] --> ST["score_table"] --> SEED["seed-scenes → 시드"] --> EXP["yeardb export"] --> GAME["p2_core (천장 없음)"]
  FIX --> SIM["simulate<br/>만난 날 · 점수 기회 · 사다리 날짜"]
  WIN["window.py"] --> BUD["budget R3 · R9 · R10"]
  SIM --> BUD
  EXP --> QA["MBTI_BUDGET_calc.py<br/>증인 20개 (창 지킴)"] --> TEST["tests/phase3 paths.LegalRun"]
```

## 지는 선택만 남은 비트 없애기 · 선택으로 정해지는 등장 (2026-11-27 플레이 점검)

Founder 플레이 점검(2026-11-27, `main` `14e8ff7`): 3월 b1~b4가 모든 히로인에게 0·−5만 남겼고(「여기서 막지는 말아라」), b6에 아무도 서 있지 않았다. 속도는 계속 배분(F83)으로 맞추되 비트를 통째로 막지 않는다. 설계도: [`#no-lose-beats`](design-book/parts/no-lose-beats.md).

### 책임
맡는 것: 점수 초점 규칙(`eventsys/rules.py` `plan`·`may_gain`·`shown`, 템플릿 정책 `scoreFocus`·`pacing.mainChances`만 데이터), 계산기 R11(보이는 비트마다 누군가 +)·R12(보이는 비트 2개 이상), 비트 건너뛰기(`showWhen`, `p2_core._settle`), 장면 `present` 역할의 해석(`yeardb` 내보내기·검사), 런타임의 선택 기반 등장(`p2_core.current_node`).
맡지 않는 것: 점수 규칙 자체(`rules.score` 그대로), 대사·선택지 문구, 세이브 판(6 그대로).

```mermaid
flowchart LR
  FIX["템플릿 정책<br/>scoreFocus · pacing.mainChances"] --> RULE["rules.plan (규칙 하나)"] --> ST["score_table"]
  RULE --> R11["budget R11 · R12<br/>보이는 비트마다 이길 길, 2개 이상(새얀 혼자 1)"]
  ST --> SEED["seed-scenes<br/>효과 · showWhen"]
  SEED -->|"showWhen"| YD2["yeardb → beats[].showWhen"] --> SKIP["p2_core._settle<br/>거짓이면 다음 비트로"]
  SC["scenes.json present<br/>@focus"] --> SEED
  SEED -->|"presentRoles · focus_from_beat_id"| YD["yeardb export·check<br/>resolve_present_roles"]
  YD -->|"못 풀면 실패<br/>(예외 파일에 이유 있으면 통과)"| PEND["pending_rule_exceptions.json<br/>present_roles_unresolved"]
  YD -->|"activeCastByChoice"| F5["story.json beats[]"] --> CN["p2_core.current_node<br/>choicesMade로 고름"] --> STAGE["화면의 등장 히로인"]
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식 |
|---|---|---|---|
| 시드 `template_beat.extra_json.presentRoles` | `scene_seed` | `yeardb` (내보낼 때 뺌) | 장면의 `present` 원문(슬롯이 아닌 역할이 있을 때만) |
| 시드 `template_beat.focus_from_beat_id` | `scene_seed`(계산기 틀 `derivedSlots.@focus.fromBeat`) | `yeardb.resolve_present_roles`, `rules._slot_pairs` | 초점을 정하는 비트 ID |
| `beats[].activeCastByChoice` (T) | `yeardb/core.py` | `p2_core.current_node` | `[{optionID, castIDs}]`: 고른 선택지 → 서 있는 히로인 |
| `present_roles_unresolved` | 사람(이유 필수) | `yeardb.check_present_roles` | `{entries: [{beatID, role, reason}]}` |
| `budget` R11·R12 | `budget.lose_only` | 계산기 시험, PR 검토 | `{status, cases, loseOnly, failures, beats}` · `{status, minimum, short}` |
| 비트 `scoreFocus`, 사건 `pacing.mainChances` | 계산기 자료(템플릿) → 시드 `extra_json` | `rules.plan` (내보내지 않음) | `'shared'`/`'rotate'`, 정수 |
| `beats[].showWhen` (S) | `scene_seed`(규칙) → `yeardb` | `p2_core._skip_to` | 조건(그 비트가 열린 히로인 중 하나라도 등장). `rotate` 비트와 `@main`에게 닫힌 공유 비트에만 |

### 확장할 때
- 새 파생 역할(예: 「b3에서 고른 사람」)은 `DERIVED_ROLES`와 해석 규칙을 함께 더한다. 화면 코드에 캐스트 ID를 쓰지 않는다.
- 비트를 막아 속도를 늦추지 않는다. 데이터에 자리 목록을 쓰지 않고 정책만 바꾼 뒤 R3·R10·R11·R12를 함께 본다. 건너뛰기 조건을 화면 코드에 따로 쓰지 않는다(내보낸 `showWhen` 하나).


## 자동 생성 파이프라인 구조 (2026-11-27)

Founder 목표: 콘텐츠를 자동으로 만들 수 있음을 보인다. 이미 있던 `agentq` 단계(packet → run → ingest → review)를 잇고 빈 곳을 채웠다. 설계도: [`#generation-pipeline`](design-book/parts/generation-pipeline.md).

### 책임
맡는 것: 페르소나 요약(`agentq/persona.py`), 규칙 어댑터(`eventsys/agent_rule.py`, 계산은 `rules.py`), 장면 패킷 v3(`packet.to_scene_packet`), 실행기·녹음 재생(`driver.py`·`runner.py`), lines-only 승인(`linesonly.py`)과 승인 job(`jobs.py`), 장면 초안(`scenegen.py`), 자동 검토(`linereview.py`), `seed-scenes`의 승인 원본 읽기.
맡지 않는 것: 점수 규칙 자체, 말투 규칙 자체, 원고 고쳐 쓰기, 게임 런타임·세이브(그대로), Ren'Py 실행.

```mermaid
flowchart LR
  PER["persona.py<br/>유형 문서 → 요약"] --> PK["packet.py v3"]
  SCN["scenes.scene_block"] --> PK
  AR["agent_rule → score_table.cell → rules.score"] --> PK
  AR --> ING
  PK --> DRV["driver.generate"] --> RUN["runner → bin/loom-agent"] --> ING["ingest<br/>output · voice · rule"] --> Q["agent.db"]
  Q --> REV["review approve"] --> LO["linesonly<br/>원본 행 → seed-scenes(준비) → 검사"] --> JOB["jobs<br/>백업 · 교체 · 한 커밋"] --> SEED["db/seed + agent-approved.jsonl"]
  SG["scenegen"] --> RUN
  SG --> SCQ["scene_candidate"] --> JOB
  LR["linereview<br/>scene_report + 모델"] --> RPT["line-review.md"]
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식 |
|---|---|---|---|
| `db/personas/type.<MBTI>.persona.md` | `persona build` | 패킷 번들, ingest 앵커 목록 | 절 복사 + `{#s<절>}`, 원본 sha256 |
| 패킷 v3 | `packet.prepare_packet` | 프롬프트 v4, ingest 사전 검사(I303: 지금 만든 패킷과 완전히 같아야) | v2 키 + `castBinding`, `sceneContext`, 선택지 `ruleDelta`·`ruleTag` |
| 녹음 `<dir>/<input_hash>/{receipt.json,events.jsonl,meta.json[,packet.json]}` | `runner.record` | `runner.replay` | 영수증 필드 일부 + 모델 글 이벤트만 |
| `docs/design/scene-fill/lines/agent-approved.jsonl` | `linesonly`(유일한 쓰는 쪽) | `scene_seed.load_overrides` | 한 줄 한 칸: 사건·비트·선택지·히로인·단계·화자·`baseTier`·`lines`·꼬리표·후보·실행·입력 해시·승인 시각 |
| `approval_job` + `<agent.db 폴더>/jobs/<id>/manifest.json` | `jobs.begin` | `jobs.recover` | 파일마다 이전·이후 sha256, 백업 경로 |
| 장면 초안 출력 v1 | 모델 | `scenegen.validate_draft` | 제목·흐름 근거·장면(창작 칸만) |
| 검토 출력 v1 | 모델 | `linereview.validate_review` | 흐름 메모 + 표시(줄 ID·축·표시·이유) |

### 확장할 때
- 새 사건: 계산기 템플릿 → `scene-gen` → 승인 → `seed-scenes`의 `MONTH`·`OWNED_PREFIXES`에 사건을 더해야 반응 줄도 같은 길로 간다.
- 다른 모델 경로는 등록부 `execution`만 바꾼다(해시가 바뀌어 다시 돈다). 실행기에 경로를 박지 않는다.
- 단계별 반응을 시드에 쓰려면 `seed-scenes`에 단계 칸 열쇠가 먼저 있어야 한다(R012 해제 조건).

## 조기 종료 예외 길(짧은 결말) 구조 · 기준 `e6e9127` (2026-11-27)

설계도: [`#prototype-finish`](design-book/parts/prototype-finish.md).

### 책임
맡는 것: 루트 히로인이 모두 떠났을 때의 엔딩 선택(짧은 결말 또는 공통 조기 종료), 짧은 결말 콘텐츠의 시드 생성, 계산기의 같은 판정(R13), 말투 보고.
맡지 않는 것: 이탈·탈락 규칙 자체(15.5 그대로), 루아·나츠 루트(없음), 공통 조기 종료 대사(그대로).

### 구성 요소 그래프

```mermaid
flowchart LR
  QJ["quick-endings.json<br/>원고"] --> QS["eventsys seed-quick-endings<br/>(quick_seed.py)"]
  QS --> SEED["시드 ending kind quick · event type ending<br/>template_beat · event_line · choice · choice_option"]
  RQ["시드 rule_quick_ending"] --> YD
  SEED --> YD["yeardb export<br/>rules.quickEnding · endings[] · 검사"]
  YD --> F5["story.json · text.ko.json"]
  F5 --> AC["p2_core._after_completion<br/>_all_departed → _quick_ending_id"]
  AC --> END["_begin_ending<br/>짧은 결말 또는 공통 조기 종료"]
  SEED --> CC["eventsys conclude.close_year"]
  RQ --> CC
  CC --> R13["budget R13"]
  SEED --> VR["voice quick-report"]
  YD -->|"규칙·짧은 결말 제거"| LUA["lua_loader (슬라이스 구조 그대로)"]
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식·판 |
|---|---|---|---|
| `rules.quickEnding` (S) | `yeardb`(시드 `rule_quick_ending`) | `p2_core`, `lua_loader`(뺌) | `{minAffection: 0..100}`. 짧은 결말 엔딩이 있으면 반드시 있음(컴파일 검사) |
| `endings[]` kind `quick` (S) | `quick_seed` → `yeardb` | `p2_core`, `screens.rpy`, 계산기 | `routeID: null`, `gameCastID`: 루트 없는 배역, 배역당 하나, 사건은 type `ending` 같은 배역 |
| 엔딩 이유 `all_departed` | `p2_core._after_completion` | `validate_state` | kind `quick`은 이 이유만 받는다 |
| `close_year(relationships, route_casts)` | `eventsys/conclude.py` | `budget` R13, 시험 | `{ending: quick|early_close, cast}` (런타임과 같은 결과 시험) |
| `run.allDeparted` | `simulate.run_between_events` | R13 INFO | `{date, event, affection, branch}` (실행은 멈추지 않음, R1~R12 수치 그대로) |

### 정본과 다시 만드는 것
정본: 원고 `docs/design/quick-ending/quick-endings.json`, 시드 `rule_quick_ending`. 다시 만드는 것: 시드의 짧은 결말 행(`seed-quick-endings`), 게임 파일(`yeardb export`), 말투 보고(`voice quick-report`).

### 확장할 때
- 루트 없는 히로인이 늘면 원고에 엔딩 하나를 더하고 `seed-quick-endings`를 돌린다. 런타임·계산기는 엔딩 행을 따라간다(코드에 캐스트 ID 없음).
- 그 히로인에게 루트가 생기면 짧은 결말 행을 지운다(내보내기 검사가 루트 배역의 짧은 결말을 막는다).

## 원고 검토 관문 구조 · 관계 원본 · 협업 검토 (2026-11-28)

Founder 결정(2026-11-27): AI 결과 → 검토 노드 → 통과하면 원고로. 생성 파이프라인(#53)의 끝을 승인 원본에서 원고로 옮겼다. 새 작업 흐름을 만들지 않고 대사 검토(`linereview`)의 사건 패킷·파서, 승인 job(`jobs`), seed-scenes 준비 사본(`linesonly.stage`), 협업 변경함을 그대로 쓴다. 설계도: [`#review-gate`](design-book/parts/review-gate.md).

### 책임
맡는 것: 관계 원본 읽기(`voice/relations.py`), 자동 검토 노드·결정·승격·되돌리기·검토 대기열(`agentq/gate.py`), 모델 경로 선택과 Claude 실행기(`runner.py`), 시험(`trial.py`), 원고 생성 줄 빌드(`scene_seed.promoted_override`), 협업 검토 화면·결정 가져오기(`collab/site.py`, `pull.py`, `tools/collab-site/app.js`).
맡지 않는 것: 점수 규칙·말투 규칙 자체(문턱 숫자는 프로필), 게임 런타임·세이브, Supabase 배포(커맨더), 등록부 기본 binding 변경.

```mermaid
flowchart LR
  REL["voice/relations.py<br/>relations.json"] --> PK["packet.py<br/>sceneContext.relation"]
  REL --> VC["contracts.speech_ctx<br/>beforeFirstMeeting"]
  REL --> RG["eventsys/ranges · voice 보고"]
  PK --> RUN["runner<br/>loom-agent(Grok) · claude -p"] --> ING["ingest"] --> Q[("agent.db")]
  Q --> GR["gate.cmd_review<br/>linereview.event_packets + candidates"]
  GR --> RUN
  GR --> GRV[("gate_review")]
  GRV --> GD["gate.record_decision<br/>CLI · collab"]
  GD --> GP["gate.cmd_promote"]
  GP --> ST["linesonly.stage(lines_dir, lines_changes)<br/>scene_seed.build(lines_dir)"]
  ST --> JOB["jobs manuscript_promote"]
  JOB --> FILES["lines/*.json · agent-approved.jsonl · db/seed"]
  GRV --> EXP["gate.queue → export"] --> SITE["collab site --review-queue"]
  SITE --> SB[("Supabase review.decision")] --> PULL["collab pull --accept-reviews"] --> GD
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식 |
|---|---|---|---|
| `db/voice/relations.json` (`miyeonsi.relations.v1`) | 사람(Founder 결정) | `relations.spec/relation_of/before_meeting_for/check` | 배역마다 관계·결정·첫 만남·`timeline[{fromMonth, baseTier, casualFrom, decisions, noteKo}]`, `futureCast`, `pendingCasts`(미정 13명: `relation`·`firstMeeting`·`timeline`이 `unknown`, 추측 없음, 생성은 RelationGap으로 멈춤), `openQuestions` |
| `gate_reading` 표 (editor_reading v3) | `gate.cmd_read` | `gate.reading_ok`(내보내기·사이트) | `{prompt_id, verdict pass\|revise\|reject\|revise_rejected_overedit, reading, revision_json(판마다 줄), revision_check pass\|warn\|fail, proposal_json{edits, findings}, provider, model, effort, run_id, input_hash, output_sha256}` |
| `docs/design/model-context/index.json` (`miyeonsi.model_context.v1`) | `db/tools/modelctx.py build` · `check` | `modelctx.load(groups)` (생성기) · `modelctx.block(groups)` (편집자 읽기·반응 생성 패킷) | 규칙 원본 29개(고치는 규칙 `editing-rules` 포함)의 경로·sha256·바이트. 드리프트면 `MODELCTX_DRIFT`로 멈춘다 |
| 관계 제안 (`relgen`, `relation_proposal.v1`) | `relgen.cmd_propose` → 제안 파일 → `relgen.apply_proposal` | `voice/relations.py` `check` (생성 배역 예외) | `{mbti, relation, relationKo, firstMeeting{tier, placeKo, monthMd}, timeline[], reason}`; 적용은 `relations.json` `status: generated`만 쓴다. 시드는 쓰지 않는다 |
| 말투 프로필 제안·적용·검토 (`voicegen`, `voice_profile_proposal.v1`, `voice_profile_review.v1`) | `voicegen.cmd_propose` → `apply_proposal`; `cmd_review`(전역 `--route`) | `voice/profile.py` `load_profile` | `type.<MBTI>.voice.json` status draft, origin generated, provenance; 숫자는 ENFP 템플릿 복사 |
| 초상 파생 (`docs/design/actor-portraits/derivation.json`) | `cwebp -q 88 -resize 816 1088` (수동 기록) | 시드 `asset_revision` (path_root game, rights private_only) | 원본·파생 sha256, 변환, 권리 근거 |
| 패킷 v3 `sceneContext.relation` | `packet.to_scene_packet` | 프롬프트 v5, 말투 검사 문맥, 검토 패킷 | `{castID, relation, relationKo, month, beforeFirstMeeting, firstMeetingEvent, baseTier, casualFrom, decisions, noteKo}`; `speechTiers` 첫째 = `baseTier` |
| 검토 패킷 | `gate.cmd_review` | 프롬프트 `manuscript_gate.v1` | 대사 검토 사건 패킷 + `gatePacketVersion: 1` + `candidates[]` |
| 검토 출력 v2 (`manuscript_gate`) | 모델 | `linereview.validate_review(kind=)` | v1 키 + `verdicts[{lineID, verdict, score, note}]`, 축 `speech` 추가 |
| 원고 생성 줄 | `gate.cmd_promote`/`cmd_revert` | `scene_seed`, `gate.verify`, 협업(잠금) | `{speaker, text(=원고 registers 판), generated{tiers, emotionTag, candidateID, runID, inputHash, approvedAt, generatedBy, reviewedBy, reviewVerdict, reviewScore, decision, decidedBy, decisionSource, decidedAt, replaced}}` |
| 자동 상태 `gate.review_state(conn, cand)` (F127) | `gate_review` 행 | `gate list`·`gate export`·`gate decide`·`gate promote`·`review verify`·협업 `gateKey` | `{status: pass\|fail\|needs_second_review, reviews, latest, missing}`. 규칙 점수 −5는 Grok·Claude 두 계열의 현재 줄 검토를 모두 보고, 나머지는 최신 검토 하나. 표 `gate_review`·`gate_decision`은 바뀌지 않음(읽을 때 계산) |
| 검토 대기열 `miyeonsi.review_queue.v1` | `gate export` | `collab site --review-queue` | 후보·지금 원고·판·규칙 점수·꼬리표·관계·자동 검토(`verdict`는 `pass`·`fail`·`needs_second_review`)·결정 |
| 협업 결정 `review.decision` | 공개 사이트 | `collab pull` → `gate.apply_collab` | `{op, scene, candidateID, gateKey, decision, lines?, note?}` |
| 실행 경로 `--route provider:model:effort` | CLI | `runner.run` | `grok` → `bin/loom-agent`, `claude` → `claude -p --tools "" --no-session-persistence --strict-mcp-config`; 영수증 같은 모양 + `host`·`cost_usd`·`usage` |

### 확장할 때
- 새 배역: `relations.json`의 `casts`에 한 줄. 없으면 패킷이 P022로 멈춘다. `voice relations --check`로 시드·프로필·원고와 대조.
- 새 검토 경로: `--route`만. 기본은 등록부 binding. −5 반응의 두 번째 경로는 `--route claude:<모델>:<노력> gate review --needs-second`로 그 후보에만 돌린다. 필요한 경로 계열은 `gate.REQUIRED_ROUTES`, 두 경로가 필요한 점수는 `gate.TWO_ROUTE_DELTA`.
- 단계 비트의 단계별 반응을 원고로 올리려면 원고에 단계 칸 자리가 먼저 있어야 한다(지금은 G021·R012).

## 사건 표 구조 · 새 히로인 한 바퀴 (2026-11-28)

Founder 지시: 파이프라인이 다루는 사건을 코드가 아닌 데이터로 두고, 13명 중 한 명으로 자동 생성 한 바퀴를 보인다. 설계도: [`#event-table-cycle`](design-book/parts/event-table-cycle.md).

### 책임
맡는 것: 사건 표 읽기(`eventsys/event_table.py`), 히로인 사건 템플릿(`model.heroine_events`), 시드 만들기의 사건 종류 분기(`scene_seed`), 히로인 사건의 호감 범위·예산(`ranges.heroine_rows`, `budget.heroine_report`), 장면 생성의 히로인 맥락(`scenegen.heroine_context`).
맡지 않는 것: 점수·말투·관계 규칙 자체, 게임 런타임·세이브 규칙(그대로), 모델 binding 변경.

```mermaid
flowchart LR
  ET["사건 표<br/>event-table.json"] --> SS["seed-scenes<br/>소유 접두사·달력·장면·원고"]
  ET --> PK["패킷 v3<br/>장면 맥락·슬롯·규칙 점수"]
  ET --> GT["원고 관문<br/>review·read·export·promote"]
  ET --> LR["line-review"]
  ET --> SG["scene-gen · approve"]
  ET --> VR["말투 장면 보고 · 관계 검사"]
  ET --> CO["협업 사이트 · collab"]
  TP["히로인 템플릿<br/>heroine.events.json"] --> SG
  TP --> ST["score-table · agent_rule"]
  TP --> RG["ranges · budget --heroines"]
  SG --> SC["장면 파일"] --> SS
  ORI["원고 파일"] --> SS
  SS --> SEED["db/seed"] --> EXP["yeardb export"] --> GAME["게임"]
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식 |
|---|---|---|---|
| 사건 표 `miyeonsi.event_table.v1` | 사람(데이터) | 위 도구 모두 | 행: `eventID`·`gameEventID`·`prefix`·`kind`·`monthKey`·`sceneFile`·`linesFile`·`ownedPrefixes`·`calendar`(`entryID`·`date`·`where`·`newEntry?`), 히로인 행은 `castID`·`castSlots`·`templateFile` 더 |
| 히로인 템플릿 `eventsys.heroine.v1` | 사람(데이터) | `model.heroine_events` | 계산기 사건과 같은 모양(`slotCandidates`는 `@main` 하나) |
| 장면 파일 | `scenes approve --write-source` | `event_table.load_scenes`(합쳐 읽음) | `scenefill.v1`, 사건마다 자기 파일 |
| 히로인 줄 입력 해시 | `ranges.heroine_digest` | 패킷 검사(I008) | 템플릿·묶음·궁합 열·관계·말투 프로필 sha256 |

### 정본과 다시 만드는 것
정본: 사건 표, 템플릿, 장면 파일, 원고 파일. 다시 만드는 것: 시드(`seed-scenes`), `score-table.json`, `stage_ranges_prototype.csv`, 게임 자료(`yeardb export`), 협업 사이트.

### 확장할 때
- 새 사건: 표 한 행 + 템플릿(또는 계산기 사건) + 장면 파일 + 원고 파일. 도구는 고치지 않는다.
- 새 히로인 사건은 말투 프로필·페르소나 요약·등록부 행(`persona build`)이 먼저 있어야 한다.
- 달력은 새 날(`newEntry`)로만 더한다(앞선 날의 칸 번호가 밀리면 세이브 위치가 바뀐다).

## 국소 수정 읽기 구조 (2026-11-28)

Founder 지시: 읽기의 수정은 초안의 국소 수정이어야 하고 모든 판에 같이 적용돼야 한다. 그 규칙은 구문 검사만으로 지키지 못하므로(한 동사가 다른 행동으로 바뀌는 것) 모델 맥락 묶음의 한 글(`editing-rules`)로 모델을 묶고, 모델이 행동을 진술하게 한다. 설계도: [`#local-edit-revisions`](design-book/parts/local-edit-revisions.md).

### 책임
맡는 것: 읽기 답 v3 파서와 국소 수정·행동 진술 검사(`gate.validate_reading` → `localedit`), 고치는 규칙 한 글(`editing-rules`)을 패킷에 싣기(`modelctx.block`), `gate_reading` 표 개정, 사이트의 새 상태 라벨, 승인 줄 거절의 시드 반영(`gate.cmd_withdraw`).
맡지 않는 것: 점수·말투·관계 규칙, 사람 결정과 승격(기존 `gate decide`·`promote`), 모델 binding.

```mermaid
flowchart LR
  R[("모델 맥락 묶음<br/>editing-rules E1~E8<br/>sha256 고정")] --> PK["패킷 modelContext<br/>(읽기 · 생성 같은 글)"]
  PK --> M["모델 (grok-4.6 xhigh)<br/>읽기 프롬프트 v3 · 생성 프롬프트 v6<br/>규칙은 가리키기만"]
  M --> V["gate.validate_reading<br/>모양 E002~E009"]
  V --> LE["localedit.judge<br/>판 빠짐 · 판마다 다름 · 한도<br/>행동 진술(sameAction) 검사"]
  LE -- 국소 수정 --> VC["_voice_check<br/>모든 판 함께"]
  LE -- 넘침 --> K["revise_rejected_overedit<br/>초안을 둠"]
  VC --> GR[("gate_reading")]
  K --> GR
  GR --> EX["gate export → 사이트"]
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식 |
|---|---|---|---|
| 읽기 답 v3 (`editor_reading`) | 모델 | `gate.validate_reading` | `{outputSchemaVersion: 3, kind, packetHash, candidateID, reading, verdict, edits}`; `edits`는 revise에서만 `{판: [{span, to, draftVerb, editedVerb, sameAction}]}`(판마다 1~3개; `draftVerb`·`editedVerb`는 span·`to`에 적힌 그대로의 동사 또는 `null`, `sameAction`은 불리언), 그 밖에는 `null` |
| 패킷 `modelContext` (읽기 패킷 v2) · `sceneContext.modelContext` (생성 패킷 v3) | `modelctx.block(('rules.editing',))` | 프롬프트 `editor_reading.v3`·`heroine_reaction.v6` | `{packHash, groups, pinned[{id, sha256}], rules{id: 글}}`; 글이 바뀌면 입력 해시가 바뀐다 |
| 검사 결과 | `localedit.judge(drafts, edits, reading, base_tier)` | `validate_reading` | `(revision {판: 줄} 또는 None, findings [{code, detail, tier?}])` |
| `gate_reading.proposal_json` | `gate.cmd_read` | 사람(CLI·보고) | `{edits, findings}` — 막힌 수정의 이유가 남는다 |

### 정본과 다시 만드는 것
정본: `docs/design/model-context/editing-rules.md`(모델이 지키는 규칙), `db/tools/agentq/localedit.py`의 한도 상수와 행동 진술 검사. 다시 만드는 것: `gate_reading` 행(`gate read`), 사이트 검토 항목(`gate export`).

### 확장할 때
- 한도를 바꾸면 `test_local_edit.Measured`가 받은 사례와 막은 사례의 측정값을 다시 보게 한다.
- 새 판(speech tier)이 생기면 `candidateLines` 키만 늘면 된다(검사는 판 이름을 모른다).
- 낱말 뜻 비교(같은 행동인지)는 이 검사 밖이다. 모델의 진술(`sameAction`)이 대신하고, 검사는 진술이 글에 묶여 있고(`draftVerb`가 span에, `editedVerb`가 `to`에 있음) 서로 맞는지만 본다. 서술어 찾기는 어미 규칙이라 해체 어간(봐·줘)은 못 본다. 사전·형태소 분석이나 두 번째 모델 판정을 더하려면 새 결정이 필요하다.
- 고치는 규칙을 바꾸려면 `editing-rules.md`를 고치고 `modelctx build`로 색인을 다시 만든다(입력 해시가 바뀌어 읽기·생성이 다시 돈다). 프롬프트에 규칙을 되풀이해 적지 않는다.

## 등록 명령 · 사전 점검 · 협업 장 규칙 구조 (2026-11-28)

Founder 지시: 새 히로인·새 사건 등록과 병합 전 점검을 사람의 기억이 아니라 도구가 하게 한다. 설계도: [`#register-verify`](design-book/parts/register-verify.md).

### 책임
맡는 것: ID 등록부 대조·할당(`register/ids.py`), 한 거래(`register/core.py`: 임시 복사본, diff, 한꺼번에 쓰기·되돌리기), 사건·히로인 등록(`register/event.py`·`heroine.py`), 파생 파일 재생성 순서(`register/regen.py`), 저장 호환 초안(`save_compat.py draft`), 사전 점검(`db/tools/verify.py`), 사건 표 일관성 점검(`event_table.check`), 협업 장 규칙(`collab/chapters.py`).
맡지 않는 것: 점수·말투·관계 규칙 자체, 모델 호출, 원격 쓰기, 장면·줄 글, 저장 호환 승인.

```mermaid
flowchart LR
  CLI["register heroine / event"] --> ID["ID 등록부 대조"]
  ID --> SC["임시 복사본"]
  SC --> W["정본 쓰기 길<br/>사건 표·템플릿·줄 껍데기·관계 원본·relgen 시드 쓰기"]
  W --> RG["파생 파일 재생성<br/>yeardb export · 모델 맥락 · 점수 표 · 호감 범위 · 말투 보고 · 페르소나"]
  RG --> CP["저장 호환 초안<br/>인벤토리 + NEEDS-APPROVAL-REFERENCE"]
  CP --> V["사전 점검 21단계"]
  V -- 통과 --> WR["바뀐 파일만 한꺼번에 쓰기"]
  V -- 실패 --> X["아무것도 쓰지 않음"]
  ET["사건 표"] --> CH["collab chapters<br/>조회표 · 드리프트"]
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식 |
|---|---|---|---|
| 등록 요청 | 사람·세션 | `register` | 인자(히로인·날짜·관계·장소·달) |
| 거래 결과 | `register` | 저장소 | 바뀐 파일 집합(추가·수정·삭제), 체크리스트(한 일·사람이 할 일·다음 칸) |
| 사전 점검 표 | `db.tools.verify` | 사람·PR 본문·`register` | 행: 단계·상태(PASS·FAIL·SKIP·HOLD)·종료 코드·초·설명, 종료 코드 0/1 |
| 저장 호환 초안 | `save_compat.py draft` | 사람(승인 근거 적기) | 인벤토리 파일 + `mapped` 이전 줄(`approvedBy` 표식) |
| 장 조회표 `collab_chapters` | `collab chapters sql`·`sync` | 변경함의 외래 키·트리거 | 행: 장(사건 ID)·비트 접두사·틀 종류·게임 사건 ID·달 |

### 정본과 다시 만드는 것
정본: 사건 표, 템플릿, 관계 원본, 시드, 저장 호환 데이터. 다시 만드는 것: 점수 표, 호감 범위, 모델 맥락 묶음, 말투 보고, 페르소나 요약, 게임 자료. `register`는 정본을 정본의 쓰기 길로만 쓰고 파생 파일은 그 도구가 다시 만든다.

### 확장할 때
- 새 점검 단계는 `verify.steps()`에 한 줄과 파서 하나다.
- 새 히로인 사건의 틀(`heroine_short` 말고)은 `register event --template`에 더하고 사건 표 종류 목록에 더한다.
- 다시 만드는 파일이 늘면 `regen.STEPS`에 (점검, 쓰기) 쌍을 더한다.

## 줄 그래프 구조 (2026-11-29)

Founder 지시: 현재 엔지니어링을 유지하고 LangGraph를 얹어, 사건이 있으면 그 사건의 대사가 한꺼번에 나오게 한다. 설계도: [`#line-graph`](design-book/parts/line-graph.md). 원칙(HQ AGENTIC_WORKFLOW_REFERENCE §2~§5·§9): 컨트롤러(그래프)가 상태와 수락을 갖고, 모델 답은 기존 파서와 검사를 통과해야 남으며, 같은 입력의 결과는 입력 해시로 다시 쓰고, 모델에는 정확한 맥락 묶음만 준다. **판단 단계(생성·읽기)는 묶지 않는다**: 처음 판은 사건 한 번 생성·읽기였으나 줄이 덜 자연스러워(Founder 확인) 히로인 × 비트마다, 후보마다 한 번으로 되돌렸다. 되돌린 판은 −5 한 문장을 더한 프롬프트(v8)가 줄이 감정을 이름으로 말하게 해서 **v5 프롬프트 그대로**로 돌아갔고, 초안 셋을 점수로 고르는 판(best of 3)은 검토가 감정을 설명하는 줄을 좋아해 줄 품질이 v5 때에 못 미쳐서 **기본 길을 v5 때의 길로 되돌렸다**(Founder 최종): 초안 하나 → 검토는 **걸러내기만**(`manuscript_gate.v3`: fail은 한 번 다시 쓰고 점수 3 이하는 사람 확인) → **읽기는 `editor_reading.v1`의 글**(`editor_reading.v7`: 판마다 고친 줄)이고 그 수정이 사이트의 제안 줄이 된다. best of N은 `--drafts N` 선택이다.

### 책임
맡는 것: 노드 순서와 호출 예산(`graph.py`, `graphnodes.py`), 한 (히로인, 비트)의 초안(기본 하나)·재시도·다시 쓰기 호출(`beatgen.py`: 장면 패킷 v3(점수 없는 선택지는 뺌), 프롬프트 v5 그대로, 초안 번호는 입력 해시에만, 정정 문단), 걸러내기와 선택(`graphnodes.select`: 검토가 fail한 줄 다시 쓰기, `--drafts N`일 때 칸마다 가장 나은 초안), 후보마다의 읽기(`gate.read_candidates`: 프롬프트 v7 = v1의 글), 현재 검토 프롬프트(v3)의 상태와 사람 확인(`gate.review_state`), 호출·시간·토큰·캐시 적중의 기록(`graphnodes.measure`, `graph.efficiency`), 실행·노드 기록(`graphdb.py`), 내보내기 필터와 `decidedBy`(`gate.py`).
맡지 않는 것: 말투·점수·꼬리표 규칙, 두 경로 검토 규칙(F127: `review_state`의 한 곳), 사람 결정, 승격·되돌리기(기존 job), 모델 binding, 본문 생성. 쓰지 않는 선택 길: 사건 한 번 생성(`batch.py`, v7)·읽기(`readbatch.py`, v4).

```mermaid
flowchart TB
  CTX["context<br/>고정 해시 · 0회"] --> GEN["generate<br/>히로인 × 비트마다 초안 하나"]
  GEN --> CHK["checks<br/>형식 · 말투 · 점수 · 꼬리표 · 0회"]
  CHK -- 형식 틀린 호출 · 길 실패 --> RET["retry_format<br/>호출마다 최대 1회 · 길 실패는 같은 입력"]
  RET --> CHK
  CHK -- 어떤 초안도 검사를 못 넘은 칸 --> REG["regen_line<br/>칸마다 1회"]
  REG --> CHK
  CHK --> REV["review<br/>사건 1회 · manuscript_gate.v3 · 걸러내기"]
  REV -- −5가 있을 때 --> SEC["review_second<br/>Claude 1회"]
  SEC --> SEL["select<br/>걸러내기 · 0회<br/>(--drafts N일 때만 고르기)"]
  REV --> SEL
  SEL -- 검토가 fail한 줄 --> REG
  SEL --> RD["read<br/>후보마다 1회 · editor_reading.v7 = v1의 글"]
  RD -- 읽기가 reject한 줄 --> REG
  RD --> EXP["export<br/>gate export · 0회"]
  EXP --> HUM(["human<br/>LangGraph 중단"])
  HUM --> PRO["promote<br/>gate promote job → seed-scenes → yeardb export → verify"]
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식 |
|---|---|---|---|
| 한 비트 패킷(장면 패킷 v3)과 답(`outputSchemaVersion` 3) | `packet.build_packet_object(scored_only)`(규칙 블록 없음, 규칙 점수가 없는 선택지는 뺌), 모델 | `output.validate_parsed` → `ingest.ingest_run` | v5 때와 같다. 정정(재시도·다시 쓰기)은 번들의 `correction`과 프롬프트 글 뒤의 한 문단이고, 초안 번호는 번들의 `draft`(프롬프트 글에는 없음)이며 둘 다 입력 해시에 묶인다 |
| 읽기 답 (`editor_reading.v7`, `outputSchemaVersion` 7; v5·v6은 5) | 모델 | `gate.validate_reading_v5(schema)` | `{outputSchemaVersion, kind, packetHash, candidateID, reading, verdict, revision}`; `revision`은 revise에서만 `{판: 전체 수정 줄}`(후보의 모든 판), 그 밖에는 `null` |
| 검토 답 (`manuscript_gate.v3`, 출력 판 2) | 모델(grok·Claude 같은 프롬프트) | `linereview.validate_review` | 축은 `mood`·`tone`·`flow`·`speech`·`natural`이고 `tone`은 점수 계급(+5·0·−5)마다 다른 기준이다 |
| 자동 상태 | `gate.review_state` | list·export·decide·promote·verify·사이트 | `pass` · `fail` · `needs_second_review` · **`needs_human`**(현재 프롬프트 점수 ≤ 3, −5는 두 경로 중 낮은 쪽) |
| 그래프 상태 | 노드 | 다음 노드, 체크포인트 | 식별자·해시·개수만(`LineState`). 패킷·줄은 상태에 두지 않고 `agent.db`에서 읽는다 |
| 칸의 걸러냄·고름 | `graphnodes.select` | 다시 쓰기, 읽기, 보고 | 기본은 검토가 fail한 줄의 목록(`reviewFailed`); `--drafts N`이면 칸마다 초안들의 상태·점수와 고른 후보(`graph_step` `select`의 `counts_json`), 남지 못한 초안은 `superseded` + `review_log` `supersede` |
| 측정 | `graphnodes.measure`(`runner.usage_of`) | 보고(`graph.efficiency`) | 노드·호출마다 `modelSeconds`·`tokens`(길이 알린 만큼, 모르면 null)·`costUsd`·`cacheHits`·재시도의 이유(`graph_step.counts_json`) |
| 실행 기록 | `graphdb` | `review verify`, 보고 | `graph_run`·`graph_step`·`graph_candidate` |

### 정본과 다시 만드는 것
정본: 사건 표, 시드, 원고, `agent.db`의 후보·검토·읽기·결정. 그래프는 어느 것도 새로 정본으로 만들지 않는다. 다시 만드는 것: 체크포인트(`graph.db`)와 `graph_*` 표는 증거이며 잃어도 대기열은 그대로다.

### 확장할 때
- 새 노드는 `graphnodes.Nodes`에 메서드 하나, `graph.build_graph`에 간선 하나, `graphdb.NODES`에 이름 하나다.
- 본문 생성(서술·선택지 글·결론)은 같은 길로 붙인다: 단위 종류를 `unit_kind`로 두고, 종류마다 한 단위 패킷·파서·후보 슬롯을 더한 뒤 같은 `checks → review → read → export`를 쓴다. 판단 단계는 묶지 않는다. 다른 종류의 후보는 `option_id`·`cast_id`를 풀어 주는 자기 마이그레이션이 필요하다.
- 호출 예산을 바꾸려면 `retry_done`·`regen_used`와 `route_after_*` 한 곳만 본다. 검토 점수 문턱은 `gate.HUMAN_CHECK_SCORE` 한 곳이다.

## 공유 모델 맥락 · 확장 생성 틀 구조 (설계 PR 0, 2026-11-30, Founder 검토 반영) · 기준 `514a1e2`

설계로 시작했고 구현 PR이 하나씩 채운다: PR 1 관계 표, **PR 2 저장 기초 + 결정적 검사**(시드 카드 표·`card_candidate`·`card promote`·카드 검사·agent DB 판 4 칸 키·계산기 `carry_in`·축별 칸 수, 모델 호출 없음), PR 3 카드 단계(`card gen`, 줄 그래프 `--cards`), **PR 4 줄 맥락 v10**(`agentq.py linegen`: 히로인 × 사건 1회, 빈칸만, 히로인 순서와 대본, `relationRead`, A/B `--unit beat`·`--stage split`). 설계서: [generation-frame](design/generation-frame/README.md). 설계도: [`#model-context`](design-book/parts/model-context.md). 원칙: 규칙의 정본은 하나(점수는 `rules.score`), 콘텐츠와 진행 상태 분리(카드는 제작 자료, 게임으로 가지 않음), ID는 의미 보존(변형은 같은 노드 안), 표시와 복원은 보상이 아님(변형 고르기는 읽기 전용).
설계로 시작했고 구현 PR이 하나씩 채운다: PR 1 관계 표, **PR 9 DB-09 닫기**(플레이 거울 표 은퇴, 마이그레이션 018·시드 판 19; 설계도 [`#frame-mirror`](design-book/parts/frame-mirror.md)), **PR 6 변형과 본문 줄을 게임까지**(원고 `variants`·`turn`, 마이그레이션 017·시드 판 18, 내보내기 접기, EV35 반응 줄, 게임의 감정 이동, `variant_for`, 세이브 판 7, DB-10, 단계 비트 여럿; 설계도 [`#frame-game`](design-book/parts/frame-game.md)), **PR 2 저장 기초 + 결정적 검사**(시드 카드 표·`card_candidate`·`card promote`·카드 검사·agent DB 판 4 칸 키·계산기 `carry_in`·축별 칸 수, 모델 호출 없음). 설계서: [generation-frame](design/generation-frame/README.md). 설계도: [`#model-context`](design-book/parts/model-context.md). 원칙: 규칙의 정본은 하나(점수는 `rules.score`), 콘텐츠와 진행 상태 분리(카드는 제작 자료, 게임으로 가지 않음), ID는 의미 보존(변형은 같은 노드 안), 표시와 복원은 보상이 아님(변형 고르기는 읽기 전용).

### 책임
맡는 것: 물려받는 맥락(`carryIn`)의 조립, 카드 계약과 카드 단계(사건 카드 → 사건 본문 계획 → 선택지 카드 → 검사 → 사람 승인 → `card promote`), 줄 맥락의 조립과 `contextHash`·`scriptHash`, 한 사건 안의 히로인 순서, 히로인 × 사건 생성 단위, 변형 키(생성 → agent DB → 사이트 → 승격 → 시드 → 내보내기 → 런타임), 관문이 같은 맥락을 읽게 하는 것, 본문 생성 단위의 나눔, 콘텐츠 열의 세이브 영향 분류(DB-10).
맡지 않는 것: 점수 규칙(그대로 `rules.score`), 말투 수준 규칙(F33~F43), 사람 결정·승격 job(그대로), 장면 계약(scene-fill v1), 모델 binding(등록부), 창작 칸의 내용.

```mermaid
flowchart TB
  SK["뼈대 · 사건 표 · 계산기"] --> EC["사건 카드 event_card.v1"]
  CI[("carryIn · 앞 사건 끝 · 닿는 결론·끝 감정 · 기억 · 관계 범위")] --> EC
  EC --> BP["사건 본문 계획 · 사건 1회<br/>서술 · 선택지 글 · 발화 계획"]
  BP --> OC["선택지 카드 option_card.v1 · leadIn"]
  RULE[("rules.score · ruleDelta")] --> OC
  OC --> CC{"카드 검사"} --> APP(["사람 승인 · 사이트"])
  APP --> CP["card promote job → 시드 event_card · option_card<br/>(내보내지 않음)"]
  CP --> CTX["context 노드 · line_context.v1 · contextHash · scriptHash"]
  F134[("F134 · relations.spec")] --> CTX
  CTX --> GA["generate · @main 히로인 × 사건"] --> GB["generate · @a · @b … (앞 줄을 대본으로)"]
  GA --> CHK["checks · 칸마다"]
  GB --> CHK
  CHK --> REV["review · manuscript_gate.v4"] --> RD["read · editor_reading.v8"]
  RD --> EXP["export → 사이트 → pull → promote"]
  EXP --> SEED["seed-scenes · event_line.variant_key"] --> YDB["yeardb export · 노드 variants"]
  YDB --> RT["p2_core.variant_for · 읽기 전용"]
```

### 입력과 출력 계약
| 계약 | 만드는 쪽 | 쓰는 쪽 | 형식·판 |
|---|---|---|---|
| 물려받는 맥락 **(결정적 부분 구현됨, PR 2)** | 결정적(앞 사건 끝 장면 `scenegen.previous_event`, 계산기 사건 입구 행 `ranges` `carry_in` ← `eventsys reach`, 사건의 기억 키, 관계 범위 → F134 이름) + 모델 요약 | 사건 카드 → 선택지 카드 → 줄 맥락 | `carryIn`: `previousEvent`, `heroines[castID]`(`previousEventID`·`previousPresent`·`conclusions`·`endEmotions`·`recall`·`relationRange{stages, relationKo}`), `summary`. 결정적 칸은 `agentq cards.deterministic(gameEventID)` 하나가 만들고 카드 검사가 같은 함수로 비교한다(C012) |
| 사건 카드 **(계약·저장 구현됨, PR 2)** | 모델(카드 단계, PR 3) → `card_candidate` → 카드 검사 → 사람 승인(`card decide`) → `card promote` | 사건 본문 계획, 선택지 카드, 줄 맥락 블록 4, 사이트 | `event_card.v1`: `eventID`·`gameEventID`·`beats[]`(`beatID`·`order`·`kind` entry·beat·ending·`choiceID`·`optionIDs`)·`sceneIDs`·`carryIn`·`progression[]`(`happens`·`handsOff`)·`purpose`·`senses[]`·`heroines[]`(`state`·`wants`·`relationByBeat`)·`speechPlan[]`(`turnID`·`beatID`·`speaker`·`gist`) + `skeletonHash`·`scenesHash`·`manuscriptHash`. 카드 해시 = `provenance`·`status`를 뺀 정규 JSON의 sha256. 시드 `event_card` |
| 사건 본문 계획 **(구현됨, PR 3)** | 모델(사건 1회, `event_body_plan.v1`) | 사건 카드 `speechPlan`, 선택지 카드 `leadIn`, 히로인 호출 | 발화 계획: 원고 본문 줄마다 고정 차례 ID(`<비트>.t20`·`.t40`…, 바뀌면 거절 K221)와 요지, 새 차례는 빈 홀수 열(`t10`·`t30`…)이고 그 자리에 선 히로인이나 서술자만. 새 서술 차례의 서술 글과 글 없는 선택지의 글(지금 사건엔 없음)은 사건 카드 출처(`provenance.narration`·`optionText`, 차례 출처 `turnSources`)에 둔다. 히로인 말 글 없음 |
| 카드 단계 실행 **(PR 3)** | `agentq.py card gen` | `card_candidate`, `agent_run`(카드 실행 행: 페르소나·말투 칸 `-`) | 사건마다 `event_card.v1` → `event_body_plan.v1` → `option_card.v1` → `card_review.v1`(걸러내기만, 걸리면 K101 보류). 답 검사 K210~K241(패킷 해시·칸·차례·히로인 목록), 입력 해시 캐시, 사건끼리 나란히. 사람 결정에서 멈춘다 |
| 카드 문 **(PR 3)** | `cards.gate` | 줄 그래프 context(`--cards`) | 승인된 사건 카드 + 선택 비트마다 그 해시에 묶인 승인 선택지 카드. 모자라면 `GRAPH_HOLD cards: …`, 있으면 카드 해시를 고정 해시에, `fit`이 ok가 아닌 선택지는 `notGenerated` |
| 선택지 카드 **(계약·검사·저장 구현됨, PR 2 · v2 F173)** | 모델(PR 3, `option_card.v2`) → 카드 검사 → 사람 승인 → `card promote` | 줄 맥락 블록 5, 검토 상황 축, 사이트 | `option_card.v2`: `gameEventID`·`beatID`·`choiceID`·`optionIDs`·`eventCardHash`·`leadIn[]`·`options[]`(`playerAct`·`fit`·`fitReason`·`heroines{castID: asks·why + 읽기 전용 ruleDelta·closedByFocus·reachableGiven·emotion·reachableEmotions}`). `emotion` = 7감정 또는 `none`(`reach.lit`: `rules.score`의 꼬리표를 그 점수를 허용하는 감정만), `reachableEmotions` = 닿는 상태마다의 값(`reach.event_reach`). 읽기 전용 칸은 `eventsys reach.option_facts`(`score_table.cell`·`rules.score`). v1 초안은 모델 칸 `feel`(검사 C005·C006). 시드 `option_card`(계약 v1·v2를 받음) |
| 관계 표 **(구현됨, PR 1)** | 시드 `stage_meaning.relation_ko`(마이그레이션 015, 시드 판 16) | `relations.spec` → 패킷·검토·읽기·사이트 | 모두 같은 5행. `spec()`이 `relationStages`(5행: `stage`·`minAffection`·`maxAffection`·`relationKo`)와 `currentRelation`(`relation_at(affection, before_meeting)`: 첫 만남 전은 0단계 「처음 보는 사이」, 점수 없으면 없음)을 더한다. 이 표 이전 패킷(생성 v3~v7·검토·읽기 v7·장면 초안)은 `without_relation_table()`로 예전 블록 그대로(입력 해시·캐시 같음). 블록 3에는 그 히로인의 관계 종류·달·단계 범위가 데이터로 함께 들어간다(PR 4) |
| `relationRead` **(생성·저장·검사 구현됨, PR 4)** | 히로인 × 사건 호출(모델) | `agent_run.relation_read` → 검토 v4·읽기 v8 패킷, 사이트 항목 | 한 줄, 사건마다 생성(고정 표 글 아님), 결정적 검사(비어 있지 않음·한 줄·점수·숫자·유형 글자 없음), 내보내지 않음 |
| 줄 맥락 **(구현됨, PR 4)** | `linegen.build_blocks`(카드는 `cards.gate`의 승인본) | generate(`agentq.py linegen`), review·read(PR 5, `gatectx`) | `line_context.v1` 블록 1~7, `contextHash`(1~5 + 프롬프트 ID, 관문 일치 조건), `scriptHash`(6, 입력 해시에 들어감, 관문은 표시만). 프롬프트 `heroine_reaction.v10`: 블록 1(계약)은 모든 호출이 같은 글이라 캐시 앞부분, 그녀의 이름은 블록 7에서 처음 나온다 |
| 한마디 **(구현됨, PR 8)** | `asidegen`(히로인 1회: 블록 1~3은 `linegen`과 같은 글, 블록 4·5 없음, 대본 자리는 고정 안내) | `agentq.py aside --cast` → 후보 → `gate review`(v4) · `gate read`(v8) · `gate.queue` | 요청 칸: `slot`(`emotion.<감정>.s<단계>` · `memory.<키>` · `stage.s<단계>.r<결과>`)·`asideKind`·붙는 때(감정 이름 · 관계 이름 · 기억의 사건과 플레이어 말 · 반응 결과)·말투 판·한 문장과 글자 한도. 출력 판 6: `cells[]`(요청 순서, `lines{tier}` · `form` · `rationale`). 후보 `unit_kind` aside, `event_id`·`beat_id` 없음 |
| 같은 맥락의 관문 **(구현됨, PR 5)** | `gatectx`(블록 1~6을 `linegen.build_blocks`로 지금 다시 만듦: 앞 히로인 초안은 대기열에서, `current_drafts`) | `gate review`(`manuscript_gate.v4`, 히로인 × 사건 1회) · `gate read`(`editor_reading.v8`, 히로인 × 사건 1회가 기본(F174) · `--unit candidate`는 한 줄 다시 읽기) · `gate.queue` 항목 | 패킷 `{contextHash, scriptHash, blocks 1~6, candidates[]}`(후보: 단위 종류·자리·변형 키·줄·`form`·`relationRead`·`replacesText`·점수·꼬리표·말투 결과). 다시 만든 `contextHash` ≠ `candidate.context_hash` → `CONTEXT_MISMATCH`(부르지 않음), 대본 해시가 다르면 표시만(`currentScriptHash`). 검토 답 판 4(축 + `situation`·`relation`), 읽기 답 판 8(`readings[]` 후보마다). 행: `gate_review`·`gate_reading`의 `context_hash`·`script_hash`, `gate_reading.read_unit` |
| 생성 답 **(구현됨, PR 4)** | 모델 | `linegen.validate_reply`(요청한 칸과 정확히 같음·말투 판·반응 형태 ID·페르소나 참조·점수 = given·`relationRead` L101) → `insert_cells`(말투 검사기·점수·꼬리표 상태, 칸 행; 단계 비트의 칸은 그 단계 하나로 검사하고 요청도 그 단계의 말단 하나) | 출력 판 5: 맨 위 `relationRead` 한 줄 + 칸(`unitKind` reaction · beat_line · entry_line · conclusion, `slot`, `variantKey`, `given`, `lines{tier}`, `emotionTag`, `form?`) |
| 변형 키 **(agent DB까지 구현됨, PR 2)** | 요청 칸(결정적) | agent DB, 사이트, 원고, 시드, 내보내기, 런타임 | `축=값\|축=값`, 등록 순서 `stage`·`given`, 기본 `''`. 등록부와 읽기·쓰기는 `db/tools/agentq/variants.py` 하나. agent DB 칸 = (`unit_kind`, `event_id`, `beat_id`, `slot_id`, `cast_id`, `variant_key`), `stage` 열은 키의 거울 |
| 반응 노드 변형 | `yeardb export` | `p2_core.variant_for` | `response[].variants: [{key, text, textKey, textVariants}]`, 세이브 분류 T |
| 감정 이동 결과 | 시드(`rules.score`) | 런타임(찾기만) | 선택지 아래 구조(S) 칸. `rules` 아래에 두지 않는다(규칙 지문이 바뀌면 추가형 이전이 안 됨) |
| 런타임 기록 | `p2_core` | 변형 고르기, 세이브 | `occurrence.track[cid].emotion`, `reaction.given` → 세이브 판 7(더하기만) |
| 카드 검사 결과 **(PR 2)** | `yeardb/cards.py`(계약) + `agentq/cards.py`(저장소) | `card_candidate.check_status`·`check_findings_json`, `yeardb check` | 찾은 것 `{code, severity fail·hold, where, message}`. C001 모양·C002 값·C003 해시 묶음·C004 `leadIn`·C005 감정 값 목록(v1 초안은 `feel`↔`ruleDelta`)·C006 초점 닫힘(v1)·C007 `fit` 보류·C008 유형 글자·점수 말·C009 차례 ID·말할 자리·C010 히로인 목록·C011 입력 낡음·C012 결정적 칸 다름 |
| `relationRead` | 히로인 × 사건 호출(모델) | `agent_run.relation_read` → 검토 v4·읽기 v8 패킷, 사이트 항목 | 한 줄, 사건마다 생성(고정 표 글 아님), 결정적 검사(비어 있지 않음·한 줄·점수·숫자·유형 글자 없음), 내보내지 않음 |
| 줄 맥락 | `graphnodes.build_context` | generate·review·read | `line_context.v1` 블록 1~7, `contextHash`(1~5 + 프롬프트 ID, 관문 일치 조건), `scriptHash`(6, 표시만) |
| 생성 답 | 모델 | `output.validate_object`(칸마다) → `ingest` | 출력 판 5: 맨 위 `relationRead` 한 줄 + 칸(`unitKind` reaction · beat_line · entry_line · conclusion, `slot`, `variantKey`, `given`, `lines{tier}`, `emotionTag`, `form?`) |
| 변형 키 **(agent DB PR 2, 원고·시드·내보내기·런타임 PR 6)** | 요청 칸(결정적) | agent DB, 사이트, 원고, 시드, 내보내기, 런타임 | `축=값\|축=값`, 등록 순서 `stage`·`given`, 기본 `''`. 등록부와 읽기·쓰기는 `db/tools/agentq/variants.py` 하나. agent DB 칸 = (`unit_kind`, `event_id`, `beat_id`, `slot_id`, `cast_id`, `variant_key`), `stage` 열은 키의 거울 |
| 반응 노드 변형 **(구현됨, PR 6)** | 원고 `variants` → `seed-scenes`(키 줄 `event_line.variant_key`) → `yeardb export`(기본 줄로 접음) | `p2_core.variant_for`·`line_view`, 대화 기록 | `year.json` `response[].variants: [{key, text, textKey}]`, 판 5 `nodes[].variants: [{key, textKey}]`(말투 판은 글 표 `text.ko.json`), 세이브 분류 T. 노드 ID는 기본 줄 하나 |
| 감정 이동 결과 **(구현됨, PR 6)** | `seed-scenes` ← `score_table.shift_rows`(`rules.score`) | 런타임 `_shifted_effects`(찾기만) | `choice_option.extra_json.emotionShift` → `options[].emotionShift: {castID: {when?, rows: [{from?, base, given, emotion?, minAffection?}]}}`. 선택지 아래 구조(S). 행 없음 = 점수·감정 그대로. `rules` 아래에 두지 않는다(규칙 지문이 바뀌면 추가형 이전이 안 됨) |
| 런타임 기록 **(구현됨, PR 6)** | `p2_core` | 변형 고르기, 세이브, 대화 기록 | `occurrence.track[cid].emotion`(켜진 감정, 없으면 칸 없음), `reaction.given`(추적 히로인마다 실제 준 점수), 대화 기록 행 `variant` → 세이브 판 7(더하기만, 판 6은 채우지 않고 7로 읽음) |
| EV35 반응 줄 **(구현됨, PR 6)** | `seed-scenes`(히로인마다 반응 항목 → `event_line.reaction_cast_id`), 표 `rule_reaction_speaker` | `yeardb export` → `reactionOf`, `rules.reactionSpeakers` → `p2_core._choose_speakers` | 선택지 × 히로인마다 반응 줄 하나(DB 고유 색인 = 런타임 검사). 반응 줄이 있을 때만 `reactionSpeakers`를 낸다 |
| DB-10 내보내기 경로 **(구현됨, PR 6)** | `db/tools/yeardb/export_paths.py` `EXPORT_PATHS` | `yeardb export-paths --check`(verify), `impact` | 콘텐츠 열마다 경로 → `FIELD_CLASSES`(S·T·D), 배우 파일, 순서만, production-only. JSON 열은 키마다. 빠진 열·미분류 경로는 D001 |
| 승격 슬롯 **(구현됨, PR 6)** | `gate.cell_key`·`manuscript_slot` | `gate promote`·`revert`·`verify` | 칸 키 (단위 종류, 사건, 비트, 자리, 배역, 변형 키). 키 있는 반응 → 기본 반응 항목의 `variants`, `beat_line` → `turn`이 같은 본문 줄(차례 순서로 끼움), 다른 단위는 아직 승격하지 않음(G021) |
| 세이브 정의 **(DB-09 닫음, PR 9)** | `save_contract.py`(판·분류·이전), `p2_core.validate_state` | 게임 불러오기·저장, `save_compat.py` | 한 곳. 제작 DB 스키마의 플레이 거울 16표·`v_casanova_eye`는 마이그레이션 018(시드 판 19)로 은퇴. SQL로 볼 일이 생기면 검증기를 따라 푸는 읽기 전용 도구를 그때 |
| 감정 고침 **(F175, 규칙 쪽 구현됨 PR 10)** | 시드 표 `emotion_override` → `eventsys/emotion_override.annotate`(계산기 사건 `emotionOverride`) → `rules.score`(다른 태그보다 먼저, none은 기본값을 막음) | 카드 사실(C012), 점수 표, `seed-scenes`의 `emotionShift` → 게임 | 쓰는 곳은 agentq 묶은 검토의 자동 반영뿐(PR 11). 점수는 바꾸지 않고, 게임은 모델을 부르지 않는다 |
| 묶은 감정 검토 **(F175, 구현됨 PR 11)** | `gatectx.review`(`manuscript_gate.v5`: 줄 판정 + 칸마다 감정 `keep`·`change`) → `emotion_review.apply`(값·허용 점수만 검사, 시드 `emotion_override` 쓰기, agent DB `emotion_correction` 기록) | `agentq emotion list·revert·redo`, 다음 카드·줄 생성(규칙이 고침을 읽음) | 칸마다 따로 부르지 않는다. redo는 한 번: 고친 비트 카드 다시(`emotion-review` 승인) → 고친 칸 줄만 → 두 번째 검토, 다르면 `founder`. 카드 검토 v3 감정 지적은 K102 메모 |
| 검토 한 번 **(F176, 구현됨 PR 12)** | `gatectx.review`(`manuscript_gate.v6`: 줄 판정 + 고친 줄 + 칸 감정) → `gate_review`(판정) · `gate_reading`(고친 줄, 원래 줄과 함께, `revision_check`) · `emotion_review.apply` | 사이트·대기열(고친 줄과 원래 줄), ⑦ Founder 승인 | v10 길에서 따로 읽기(⑥)와 −5 두 번째 검토(⑤, F127)를 없앰. `gate read`는 한 줄 다시 읽기만 |
| 낱말 고르기 규칙 **(F177)** | 모델 맥락 원본 `docs/design/model-context/word-choice.md`(그룹 `rules.wording`) → `modelctx.rule` | 카드 호출 4개(묶음에 sha256), `linegen.build_blocks` 블록 1(contextHash), `gatectx.render` 블록 1 | 프롬프트의 `{{wordChoice}}`. 편집 규칙 E6은 가리키기만 한다. 프롬프트 판: 사건 카드 v2 · 본문 계획 v2 · 선택지 카드 v3 · 카드 검토 v4 · 대사 v11 · 검토 v7(카드 계약 판과 따로 센다). `heroine_reaction.v10` 줄은 v6 검토가 계속 유효(`gatectx.gate_id_for`) |
| 감정 스위치 **(F178)** | 시드 `emotion.enabled`(마이그레이션 020, 시드 판 21) → `rules.enabled_emotions` | `rules.score`(꺼진 감정 → none), `score_table.shift_rows` → `emotionShift`, `reach` → 카드, `emotion_review.allowed`, `cardgen.emotion_definitions`, `asidegen.cells` | 지금 켬: 서운함 · 설렘. 다시 켜기: [감정 스위치 검토](design/generation-frame/emotion-switch.md) |
| 카드 검사 결과 **(PR 2)** | `yeardb/cards.py`(계약) + `agentq/cards.py`(저장소) | `card_candidate.check_status`·`check_findings_json`, `yeardb check` | 찾은 것 `{code, severity fail·hold, where, message}`. C001 모양·C002 값·C003 해시 묶음·C004 `leadIn`·C005 `feel`↔`ruleDelta`·C006 초점 닫힘·C007 `fit` 보류·C008 유형 글자·점수 말·C009 차례 ID·말할 자리·C010 히로인 목록·C011 입력 낡음·C012 결정적 칸 다름 |
| 축별 칸 수 **(PR 2)** | `eventsys count` | 규모 판단(9.3절) | `axis_cells`: 사건마다 `base`·`given`·`stage`·`stageGiven`·`total` |
| 카드 대기열 내보내기 **(PR 7)** | `collab card-export`(agent DB를 읽기 전용 URI로 연다. 판 올리기·쓰기 없음) | `collab site --card-queue`, `deploy.sh` | `miyeonsi.card_queue.v1`: `items[]` = `cardID`·`kind`·`gameEventID`·`beatID`·`cardHash`·`checkStatus`·`findings`·`reviewStatus`(대기·승인만)·`revisionOf`·`author`·`createdAt`·`card`(초안 전체). `card_candidate` 표가 없는 옛 대기열은 빈 목록 |
| 사이트 카드 블록 **(PR 7)** | `site_cards.blocks` | `site.public_data` → `data/site.json` → `app.js` | 장 `eventCard`·장면 `optionCard`. 카드 키마다 대기 초안(가장 새 것) → 없으면 승인 카드. 배열은 초안 순서 그대로라 사이트가 JSON 포인터로 칸을 가리킨다. 규칙 값·해시·출처·차례 ID·기억 키는 빼고, 검사는 코드·뜻·자리(카드 검토 K101만 글). `guard` 허용 목록(`eventCard`·`optionCard`·`cardFinding`·`carryIn`·`carryPrevious`·`carryHeroine`·`progressionStep`·`cardHeroine`·`speechTurn`·`cardOption`·`cardOptionHeroine`)과 값 모양 검사 |
| 원고 줄의 PR 6 모양 **(PR 7 표시)** | 원고 `lines/*.json`(PR 6: 본문 줄 `turn`, 반응 줄 `variants[{key, text, generated?}]`) | `common.text_rows` → `site.public_row` → `app.js` | `turn`은 줄이 아니라 줄의 칸(`turn`), 변형 글 줄은 `variantKey`·`variantKo`(F134 이름)·`speakerPath` 없음, `generated`가 있는 변형은 `locked`. guard `row`에 `turn`·`variantKey`·`variantKo` |
| 검토 항목의 칸 **(PR 7)** | `gate.queue`(더한 칸: `unitKind`·`slot`·`variantKey`·`stages`·`beforeFirstMeeting`, 열이 있으면 `relationRead`·`scriptHash`) + PR 4·5의 `currentScriptHash` | `site.cell_view` → 항목 `CELL_KEYS` | `variant_view`: 등록부(`variants.parse`)와 F134 표(`relations.relation_stages`)에서 `relationNameKo`·`variantKo`(「관계: 편한 친구 · 실제 0」)·`stage`·`given`. `scriptChanged` = 두 해시가 다 있고 다를 때. 빈 칸은 반응·없음·표시 없음 |
| 카드 op **(PR 7)** | 사이트 → Supabase `collab_changes`(`card.set`·`card.decision`, 마이그레이션 `20261130000000_card_ops.sql`, 적용 전) | `collab pull --accept-cards`(`pull.card_batch`), `collab apply-changeset`(`part: cards`) → `card_ops.apply_rows` | `card.set {scene, cardID, cardHash, path, value}`(고칠 칸 `card_ops.EDITABLE`; 선택지 카드의 규칙 칸·감정 `emotion`·`reachableEmotions`(F173)과 옛 v1 `feel`은 읽기 전용, `card_ops.read_only_reason`), `card.decision {scene, cardID, cardHash, decision approve·reject, note?}`. 카드마다 고친 판 하나(`revision_of`, `provenance.revisedBy`, 대기열 검사와 같은 검사, 보인 대기 초안 `superseded`) → 결정(같은 묶음에서 고친 카드는 고친 판에) → 승인 카드 `card promote` job. 결과 행 `CARD_STALE`·`CARD_PATH`·`CARD_MISSING`·`CARD_REFUSED`. 다른 변경과 섞인 묶음은 거절 |

### 정본과 다시 만드는 것
정본: 사건 표·시드·원고(그대로), 시드 카드 표 `event_card`·`option_card`(마이그레이션 016, 시드 판 17, 내보내지 않음, 쓰는 길은 `card promote` 하나, `yeardb check`가 다시 검사), 관계 표 `stage_meaning`(새 열), `agent.db`의 후보·카드 초안·검토·읽기·결정. 다시 만드는 것: `stages.csv`의 `relation_ko` 열(시드에서, EV37: `python3 -m db.tools.voice relations --stages-csv`, 어긋나면 `relations --check` 실패), `year.json`·판 5 파일(내보내기), 모델 맥락 색인(`modelctx build`), 체크포인트·`graph_*`(증거).

### 확장할 때
- **새 변형 축**(예: 기억): 축 등록부에 한 줄(순서는 뒤에), 그 축을 선언할 칸의 규칙(어디서만), 런타임이 그 값을 읽는 기록 하나. 키 글·저장 열·사이트·승격·내보내기는 그대로 따라온다. 규모는 계산기 `count`의 축별 칸 수로 먼저 본다.
- **새 히로인**: 관계 표는 같다. 페르소나 요약(`persona build`)과 관계 원본 한 행이 필요하다. 생성 호출은 그 히로인이 서는 사건 수만큼 는다.
- **새 사건**: 뼈대 → `carryIn` → 사건 카드 → 사건 본문 계획 → 선택지 카드 → 승인 뒤에야 줄 생성이 돈다. 앞 사건이 바뀌면 `carryIn`이 바뀌어 뒤 사건 카드가 낡았다고(`stale`) 표시된다. 카드가 바뀌면 그 사건의 `contextHash`가 바뀌어 옛 캐시는 쓰이지 않는다.
- **새 본문 단위**: `unit_kind` 값 하나 + 단위 패킷·파서·슬롯. 같은 `checks → review → read → export`를 쓴다.
- **새 카드 계약 판**(계약 상수 `EVENT_CARD` · `OPTION_CARD`의 새 값; 프롬프트 판과 따로 센다): `yeardb/cards.py`의 계약 상수와 검사 하나, 시드 표의 `contract` CHECK(마이그레이션), `card_candidate.contract` CHECK. 옛 판 행은 그대로 읽히고 다시 만들 때 새 판이 된다.
