# 열림 조건

어떤 사건이 열리는지 정하는 조건.

- 코드 이름: `open_condition`, `event.open_condition_id`, `event_open_alt`
- 정본 위치: 설계 [README 4절](../../design/event-system/README.md), [db-shapes 2절](../../design/event-system/db-shapes.md)
- 결정: F16
- 쓰지 않는 말: 가용 조건, 진입 조건

## 설명
공통 사건은 날짜로 열린다. 사다리 사건은 만남 + 호감 문턱 + 앞 층 끝 + 이탈·탈락 아님으로 열린다. 기억이 켜져 있으면 더 일찍 열리는 길(기억 열쇠)이 있다. 끝 감정이 삐짐이면 화해 사건이 열린다. 조건은 지금 처리기의 조건 종류(`flag`, `affectionAtLeast`, `completedEvent`, `all/any/not`)로 쓴다.

예: 루아 사다리 2층 = 만남 ∧ 탈락·이탈 아님 ∧ 1층 끝 ∧ 호감 40 이상.

## 관련
- [사건 결론](event-outcome.md)
- [사다리 사건](ladder.md)
