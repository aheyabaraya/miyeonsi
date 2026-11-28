# 원고 검토 관문

생성된 반응 초안이 원고(작가 원본)에 들어가기 전에 거치는 자동 검토와 사람 결정. 통과한 초안만 원고의 그 자리에 올라간다(승격).

- 코드 이름: `agentq.py gate review|list|decide|promote|revert|export`, 표 `gate_review`·`gate_decision`(agent.db), 원고 줄의 `generated` 블록
- 정본 위치: 원고 `docs/design/scene-fill/lines/*.json`, 관계 원본 [db/voice/relations.json](../../../db/voice/relations.json), 코드 [db/tools/agentq/gate.py](../../../db/tools/agentq/gate.py)
- 결정: Founder 2026-11-27(원고 검토 관문, 협업 도구 연결, 관계 미리 정하기), DB-03(한 행에 쓰는 쪽 하나), DB-06(job 되돌리기), F39·F41·F42·F43(말투 수준)
- 쓰지 않는 말: 「승인 원본이 최종」(이제 원고가 최종)

## 설명
자동 검토 노드는 대사 검토(`line-review`)와 같은 기준(장면 분위기·사건 흐름, 규칙 점수·감정 꼬리표에 맞는 어조, 관계와 단계에 맞는 말투)으로 후보마다 통과/실패와 1~5점을 낸다. 자동 상태는 모델 통과 + 말투 검사기 fail 아님 + 꼬리표 ok. 판정이 갈리기 쉬운 규칙 점수 −5 반응은 Grok 경로와 Claude 경로가 모두 통과해야 자동 통과다(F127). 한 경로만 있으면 상태가 `needs_second_review`이고 통과 결정·승격이 막히며, 빠진 경로는 `gate review --needs-second`(전역 `--route`로 경로 지정)로 그 후보에만 돌린다. 사람은 CLI나 협업 사이트에서 통과·거절·고쳐서 통과를 고른다. 승격은 DB-06 job으로 원고·승인 원본·시드를 함께 바꾸고, 중단되면 되돌린다. 원고의 생성 줄은 `gate promote`/`gate revert`만 쓴다.

## 관련
- [반응 초안 대기열](agent-queue.md)
- [협업 변경함](collab-change-store.md)
- [설계도 장](../../design-book/parts/review-gate.md)
