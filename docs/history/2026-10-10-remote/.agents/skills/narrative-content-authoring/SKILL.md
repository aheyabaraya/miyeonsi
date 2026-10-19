---
name: narrative-content-authoring
description: Author or revise branching dialogue, choices, conditions, effects, text keys, and asset requests as reviewable game content data. Use when writing executable narrative contracts or adapting character IP; exclude runtime engine implementation.
---

# 분기 콘텐츠 데이터 집필

원본 인물의 개성과 사건의 감정 변화가 조건·효과·다음 노드까지 연결되는 콘텐츠를 만든다. 기존 스키마가 있으면 그대로 사용하고, 새 필드는 필요와 호환 영향을 설명한다.

## 입력

- 사건 계약: 목적, 진입·종료, 기간·비용·반복 정책, 연결 노드.
- 인물 원본과 게임 배역 설정, 화자·텍스트·자산 ID 규칙.
- 플레이어와 인물이 그 시점에 아는 사실, 이전 선택, 승인된 규칙표.
- 집필 범위·분량·표현 수위·언어·검수 기준. 누락은 임시 집필 조건으로 명시한다.

## 작업 순서

1. 사건의 시작 감정과 끝 감정, 플레이어가 얻는 정보·관계 변화·다음 약속을 정리한다. 아직 승인되지 않은 사실은 제안으로 표시한다.
2. 원본 인물과 게임 안의 배역을 구별한다. 원본의 이름·성격·외형 등 확인된 설정은 참조하고, 게임용 역할·의상·말투 변형은 별도 레코드에 쓴다. 미확인 나이·배경을 원본 사실로 채우지 않는다.
3. 대사보다 먼저 선택·조건·효과·다음 노드 표를 작성한다. 표시 조건과 선택 가능한 조건을 구별하고, 선택 직전 재검사할 조건을 표시한다.
4. 조건은 승인된 읽기 전용 연산으로, 효과는 허용 목록과 규칙 ID로 표현한다. 임의 코드 문자열, 엔진 함수명, 범용 상태 경로 대입으로 우회하지 않는다.
5. 대사·선택 문구를 안정된 textKey에 연결하고 화자 ID·표정·음성 요구를 붙인다. 번역문이나 배열 순서로 노드를 식별하지 않는다.
6. 인물별 목표·말투·이전 선택의 반응을 검수한다. 공통 사건 틀은 재사용하되 이름만 바꾼 대사를 개별 루트 완성으로 계산하지 않는다.
7. 자산 요구에는 논리 ID, 필요한 장면, 제작 상태, 출처·권리 확인 상태를 넣는다. 원본 참고 이미지·음악을 배포 자산으로 자동 편입하지 않는다.
8. 구조·내용·자산·승인 상태를 분리해 기록하고, 실제 배포 콘텐츠 목록에는 해당 단계의 승인 조건을 만족한 항목만 포함한다.

## 출력 계약

사건 계약, 선택 결과표, 노드·텍스트 데이터, 새 규칙/미정 목록, 자산 요구를 만든다. 한 곳에 이미 있는 규칙을 대사 파일에 다시 정의하지 않는다.

| 구분 | 최소 정보 |
|---|---|
| 사건 | eventID, entryNodeID, bindings, entryCondition, costRuleID, repeatPolicy, returnPoint |
| 노드 | nodeID, kind, speakerCastID, textKey, presentationAssetIDs, nextNodeID 또는 choices |
| 선택 | choiceID, textKey, visibleWhen, enabledWhen, resultRuleID, nextNodeID |
| 텍스트 | textKey, locale, text, source/proposal, revision, reviewStatus |
| 자산 요청 | assetID, type, sceneIDs, creator/source, permittedUse, rightsStatus, replacementStatus |

`bindings`는 재사용 사건의 대상 배역을 묶는다. 진행 상태는 원본 인물 ID가 아니라 실제 배역 ID를 대상으로 한다. 효과 ID 자체를 모든 회차의 중복 방지 키로 쓰지 않는다. 중복 방지는 회차·사건 발생·결정 토큰과 함께 처리한다.

### 짧은 데이터 예시

기존 스키마가 없는 경우 검토용으로 사용할 수 있는 형식이다. 실행 가능한 게임 데이터라는 뜻은 아니다.

```json
{
  "eventID": "sample.library",
  "bindings": {"targetCastID": "sample.cast-a"},
  "entryNodeID": "sample.library.offer",
  "reviewStatus": "draft",
  "nodes": [
    {"nodeID": "sample.library.offer", "kind": "choice", "choices": [
      {"choiceID": "sample.library.listen", "textKey": "sample.library.listen.label",
       "resultRuleID": "sample.rules.listen", "nextNodeID": "sample.library.response"}
    ]},
    {"nodeID": "sample.library.response", "kind": "dialogue",
     "speakerCastID": "sample.cast-a", "textKey": "sample.library.response.text",
     "nextNodeID": "sample.library.done"},
    {"nodeID": "sample.library.done", "kind": "event_end"}
  ]
}
```

이 예시에는 rules·text·cast의 실제 정의가 포함되지 않았다. 참조를 채우기 전에는 완성 데이터나 테스트 통과로 분류하지 않는다. 수치 변경은 `sample.rules.listen`에서 정의하며 본문이나 연출에서 재적용하지 않는다.

## 검토 체크리스트

- 모든 노드·선택·화자·규칙·텍스트·자산 참조가 존재하고 ID 의미가 중복되지 않는가?
- 모든 선택 결과에 반응과 복귀가 있고, 거절·중립 선택도 시간 소비 규칙이 명시됐는가?
- 인물이 아직 모르는 사실이나 보지 못한 사건을 기억하지 않는가? 공통·루트·회상 경로의 스포일러 범위가 맞는가?
- 첫 진입과 재진입이 구분되고, 회상·다시 읽기가 성장 보상을 만들지 않는가?
- 대사 변경 시 번역·음성·자막·분기 검수의 재작업 대상을 표시했는가?
- 원본 사실, 각색 제안, 임시 자리표시자, 배포 승인 상태가 구별되는가?

## 사용 예

“이 루트 계약의 도서관 사건을 대사와 분기 데이터로 채워줘. 이미 정한 결과 규칙은 유지하고, 새 인물 설정은 제안으로 분리해줘.”
