## 무엇
Founder 목표(2026-11-29): 「현재를 유지하며 LangGraph를 추가하고 DB를 개선해서, 사건이 있으면 그 사건에 맞게 대사들이 쭉 뽑혀 나오게 하고, 실제로 테스트해 보자.」

1. **LangGraph 그래프**(`python3.14 -m db.tools.agentq.graph run --event <사건 ID>`): 사건 표의 사건 하나를 주면 모든 비트 · 모든 선택지(규칙 점수 +5·0·−5) · 나오는 모든 히로인의 반응 대사 후보가 한 번의 실행으로 후보 대기열까지 나온다. 기존 검사는 하나의 구현으로 남는다(형식 파서 · 말투 검사 · 점수·꼬리표 검사 · F127 두 경로 검토 · 국소 수정과 `sameAction`이 있는 읽기 · 내보내기 필터 · DB-06 job의 승격). 그래프는 순서와 호출 예산만 맡는다. −5는 예외 길이다: 두 번째 경로(Claude) 검토 한 번뿐.
2. **DB 개선**(더하기만, `review verify`가 읽음): `graph_run`·`graph_step`·`graph_candidate`(노드마다 모델·effort·입력/출력 해시·시간·판정 개수·모델 실행 ID·`approval_job` 연결), 내보내기 필터(현재 읽기 프롬프트 + 현재 고치는 규칙 해시, 감사 5번), `decidedBy`는 검토자 이름이고 계정은 따로(감사 8번), 후보 `unit_kind`(본문 단위 자리).
3. **실제 실행**(grok-4.6 xhigh, 두 번째 경로 claude-opus-5-5 xhigh): 모아 첫 만남과 7월 사건을 사람 결정 중단 지점까지 돌렸고 사이트를 배포했다. **아무것도 승인·승격·결정하지 않았다.**

## 설계도
- 펼쳐 보기(비공개 페이지): https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#line-graph
- 저장소 안 장: `docs/design-book/parts/line-graph.md` · 실행 기록: `docs/portfolio/2026-11-29-line-graph.md` · 위키: `docs/wiki/rules/line-graph.md`

```mermaid
flowchart TB
  CTX["context · 0회<br/>사건·비트·선택지·규칙 계획·관계·말투·페르소나·규칙 해시 고정"] --> GEN["generate · 히로인마다 1회<br/>그 사건의 모든 비트·선택지"]
  GEN --> CHK["checks · 0회<br/>형식 · 말투 · 점수 · 꼬리표"]
  CHK -- "형식이 틀린 비트" --> RET["retry_format · 최대 1회/히로인<br/>틀린 비트만, 오류와 함께"]
  RET --> CHK
  CHK -- "검사가 막은 줄" --> REG["regen_line · 줄마다 1회"]
  REG --> CHK
  CHK --> REV["review · 사건 1회"]
  REV -- "−5 줄이 있을 때만" --> SEC["review_second · Claude 1회<br/>그 줄만 (F127)"]
  SEC --> RD["read · 사건 1회<br/>editor_reading.v4"]
  REV --> RD
  RD -- "읽기가 reject한 줄" --> REG
  RD --> EXP["export · 0회"]
  EXP --> HUM(["human · 중단"])
  HUM -- "collab pull --accept-reviews 뒤 resume" --> PRO["promote · 0회<br/>gate promote job → seed-scenes → yeardb export → verify"]
```

### 호출 수: 오늘의 흐름과 그래프

「오늘」은 이 PR 전의 명령이 같은 줄을 만들 때 부르는 횟수를 센 값이다(실행해 재지 않았다). 그래프 열은 이번 실제 실행이다.

| 사건 | 줄 | 오늘 | 그래프 | 시간 |
|---|---|---|---|---|
| 모아 첫 만남 `ev.2024-04.m16.meet` (`heroine_short`) | 6 | 생성 2 + 검토 2 + 읽기 6 = **10** | **4** = 생성 1 · 검토 1 · Claude 1 · 읽기 1 | 686초 |
| 7월 `ev.2024-07.summer` (히로인 3명) | 33 | 생성 12 + 검토 2 + 읽기 33 = **47** | **6** = 생성 3 · 검토 1 · Claude 1 · 읽기 1 | 1078초 |

노드별(호출 / 초): 모아 — generate 1/207.6, review 1/194.5, review_second 1/37.8, read 1/245.7. 7월 — generate 3/372.1(나란히), review 1/291.0, review_second 1/120.1, read 1/293.3. 나머지 노드는 모델을 부르지 않는다.

### 두 사건의 줄 단위 결과

| 사건 | 줄 | 형식·말투·점수·꼬리표 | 읽기: 통과 / 국소 수정 받음 / 초안 유지(overedit) / reject | 기계 거절 | 자동 검토 |
|---|---|---|---|---|---|
| 모아 | 6 | 6/6 통과, 재시도 0 | 6 / 0 / 0 / 0 | 0 | pass 6 (−5 둘은 Claude도 pass) |
| 7월 | 33 | 33/33 통과, 재시도 0 | 33 / 0 / 0 / 0 | 0 | pass 29 · fail 4(#28·#46 첫 경로, #50·#54 Claude) |

표본 줄(+5 · 0 · −5, 검토·읽기 글 포함)은 `docs/portfolio/2026-11-29-line-graph.md`에 있다. 예:
- +5 모아 b1 a 「다음이 보여서 마음이 놓여요. 적어 둔 순서부터 같이 맞춰 볼까요?」 — 읽기: 순서가 남아 안도하는 +5, 첫 만남 해요체에 맞음
- 0 새얀 b1 c 「아직 없어도 되지. 같이 있다 보면 뭔가 생기지 않아?」 — 읽기: 가벼운 제안, 루아의 빈칸 이야기와 이어짐
- −5 모아 b1 b 「갑자기 바꾸면 눌러 둔 종이가 허전해지네요. 원래 적어 둔 쪽을 먼저 지켜 주시면 좋겠어요.」 — grok pass 3 `tone:weak`, claude pass 3(「사물 비유가 어색」), 읽기: 계획을 놓는 서운함이 새고 화내지 않음
- −5 나츠 b1 a 「방학 표부터면 손이 안 움직인다. 그건 안 했으면 해.」 — grok pass 5, **claude fail 2**(같은 서술에서 「말없이」 눈을 돌리는데 대사를 더해 모순), 읽기 pass

## 알아야 할 것
- **플레이어에게 보이는 변화: 없음.** 후보가 대기열에 `pending`으로 들어왔을 뿐 원고·시드·게임 파일은 바뀌지 않았다. 이미 승격된 모아 줄과 같은 칸의 새 후보가 하나 더 있다: 사이트에서 통과시키면 기존 `gate promote`가 이전 줄을 교체하고(`replaced`에 남음) `gate revert`로 되돌릴 수 있다.
- **만들지 않는 칸이 있다. 7월은 5비트가 아니라 4비트 33줄이다.** b5는 스테이지 분할 비트(호감 단계마다 반응이 갈림)인데 원고·시드에 단계 칸이 없다(DB-03, `linesonly` R012). b2 a는 규칙 점수가 없어(기억 선택지) 승인할 수 없다. 오늘의 `generate`도 이 칸의 후보를 만들 수는 있지만 승인·승격할 수 없다. 그래프는 요청하지 않고 보고서에 이유와 함께 적는다. 본문 생성 전에 단계 칸이 먼저 필요하다.
- **실제 실행 결과는 거의 전부 pass였다.** 첫 응답에서 형식·말투·점수·꼬리표를 모두 통과했고 읽기도 39줄 모두 pass였다. 그래서 `retry_format`·`regen_line`·국소 수정 경로는 실제 모델로는 돌지 않았다(합성 답으로 시험). 읽기 v4가 흠을 잡는지는 흠을 심은 복사본 1회로 따로 봤다: 심은 셋(조사·동사·번역투) 모두 국소 수정을 냈고(`sameAction` true, 검사·말투 통과) 손대지 않은 셋은 pass(표본이 작다, 심은 흠은 찾기 쉽다). 검토 모델이 fail로 본 7월 4줄도 읽기는 pass로 읽었다: 이 갈림은 사람이 볼 곳이다.
- **사이트를 병합 전에 배포했다**(https://miyeonsi-collab.vercel.app, `review` 39건: 후보 22~60). 메인 체크아웃의 옛 코드가 이 대기열을 읽을 수 있는지 먼저 확인했다: 기준 커밋(`1b48ea9`)의 `gate export`를 공유 대기열 사본에 돌려 이 브랜치의 내보내기와 39건이 한 줄도 다르지 않았다(배치 패킷에 옛 읽는 쪽용 요약 필드를 남긴 덕). 메인 체크아웃은 건드리지 않았다.
- **사람이 결정한 뒤**: `MIYEONSI_SEED_AUTHORITY=db-seed python3 -m db.tools.collab pull --accept-reviews`(옛 코드로도 된다. 이 PR 병합 뒤에는 `decidedBy`가 검토자 이름이 된다) → `python3.14 -m db.tools.agentq.graph resume --event <사건 ID>`(승격된 후보 확인 · `seed-scenes` → `yeardb export` → `db.tools.verify`).
- **그래프는 `python3.14`에서만 돈다.** LangGraph가 그 해석기에만 설치돼 있다. 나머지 `agentq` 도구와 노드 코드는 어느 Python에서도 돈다(python3.15 전체 db 시험 OK, 그래프 시험 18개는 건너뜀 / python3.14 전체 OK). `db.tools.verify`가 두 시험 묶음을 모두 돌린다(3.14가 없으면 그 한 단계는 SKIP).
- **내보내기 필터가 좁아졌다(감사 5번).** 읽기 프롬프트가 현재(v3·v4)이고 `rules_hash`가 현재 고치는 규칙 해시일 때만 사이트에 간다. 옛 읽기(v1·v2)만 있는 후보는 다시 읽기 전에는 사이트에 가지 않는다. 규칙 글(`editing-rules.md`)을 고치면 이미 읽은 후보도 다시 읽어야 한다.
- **`decidedBy`(감사 8번)**: 새 결정부터 검토자 이름이 남는다. 이전에 승격된 줄의 `decidedBy`(OS 계정)는 고치지 않았다.
- **DB 변경(공유 `agent.db`)은 더하기만**: 표 셋, 열 셋(`candidate.unit_kind`, `gate_reading.rules_hash`, `gate_decision.reviewer`), 슬롯 유일 색인 둘에 `unit_kind`. 열기만 해도 한 번 올라가고, 옛 코드가 읽고 써도 깨지지 않는다(위 내보내기 확인). 실행 전에 대기열 사본을 따로 떠 두었다. `user_version` 3 그대로, 시드·세이브 영향 없음.
- **모델 호출 수는 센 값과 잰 값이 섞여 있다**: 그래프 열은 실제 실행의 호출 수이고, 「오늘」 열은 명령 구조에서 센 값이다.
- **재생 시험은 후보 번호와 원고에 묶인다.** 이번 두 실행의 녹음(`db/tests/fixtures/agentq_canned/`와 `line-graph-runs.json`)으로 오프라인 재생이 되지만, 원고·시드·규칙·프롬프트가 바뀌면(사이트에서 줄이 승격되면) 낡아서 건너뛴다. 합성 시험이 흐름을 지킨다.
- **프롬프트**: `heroine_reaction.v7`(배치)·`editor_reading.v4`(배치)를 더했다. v6·v3은 그대로다(한 줄씩 다시 돌릴 때 쓴다).
- **Ren'Py는 실행하지 않았다.** `.env` 파일은 열지 않았고(배포 스크립트가 안에서 읽는다), 원격 쓰기는 사이트 배포뿐이다.
- **제작 지도**: 흐름 노드 「줄 그래프」·「graph_run · graph_step」과 선 일곱, 항상 확인할 것 6건, DB 아키텍처 3-3c 갱신. 사건·비트 그래프 변경 없음.

## 바뀐 것
- 설계·코드: `db/tools/agentq/graph.py`(새, LangGraph 진입·CLI·실행 보고), `graphnodes.py`(새, 노드 11개), `batch.py`(새, 한 히로인·한 사건 생성), `readbatch.py`(새, 한 사건 읽기), `graphdb.py`(새, 실행 기록 + `review verify` 검사), `output.py`(`validate_object`를 떼고 `validate_batch`), `ingest.py`(`insert_reactions`를 떼어 둘이 함께 씀), `gate.py`(`reading_core`, 현재 읽기 필터, `rules_hash`·`reviewer` 열, `decidedBy`/`pulledBy`), `packet.py`(`beat_packet`, 프롬프트 v7), `store.py`(`unit_kind`), `review.py`·`seedwrite.py`·`linesonly.py`(저장된 실행 패킷을 `beat_packet`으로 읽음), `runner.py`(호출 기록), `db/tools/verify.py`(시험 두 단계), 프롬프트 `heroine_reaction.v7.md`·`editor_reading.v4.md`, `db/agent_schema.sql`.
- 기능명세 `FS-LGR-01~14` / 요구사항 `FR-LGR-01~09`·`NFR-LGR-01·02` / 아키텍처 「줄 그래프 구조」 / DB 아키텍처 3-3c / 설계도 장 `line-graph` / 위키 `rules/line-graph.md` / 제작 지도(`db-flow.json`·`db-must-check.md`) / 진행 방식 표 15행 / `docs/design/model-context/README.md` 한 문장 / `db/README.md` 명령
- 데이터: 실제 실행 녹음 10건(`db/tests/fixtures/agentq_canned/`) + `line-graph-runs.json`
- 시험: `test_line_batch`(20, 어느 Python이든), `test_line_graph`(18: 흐름 · 예산 · 재개 · 승격 · 이번 두 실행의 재생), `test_review_gate`(`mark_read`를 현재 읽기로)

## 확인
`scripts/premerge.sh` (python3.15, 23단계, 75초):

```
 #  step                              status  exit    sec  detail
 1  yeardb check                      PASS       0    0.6  OK: seed export is byte-identical to renpy/phase3-year-runtime/game/data/story.notes.json
 2  migrate --check                   PASS       0    0.1  OK migration: seed_format_version=15 pending=0
 3  save_compat check                 PASS       0    0.3  save compatibility OK: 16 inventories, 2 released, 2 legacy, 10 migrations
 4  eventsys budget R1-R13            PASS       0    1.0  R1-R13 all PASS
 5  eventsys budget --heroines        PASS       0    0.1  2 heroine events: R11, R12, R3 PASS
 6  eventsys ranges --check           PASS       0    0.2  RANGES OK: 79 rows current
 7  eventsys score-table --check      PASS       0    0.1  SCORE TABLE OK
 8  voice relations --check           PASS       0    0.1  OK relation source agrees with seed, profiles and manuscript
 9  voice scene-report --check        PASS       0    0.3  OK voice scene report up to date, 0 real voice failures
10  modelctx check                    PASS       0    0.0  MODELCTX_OK
11  agentq persona check              PASS       0    0.1  PERSONA OK
12  review verify (read-only)         PASS       0    0.2  OK
13  event-table consistency           PASS       0    0.1  EVENT TABLE OK: 6 events
14  collab chapters (offline)         PASS       0    0.1  6 chapters pass the change-store rule (remote not checked)
15  unit: event table                 PASS       0    0.1  OK
16  unit: line batch                  PASS       0    9.8  OK
17  unit: line graph (python3.14)     PASS       0   32.8  OK
18  runtime phase9 scene_fill_flow    PASS       0    1.2  OK
19  runtime phase9 event_flow         PASS       0    3.1  OK
20  runtime phase9 save_contract      PASS       0    7.2  OK
21  runtime phase9 format5            PASS       0    6.1  OK
22  runtime phase7 all_event_modules  PASS       0    4.9  OK
23  runtime phase5 annual_module      PASS       0    6.4  OK

23 PASS, 0 FAIL, 0 HOLD, 0 SKIP in 75s
```

- db 시험 전체: python3.15 `Ran 533 tests, OK (skipped=20)`(건너뜀에 그래프 시험 18 포함) · python3.14 `Ran 536 tests, OK (skipped=6)`.
- `review verify`: 새 실행 기록(`graph_run` 2·`graph_step`·`graph_candidate`)이 들어 있는 실제 대기열 사본에서 OK.
- 안 한 것: Ren'Py 실행, 게임 화면 확인, 사이트 브라우저 조작(배포 스크립트의 응답 코드·설정 확인까지만), 사람 결정 이후의 승격(`promote` 노드)을 실제 저장소로 돌리는 것(임시 복사본으로만 시험).

## 검토할 것 (결정 제안)
1. 스테이지 분할 비트와 규칙 점수 없는 선택지를 생성에서 뺀다(이유가 보고서에 남는다). 스테이지별 반응 칸(DB-03 이어서)은 본문 생성 PR의 선행 일로 할지.
2. 한 사건 · 한 히로인을 한 번에 생성하는 배치(v7)와 한 사건을 한 번에 읽는 배치(v4)를 기본 길로 한다. 한 줄씩(v6·v3)은 다시 돌릴 때만.
3. 기계 거절의 범위: 검사가 막은 줄과 읽기가 reject한 줄만 한 번 다시 쓴다. **검토 모델이 fail한 줄(7월 4줄)은 지금 사람에게 간다.** 이 줄도 다시 쓰게 할지.
4. 내보내기 필터: 읽기 프롬프트 현재(v3·v4)와 규칙 해시 일치만 사이트에 간다. 옛 읽기만 있는 후보는 다시 읽기.
5. `decidedBy` = 검토자 이름(변경함 `author`), `pulledBy` = `collab pull`을 돌린 계정. 이전 승격 줄은 그대로 둔다.
6. `unit_kind`를 슬롯 유일 색인에 넣었다. 서술·선택지 글·결론은 `option_id`·`cast_id`를 풀어 주는 자기 마이그레이션이 필요하다.
7. LangGraph를 기본 `python3`(3.15)에도 설치할지, 아니면 `python3.14`로 고정하고 `verify`가 SKIP하게 둘지.
8. `collab pull --accept-reviews`(시드 권한·자격 증명)는 그래프 밖에서 사람이 돌린다. 그래프가 그것을 대신 부르게 하지는 않았다.

## 남은 일 (본문 생성 다음)
본문 생성(도입 · 비트 서술 · 선택지 글 · 결론)을 같은 길(`unit_kind`, 배치 패킷, 같은 `checks → review → read → export`)로 붙이는 것, 스테이지별 반응 칸, 본문 단위의 `option_id`·`cast_id` 완화 마이그레이션, 읽기 batch가 한 사건 33줄을 넘길 때 나누기(`MAX_PER_CALL` 60, 아직 안 넘음).

## 기대는 PR
없음(`main` `1b48ea9` 기준).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
