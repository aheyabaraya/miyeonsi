# 상황 태그

함정 판정에만 쓰는, 비트에 붙는 상황 표시. 상황 태그마다 그 비트 선택지가 "하는 일" 3개가 있다.

- 코드 이름: `situation_tag`, `option_intent`
- 정본 위치: [situation_tags.json](../../research/mbti/registry/situation_tags.json) (사람용 [등록부](../../research/mbti/registry/situation-tags.md))
- 결정: F23, J7
- 쓰지 않는 말: 함정 태그

## 설명
지금 상황 태그 21개, 하는 일 63개다. 하는 일 ID는 `<상황 태그>.<동사>` 모양이다(예: `after_crowd_peak.quiet_company`). 태그나 하는 일을 더하면 JSON을 먼저 고치고 `registryVersion`을 올린다.

## 관련
- [함정](../rules/trap.md)
