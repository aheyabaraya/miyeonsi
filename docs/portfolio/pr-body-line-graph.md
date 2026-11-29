## 무엇
Founder 목표(2026-11-29): 「현재를 유지하며 LangGraph를 추가하고 DB를 개선해서, 사건이 있으면 그 사건에 맞게 대사들이 쭉 뽑혀 나오게 하고, 실제로 테스트해 보자.」

**Founder 결정 (2026-11-29, 이 PR에 반영)**
- 묶은 호출(사건 한 번에 생성·읽기)은 줄을 덜 자연스럽게 해서 **되돌린다**: 생성은 히로인 × 비트마다 1회(`heroine_reaction.v8` = v5 글 + −5 한 문장), 읽기는 후보마다 1회(`editor_reading.v5`, 모든 판의 전체 수정 줄). 그래프는 그대로 두고 이 단계들을 나란히 부른다. 첫 판의 배치 후보 39건(22~60)은 철회했다.
- **자동 검토에 자연스러움 축이 더해진다**(`manuscript_gate.v2`): 한국어가 말로 자연스러운가(어색한 낱말·동사, 조사·어미, 번역투, 서술이 말에 샘, 이유 없이 끼운 사물, 억지 비유). **검토 점수가 3 이하이면(−5는 두 경로 중 낮은 쪽) 판정이 pass여도 기계 거절이 아니라 사이트의 「사람 확인」으로 간다.**

1. **LangGraph 그래프**(`python3.14 -m db.tools.agentq.graph run --event <사건 ID>`): 사건 표의 사건 하나를 주면 모든 비트 · 모든 선택지(규칙 점수 +5·0·−5) · 나오는 모든 히로인의 반응 대사 후보가 한 번의 실행으로 후보 대기열까지 나온다. 기존 검사는 하나의 구현으로 남는다(형식 파서 · 말투 검사 · 점수·꼬리표 검사 · F127 두 경로 검토 · 읽기 · 내보내기 필터 · DB-06 job의 승격). 그래프는 순서·재시도·실행 기록·사람 결정 중단만 맡는다.
2. **DB 개선**(더하기만, `review verify`가 읽음): `graph_run`·`graph_step`·`graph_candidate`(노드마다 모델·effort·입력/출력 해시·시간·판정 개수·모델 실행 ID·`approval_job` 연결), 내보내기 필터(현재 읽기 프롬프트 `editor_reading.v5`, 감사 5번), `decidedBy`는 검토자 이름이고 계정은 따로(감사 8번), 후보 `unit_kind`(본문 단위 자리), 검토 행의 `prompt_id`(현재 프롬프트의 검토만 자동 상태를 계산).
3. **실제 실행**(grok-4.6 xhigh, 두 번째 경로 claude-opus-5-5 xhigh): 모아 첫 만남(`ev.2024-04.m16.meet`)과 7월(`ev.2024-07.summer`)을 사람 결정 중단 지점까지 다시 돌렸고 사이트를 배포했다. **아무것도 승인·승격·결정하지 않았다.**

## 설계도
- 펼쳐 보기(비공개 페이지): https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#line-graph
- 저장소 안 장: `docs/design-book/parts/line-graph.md` · 실행 기록: `docs/portfolio/2026-11-29-line-graph.md` · 위키: `docs/wiki/rules/line-graph.md`

```mermaid
flowchart TB
  CTX["context · 0회<br/>사건·비트·선택지·규칙 계획·관계·말투·페르소나 고정"] --> GEN["generate · 히로인 × 비트마다 1회<br/>(나란히) heroine_reaction.v8"]
  GEN --> CHK["checks · 0회<br/>형식 · 말투 · 점수 · 꼬리표"]
  CHK -- "형식이 틀린 호출" --> RET["retry_format · 그 호출마다 최대 1회"]
  RET --> CHK
  CHK -- "말투가 막은 줄" --> REG["regen_line · 줄마다 1회"]
  REG --> CHK
  CHK --> REV["review · 사건 1회<br/>manuscript_gate.v2 (+자연스러움)"]
  REV -- "−5 줄이 있을 때만" --> SEC["review_second · Claude 1회<br/>−5 줄 (F127)"]
  SEC --> RD["read · 후보마다 1회<br/>editor_reading.v5 · 전체 수정 줄"]
  REV --> RD
  RD -- "읽기가 reject한 줄" --> REG
  RD --> EXP["export · 0회"]
  EXP --> HUM(["human · 중단<br/>점수 3 이하는 「사람 확인」"])
  HUM -- "collab pull --accept-reviews 뒤 resume" --> PRO["promote · 0회<br/>gate promote job → seed-scenes → yeardb export → verify"]
```

### 호출 수: 오늘의 흐름과 그래프

「오늘」은 이 PR 전의 명령이 같은 줄을 만들 때 부르는 횟수를 센 값이다(실행해 재지 않았다). 그래프 열은 이번 실제 실행이다. **호출 수가 오늘과 비슷한 이유**: 줄을 쓰는 것(생성)과 줄을 읽는 것(읽기)은 모델의 판단이고 한 줄씩 해야 자연스러운 줄이 나온다는 것을 첫 판이 보여 주었다. 그래서 묶지 않았고, 그래프가 더한 호출은 사람이 다시 부르던 것(형식 재시도 · 말투가 막은 줄 다시 쓰기)뿐이다.

| 사건 | 줄 | 오늘 | 그래프 | 시간 |
|---|---|---|---|---|
| 모아 첫 만남 `ev.2024-04.m16.meet` | 6 | 생성 2 + 검토 2 + 읽기 6 = **10** | **11** = 생성 2 · 검토 1 · Claude 1 · 읽기 6 · 다시 쓰기 1 | 634.8초 |
| 7월 `ev.2024-07.summer` (히로인 3명) | 33 | 생성 12 + 검토 2 + 읽기 33 = **47** | **50** = 생성 12 · 형식 재시도 3 · 검토 1 · Claude 1 · 읽기 31 · 다시 쓰기 2 | 2379.5초 |

(첫 판의 묶은 호출은 4와 6이었다. 7월은 33줄 계획 중 31줄이 들어왔다: 루아 b2의 형식 재시도가 한 번 더 틀렸다.)

노드별(호출 / 초): 모아 — generate 2/127.4, retry 0, review 1/161.1, review_second 1/52.6, read 6/208.3, regen_line 1/84.9. 7월 — generate 12/442.9, retry_format 3/489.6, review 1/348.7, review_second 1/118.2, read 31/751.6, regen_line 2/226.9. 나머지 노드는 모델을 부르지 않는다.

### 두 사건의 줄 단위 결과

| 항목 | 모아 | 7월 | 합 |
|---|---|---|---|
| 계획 줄 | 6 | 33 | 39 |
| 들어온 줄 | 6 | 31 | 37 |
| 읽기 pass / revise / reject | 4 / 2 / 0 | 20 / 11 / 0 | 24 / 13 / 0 |
| 수정 줄이 말투 재검사 실패(내보내지 않음) | 0 | 1 (`#82`) | 1 |
| 검토 grok pass / fail | 5 / 1 | 30 / 1 | 35 / 2 |
| 검토 Claude (−5) pass / fail | 0 / 2 | 8 / 3 | 8 / 5 |
| 자동 상태 통과 / 실패 / **사람 확인** | 2 / 3 / 1 | 18 / 4 / 9 | 20 / 7 / **10** |
| 사이트로 | 6 | 30 | 36 |

- 「자연스러움」 축은 37줄 중 13줄에 걸렸다(주의 16건: misfit 4 · weak 12). 자동 실패 7줄 중 3줄(`#62` `#76` `#83`)은 자연스러움만으로 misfit이었다.
- 사람 확인 10줄: `#66 #68 #71 #74 #77 #79 #81 #92 #96 #99`(검토자 메모는 실행 기록에 있다).
- 검토는 **초안**을 본다. 읽기가 고친 줄(12줄)은 다시 검토하지 않는다(오늘의 흐름도 같다).

### 새 줄과 이전 줄 나란히 (모아 모든 칸 · 새얀 b3)

「새 (v8)」은 이번 실행의 초안(읽기가 고쳤다면 「읽기 수정」)과 검토 점수(G=grok, C=Claude)·자동 상태, 「v5」는 같은 칸의 후보 7~21(승인·거절 표시), 「v7」은 첫 판 배치 후보 22~60(철회). 줄은 한 판만 적는다(모아 해요체, 새얀 반말). 37줄 모두의 점수·읽기 결과는 `docs/portfolio/2026-11-29-line-graph.md`.

| 칸 | 점수 | 새 (v8) | v5 (7~21) | v7 (22~60, 철회) |
|---|---|---|---|---|
| 모아 b1 a | +5 | #61 맞아요, 이 순서면 마음이 놓여요. 적어 둔 대로 가는 게 좋죠.<br>검토 G4 · 통과 | #16 (승인) 그래요, 원래 순서대로면 저도 마음이 놓여요. 적어 둔 대로 같이 가요. | #22 다음이 보여서 마음이 놓여요. 적어 둔 순서부터 같이 맞춰 볼까요? |
| 모아 b1 b | −5 | #62 재미있어 보여도 지금은 조금 속상해요. 순서가 갑자기 흔들리면 마음이 급하거든요.<br>읽기 수정: 재미있어 보여도 지금은 조금 걱정돼요. 순서가 갑자기 바뀌면 마음이 급하거든요.<br>검토 G3 / C2 · 실패 | #17 (승인) 지금 바꾸면 손이 꼬일 것 같아서요. 적어 둔 순서부터 가면 안 될까요? | #23 갑자기 바꾸면 눌러 둔 종이가 허전해지네요. 원래 적어 둔 쪽을 먼저 지켜 주시면 좋겠어요. |
| 모아 b1 c | 0 | #63 어느 쪽이 나을지는 조금 아쉽네요. 일단 같이 읽어요.<br>읽기 수정: 어느 쪽이 나을지 아직 못 정해서 조금 아쉽네요. 일단 같이 읽어요.<br>검토 G2 · 실패 | #18 (승인) 천천히 보셔도 돼요. 어느 쪽이 나을지, 같이 정해 주면 좋겠어요. | #24 말없이 같이 보니 종이가 한 줄씩 읽히네요. 순서와 새 안을 나란히 두고 볼게요. |
| 모아 b2 a | −5 | #67 그렇게 바로 말씀하시니까 조금 아파요. 제가 꼼꼼하지 못했나 봐요.<br>검토 G3 / C2 · 실패<br>(처음 줄 #64 「아... 제가 손이 서툴러서 민망하네요. 간격을 놓쳤나 봐요.」는 말투 검사에 막혀 다시 썼다) | #19 (승인) 제가 간격을 덜 봤나 봐요. 다시 맞춰 볼게요. | #25 글씨가 먼저 보이니까 잘 붙은 면이 초라해지네요. 제가 간격을 급하게 붙였나 봐요. |
| 모아 b2 b | +5 | #65 정말요? 따뜻하다고 해 주시니까 고마워요.<br>검토 G4 · 통과 | #20 (승인) 손으로 붙인 티가 나서 걱정했어요. 그렇게 봐 주시니 정말 고마워요! | #26 따뜻하다고 해 주시니 붙인 보람이 나요. 시안을 그렇게 봐 주셔서 고마워요! |
| 모아 b2 c | 0 | #66 표정이 잘 안 읽혀서요. 천천히 보셔도 괜찮아요.<br>검토 G3 · **사람 확인** | #21 (승인) 이 쪽에서 보니까 또 다르네요. 천천히 보셔도 괜찮아요. | #27 아무 말씀 없으시니까 시안만 마주하게 되네요. 보신 느낌은 천천히 말씀해 주셔도 돼요. |
| 새얀 b3 a | +5 | #71 와, 지금 들어가자! 이 골목 더위엔 노래방이 딱이야.<br>읽기 수정: 와, 지금 들어가자! 이렇게 더운 골목에선 노래방이 딱이야.<br>검토 G3 · **사람 확인** | #7 (승인) 와, 더운데 거긴 딱이지! 지금 다 같이 들어가자. | #33 와, 그 말 기다렸어. 종강이니까 저 방에서 목부터 풀자! |
| 새얀 b3 b | −5 | #99 응, 우리끼리 가자. 저 간판 보고 신났는데 지금 좀 허하네.<br>읽기 수정: 응, 우리끼리 가자. 저 간판 보고 신났는데 지금 좀 김이 빠지네.<br>검토 G3 / C3 · **사람 확인**<br>(처음 줄 #72는 말투 검사에 막혀 다시 썼다) | #8 (거절) 아, 그래. 노래방은 다음에 해도 되지. | #34 저 간판 보고 벌써 첫 곡 고르고 있었는데. 우리끼리면 김이 빠지네. |
| 새얀 b3 c | 0 | #73 어, 그럼 각자 하지. 나는 저 간판 쪽으로 갈게.<br>검토 G4 · 통과 | #9 (승인) 음, 그럼 각자 정하자. 난 저 간판 쪽에서 기다릴게. | #35 가고 싶은 쪽만 모여도 돼. 난 일단 골목 입구에 서 있을게. |

## 알아야 할 것
- **플레이어에게 보이는 변화: 없음.** 후보가 대기열에 `pending`으로 들어왔을 뿐 원고·시드·게임 파일은 바뀌지 않았다. 이미 승격된 모아·새얀 줄과 같은 칸의 새 후보가 하나 더 있다: 사이트에서 통과시키면 기존 `gate promote`가 이전 줄을 교체하고(`replaced`에 남음) `gate revert`로 되돌릴 수 있다.
- **줄이 덜 자연스러워 되돌렸다.** 한 사건을 한 번에 쓰거나 읽는 호출은 호출 수는 줄었지만 줄이 덜 자연스러웠다(Founder 확인). v7(생성)·v4(읽기) 프롬프트와 `batch.py`·`readbatch.py`는 쓰지 않는 선택 길로 남겼고 v6·v3도 그대로다.
- **규칙 점수가 없는 선택지가 형식 오류(F005)를 낸다.** 7월 b2 a(기억 선택지)는 규칙 점수가 없어 패킷의 `ruleDelta`가 `null`이고 모델이 `affectionDelta`를 `null`로 답하면 형식 검사가 막는다. b2 세 호출이 모두 그랬고 오류를 알려 한 번 다시 부르니 둘은 풀리고 하나(루아)는 같은 `null`로 다시 틀려 **그 비트의 두 줄이 비었다**(오늘의 `generate`도 같은 칸에서 같다). 고치는 길은 (1) 점수 없는 선택지를 비트 패킷에서 빼는 것(모델이 묻지 않음) (2) 재시도 안내에 「점수 없는 선택지는 0」을 적는 것: 결정 제안 3번.
- **「사람 확인」 라벨은 병합 뒤에 사이트에 붙는다.** 사이트는 메인 체크아웃의 옛 코드(`1b48ea9`)로 배포했다. 옛 코드의 `gate export`는 같은 36건을 내지만 `needs_human`을 몰라 열 줄을 `pass`로 낸다(점수와 메모는 그대로 보인다). 병합 뒤 메인 체크아웃에서 다시 배포하면 라벨이 붙는다. 열 줄: `#66 #68 #71 #74 #77 #79 #81 #92 #96 #99`.
- **만들지 않는 칸이 있다. 7월은 5비트가 아니라 4비트 33줄 계획이다.** b5는 스테이지 분할 비트(호감 단계마다 반응이 갈림)인데 원고·시드에 단계 칸이 없다(DB-03, `linesonly` R012). b2 a는 규칙 점수가 없어 승인할 수 없다. 그래프는 요청하지 않고 보고서에 이유와 함께 적는다.
- **읽기 수정이 말투 재검사를 못 넘으면 그 후보는 사이트에 가지 않는다**(7월 `#82`: 루아의 「네, 그렇게 하죠」). 오늘의 읽기도 같고 그래프는 이 줄을 다시 쓰지 않는다.
- **현재 프롬프트 규칙**: 자동 상태는 현재 검토 프롬프트(`manuscript_gate.v2`)의 검토만 본다. v1로만 검토된 후보는 자동 검토가 없는 것으로 보고 사이트·`gate export`에 가지 않는다(다시 `gate review`). 옛 검토 행은 남는다. 이미 v1 결정으로 승격된 줄의 검증(`review verify`)은 그 결정의 프롬프트로 본다. 같은 규칙으로 내보내기는 현재 읽기 프롬프트(`editor_reading.v5`)의 읽기만 쓴다(`m12.meet`의 옛 pending 4건 `#10 #12 #14 #15`은 v1 검토뿐이라 이 PR 전에도 사이트에 없었고 지금도 없다).
- **「사람 확인」은 사람의 결정이 해소다.** `needs_human` 줄은 `--over-auto` 없이 결정·승격할 수 있다(기계 fail 줄은 `--over-auto`가 그대로 필요). F127(−5는 두 경로)과 같은 결이다.
- **사이트를 병합 전에 배포했다**(https://miyeonsi-collab.vercel.app, `review` 36건: 후보 61~100, 통과 29 · 실패 7로 표시, 읽기 pass 24 · revise 12). 메인 체크아웃의 옛 코드가 이 대기열을 읽을 수 있는지 먼저 확인했다: 기준 커밋의 `gate export`를 공유 대기열 사본에 돌려 같은 36건을 냈고 달라진 것은 위의 `auto.verdict` 열 줄뿐이다. 메인 체크아웃은 건드리지 않았다.
- **사람이 결정한 뒤**: `MIYEONSI_SEED_AUTHORITY=db-seed python3 -m db.tools.collab pull --accept-reviews` → `python3.14 -m db.tools.agentq.graph resume --event <사건 ID>`(승격된 후보 확인 · `seed-scenes` → `yeardb export` → `db.tools.verify`).
- **그래프는 `python3.14`에서만 돈다.** LangGraph가 그 해석기에만 설치돼 있다. 나머지 `agentq` 도구와 노드 코드는 어느 Python에서도 돈다(python3.15 전체 db 시험 OK, 그래프 시험은 건너뜀 / python3.14 전체 OK). `db.tools.verify`가 두 시험 묶음을 모두 돌린다(3.14가 없으면 그 한 단계는 SKIP).
- **DB 변경(공유 `agent.db`)은 더하기만**: 표 셋(`graph_run`·`graph_step`·`graph_candidate`), 열 넷(`candidate.unit_kind`, `gate_reading.rules_hash`, `gate_decision.reviewer`, `gate_review.prompt_id`), 슬롯 유일 색인 둘에 `unit_kind`, 검토 유일 색인에 `coalesce(prompt_id, 'manuscript_gate.v1')`. 열기만 해도 한 번 올라가고 옛 코드가 읽고 써도 깨지지 않는다(위 내보내기 확인). `user_version` 3 그대로, 시드·세이브 영향 없음.
- **재생 시험은 후보 번호와 원고에 묶인다.** 이번 두 실행의 녹음 61건(`db/tests/fixtures/agentq_canned/`와 `line-graph-runs.json`)으로 오프라인 재생이 되지만(모아 11호출 · 7월 50호출 모두 재생, 호출 0), 원고·시드·규칙·프롬프트가 바뀌면 낡아서 건너뛴다. 합성 시험이 흐름을 지킨다. 기존 `test_new_heroine_cycle`은 이 녹음으로 재생되도록 기대값을 고쳤다(`outputSchemaVersion` 5 허용, 모아 b2의 말투 실패 한 줄).
- **모델 호출 수는 센 값과 잰 값이 섞여 있다**: 그래프 열은 실제 실행의 호출 수이고 「오늘」 열은 명령 구조에서 센 값이다.
- **Ren'Py는 실행하지 않았다.** `.env` 파일은 열지 않았고(배포 스크립트가 안에서 읽는다), 원격 쓰기는 사이트 배포뿐이다.
- **제작 지도**: 흐름 노드 「줄 그래프」·「graph_run · graph_step」·「gate」·「read」 설명 갱신, 항상 확인할 것 갱신, DB 아키텍처 3-3c 갱신. 사건·비트 그래프 변경 없음.

## 바뀐 것
- 설계·코드: `db/tools/agentq/graph.py`(새, LangGraph 진입·CLI·실행 보고), `graphnodes.py`(새, 노드 11개), `beatgen.py`(새, 한 비트 생성), `graphdb.py`(새, 실행 기록 + `review verify` 검사), `batch.py`·`readbatch.py`(쓰지 않는 선택 길), `gate.py`(검토 v2 · `needs_human` · 읽기 v5 · 현재 프롬프트 규칙 · 읽기 필터 · `reviewer`), `packet.py`(`prepare_packet`의 정정 문단 · 프롬프트 v8), `ingest.py`(`only_options`), `linereview.py`(축), `output.py`(`validate_object`), `store.py`(`unit_kind`), `runner.py`(호출 기록), `db/tools/verify.py`(시험 두 단계), 사이트 `app.js`·`styles.css`(「사람 확인」), 프롬프트 `heroine_reaction.v8.md`·`editor_reading.v5.md`·`manuscript_gate.v2.md`, `db/agent_schema.sql`.
- 기능명세 `FS-LGR-01~16` / 요구사항 `FR-LGR-01~11`·`NFR-LGR-01·02` / 아키텍처 「줄 그래프 구조」 / DB 아키텍처 3-3c / 설계도 장 `line-graph` / 위키 `rules/line-graph.md` / 제작 지도(`db-flow.json`·`db-must-check.md`) / 진행 방식 표 15행 / `docs/design/model-context/README.md` / `db/README.md` 명령
- 데이터: 실제 실행 녹음 61건(`db/tests/fixtures/agentq_canned/`) + `line-graph-runs.json`
- 시험: `test_line_batch`(어느 Python이든), `test_line_graph`(흐름 · 예산 · 재개 · 승격 · 이번 두 실행의 재생), `test_review_gate`(검토 v2 · `needs_human` · 현재 프롬프트), `test_generation_pipeline`, `test_model_context`, `test_new_heroine_cycle`(기대값)

## 확인
`scripts/premerge.sh` (python3.15, 23단계, 84초):

```
 #  step                              status  exit    sec  detail
 1  yeardb check                      PASS       0    0.7  OK: seed export is byte-identical to renpy/phase3-year-runtime/game/data/story.notes.json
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
16  unit: line batch                  PASS       0   17.7  OK
17  unit: line graph (python3.14)     PASS       0   33.3  OK
18  runtime phase9 scene_fill_flow    PASS       0    1.2  OK
19  runtime phase9 event_flow         PASS       0    3.2  OK
20  runtime phase9 save_contract      PASS       0    7.3  OK
21  runtime phase9 format5            PASS       0    6.4  OK
22  runtime phase7 all_event_modules  PASS       0    4.9  OK
23  runtime phase5 annual_module      PASS       0    6.6  OK

23 PASS, 0 FAIL, 0 HOLD, 0 SKIP in 84s; restored 1 rewritten file(s): renpy/phase3-year-runtime/evidence/phase5/annual-module-parity.json
```

- db 시험 전체: python3.15 `Ran 551 tests, OK (skipped=24)`(건너뜀에 그래프 시험 포함) · python3.14 `Ran 551 tests, OK (skipped=4)`.
- `review verify`: 새 실행 기록(`graph_run`·`graph_step`·`graph_candidate`)이 들어 있는 실제 대기열에서 OK(premerge 12단계).
- 실제 실행: 모아 11호출 · 7월 50호출(위 표).
- 안 한 것: Ren'Py 실행, 게임 화면 확인, 사이트 브라우저 조작(배포 스크립트의 응답 코드·설정 확인과 `site.json` 개수 확인까지만), 사람 결정 이후의 승격(`promote` 노드)을 실제 저장소로 돌리는 것(임시 복사본으로만 시험), 설계도 아티팩트 재게시.

## 검토할 것 (결정 제안)
1. 묶은 호출(v7·v4)을 기본 길로 쓰지 않고 생성은 히로인 × 비트마다, 읽기는 후보마다 한다(Founder 확정의 기록). v7·v4와 `batch.py`는 쓰지 않는 선택 길로 둔다.
2. 검토 v2: 자연스러움 축과 「점수 3 이하 → 사람 확인」의 문턱(이번 실행에서 37줄 중 13줄이 걸렸고 열 줄이 사람 확인으로 갔다). 문턱을 3으로 둘지, 자동 실패 7줄 중 자연스러움만으로 실패한 3줄도 사람이 볼 곳으로 둘지.
3. 규칙 점수가 없는 선택지(7월 b2 a)를 비트 패킷에서 빼서 모델이 묻지 않게 할지, 재시도 안내에 「점수 없는 선택지는 0」을 적을지(이번에 한 비트가 비었다).
4. 스테이지 분할 비트(7월 b5)의 반응을 어떻게 원고·시드에 둘지(본문 생성 PR의 선행 일).
5. 기계 거절의 범위: 말투가 막은 줄·읽기가 reject한 줄만 한 번 다시 쓴다. 읽기 수정이 말투 재검사를 못 넘은 줄(7월 `#82`)은 사이트에 가지 않고, 검토가 fail한 줄(7줄)은 사이트에 실패로 표시되어 사람에게 간다. 이 줄도 다시 쓰게 할지.
6. 내보내기 필터: 현재 읽기 프롬프트(`editor_reading.v5`)의 읽기만 사이트에 간다. 옛 읽기만 있는 후보는 다시 읽기.
7. `decidedBy` = 검토자 이름(변경함 `author`), `pulledBy` = `collab pull`을 돌린 계정. 이전 승격 줄은 그대로 둔다.
8. `unit_kind`를 슬롯 유일 색인에 넣었다. 서술·선택지 글·결론은 `option_id`·`cast_id`를 풀어 주는 자기 마이그레이션이 필요하다.
9. LangGraph를 기본 `python3`(3.15)에도 설치할지, 아니면 `python3.14`로 고정하고 `verify`가 SKIP하게 둘지.
10. `collab pull --accept-reviews`(시드 권한·자격 증명)는 그래프 밖에서 사람이 돌린다. 그래프가 대신 부르게 하지는 않았다.

## 남은 일 (본문 생성 다음)
본문 생성(도입 · 비트 서술 · 선택지 글 · 결론)을 같은 길(`unit_kind`, 비트 패킷, 같은 `checks → review → read → export`)로 붙이는 것, 스테이지별 반응 칸, 본문 단위의 `option_id`·`cast_id` 완화 마이그레이션.

## 기대는 PR
없음(`main` `1b48ea9` 기준).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
