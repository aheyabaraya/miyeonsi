# 말투 검사

에이전트가 낸 히로인 대사가 그 배역 MBTI의 말투 프로필에 맞는지 규칙으로 판정하는 제작 도구.

- 코드 이름: `db/tools/voice/` — `check_line`, `check_variants`, `check_batch`, `profile_fingerprint` (제작 3단계 구현)
- 프로필: `db/voice/profiles/` (공통·ENFP·INFP·ISTP·플레이어, 초안)
- 실행: `python3 -m db.tools.voice scene-report` → [검사 결과](../../design/voice/reports/scene-fill-draft.md)
- 정본 위치: [말투 설계 README 4·6·12절](../../design/voice/README.md)
- 결정: F7 · F11 · F14 · F22 · V1
- 쓰지 않는 말: 말투 점검(「점검」은 5·7월 호감 점검 뜻으로만)

## 설명
순서: 입력 확인 → 이름 토큰 → 인용 가리기 → 문장 분리 → 종결어미 → 높임 수준 → 문장부호·이모티콘 → 길이 → 호칭 → 금지 표현 → 판정. 프로필은 공통 → 유형 → 배역 → 호감 단계 → 감정 꼬리표 순으로 덮어쓴다. 결과는 통과·경고·실패와 사유 코드다. 실패는 대기 테이블에서 탈락, 경고와 통과는 사람 검토로 간다. 애교 꾸밈은 금지 자리(해요체, 호감 80 미만, 화남·경계심·실망, 말 속 ㅠㅠ, 한 줄 2개 이상)만 본다. 규칙 통과가 「그 히로인다움」의 보증은 아니다.

예: 반말이어야 할 줄에 「싶어요」 → `HON_LEVEL_MISMATCH`, 실패. 같은 줄이 해요체·반말 수준 둘 다에서 보이는데 변형이 하나뿐이면 → `VARIANT_MISSING`, 실패.

문턱은 모두 「넘으면」이다(`warn: 3` = 4개부터 경고). ingest는 따로 지정하지 않으면 이 검사기를 쓴다(형식 → 말투 → 점수).

## 관련
- [말투 수준](../terms/speech-level.md)
- [한마디](../terms/aside.md)
