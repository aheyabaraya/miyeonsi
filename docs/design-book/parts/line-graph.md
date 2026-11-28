# 줄 그래프 · 사건 하나에서 반응 대사 전부

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#line-graph
실행 기록: [docs/portfolio/2026-11-29-line-graph.md](../../portfolio/2026-11-29-line-graph.md)

## 한눈에

Founder 목표(2026-11-29): 「현재를 유지하며 LangGraph를 추가하고 DB를 개선해서, 사건이 있으면 그 사건에 맞게 대사들이 쭉 뽑혀 나오게 하고, 실제로 테스트해 보자.」

지금까지는 생성 → 검토 → 읽기 → 내보내기가 따로 부르는 명령이었다(비트마다 1회, 후보마다 1회). 사건 표의 사건 하나를 주면 **모든 비트 · 모든 선택지(규칙 점수 +5·0·−5) · 나오는 모든 히로인**의 반응 대사가 한 번의 실행으로 후보 대기열까지 나오게 묶었다. **기존 검사는 하나의 구현으로 남는다**(형식 파서, 말투 검사, 점수·꼬리표 검사, 두 경로 검토, 국소 수정 읽기, 내보내기 필터, 승격 job). 그래프는 순서와 호출 예산만 맡는다. −5는 예외 길이다: 두 번째 경로(Claude) 검토가 한 번 더 있을 뿐이다.

```mermaid
flowchart TB
  CTX["context · 0회<br/>사건·비트·선택지·규칙 계획·관계·말투·페르소나·규칙 해시 고정"] --> GEN["generate · 히로인마다 1회<br/>그 사건의 모든 비트·선택지"]
  GEN --> CHK["checks · 0회<br/>형식 · 말투 · 점수 · 꼬리표"]
  CHK -- "형식이 틀린 비트" --> RET["retry_format · 최대 1회/히로인<br/>틀린 비트만, 오류와 함께"]
  RET --> CHK
  CHK -- "검사가 막은 줄" --> REG["regen_line · 줄마다 1회<br/>그 선택지만, 사유와 함께"]
  REG --> CHK
  CHK --> REV["review · 사건 1회<br/>gate review"]
  REV -- "−5 줄이 있을 때만" --> SEC["review_second · Claude 1회<br/>그 줄만 (F127)"]
  SEC --> RD["read · 사건 1회<br/>editor_reading.v4 · 국소 수정 검사"]
  REV --> RD
  RD -- "읽기가 reject한 줄" --> REG
  RD --> EXP["export · 0회<br/>gate export"]
  EXP --> HUM(["human · 중단<br/>사이트 결정을 기다림"])
  HUM -- "collab pull --accept-reviews 뒤 resume" --> PRO["promote · 0회<br/>gate promote job → seed-scenes → yeardb export → verify"]
```

## 호출 수

모델 호출 수가 목표다. 오늘의 흐름(후보 하나 · 비트 하나씩)과 그래프를 같은 줄 수로 비교한다.

| 단계 | 오늘 | 그래프 |
|---|---|---|
| 생성 | 비트 × 히로인마다 1회 | 히로인마다 사건당 **1회** |
| 검토 | 사건당 1회 | 사건당 **1회** |
| 두 번째 경로(−5) | `--needs-second` 사건당 1회 | −5가 있을 때만 **1회** |
| 읽기 | **후보마다** 1회(매번 사건 원고 전체를 보냄) | 사건당 **1회**(원고 한 번) |
| 재시도·다시 쓰기 | 사람이 다시 부름 | 틀린 비트 히로인당 최대 1회, 줄마다 최대 1회 |

| 사건 | 줄 | 오늘 | 그래프 (이번 실행) |
|---|---|---|---|
| 모아 첫 만남 `ev.2024-04.m16.meet`, `heroine_short` | 6 | 생성 2 + 검토 2 + 읽기 6 = **10** | **4** (생성 1 · 검토 1 · Claude 1 · 읽기 1), 686초 |
| 7월 `ev.2024-07.summer`, 히로인 3명 | 33 | 생성 12 + 검토 2 + 읽기 33 = **47** | **6** (생성 3 · 검토 1 · Claude 1 · 읽기 1), 1078초 |

## 노드 · 기존 코드

| 노드 | 종류 | 부르는 기존 코드 | 하는 일 |
|---|---|---|---|
| `context` | 결정적 | `event_table`, `packet.build_packet_object`, `modelctx`, `persona` | 사건 표 행·비트·선택지·규칙 점수 계획·나오는 역할·관계·말투·페르소나·고치는 규칙·프롬프트 해시를 고정. 같은 해시 = 같은 스레드 |
| `generate` | 모델(grok-4.6 xhigh) | `batch.prepare`·`call`, 프롬프트 `heroine_reaction.v7` | 한 히로인의 모든 비트·선택지를 한 번에. 비트 패킷(v3)은 그대로 모으고 같은 것(고치는 규칙 글·작가 규칙·관계)은 프롬프트에 한 번만 싣는다 |
| `checks` | 결정적 | `output.validate_batch`→`validate_object`(F001~F021), `ingest.insert_reactions`(말투 검사·규칙 점수·꼬리표) | 한 비트가 틀려도 다른 비트는 들어간다 |
| `retry_format` | 모델 | `batch.prepare(retry_errors)` | 틀린 비트만, 오류 코드와 함께 최대 1회 |
| `review` | 모델 | `gate.cmd_review` | 사건 1회. 검사를 통과한 후보만 |
| `review_second` | 모델(Claude opus 5.5 xhigh) | `gate.cmd_review(needs_second=True)` | −5 후보 중 `needs_second_review`인 것만 1회. 두 경로 규칙은 `review_state` 한 곳 |
| `read` | 모델 | `readbatch.read_batch`→`gate.reading_core`→`localedit.judge` | 사건 1회. 후보마다 판단·제안 수정, 수정은 국소 수정 검사와 모든 판 말투 재검사를 지난다 |
| `regen_line` | 모델 | `batch.prepare(write, feedback)` | 읽기가 reject한 줄·검사가 막은 줄을 한 번만 다시 쓴다. 옛 후보는 기계 거절(`review_log`) |
| `export` | 결정적 | `gate.cmd_export` | 현재 읽기 프롬프트·현재 규칙 해시의 읽기를 가진 후보만 |
| `human` | 중단 | LangGraph `interrupt` | 사이트 결정을 기다린다. 재개는 `collab pull --accept-reviews`(시드 권한) 뒤 `graph resume` |
| `promote` | 결정적 | `gate.cmd_promote`(DB-06 job), `seed-scenes`, `yeardb export`, `db.tools.verify` | 결정된 통과 후보를 승격하고 job을 실행 기록에 잇는다 |

## DB · 실행 기록

```mermaid
erDiagram
  graph_run ||--o{ graph_step : "노드 호출마다"
  graph_run ||--o{ graph_candidate : "이 실행의 후보"
  graph_run }o--o| approval_job : "승격 job"
  graph_step }o--o| agent_run : "generate · retry · regen"
  graph_step }o--o| gate_review : "review"
  graph_step }o--o| gate_reading : "read"
```

- `graph_run` · `graph_step` · `graph_candidate`: 모델·effort·입력/출력 해시·초·판정 개수·호출 수·모델 실행 ID·`approval_job` 연결. 읽기 전용 증거이고 `review verify`가 읽는다.
- 내보내기 필터(감사 5번): 읽기 프롬프트가 현재(`editor_reading.v3`·`v4`)이고 `gate_reading.rules_hash`가 현재 고치는 규칙 묶음 해시일 때만 사이트에 간다.
- `decidedBy`(감사 8번): 사이트 결정은 변경함 `author`를 `gate_decision.reviewer`에, `collab pull`을 돌린 계정은 `actor`(승격 줄의 `pulledBy`)에 남는다.
- 본문 단위 자리: 후보 `unit_kind`(`reaction` · `narration` · `option_text` · `conclusion`, 기본 reaction). 지금은 `reaction`만 만든다. 모두 더하기만이다.

## 이번에 바뀐 점

- 새: `graph.py`(LangGraph 진입), `graphnodes.py`, `batch.py`, `readbatch.py`, `graphdb.py`, 프롬프트 `heroine_reaction.v7`·`editor_reading.v4`(v6·v3 유지), 시험 `test_line_batch`·`test_line_graph`.
- 고침: `output.validate_object`(한 비트 검사를 따로 뗌), `ingest.insert_reactions`, `gate.reading_core`·`record_decision(reviewer)`·읽기 필터, `store`(`unit_kind`), 저장된 실행 패킷을 읽는 곳 모두 `packet.beat_packet`으로.

## 알아야 할 것

- **만들지 않는 칸이 있다.** 스테이지 분할 비트(7월 b5: 호감 단계마다 반응이 갈리는데 원고·시드에 단계 칸이 아직 없다. DB-03, `linesonly` R012)와 규칙 점수가 없는 선택지(7월 b2 a: 기억 선택지)는 만들지 않는다. 승격할 자리나 점수가 없기 때문이다. 7월 사건은 5개 비트가 아니라 4개 비트 33줄이다.
- **새 후보는 이미 승격된 줄과 같은 칸에 `pending`으로 들어온다.** 사이트에서 통과시키면 기존 `gate promote`가 이전 줄을 교체하고 `gate revert`로 되돌릴 수 있다. 이번 실행은 아무것도 승인·승격·결정하지 않았다.
- **그래프는 `python3.14`에서만 돈다.** LangGraph가 그 해석기에만 있다. 나머지 `agentq` 도구와 노드 코드는 어느 Python에서도 돈다.
- **실제 실행의 결과는 거의 전부 pass다.** 모아 6줄과 7월 33줄 모두 첫 응답에서 형식·말투·점수·꼬리표를 통과했고(재시도·다시 쓰기 0) 읽기는 39줄을 모두 pass로 읽었다. 그래서 재시도·다시 쓰기·국소 수정 경로는 실제 모델로는 돌지 않았다(합성 답으로 시험). 읽기 v4가 흠을 잡는지는 흠을 심은 복사본 탐침 1회로 따로 봤다(심은 셋 모두 국소 수정, 손대지 않은 셋은 pass; 표본이 작다). 검토 모델은 7월 4줄을 fail로 보았고(자동 fail로 사이트에 표시) 읽기는 그 줄도 pass로 읽었다.
- 배포는 병합 전에 했다: 옛 코드(기준 커밋)의 `gate export`가 이 브랜치의 내보내기와 같은 39건을 낸다는 것을 대기열 사본에서 확인한 뒤 메인 체크아웃에서 `deploy.sh`를 돌렸다(사이트 `review` 39건: 후보 22~60).
- 사이트·`gate export`는 현재 규칙·프롬프트로 읽은 후보만 보인다. 옛 읽기(v1·v2, 규칙 해시 없음)만 있던 후보는 다시 읽기 전에는 사이트에 가지 않는다.

## 검토할 것

- 스테이지 분할 비트의 반응을 어떻게 원고·시드에 둘지(본문 생성 PR의 선행 일).
- 기계 거절(검사가 막은 줄·읽기가 reject한 줄을 한 번 다시 쓴 뒤)의 범위가 지금 정도면 되는지.

## 문서

- [기능명세](docs/specs/FUNCTIONAL_SPEC.md)
- [요구사항](docs/specs/REQUIREMENTS.md)
- [아키텍처](docs/ARCHITECTURE.md)
- [DB 아키텍처](docs/DB_ARCHITECTURE.md)
- [제작 지도](docs/design-book/db-graph.html)
