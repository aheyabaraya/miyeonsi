# 등장한 히로인의 호감 변화

한 사건에 등장한 히로인은 모두 같은 선택지로 호감이 바뀐다. 등장하지 않은 히로인은 바뀌지 않는다.

- 코드 이름: `activeCastIDs`(등장), `effectTargets`(효과 대상), 검사 `Cross-cast authored binding`(`game/p2_core.py`)
- 정본 위치: `db/seed/event_cast_binding.jsonl`(role `active`, `effect_target`), `db/seed/effect.jsonl`
- 결정: F9, F16, Founder 승인 2026-11-25(같이 있는 히로인에게도 기획서 15쪽 규칙 적용, 확장)
- 쓰지 않는 말: 손님 점수, 교차 점수, 끼어든 사람 점수

## 설명
기획서 14~15쪽은 권유받은 히로인 한 명의 호감만 다룬다(호수 = E +5 / I −5, 도서관 = I +5 / E −5). 이 게임은 같은 자리에 있는 히로인에게도 같은 규칙을 적용한다. 이것은 기획서 확장이다.
효과 대상은 「사건 주인 + 등장한 히로인」 안에서만 정할 수 있다. 무대에 없는 히로인을 적으면 콘텐츠를 읽을 때 거부한다.
예: 3/8 「신발이 나온 하늘」에서 도서관을 고르면 새얀(ENFP, E) −5, 루아(INFP, I) +5.
루트가 없는 히로인(지금 루아)은 호감이 80을 넘어도 10월 고백 후보에 나오지 않는다.

## 관련
- [설계도 루아 등장 장](../../design-book/parts/ref-cast.md)
- [설계도 #scoring 한 선택의 점수](../../design-book/index.html#scoring)
- [루아 등장 계획](../../plans/2026-11-25-ref-cast-lua-guest.md)
