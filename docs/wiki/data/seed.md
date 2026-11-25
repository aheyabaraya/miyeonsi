# 시드

게임 콘텐츠의 정본. git에 있는 표별 JSONL 파일이다.

- 코드 이름: `db/seed/*.jsonl`, 판 `seed_meta.seed_format_version`(지금 12)
- 정본 위치: [db/seed](../../../db/seed), 표 모양 [db/schema.sql](../../../db/schema.sql)
- 결정: F2, M3, K1
- 쓰지 않는 말: 시드 DB(시드는 파일이고, DB는 시드에서 만든다)

## 설명
`yeardb.py build`가 시드에서 `content.db`를 만들어 FK·CHECK를 검사하고, `yeardb.py check`가 게임 파일(`year.json`, actor JSON)을 만들어 지금 파일과 바이트로 비교한다. `content.db`는 커밋하지 않는다. 표 모양은 마이그레이션(`db/tools/migrate.py`)으로만 바꾼다. 예: 사건 하나에 비트를 더하면 `template_beat.jsonl`에 행이 하나 생긴다.

## 관련
- [반응 초안 대기열](agent-queue.md)
- [자산](assets.md)
- [DB 아키텍처](../../DB_ARCHITECTURE.md)
