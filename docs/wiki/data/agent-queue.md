# 반응 초안 대기열

히로인 에이전트가 낸 반응 초안을 검사하고 사람이 승인할 때까지 두는 곳.

- 코드 이름: `agent.db`(표 `agent_run`, `candidate`, `review_log`), 도구 `db/tools/agentq.py`
- 정본 위치: git 밖 `/Users/yuminseog/loom_hq/.work/miyeonsi-agent/agent.db`, 표 모양 [db/agent_schema.sql](../../../db/agent_schema.sql)
- 결정: F3, G1~G4, F15·F16(감정 꼬리표 하나), F20(말투 변형)
- 쓰지 않는 말: 후보(혼자 쓰지 않는다 — 「반응 초안」)

## 설명
같은 입력(장면 패킷 + 페르소나·말투·프롬프트 판 + 모델)이면 에이전트를 다시 부르지 않는다. 들어온 출력은 형식 → 말투 → 점수 규칙 순으로 검사한다. 승인 점수는 언제나 규칙 점수이고, 에이전트 점수는 표시만 한다. 승인된 반응만 출처(실행 ID, 입력 해시)와 함께 시드로 간다.

## 관련
- [시드](seed.md)
- [설계](../../../db/INGEST_DESIGN.md)
