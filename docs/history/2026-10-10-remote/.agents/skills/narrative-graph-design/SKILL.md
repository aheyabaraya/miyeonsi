---
name: narrative-graph-design
description: Design or review whole-game progression, calendar boundaries, character routes, and event node contracts for branching narrative games. Use for story-flow architecture and reachability work, not engine scene-tree layout or dialogue prose alone.
---

# 서사 진행 그래프 설계

게임의 시작부터 종료까지 합법적인 경로와 상태 소유를 설명할 수 있는 설계를 만든다. 특정 엔진·캐릭터 수·수치 규칙을 이 스킬의 기본값으로 추가하지 않는다.

## 입력

- 프로젝트 맥락과 최신 결정 기록: 대상 범위, 제작 단계, 규칙 승인 상태.
- 기존 진행·달력·루트·사건 자료와 데이터 사전. 없으면 새 제안임을 표시한다.
- 원본 근거, 알려진 조건·효과, 저장·회상·종료 정책.

## 작업 순서

1. 요청 범위를 전체 게임, 달력, 루트, 개별 사건 중 어디에 두는지 명시한다. 전체 구조를 요구받았으면 한 장면의 상세 대사로 대체하지 않는다.
2. 각 계층의 노드와 전이를 분리한다. 상위 진행이 사건을 호출하고 사건은 완료 결과와 복귀 위치를 반환하게 한다. 화면 하나를 진행 상태 하나와 강제로 일치시키지 않는다.
3. 각 상태에 진입 조건, 허용 행동, 읽는 상태, 변경 담당, 정상 종료·취소·실패·로드 경로, 저장 가능한 안정 지점을 적는다. 결정이 없는 칸에는 미정 결정 ID를 연결한다.
4. 안정된 `eventID`, `nodeID`, `routeID`, `boundaryID`를 부여한다. 이름·표시 문구가 바뀌어도 ID는 보존하며, 기존 ID 변경은 호환성 변경으로 다룬다.
5. 조건과 효과를 중앙 규칙 ID로 연결한다. 후보 조회와 선택 확정을 구별하고 확정 시 조건을 다시 검사한다. 효과 적용, 커서 이동, 처리 기록의 확정 경계를 표시한다.
6. 달력의 필수 사건과 주요 판정 경계에 선후관계·충돌·건너뛰기 정책을 둔다. 경계가 사건 직후라면 다음 자유 활동 전에 처리한다. 모든 판정을 하루 종료로 임의 이동하지 않는다.
7. 각 루트에 진입, 관계 이정표, 공통 줄기와의 연결, 최종 사건, 가능한 종료를 등록한다. 공통 실행 규칙은 공유하고 인물별 콘텐츠 상태는 분리한다.
8. 구조 검사와 조건부 도달성 검토를 따로 수행한다. 연결선이 존재하는 것만으로 시간·자원·플래그를 모두 만족하는 실제 경로가 있다고 결론 내리지 않는다.

## 출력 계약

작업 범위에 맞는 그래프와 다음 세 표를 만든다. 이미 같은 정보를 가진 파일이 있으면 그 파일을 갱신한다.

| 표 | 필요한 필드 |
|---|---|
| 상태·사건 계약 | ID, 계층, 목적, 진입 조건, 읽는 상태, 변경 담당, 완료·복귀, 저장 경계, 미정 결정 |
| 전이 | fromID, trigger/choiceID, conditionRuleID, effectRuleIDs, toID/returnPoint, 경계 우선순위 |
| 완성도 | ID, 구조 상태, 집필 상태, 자산 상태, 검수 상태, 근거·검증 기록 |

구조 상태와 대본 완성 상태를 별도 열로 둔다. 저장된 노드의 변경·삭제가 있으면 영향 목록을 저장 호환성 작업에 전달한다.

### 짧은 출력 예시

다음은 형식 예시이며 어떤 프로젝트의 확정 규칙도 아니다.

```text
eventID: sample.club-meeting
entry: sample.club-meeting.offer
precondition: rules.club-meeting.available
effectsOwner: CommandProcessor
completion: sample.club-meeting.done
returnPoint: caller.calendar
saveBoundary: 선택 대기 직전 또는 효과·커서 확정 직후
status: proposed; dialogue=unwritten; assets=unassigned

offer --choice.listen / rules.listen-result--> response
response --continue--> done
done --completed--> caller.calendar
```

`rules.listen-result`의 조건·수치·활동 비용은 해당 규칙표에 한 번 정의한다. 별도 화면에 같은 계산식을 복사하지 않는다. 종료 노드가 남은 활동을 임의 소진하거나 다른 루트를 확정하지 않게 한다.

## 검토 체크리스트

- 중복·누락 ID, 존재하지 않는 대상, 출구 없는 사건, 진행 없는 순환을 구분해 보고한다. 의도한 반복은 종료 조건과 반복 정책이 있어야 한다.
- 조건부 분기에 겹침·빈틈·조건을 모두 잃었을 때의 경로가 있는지 확인한다.
- 새 게임, 정상 진행, 자격 미달, 취소, 로드, 최종 종료, 회상의 진입·복귀를 추적한다.
- 대표 경로마다 초기 상태, 선택 순서, 경계, 예상 종료를 적는다. 시간·자원이 부족한 경우는 실패 경로로 남긴다.
- 원본 캐릭터를 여러 배역에 연결해도 진행 상태가 전파되지 않는지 확인한다.
- 설계 검토 결과, 실행으로 확인한 결과, 아직 가정인 부분을 분리한다.

## 사용 예

“현재 문서를 바탕으로 전체 사건 연결표를 만들어줘. 아직 정하지 않은 날짜는 경계 ID로 표현하고, 루트별 진입·종료와 저장 위치를 보여줘.”

“이 사건은 선택 조건을 모두 잃으면 멈춰. 기존 규칙을 바꾸지 말고 빠진 복귀 경로와 영향을 받는 노드만 제안해줘.”
