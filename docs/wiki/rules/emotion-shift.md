# 감정 이동

켜진 감정이 같은 사건의 뒤 선택 점수를 한 칸 옮기는 규칙(규칙 ③). 계산기와 게임이 같은 결과를 낸다.

- 코드 이름: `rules.score`(정본), `score_table.shift_rows`(표 만들기), `choice_option.extra_json.emotionShift` → `options[].emotionShift`(내보낸 표), `p2_core._shifted_effects`(찾기), `occurrence.track[cid].emotion`, `reaction.given`
- 정본 위치: [설계서 7절](../../design/generation-frame/README.md), 감정 표 `db/seed/emotion.jsonl`
- 결정: F17, F149, F150, EV28
- 쓰지 않는 말: 감정 보정, 감정 점수

## 설명
삐짐·실망·상처는 +5를 0으로, 질투는 0을 −5로, 설렘·감동은 −5를 0으로 옮긴다. 상처는 다음 선택 한 번만 간다. 감정은 사건이 시작될 때 없다. 계산기는 처음부터 이렇게 셌고, 게임은 생성 틀 PR 6(2026-11-30)부터 같다. 게임은 규칙을 다시 구현하지 않는다: 시드가 선택지 × 히로인마다 「들어온 감정 × 기본 점수 → 실제 준 점수 · 나가는 감정」 행을 `rules.score`로 만들어 내보내고, 게임은 선택 직전 상태로 행을 찾는다. 행이 없으면 점수와 감정이 그대로다. 질투처럼 선택 직전 호감에 기대는 결과는 `minAffection` 행으로 나뉜다. 이 표는 선택지 아래 구조 칸이라 `rules`의 규칙 지문을 바꾸지 않는다.

예: 7월 b3에서 새얀에게 설렘이 켜진 채 b5 선택지 b(기본 −5)를 고르면 실제로 0을 준다. 그 칸의 `given=0` 변형 줄이 있으면 그 줄이 나온다.

## 관련
- [변형 키](../terms/variant-key.md)
- [감정 꼬리표](emotion-tag.md)
- [사건 기록](event-record.md)
