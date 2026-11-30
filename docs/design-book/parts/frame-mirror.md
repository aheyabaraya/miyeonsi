# 세이브 정의는 한 곳 · DB-09 닫기 (생성 틀 PR 9)

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#frame-mirror
설계서: [docs/design/generation-frame/README.md](docs/design/generation-frame/README.md) 12절 「DB-09 플레이 거울 표 × 세이브 판 6」, 17절(PR 순서 9)
결정: F145, F153 · 앞 장: [frame-game](frame-game.md) · [db](db.md)

## 한눈에

손으로 맞추던 **플레이 거울 표 16개와 뷰 하나를 은퇴**시켰다(마이그레이션 018, 시드 판 18 → 19). 세이브의 정의는 이제 런타임 세이브 계약 한 곳이다. 게임·세이브·내보내기 바이트는 그대로다.

```mermaid
flowchart LR
  subgraph 전["전 (두 정의)"]
    SC1["save_contract.py<br/>p2_core.validate_state<br/>세이브 판 7"]
    MIR[("schema.sql Part B<br/>거울 16표 + v_casanova_eye<br/>세이브 판 4 모양")]
    SC1 -. "손으로 맞춤 · 어긋남" .- MIR
  end
  subgraph 후["후 (한 정의)"]
    SC2["save_contract.py<br/>p2_core.validate_state<br/>세이브 판 7"]
    INS["save inspect (필요할 때)<br/>검증기를 따라 세이브를 풀어 읽기만"]
    SC2 -. "나중에" .-> INS
  end
  전 -->|"마이그레이션 018<br/>시드 판 19"| 후
```

## 왜

| 사실 | 근거 |
|---|---|
| 아무것도 쓰거나 읽지 않았다 | 게임은 SQLite를 열지 않는다. 도구·시험·런타임 코드에 그 표를 부르는 SQL이나 이름이 없다(시험이 코드 전체를 훑어 확인) |
| 시드 파일이 없었다 | 시드에서 다시 만드는 `content.db`에 빈 표로만 있었다 |
| 세이브와 어긋났다 | 세이브 판 4 모양. 판 6의 사건 기록, 판 7의 켜진 감정·`given`이 없다. 풀어 넣는 변환기도 없었다 |
| 카사노바의 눈 | 뷰 `v_casanova_eye` 대신 게임이 `p2_core.casanova_eye`로 계산한다 |

버린 안: 거울을 판 7 모양으로 다시 쓰고 변환기·왕복 시험을 둔다(가장 크고 쓰는 곳이 없음).

## 확인한 것

- `db/tests/test_retire_play_mirror.py` 4건: 마이그레이션 018 단위(거울 표 시드 파일이 있으면 거절), 실제 시드 내리기·올리기(행 같음, 보고 `check: passed`·`outputChange: false`, 내보내기 해시가 지금 게임 파일과 같음), 스키마에 거울 표·뷰가 없음, 코드에서 그 이름을 부르는 곳 없음.
- `yeardb check`(바이트 일치), `migrate --check`(판 19), `yeardb export-paths --check`(DB-10, 열 수 그대로 457).

## 알아야 할 것

- 플레이어에게 보이는 변화 없음. 세이브 영향 없음(게임 파일 바이트 같음).
- 세이브를 SQL로 보는 도구는 지금 없다. 필요하면 `save inspect`(읽기 전용, 검증기를 따라 풀기)를 그때 만든다.
- 문서의 옛 기록(설계도 `db` 장의 그림, `docs/history/**`)은 지우지 않고 「은퇴」 표시만 달았다.

## 이번에 바뀐 점

새 장. [db](db.md) 장의 「플레이 쪽 표」에 은퇴 표시.

## 검토할 것

없음.

## 문서

- [DB 아키텍처 2절](docs/DB_ARCHITECTURE.md)
- [런타임 세이브 계약](docs/design/runtime-save-contract/README.md)
- [세이브 정의 위키](docs/wiki/rules/save-definition.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md)
