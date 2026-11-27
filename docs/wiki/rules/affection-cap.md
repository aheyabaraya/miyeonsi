# 호감 상한

히로인 호감이 너무 일찍 80에 닿지 않게 하는 시간 기준.

- 코드 이름: `rules.affectionCap`, `affection_cap.upper_bound`, `metOn`
- 정본 위치: `renpy/phase3-year-runtime/game/affection_cap.py`, 시드 `rule_affection_cap`, [세이브 계약 22절](../../design/runtime-save-contract/README.md)
- 결정: F83(EV10 대체)
- 쓰지 않는 말: 등장 횟수 상한

## 설명
히로인 호감은 처음 만난 날(그 히로인의 `introduced`가 켜진 날)로부터 6개월이 지나야 75를 넘을 수 있다. 늦어도 2024-09-20에는 풀린다. 막혀 있는 동안 받은 점수도 사건 결론에는 그대로 센다. 이미 75를 넘은 값은 낮추지 않는다. 밤 요약에서 막힌 히로인 아래 「지금은 시간이 더 필요해 보인다」가 보인다.

예: 3월 8일에 만난 새얀은 9월 8일부터, 3월 29일에 만난 나츠는 9월 20일부터 75를 넘을 수 있다.

## 관련
- [사건 결론](event-outcome.md)
- [점검과 이탈](checkpoint-dropout.md)
