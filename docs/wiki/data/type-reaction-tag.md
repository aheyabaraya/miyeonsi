# 유형 반응표

MBTI 유형 × 반응 종류 → 감정 꼬리표(와 점수 예)의 기계 표.

- 코드 이름: `type_reaction_tag` (G2)
- 정본 위치: 유형 문서 7.1~7.3 표. 기계 표 [type_reaction_tags.json](../../research/mbti/registry/type_reaction_tags.json)은 그 표에서 만든다
- 결정: F15·F20, 정본 지도 G2
- 쓰지 않는 말: `type_emotion_map`, `type_emotion_profile`

## 설명
반응 종류는 극 8개(`pole:E`…`pole:P`), 유지(`keep`), 기대 장면 유지(`keep_high_stakes`), 시작 호감 0 첫 비트(`first_meet_zero`), 관계 품질 −5·+5(`quality_neg`·`quality_pos`), 편들기(`favors_other`)다. 지금 16유형 352행. 고칠 때는 유형 문서를 고치고 `docs/research/mbti/tools/export_reaction_tags.py`로 다시 만든다.

## 관련
- [감정 꼬리표](../rules/emotion-tag.md)
- [유형 문서](../terms/type-document.md)
