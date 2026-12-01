# F134 관계 표 (생성 틀 PR 1)

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#relation-table
설계서: [docs/design/generation-frame/README.md](docs/design/generation-frame/README.md) 4절(관계 표)·17절(PR 순서 1)
결정: F134, F151 · 앞 장: [model-context](model-context.md)

## 한눈에

호감 단계마다 붙는 **관계 이름 5행**을 시드에 넣고, 패킷·검토·읽기·사이트가 읽을 **한 함수**(`relations.spec()`)가 그 표를 준다. 모든 히로인에게 같은 5행이고 선배·조교 문장은 없다. 게임 파일(`year.json`·`text.ko.json`·`story.json`·연간 묶음)과 세이브는 바뀌지 않는다. 지금 돌아가는 생성(v5)·읽기(v7) 패킷도 한 바이트도 바뀌지 않는다. 표를 실제로 모델에 넣는 것은 PR 4(줄 맥락 v10)다.

| 단계 | 호감 | 관계 이름 |
|---|---|---|
| 0 | 0–19 | 처음 보는 사이 |
| 20 | 20–39 | 얼굴과 이름을 아는 사이 |
| 40 | 40–59 | 편한 친구 |
| 60 | 60–79 | 호감 있는 친구 |
| 80 | 80–100 | 썸 |

```mermaid
flowchart LR
  MIG["마이그레이션 015<br/>시드 판 15 → 16"] --> SEED[("시드 stage_meaning.jsonl<br/>relation_ko 5행 · 정본")]
  SEED --> DB[("콘텐츠 SQLite<br/>NOT NULL · 빈 글 CHECK")]
  DB --> EXP["yeardb export<br/>stage_meaning은 내보내지 않음<br/>→ 게임 파일 바이트 같음"]
  SEED --> SPEC["relations.spec()<br/>relationStages · currentRelation"]
  SEED -->|"relations --stages-csv"| CSV["stages.csv 대장<br/>relation_ko 열 (EV37)"]
  CSV -.->|"relations --check<br/>다르면 실패"| SEED
  SPEC --> NEXT["PR 4 줄 맥락 블록 3 · PR 5 검토 v4·읽기 v8 · PR 7 사이트"]
  SPEC -->|"without_relation_table"| OLD["지금 패킷 v5·v7 · 검토 · 장면 초안<br/>관계 블록 그대로 (입력 해시 같음)"]
```

## `spec()`이 주는 것

```mermaid
flowchart TB
  IN["spec(cast, month, before_meeting, affection=None)"] --> KEEP["그대로: relation(peer·senior·ta) · relationKo(동기·선배·조교)<br/>baseTier · casualFrom · decisions (말투 F33~F43)"]
  IN --> ST["relationStages: 5행 (모두 같음)"]
  IN --> Q{"첫 만남 전?"}
  Q -- "예" --> R0["currentRelation = 처음 보는 사이<br/>점수와 상관없이 (F151)"]
  Q -- "아니오 · 점수 있음" --> RS["currentRelation = 점수 이하 가장 높은 단계의 이름"]
  Q -- "아니오 · 점수 없음" --> RN["currentRelation = 없음<br/>(비트의 단계로 고른다)"]
```

- **관계 종류는 데이터만**: 선배·조교는 지금 있던 `relation` 값으로만 드러난다. 고정 문장·`relation_consideration` 표는 없다. 이 사건에서 그녀의 자리는 PR 4의 히로인 × 사건 호출이 `relationRead`로 생성한다(F151 두 번째 고침).
- **말투와 따로**: 「40 편한 친구」는 관계의 느낌이다. `baseTier`·반말 시작 시점은 관계 시간표와 말투 프로필이 그대로 정한다.
- **지금 패킷은 그대로**: `packet.relation_spec`(v3~v7 생성), `gate.candidate_item`(검토·읽기 v7), `scenegen.heroine_context`(장면 초안)는 `without_relation_table()`로 새 두 칸을 뺀 예전 블록을 넣는다. 그래서 줄 그래프 캐시도 그대로 맞는다.

## 확인한 것

| 무엇 | 결과 |
|---|---|
| `python3 db/tools/migrate.py` (실제 시드) | `MIGRATED 15 -> 16 steps=015`, 보고서 `check: passed`, `outputChange: false`(게임 파일 22개 해시가 저장소 파일과 같음) |
| 내리기 → 올리기 시험 | 판 15로 되돌린 시드에서 다시 올리면 지금 시드와 같은 표, 실패 주입 시 판 15 바이트로 되돌아감 |
| 생성 패킷 v5 132개 · 관계 블록 1,312개 | 바꾸기 전후 해시 같음 |
| 모델 맥락 색인 | 고정한 원본이 바뀌지 않아 다시 만들지 않음(`modelctx check` OK, `packHash` 같음) |
| 말투 보고 | `scene-report`·`quick-report`가 새로 돌린 결과와 바이트 같음 |

## 알아야 할 것

- **플레이어에게 보이는 변화 없음.** 게임 파일·세이브 무관(내보내지 않는 표). 협업 사이트·생성 줄도 아직 바뀌지 않는다.
- **시드 판 16.** 판 15 시드는 `migrate.py`가 올린다. 다음 마이그레이션(카드 표)은 016(16 → 17).
- **`currentRelation`은 이 PR의 해석이다.** 설계서는 `relationStages`만 적었다. F151(첫 만남 전은 점수와 상관없이 「처음 보는 사이」)을 한 함수 안에 두려고 같은 표에서 고르는 칸을 더했다. 점수 없이 첫 만남 뒤면 비어 있다.
- **이름의 정본은 시드다.** 이름을 바꾸려면 새 마이그레이션 또는 시드 쓰기로 고치고 `relations --stages-csv`로 대장을 다시 만든다. CSV를 손으로 고치면 `relations --check`가 실패한다.
- `stage_meaning`의 다른 칸(표정·대사 거리감 메모)은 여전히 비어 있다. `단계.csv` 내보내기는 바뀌지 않는다.
- 마이그레이션 실행기는 모든 시드 파일을 정렬해 다시 쓴다. 이 PR은 의미가 바뀐 두 파일(`stage_meaning`·`seed_meta`)만 남기고, 줄 순서·칸 순서만 바뀐 7개 파일은 원래 바이트로 두었다.
