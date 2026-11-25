# 등장

사건 도입에서 한 번 정해지는, 그 사건에 나오는 히로인.

- 코드 이름: `present`, `event_presence_rule`(`max_present`, `min_affection`, `rank_by`), `event_slot_candidate`
- 정본 위치: [README 4.2](../../design/event-system/README.md), [db-shapes 5.3](../../design/event-system/db-shapes.md)
- 결정: EV2, F18
- 쓰지 않는 말: —

## 설명
자격(만남, 탈락·이탈 아님, 등장 하한)을 넘은 등장 후보를 순위(사다리 진행, 호감)대로 세워 최대 5명이 나온다. 등장 하한은 5월 20, 7월 40, 10월 75다. 루트가 정해진 뒤에는 루트 히로인 + 2명이다. 사건 도중에는 바뀌지 않는다. 한 선택에 말로 반응하는 히로인은 최대 2명이고 나머지는 표정만 바뀐다(F19).

## 관련
- [열림 조건](open-condition.md)
- [점검과 이탈](checkpoint-dropout.md)
