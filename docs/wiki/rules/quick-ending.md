# 짧은 결말

루트 히로인이 모두 떠났을 때, 남은 히로인 중 호감 80 이상인 사람과 맺는 짧은 엔딩. 공통 조기 종료의 예외 길.

- 코드 이름: 엔딩 종류 `quick`, 규칙 `rules.quickEnding.minAffection`, 런타임 `p2_core._quick_ending_id`
- 정본 위치: 시드 `ending`(kind `quick`)·`rule_quick_ending`, 대사 원고 [quick-endings.json](../../design/quick-ending/quick-endings.json), 설계도 [#prototype-finish](../../design-book/parts/prototype-finish.md)
- 결정: Founder 2026-11-27(조기 종료 예외 길), RC12(그 자리에서 마무리)
- 쓰지 않는 말: 히로인 루트(루아·나츠에게는 루트가 없다), 해피 엔딩(이 결말은 짧은 결말이다)

## 설명
루트가 있는 히로인(지금은 새얀)이 모두 이탈(`dropped`)하거나 점검에서 탈락(`cut`)하면, 그 사건이 끝나는 자리에서 한 해를 마친다(RC12). 그때 루트가 없는 히로인 중 만났고(`introduced`) 떠나지 않았고 호감이 80 이상인 사람이 있으면 공통 조기 종료 대신 그 히로인의 짧은 결말로 간다. 80 미만이면 지금처럼 공통 조기 종료다. 판정은 떠나는 순간 한 번만 한다.

같은 호감이면 엔딩 표 순서(시드 `ending.sort_order`)가 앞인 사람: 루아 → 나츠.

짧은 결말 사건은 도입 → 결정 비트 2개 → 마무리다. 선택은 반응 대사만 바꾸고 점수는 없다. 엔딩 화면 제목은 「<히로인> · 짧은 결말」.

예: 7/19 7월 사건에서 새얀이 두 번째 나쁨으로 떠날 때 루아 85·나츠 60이면 「루아 · 짧은 결말」. 루아 70·나츠 60이면 공통 조기 종료.

## 관련
- [점검과 이탈](checkpoint-dropout.md)
- [사건 결론](event-outcome.md)
- [세이브 이전](save-migration.md)
