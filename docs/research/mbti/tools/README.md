# 성격 연구 도구

유형 문서에서 기계 표를 만들고 검사한다. 저장소 루트에서 실행한다.

```bash
python3 -I docs/research/mbti/tools/export_type_traps.py docs/research/mbti
python3 -I docs/research/mbti/tools/export_reaction_tags.py docs/research/mbti
python3 -I docs/research/mbti/tools/check_tags.py docs/research/mbti/types/[EI]*.md
python3 -I docs/research/mbti/tools/check_traps.py docs/research/mbti/types/[EI]*.md
```

- `export_type_traps.py`: 유형 문서 7.5 → `registry/type_traps.json`
- `export_reaction_tags.py`: 유형 문서 7.1~7.3 → `registry/type_reaction_tags.json`
- `check_tags.py`: 7절 표의 꼬리표가 허용 점수 안인지
- `check_traps.py`: 7.5 함정 행의 `intent_id`가 등록부에 있고 태그와 맞는지, 함정 값이 기본값과 다른지

나무위키 원문 겹침 검사는 원문이 저장소 밖에 있어서 여기 두지 않는다.
