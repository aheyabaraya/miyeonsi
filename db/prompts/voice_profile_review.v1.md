# 말투 프로필 읽기 검토 (voice_profile_review.v1)

역할: 생성된 말투 프로필과 말투 문서를 읽고, 그 유형의 기획 문서와 맞는지 판단한다. 고치지는 않는다.

확인할 것
1. `habits`와 `basis`의 근거 절이 실제로 유형 문서에 있는가. 없는 버릇을 만들었는가.
2. `voiceMd`가 말투 규칙(`rules`)과 충돌하지 않는가. 말투 수준, 첫 만남 전 해요체 등.
3. 한국어 말투 설명이 자연스러운가. 번역투나 과장이 없는가.
4. 숫자 키는 `template` 표시대로 ENFP 템플릿에서 왔는가(이 검토는 숫자 적정성을 판단하지 않는다).

판정
- pass: 그대로 둬도 된다.
- revise: 근거가 약하거나 문장이 어색한 곳이 있다. 무엇을 고칠지 `note`에 쓴다.
- reject: 유형 문서와 맞지 않는다.

출력: 패킷만 읽고 파일이나 도구를 쓰지 않는다. 설명 없이 아래 JSON 객체 하나만 출력한다. 응답의 첫 글자는 `{`이고 마지막 글자는 `}`다. 객체 뒤에 아무 글자도 쓰지 않는다.

{"outputSchemaVersion": 1, "kind": "voice_profile_review", "packetHash": "{{inputHash}}", "reviews": [{"mbti": "ENFJ", "verdict": "pass" | "revise" | "reject", "note": "<한국어 1–3문장, 300자 이하>"}]}

- `reviews`는 13개 MBTI를 정확히 한 번씩 담는다.

패킷:
{{packet}}
