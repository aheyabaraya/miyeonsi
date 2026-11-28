# 줄 그래프

사건 하나를 주면 그 사건의 모든 비트 · 모든 선택지 · 나오는 모든 히로인의 반응 대사 후보가 한 번의 실행으로 나오게 묶는 LangGraph 그래프.

- 코드 이름: `db/tools/agentq/graph.py`(진입), `graphnodes.py`(노드), `batch.py`(한 히로인·한 사건 생성), `readbatch.py`(한 사건 읽기), `graphdb.py`(`graph_run`·`graph_step`)
- 정본 위치: [설계도 장 line-graph](../../design-book/parts/line-graph.md), [기능명세 FS-LGR](../../specs/FUNCTIONAL_SPEC.md), [아키텍처](../../ARCHITECTURE.md), [DB 아키텍처 3-3c](../../DB_ARCHITECTURE.md)
- 결정: Founder 2026-11-29(현재를 유지하며 LangGraph를 얹고 사건에 맞게 대사를 한꺼번에), F127(−5는 두 경로)
- 쓰지 않는 말: 파이프라인 자동 승인(그래프는 사람 결정을 기다리고 대신하지 않는다)

## 설명
노드는 기존 검사를 부르기만 한다: 생성 → 검사(형식·말투·점수·꼬리표) → 검토 → (−5가 있을 때만 Claude 두 번째 경로) → 읽기 → 내보내기 → 사람(중단) → 승격. 모델 호출은 히로인마다 사건당 1회(생성), 사건당 1회(검토), 사건당 1회(읽기)이고 −5가 있으면 Claude 1회가 더해진다. 형식이 틀린 비트는 최대 1회 다시 받고, 읽기·검사가 막은 줄은 줄마다 한 번만 다시 쓴다. 같은 입력은 입력 해시 캐시라 다시 돌려도 호출이 없다.

예: 모아(`cast.16`) 첫 만남 사건은 비트 2개 × 선택지 3개 = 6줄이고 호출은 4회(생성 1·검토 1·Claude 1·읽기 1)다.

## 관련
- [원고 검토 관문](../data/review-gate.md)
- [감정 꼬리표](emotion-tag.md)
