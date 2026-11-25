# 함정

교차 주의 상황의 관계 품질 선택지에서, 그 유형에게 예상과 반대로 나오도록 유형별로 미리 정한 값.

- 코드 이름: `type_trap`
- 정본 위치: [04 감정과 함정 2절](../../research/mbti/04-emotions-and-traps.md), 유형별 행은 각 [유형 문서 7.5절](../../research/mbti/types/README.md), 기계 표 [type_traps.json](../../research/mbti/registry/type_traps.json)
- 결정: F23(EV40·EV41·J7), T2·T3·T6
- 쓰지 않는 말: 예측 어려운 점수, 맞바꿈

## 설명
함정 비트의 선택지 3개는 관계 품질 선택지이고, 선택지마다 "하는 일"(`intent_id`)이 있다. 비트의 상황 태그 × 하는 일 × 히로인 MBTI에 함정 행이 있으면 작가 기본값 대신 그 값(−5/0/+5)을 받는다. 함정을 적용한 뒤에도 등장 히로인마다 +5 선택지가 하나 이상 있어야 한다(이길 길). 함정 전날 밤 나인기가 한 줄로 귀띔하고, 한 번 걸리면 카사노바의 눈 수첩에 남는다. 유형별 함정은 0~4개다.

예: ENFP, `after_crowd_peak`에서 "조용한 곳에서 곁에 있어 준다"는 기본값 0 대신 +5.

## 관련
- [상황 태그](../data/situation-tag.md)
- [감정 꼬리표](emotion-tag.md)
