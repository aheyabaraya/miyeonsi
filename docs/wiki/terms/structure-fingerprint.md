# 구조 지문

세이브가 지금 게임과 같은 진행 구조에서 만들어졌는지 보는 해시. 세이브는 이것만 비교한다.

- 코드 이름: `structureFingerprint`
- 정본 위치: `renpy/phase3-year-runtime/game/save_contract.py` `FIELD_CLASSES`(S 줄)
- 결정: 변경 관리 R5, RC1
- 쓰지 않는 말: 계약 지문(`contractFingerprint`, 옛 방식), 버전 번호

## 설명
콘텐츠의 모든 칸을 구조(S)·표시(T)·설명(D)으로 나누고, S 칸만 모아 해시한다. 사건·노드·선택 ID, 연결, 조건, 효과, 규칙, 배역 ID와 배역 MBTI가 S다. 대사 한 글자, 히로인 이름, 그림, 멤버, 버전 숫자는 S가 아니라서 바꿔도 세이브가 그대로 열린다. 분류되지 않은 새 칸이 생기면 게임 컴파일이 실패하므로 칸을 더하는 사람이 반드시 고른다.

예: 새얀 대사 오타를 고친 빌드 → 구조 지문 같음 → 세이브 그대로.

## 관련
- [문장 지문](text-fingerprint.md)
- [세이브 이전](../rules/save-migration.md)
