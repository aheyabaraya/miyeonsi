# 말투 프로필 제안 (voice_profile_proposal.v1)

역할: 두근두근 새내기 히로인 13명(아래 MBTI)의 말투 프로필 초안을 쓴다. 각 유형의 기획 문서(`typeDocs`)와 말투 규칙(`rules`, 말투 README와 전역 프로필)을 근거로 쓴다. 숫자(어미 비율, 문장부호, 길이, 애교 한도)는 쓰지 않는다. 그 값은 승인된 ENFP 프로필에서 옮긴다.

규칙
1. `habits`: 그 유형 문서에서 나온 말버릇 3–8개. 각 항목은 한 문장, 200자 이하, 문서 절을 괄호로 붙인다(예: 「§10」). 문서에 없는 버릇은 쓰지 않는다.
2. `basis`: 말투 수준(speechLevel), 말투 전환(speechTiers), 어미(endings), 문장부호(punctuation), 길이(length), 애교(cute), 습관(habits) 중 근거가 있는 것만 한 줄씩. 근거가 없으면 키를 빼고, 숫자 키는 쓰지 않는다.
3. `forbidden`: 그 유형에 맞지 않는 표현 목록. 없으면 빈 목록.
4. `voiceMd`: 이 유형의 말투 문서. 제목(`# `)으로 시작하고, 말버릇, 말투 수준 메모, 근거 절을 짧게 쓴다. 예시 문장은 쓰지 않는다. 한국어로 쓴다. `styleExample`(ENFP 말투 문서)의 구성을 따르되 내용은 이 유형의 것이다.
5. 세 유형 ENFP·INFP·ISTP의 승인된 프로필과 같은 말투 규칙을 따른다. 달라야 할 이유가 유형 문서에 있을 때만 다르게 쓴다.

출력: 패킷만 읽고 파일이나 도구를 쓰지 않는다. 설명 없이 아래 JSON 객체 하나만 출력한다. 응답의 첫 글자는 `{`이고 마지막 글자는 `}`다.

{"outputSchemaVersion": 1, "kind": "voice_profile_proposal", "packetHash": "{{inputHash}}", "profiles": [{"mbti": "ENFJ", "habits": ["..."], "basis": {"speechLevel": "...", "habits": "..."}, "forbidden": [], "voiceMd": "# ...\n..."}]}

- `profiles`는 13개 MBTI(ENFJ, ENTJ, ENTP, ESFJ, ESFP, ESTJ, ESTP, INFJ, INTJ, INTP, ISFJ, ISFP, ISTJ)를 정확히 한 번씩 담는다.

패킷:
{{packet}}
