# 등록 명령 · 사전 점검 · 협업 장 규칙

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#register-verify
실행 기록: [docs/portfolio/2026-11-28-register-verify.md](../../portfolio/2026-11-28-register-verify.md)

## 한눈에

Founder 지시(2026-11-28): 기존 사건 안의 대사 생성은 자동인데 **새 히로인과 새 사건을 등록하는 일은 자동이 아니어서** 연달아 깨졌다: #59의 `cast.02` 중복, 빠진 저장 호환 인벤토리, 개수를 박은 시험, 협업 변경함 제약이 사건 네 개를 박아 둬서 난 HTTP 400과 손 마이그레이션, 넓은 점검 없는 #59 병합. 이 PR은 **등록 → 사건 → 대사 → 자연어 처리 → 협업 → 원고 → 게임** 사슬의 빠진 앞쪽 두 칸과 점검을 자동으로 묶는다.

```mermaid
flowchart LR
  R["① 등록<br/>register heroine"]:::auto --> E["② 사건 껍데기<br/>register event"]:::auto
  E --> S["③ 장면 초안<br/>scene-gen (모델)"]:::model
  S --> A["장면 승인<br/>scenes approve"]:::gate
  A --> L["④ 줄 쓰기<br/>본문·선택지·마무리"]:::manual
  L --> G["⑤ 반응 생성<br/>generate (모델)"]:::model
  G --> N["⑥ 자연어 처리<br/>gate review · read (모델)"]:::model
  N --> C["⑦ 협업 사이트<br/>사람이 결정"]:::gate
  C --> P["⑧ 가져오기<br/>collab pull → 원고 승격"]:::auto
  P --> M["⑨ 시드·내보내기<br/>seed-scenes · yeardb export"]:::auto
  M --> GM["⑩ 게임"]:::auto
  V["사전 점검 21단계<br/>db.tools.verify"]:::auto -.-> R
  V -.-> E
  V -.-> M
  CH["협업 장 규칙<br/>사건 표 → collab_chapters"]:::auto -.-> C
  classDef auto fill:#d7f0e0,stroke:#1d9e75,color:#0b3d2c
  classDef model fill:#f6dce8,stroke:#d4537e,color:#4a1530
  classDef gate fill:#fbe9cf,stroke:#ba7517,color:#4a2d05
  classDef manual fill:#eee,stroke:#888780,color:#222
```

초록 = 이 PR 뒤 명령 하나로 자동(점검 포함). 분홍 = 명령은 있고 모델 실행이 든다(Grok·Claude 경로 그대로). 주황 = 사람 관문(승인·사이트 결정). 회색 = **아직 자동이 아님**(④ 본문·선택지·마무리 글은 Claude 초안).

## ① ② 등록 명령

```mermaid
flowchart TB
  RQ["register event / heroine<br/>--dry-run 은 여기서 diff만"] --> ID["ID 대조<br/>시드 · 사건 표 · 템플릿 · 관계 원본 · 에이전트 등록부 · 폐기 ID"]
  ID -- 겹침 --> STOP["어디에 있는지 적고 멈춤<br/>아무것도 만들지 않음"]
  ID -- 비어 있음 --> SC["임시 복사본<br/>(그림 폴더는 연결)"]
  SC --> WR["정본 쓰기 길<br/>표 행 · 템플릿 · 줄 껍데기 · 관계 원본 · relgen 시드 쓰기"]
  WR --> RG["정본 도구로 다시 만들기<br/>yeardb export · 모델 맥락 · 점수 표 · 호감 범위 · 말투 보고 · 페르소나"]
  RG --> CP["저장 호환 초안<br/>구조가 바뀐 길만"]
  CP --> VF["사전 점검 21단계"]
  VF -- 통과 --> OUT["바뀐 파일만 한꺼번에 쓰기<br/>(실패하면 되돌림)"]
  VF -- 실패 --> NONE["아무것도 쓰지 않음"]
```

| 명령 | 쓰는 것 | 하지 않는 것 |
|---|---|---|
| `register event --heroine cast.NN --template heroine_short --date …` | 사건 표 행(달력: 앞선 날 칸 또는 새 날), 템플릿(결정 비트 J/P·T/F 기본, `--beats`로 바꿈), 줄 껍데기(첫 만남 말투 register), 관계 원본 첫 만남, 에이전트 등록부 말투 행, 페르소나 요약, 점수 표·모델 맥락·말투 보고(정본 도구가 다시 만듦) | 장면·줄 글, 시드 행(장면을 승인할 때 `seed-scenes`가 쓴다), 모델 실행 |
| `register heroine --member MNN --relation … --place … --month …` | 관계 원본 자리표시 행, 시드 7표(`relgen.seed_casts`: 13명을 만든 그 쓰기 코드), 구조가 바뀌면 인벤토리와 승인 줄 초안 | 멤버·이름·초상 그림(밖에서 오는 입력: 없으면 무엇이 없는지 적고 멈춤), 관계 결정 |
| `register compat` | 손으로 시드를 바꾼 뒤(장면 승인 등) 인벤토리와 승인 줄 초안만 | 승인 근거 |
| `register ids [--check]` | 없음(읽기). 다음 빈 ID, 등록부끼리의 어긋남 | |

## ② 사전 점검 한 줄 (`python3 -m db.tools.verify`, `scripts/premerge.sh`)

한 줄이 한 단계이고 한 표다. 단계·상태(PASS·FAIL·SKIP·HOLD)·종료 코드·초·설명. 하나라도 FAIL이면 종료 코드 1. Ren'Py는 필요 없고 약 45초다. 시험이 다시 쓴 증거 파일은 되돌린다(점검 전부터 바뀌어 있던 파일은 건드리지 않는다).

| 단계 | 무엇을 잡나 | 이번 일에서 잡은 것 |
|---|---|---|
| `yeardb check` · `migrate --check` | 시드와 게임 자료·이전 단계가 바이트로 맞는지 | |
| `save_compat check` | 구조가 바뀌었는데 인벤토리·검토한 이전 줄이 없는 것, **승인 표식(`NEEDS-APPROVAL-REFERENCE`)이 남은 초안** | #59 직후 main이 이걸로 깨져 있었다 |
| 계산기 R1~R13 · `budget --heroines` | 호감 배분 규칙, 히로인 사건의 R11·R12·R3 | |
| `ranges` · `score-table` | 만들어진 파일이 낡았는지 | |
| `voice relations` · `scene-report` · `modelctx` · `persona` | 관계 원본·말투 보고·모델 맥락 묶음·페르소나 요약이 시드와 맞는지 | 껍데기 사건이 `firstMeeting.decisions` 없이 `KeyError`로 잡혔다 |
| `review verify`(읽기 전용) | 원고와 검토 대기열이 맞는지(대기열은 복사해서 연다) | |
| 사건 표 일관성 | 표의 파일·달력·템플릿 비트·소유 접두사·관계 원본·등록부·장면 비트 | |
| 협업 장 규칙(오프라인) | 사건 표의 모든 장·장면을 변경함 규칙이 받는지 | |
| 실행 시험 6개 | phase9 `scene_fill_flow`·`event_flow`·`save_contract`·`format5`, phase7 `all_event_modules`, phase5 `annual_module` | **phase5가 main에서 이미 실패하고 있었다**(옛 묶음의 원본 지문이 `year.json`과 어긋남) |

## ③ 협업 장 규칙은 사건 표에서

```mermaid
flowchart LR
  ET["사건 표<br/>event-table.json"] --> LK["collab_chapters<br/>조회표 (행 = 사건)"]
  LK --> FK["collab_changes.chapter<br/>외래 키"]
  LK --> TR["장면 소속 트리거<br/>비트 접두사를 이 표에서 읽음"]
  ET --> CK["collab chapters check<br/>오프라인 규칙 점검"]
  LK -.-> RC["collab chapters check --remote<br/>읽기만 · 드리프트 보고"]
  ET --> SY["collab chapters sync [--apply]<br/>원격 쓰기 = 사람 몫"]
  SY -.-> LK
```

둘 중 **조회표(B)**를 골랐다. 이유:
1. **새 사건에 마이그레이션이 필요 없다.** (A) 사건 표에서 제약 SQL을 만들어 내는 길은 사건마다 새 DDL을 원격에 적용해야 하고, 적용을 잊으면 지금과 똑같이 HTTP 400이다. (B)는 한 행을 더하는 멱등 `sync`다.
2. **어긋남을 읽기만 해서 알 수 있다.** (A)의 배포된 제약은 PostgREST로 읽을 수 없어 SQL 권한이 있어야 보인다. (B)는 같은 GET으로 `없는 것·남는 것·다른 것`을 보고한다.
3. **익명 권한은 그대로다.** 변경함은 삽입·조회, 조회표는 조회만(`revoke insert, update, delete, truncate`와 select 정책 하나). 조회표를 쓰는 건 서비스 키뿐이고 서비스 키는 이미 `collab pull`이 쓴다.
4. 문을 닫는 방향은 같다: 등록되지 않은 장은 거절된다. 외래 키는 `NOT VALID`라 이미 쌓인 행은 건드리지 않는다(새 행에만 적용).
대가: 트리거 함수 하나(조회표를 읽는 `before insert`)가 늘고, 원격에 한 번 마이그레이션을 적용해야 한다. **이 저장소 도구는 원격에 아무것도 쓰지 않았다.** 마이그레이션 적용과 `sync --apply`는 커맨더·Founder 몫이다.

## 이번에 바뀐 점

| 파일 | 바뀜 |
|---|---|
| `db/tools/register/` (새) | 등록 명령: `ids`(등록부 대조·할당), `core`(임시 복사본·diff·한꺼번에 쓰기), `event`·`heroine`, `regen`(다시 만들기 순서·저장 호환 초안) |
| `db/tools/verify.py`, `scripts/premerge.sh` (새) | 사전 점검 21단계 표 |
| `renpy/phase3-year-runtime/scripts/save_compat.py` | `describe`·`draft`, `check`가 승인 표식을 막음 |
| `eventsys/event_table.py`, `eventsys/__main__.py` | `check`·`status`·`drafted_entries`, `eventsys event-table --check` |
| `collab/chapters.py`, `collab/__main__.py`, `supabase_client.py`, 마이그레이션 `20261128020000` | 장 규칙: 조회표 + `chapters check\|sql\|sync` |
| `agentq/relgen.py` | `seed_casts`가 시드에 없는 배역만 쓰고(이어서 더하기), 배우 위치를 이어 매기고, 화자 `name_color`를 비움(#61이 고친 것을 되돌리던 코드) |
| `agentq/linereview.py`, `voice/relations.py`, `yeardb/paths.py` | 껍데기 사건 건너뛰기, 등록된 첫 만남 받기, 배우 파일 목록을 시드에서 |
| 시험 | `tests/phase3/derived.py`(기대값을 데이터에서), phase3·5·7 시험, `db/tests`의 마이그레이션 단계 수, 새 시험 3개 |

## 알아야 할 것

- **껍데기 사건은 아직 게임에 없다.** 사건 `ev.2024-04.m13.meet`(시온 `cast.13`, INTJ, 4/12 도서관)가 사건 표·템플릿·관계 원본·등록부에 올라갔지만 장면·줄·시드 행이 없어 구조 지문이 그대로고 플레이어에게는 아무것도 달라지지 않는다. 다음 칸은 `scene-gen`(모델 실행)이다.
- **새 히로인 멤버는 밖에서 온다.** 16명의 멤버가 모두 이미 있어서 `register heroine`을 실제로 쓴 적은 없다. 시험은 `cast.14`의 시드 행을 지우고 다시 등록해 같은 행이 나오는지(`test_registering_cast_14_again_reproduces_her_seed_rows`) 본다. 17번째 멤버(이름·초상 그림)는 멤버 가져오기 쪽 일이다.
- **저장 호환 승인은 사람이 적는다.** 배역을 더하면 이전 줄 초안의 `approvedBy`가 `NEEDS-APPROVAL-REFERENCE`이고 `save_compat check`가 실패한다(= 병합 불가). 껍데기 사건은 구조를 바꾸지 않아 해당 없다.
- **협업 마이그레이션은 적용 전이다.** `20261128020000_collab_chapter_lookup.sql`을 적용하기 전에는 사이트가 옛 제약(`20261128010000`)으로 동작한다. 적용 뒤 `collab chapters sync --apply`로 조회표를 채워야 한다(마이그레이션이 지금 표의 5행을 먼저 넣는다).
- **`review verify` 단계는 공유 대기열 상태에 따른다.** 다른 세션이 대기열을 바꾸는 동안에는 이 PR과 상관없이 FAIL이 날 수 있다(#63 병합 전에 그랬고, 병합 뒤에는 PASS다).
- **증명 사건은 `generate` 녹음 하나를 낡게 만든다.** 등록은 관계 원본(`relations.json`)을 바꾸고, 그 해시가 모델 맥락 묶음에 들어가 생성 패킷 입력 해시가 바뀐다(#63 뒤). 그래서 모아(`cast.16`) 반응 재생 시험 `test_heroine_reactions_replay_through_ingest`가 「녹음이 낡았다」로 건너뛴다(통과하던 시험이 건너뜀으로 바뀜). 다시 녹음하려면 모델 실행(`generate --record`)이 든다. 등록 한 번마다 같은 일이 생긴다(검토할 것 4).
- **시험 기대값을 데이터로 바꿨다.** 사건·선택·달력 날·배역 개수는 더 이상 박지 않는다. 옛 51사건·101선택·125조건만 얼린 값이다. 마이그레이션 단계 수도 폴더에서 센다(main에서 실패하던 시험 3개가 이것이었다).
- 제작 지도: 흐름 노드 3개(`register`·`premerge`·`chapters`)와 항상 확인할 것 6줄을 갱신했다. 사건 틀·비트 규칙은 바뀌지 않았다(`event-flow.json` 변경 없음).

## 확인

명령·종료 코드·실행 순서는 [실행 기록](../../portfolio/2026-11-28-register-verify.md)에 있다. 요약:

| 무엇 | 결과 |
|---|---|
| 껍데기 사건 드라이런·실제 등록(복사본 점검, #63 병합 전) | 종료 0. 21단계 중 20 PASS, 1 HOLD(`review verify`: 그때 다른 세션이 공유 검토 대기열을 바꿔 `MISMATCH not_approved 1`, `--allow-fail`로 명시해서 받아들임) |
| `scripts/premerge.sh`(실제 저장소, #63 병합 뒤) | 종료 0. **21 PASS, 0 FAIL, 0 HOLD**, 60초, 다시 쓴 증거 파일 1개 되돌림 |
| `db/tests` 전체(#63 병합 뒤) | 종료 0, 498개, 건너뜀 5: 기준선(main) 4개와 같은 것 4개 + 증명 사건 때문에 낡아진 모아 반응 재생 1개 |
| 새 시험 | `test_register`(등록·거절·`cast.14` 다시 등록·저장 호환 초안), `test_collab_chapters`, `test_verify` |
| 실행하지 않은 것 | 모델 실행(`scene-gen` 이후 전부), 협업 마이그레이션 원격 적용·`sync --apply`, Ren'Py, 실제 사이트 |

## 검토할 것

제안 결정은 PR 본문 목록에 있다.

## 문서

- [기능명세](docs/specs/FUNCTIONAL_SPEC.md)
- [요구사항](docs/specs/REQUIREMENTS.md)
- [아키텍처](docs/ARCHITECTURE.md)
- [DB 아키텍처](docs/DB_ARCHITECTURE.md)
- [설계 검토와 PR 진행 방식](docs/process/DESIGN_REVIEW_PROCESS.md)
- [협업 변경함 위키](docs/wiki/data/collab-change-store.md)
- [장 조회표 마이그레이션](tools/collab-site/supabase/migrations/20261128020000_collab_chapter_lookup.sql)
