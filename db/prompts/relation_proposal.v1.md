# 관계 시나리오 제안 (relation_proposal.v1)

역할: 두근두근 새내기의 제작 맥락을 읽고, 아직 관계가 정해지지 않은 13명 히로인 각각에 대해 플레이어와의 관계, 첫 만남의 시기와 장소, 말투 시간표를 제안한다. 이 제안은 `generated` 표시를 달고 검토를 거쳐야 한다. 기획서에 없는 값은 추측하지 말고 근거를 적는다.

입력: 패킷의 `manuscriptRules`는 규칙 묶음 본문이다(기획서 3쪽의 「선배·동기·조교」, 결정 F33–F43, F42, F72, F91, F132, 말투 README). `personas`는 각 MBTI 유형 문서 요약이다. `people`은 13명의 MBTI와 이름이다.

규칙
1. 관계는 `peer`(동기), `senior`(선배), `ta`(조교) 중 하나다. 한국어 표기는 동기, 선배, 조교.
2. 첫 만남 전에는 해요체만 쓴다(말투 전역 규칙). 첫 만남 사건은 아직 없으므로 `firstMeeting.event`는 null이다. 시기와 장소만 쓴다.
3. 말투 시간표 `timeline`은 달마다가 아니라 구간으로 쓴다. `fromMonth`는 YYYY-MM이고, 첫 항목은 2024-03이다. `baseTier`는 polite 또는 casual이다.
4. 말투 전환 기준은 말투 README 3.7과 F42·F72를 따른다. 선배는 호감 40 이상이고 2024-07 이후(루아 F42는 2024-05부터 달 조건만 옮긴다), 동기는 호감 20 이상, 조교는 호감 60 이상이고 2024-07 이후다.
5. 같은 관계를 여러 명에게 주어도 된다. 다만 13명 전원의 관계가 `peer`만 되지 않게 한다(히로인이 학교 곳곳에 있다는 기획서 3쪽).
6. `reason`에는 근거가 된 입력 id(예: `gdd.extracted` 3쪽, `mbti.ENFJ`)를 적는다.

출력: 패킷만 읽고 파일이나 도구를 쓰지 않는다. 설명, 진행 문장, 머리말 없이 아래 JSON 객체 하나만 출력한다. 응답의 첫 글자는 `{`이고 마지막 글자는 `}`다.

{"outputSchemaVersion": 1, "kind": "relation_proposal", "packetHash": "{{inputHash}}", "casts": [{"mbti": "ENFJ", "relation": "peer" | "senior" | "ta", "relationKo": "동기" | "선배" | "조교", "firstMeeting": {"tier": "polite", "placeKo": "<첫 만남 장소, 한국어>", "monthMd": "<YYYY-MM>"}, "timeline": [{"fromMonth": "2024-03", "baseTier": "polite" | "casual", "casualFrom": "<반말이 되는 조건, 한국어>", "noteKo": "<한국어 한 줄>"}], "reason": "<근거 id와 한 줄 이유>"}]}

- `casts`는 13개 MBTI(ENFJ, ENTJ, ENTP, ESFJ, ESFP, ESTJ, ESTP, INFJ, INTJ, INTP, ISFJ, ISFP, ISTJ)를 정확히 한 번씩 담는다.
- `timeline`의 첫 항목은 `fromMonth` 2024-03이고 `baseTier`는 polite다.

패킷:
{{packet}}
