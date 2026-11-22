있음

# RunState

호감, 날짜, 선택, 엔딩을 바꾸는 쪽은 RunState뿐이다. [[메인 룸]]과 [[질문 하나]]는 이 상태를 읽고 선택 id를 보낼 뿐이다.

[[점수 +5 0 -5]]를 반영하는 일도, [[메인 룸 복귀]]로 모드를 되돌리는 일도 여기서 한다.

엔딩을 고르는 규칙은 껍데기가 새로 만들지 않는다. [[10월 경계와 엔딩]]에 잠긴 분류를 연간 쪽이 그대로 쓴다. 질문 하나의 점수도 여기서만 더한다.

Founder decisions for this pull request, recorded 2026-11-21. These notes do not change `docs/DECISIONS.md`.

Play length stays inside the existing 51 Saeyan year events. One episode is one question with three answers. The list length lives in data. The initial list has 51 rows. A later edit can remove or insert rows without an engine change.

October stays the locked candidate gate, and the ending stays approved-narrow-B. Those two are the next two pull requests, in this order: October, then the ending judgment. They are not this pull request.

For the later ending pull request, a Ninegi bond change will be a score on the chosen answer, limited to the bond amounts `p2_core` already allows: -10, -5, 0, 5, and 10. That field is not implemented in this pull request.
