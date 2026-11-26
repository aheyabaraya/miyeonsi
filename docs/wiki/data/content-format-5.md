# 판 5 콘텐츠 형식

게임이 읽는 콘텐츠 파일 두 개: 대사 없는 구조 파일과 글 표.

- 코드 이름: `story.json`(`format: 5`), `text.ko.json`(`format: 1`), 개발판 메모 `story.notes.json`; 쓰기 `db/tools/yeardb/format5.py`, 읽기 `game/content_loader.py`
- 정본 위치: 설계 18절(18.8). 만드는 곳은 제작 DB 내보내기 하나(`python3 db/tools/yeardb.py export`)
- 결정: RC20~RC23, J6
- 쓰지 않는 말: 번들(옛 `annual-bundle.json`), 이중 대사

## 설명
구조 파일은 사건을 펼친 노드 그래프로 담는다(비트마다 선택 가능). 모든 글은 `…Key`로만 가리키고, 글 표가 열쇠마다 기준 문장·그 문장의 말투 수준·나머지 수준 변형을 갖는다. 대화 열쇠는 시드의 `text_key`다. 사건의 장면 정보 띠(`sceneInfo`)의 날씨·시각·장소도 글 표에 있다. 개발 채널의 집필 메모는 `story.notes.json`에 따로 있고 게임은 읽지 않는다. 출시 채널은 메모를 쓰지 않는다.

게임 본편은 2026-11-26부터 판 5 파일을 읽는다(같은 결과 시험 통과 뒤). 내보내기 한 번이 `year.json`, actor JSON, 연간 번들, 판 5 파일을 함께 만든다. `year.json`은 개발용 루아 슬라이스와 모듈 검토가 계속 읽는다. ID와 규칙 값이 같아서 세이브는 자동으로 옮겨진다.

배역에는 관계(`relation`)와 말투 수준 규칙(`speechTiers`)이 있다. 값은 말투 프로필에서 오고 말투 검사기와 같다([말투 수준 기록](../rules/speech-level-state.md)).

## 관련
- [문장 지문](../terms/text-fingerprint.md)
- [세이브 이전](../rules/save-migration.md)
