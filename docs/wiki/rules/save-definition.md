# 세이브 정의

세이브(회차 상태 RunState)의 모양과 규칙이 적힌 곳은 하나다: 런타임 세이브 계약.

- 코드 이름: `save_contract.SAVE_SCHEMA_VERSION`(지금 7), `save_contract.FIELD_CLASSES`, `p2_core.validate_state`, `save_contract.prepare_load`
- 정본 위치: [save_contract.py](../../../renpy/phase3-year-runtime/game/save_contract.py), [런타임 세이브 계약 설계](../../design/runtime-save-contract/README.md)
- 결정: F145, F153(DB-09 닫기), R5, C9
- 쓰지 않는 말: 세이브 거울, 플레이 쪽 표(은퇴함)

## 설명
세이브는 Ren'Py 세이브 안의 dict이고, 그 모양은 `validate_state`가 칸마다 검사한다. 예전에는 제작 DB 스키마에 같은 모양을 적은 「플레이 거울」 16표가 있었지만 아무것도 읽거나 쓰지 않았고 세이브 판 4에 멈춰 있어서, 생성 틀 PR 9(2026-11-30, 마이그레이션 018, 시드 판 19)가 뺐다. 세이브에 칸을 더하면 계약(판·검사·이전)만 고친다. 세이브를 SQL로 볼 일이 생기면 검증기를 따라 풀어 쓰는 읽기 전용 도구를 그때 만든다.

예: 판 7은 사건 기록에 켜진 감정(`track[cid].emotion`)과 실제 준 점수(`reaction.given`)를 더했다. 고친 곳은 `save_contract.py`와 `p2_core.py`뿐이다.

## 관련
- [세이브 옮기기](save-migration.md)
- [구조 지문](../terms/structure-fingerprint.md)
- [사건 기록](event-record.md)
