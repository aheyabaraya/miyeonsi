# 감정 꼬리표

히로인의 반응 대사 한 줄에 붙는 감정 하나(또는 없음).

- 코드 이름: `emotion_tag`, 켜진 감정 `emo.*`, 끝 감정 `endemo.*`
- 정본 위치: [04 감정과 함정 1절](../../research/mbti/04-emotions-and-traps.md), 유형별 값은 [유형 문서 7절](../../research/mbti/types/README.md), 기계 표 [type_reaction_tags.json](../../research/mbti/registry/type_reaction_tags.json)
- 결정: F15·F16·F17·F20·E1
- 쓰지 않는 말: 감정 상태, 감정 플래그, 태그(감정 뜻으로)

## 설명
감정은 오래 남는 상태가 아니라 반응 한 줄의 꼬리표다. 꼬리표마다 허용 점수가 있어서(예: 설렘은 +5에만) 검사기가 어긋남을 잡는다. 꼬리표가 붙으면 그 감정이 같은 사건 안에서 켜지고, 그 히로인의 뒤 선택 점수를 한 칸 옮긴다. 서운함은 다음 선택 한 번만 옮긴다. 당황·화남은 표정과 말투만 바꾸는 표시 전용이다. 사건이 끝나면 꺼지고 결론에 남는다.

예: ENFP는 E 선택에 +5 `flutter`. 그 뒤 같은 사건에서 S 선택(−5)은 0으로 옮겨진다.

## 관련
- [함정](trap.md)
- [유형 문서](../terms/type-document.md)
- [유형 반응표](../data/type-reaction-tag.md)
