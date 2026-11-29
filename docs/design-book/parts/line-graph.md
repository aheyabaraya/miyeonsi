# 줄 그래프 · 사건 하나에서 반응 대사 전부

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#line-graph
실행 기록: [docs/portfolio/2026-11-29-line-graph.md](../../portfolio/2026-11-29-line-graph.md)

## 한눈에

Founder 목표(2026-11-29): 「현재를 유지하며 LangGraph를 추가하고 DB를 개선해서, 사건이 있으면 그 사건에 맞게 대사들이 쭉 뽑혀 나오게 하고, 실제로 테스트해 보자.」

사건 표의 사건 하나를 주면 **모든 비트 · 모든 선택지(규칙 점수 +5·0·−5) · 나오는 모든 히로인**의 반응 대사가 한 번의 실행으로 후보 대기열까지 나온다. **기존 검사는 하나의 구현으로 남는다**(형식 파서, 말투 검사, 점수·꼬리표 검사, 두 경로 검토, 읽기, 내보내기 필터, 승격 job). 그래프는 순서와 호출 예산만 맡는다.

**모델이 판단하는 두 단계는 묶지 않는다.** 첫 판은 한 사건을 한 번에 생성하고(`heroine_reaction.v7`) 한 사건을 한 번에 읽었는데(`editor_reading.v4`), 줄이 덜 자연스러워서 Founder가 되돌리기를 확정했다(2026-11-29). 지금은 **생성은 히로인 × 비트마다 1회**(`heroine_reaction.v8` = v5 글 그대로 + −5 한 문장), **읽기는 후보마다 1회**(`editor_reading.v5`, `revise`이면 모든 판의 전체 수정 줄)다. 호출 수가 오늘의 흐름과 비슷한 것은 의도다: 줄을 쓰고 읽는 판단은 한 줄씩 해야 한다. 그래프가 더하는 것은 순서·재시도·실행 기록·사람 결정 중단이다.

**자동 검토도 바뀌었다**(Founder 승인): `manuscript_gate.v2`는 다섯째 축 「자연스러움」(`natural`)을 더하고, 점수가 3 이하인 줄은 기계 거절이 아니라 사이트의 「사람 확인」으로 간다.

```mermaid
flowchart TB
  CTX["context · 0회<br/>사건·비트·선택지·규칙 계획·관계·말투·페르소나 고정"] --> GEN["generate · 히로인 × 비트마다 1회<br/>(나란히) heroine_reaction.v8"]
  GEN --> CHK["checks · 0회<br/>형식 · 말투 · 점수 · 꼬리표"]
  CHK -- "형식이 틀린 호출" --> RET["retry_format · 그 호출마다 최대 1회<br/>오류를 정정 문단으로"]
  RET --> CHK
  CHK -- "말투가 막은 줄" --> REG["regen_line · 줄마다 1회<br/>그 선택지만, 사유와 함께"]
  REG --> CHK
  CHK --> REV["review · 사건 1회<br/>manuscript_gate.v2 (+자연스러움)"]
  REV -- "−5 줄이 있을 때만" --> SEC["review_second · Claude 1회<br/>−5 줄 (F127)"]
  SEC --> RD["read · 후보마다 1회<br/>editor_reading.v5 · 전체 수정 줄"]
  REV --> RD
  RD -- "읽기가 reject한 줄" --> REG
  RD --> EXP["export · 0회<br/>gate export"]
  EXP --> HUM(["human · 중단<br/>사이트 결정을 기다림<br/>사람 확인 줄은 점수·메모와 함께"])
  HUM -- "collab pull --accept-reviews 뒤 resume" --> PRO["promote · 0회<br/>gate promote job → seed-scenes → yeardb export → verify"]
```

## 호출 수

모델 호출 수를 센다. 오늘의 흐름(후보 하나 · 비트 하나씩)과 그래프는 호출 구조가 같고, 그래프는 재시도와 다시 쓰기를 더한다.

| 단계 | 오늘 | 그래프 |
|---|---|---|
| 생성 | 히로인 × 비트마다 1회 | 히로인 × 비트마다 **1회**(나란히) |
| 검토 | 사건당 1회 | 사건당 **1회** |
| 두 번째 경로(−5) | `--needs-second` 사건당 1회 | −5 줄이 있을 때만 **1회** |
| 읽기 | 후보마다 1회 | 후보마다 **1회** |
| 재시도·다시 쓰기 | 사람이 다시 부름 | 형식이 틀린 호출마다 최대 1회, 말투가 막은 줄마다 최대 1회 |

| 사건 | 줄 | 오늘 | 그래프 (이번 실행) |
|---|---|---|---|
| 모아 첫 만남 `ev.2024-04.m16.meet` | 6 | 생성 2 + 검토 2 + 읽기 6 = **10** | **11** = 생성 2 · 검토 1 · Claude 1 · 읽기 6 · 다시 쓰기 1, 634.8초 |
| 7월 `ev.2024-07.summer`, 3명 | 33 | 생성 12 + 검토 2 + 읽기 33 = **47** | **50** = 생성 12 · 형식 재시도 3 · 검토 1 · Claude 1 · 읽기 31 · 다시 쓰기 2, 2379.5초 |

(첫 판의 묶은 호출은 4와 6이었다. 줄이 덜 자연스러워 되돌렸다. 7월은 33줄 계획 중 31줄이 들어왔다: 루아 b2의 형식 재시도가 한 번 더 틀렸다.)

## 노드 · 기존 코드

| 노드 | 종류 | 부르는 기존 코드 | 하는 일 |
|---|---|---|---|
| `context` | 결정적 | `event_table`, `packet.build_packet_object`, `persona` | 사건 표 행·비트·선택지·규칙 점수 계획·나오는 역할·관계·말투·페르소나·프롬프트 해시를 고정. 같은 해시 = 같은 스레드 |
| `generate` | 모델(grok-4.6 xhigh) | `beatgen.prepare`·`call`, 프롬프트 `heroine_reaction.v8` | **히로인 × 비트마다 1회**, 나란히. 장면 패킷 v3(편집 규칙 블록·modelContext 없음), 프롬프트는 v5 글 + −5 한 문장 |
| `checks` | 결정적 | `output.validate_parsed`(F001~F021), `ingest.ingest_run`(말투·규칙 점수·꼬리표) | 한 호출이 틀려도 다른 호출은 들어간다 |
| `retry_format` | 모델 | `beatgen.prepare(correction=…)` | 형식이 틀린 호출만, 오류 코드를 정정 문단으로 최대 1회(정정 문단은 입력 해시에 묶임) |
| `review` | 모델 | `gate.cmd_review`, 프롬프트 `manuscript_gate.v2` | 사건 1회. 검사를 통과한 후보만 |
| `review_second` | 모델(Claude opus 5.5 xhigh) | `gate.cmd_review(needs_second=True)` | −5 후보 중 `needs_second_review`인 것만 1회. 두 경로 규칙은 `review_state` 한 곳 |
| `read` | 모델 | `gate.read_candidates`·`cmd_read`, 프롬프트 `editor_reading.v5` | **후보마다 1회**, 나란히. `revise`이면 후보가 가진 모든 판의 전체 수정 줄(판마다 같은 수정, 각 판의 말투). 수정 줄은 모든 판의 말투 재검사를 지난다 |
| `regen_line` | 모델 | `beatgen.prepare(correction=…, only=…)` | 말투·규칙이 막은 줄과 읽기가 reject한 줄을 그 줄이 속한 (히로인, 비트) 호출로 한 번만 다시 쓴다. 옛 후보는 기계 거절(`review_log`) |
| `export` | 결정적 | `gate.cmd_export` | 현재 읽기 프롬프트(`editor_reading.v5`)의 읽기를 가진 후보만 |
| `human` | 중단 | LangGraph `interrupt` | 사이트 결정을 기다린다. 재개는 `collab pull --accept-reviews`(시드 권한) 뒤 `graph resume` |
| `promote` | 결정적 | `gate.cmd_promote`(DB-06 job), `seed-scenes`, `yeardb export`, `db.tools.verify` | 결정된 통과 후보를 승격하고 job을 실행 기록에 잇는다 |

## 자동 검토 v2와 「사람 확인」

- **다섯째 축 `natural`**: 한국어가 말로 자연스러운가. 어색한 낱말·동사, 조사·어미, 번역투, 서술이 말에 샘, 이유 없이 끼운 사물, 억지 비유. v1의 「문체 취향으로 지적하지 말라」는 면제는 이 축에서 뺐다(두 자연스러운 표현 사이의 취향만 면제). `misfit`은 fail이고, `weak`는 판정은 pass여도 점수가 3 이하로 내려간다(자연스러움이 점수에 든다).
- **`needs_human`(사람 확인)**: 판정이 pass여도 **현재 프롬프트의 검토 점수가 3 이하**이면(−5는 두 경로 중 낮은 쪽) 자동 상태가 `needs_human`이다. 기계 거절이 아니고 다시 쓰지도 않는다. 사이트에 검토자 메모와 함께 「사람 확인」으로 표시된다. 계산은 `gate.review_state` 한 곳이고 `gate list` · `export` · `decide` · `promote` · `review verify`가 같은 값을 읽는다.
- **우선순위**: fail > 두 번째 경로 필요 > 사람 확인 > pass.
- **사람 결정이 해소다(F127과 같은 결)**: `needs_human` 줄은 `--over-auto` 없이 결정·승격할 수 있다(사람의 승인이 곧 확인). 기계 fail 줄을 승격하려면 `--over-auto`가 그대로 필요하다.
- **현재 프롬프트 규칙**: 검토 행은 `prompt_id`를 기록한다(비어 있으면 v1). 자동 상태는 **현재 프롬프트(`manuscript_gate.v2`)의 검토만** 본다. v1 검토는 남지만 상태 계산에는 들어가지 않고, 결정은 그 결정을 한 검토의 프롬프트로 본다. 그래서 v1로만 검토된 후보는 자동 검토가 없는 것으로 보고, 사이트·`gate export`에 가지 않으며 `gate review`로 v2 검토를 받아야 한다.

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
- 내보내기 필터(감사 5번): 읽기 프롬프트가 현재(`editor_reading.v5`)일 때만 사이트에 간다. 옛 읽기(v1~v4)는 남지만 내보내지 않는다. 규칙 해시를 읽는 프롬프트(v3·v4)의 읽기는 `gate_reading.rules_hash`를 남긴다.
- `decidedBy`(감사 8번): 사이트 결정은 변경함 `author`를 `gate_decision.reviewer`에, `collab pull`을 돌린 계정은 `actor`(승격 줄의 `pulledBy`)에 남는다.
- 본문 단위 자리: 후보 `unit_kind`(`reaction` · `narration` · `option_text` · `conclusion`, 기본 reaction). 지금은 `reaction`만 만든다. 모두 더하기만이다.

## 이번에 바뀐 점

- 새: `graph.py`(LangGraph 진입), `graphnodes.py`, `beatgen.py`(한 비트 생성), `graphdb.py`, 프롬프트 `heroine_reaction.v8`·`editor_reading.v5`·`manuscript_gate.v2`, 시험 `test_line_batch`·`test_line_graph`. 첫 판의 `batch.py`·`readbatch.py`(v7·v4)는 쓰지 않는 선택 길로 남는다.
- 고침: `gate.py`(검토 v2 · `needs_human` · 읽기 v5 · 현재 프롬프트 규칙 · 읽기 필터 · `reviewer`), `packet.py`(`prepare_packet`의 정정 문단), `ingest.py`(`only_options`), `linereview.py`(축), 사이트 `app.js`·`styles.css`(「사람 확인」), `store`(`unit_kind`).

## 알아야 할 것

- **한 줄을 쓰는 것과 읽는 것은 묶지 않는다.** 첫 판의 묶은 호출은 호출 수는 줄었지만 줄이 덜 자연스러웠다. 되돌리면서 호출 수는 오늘의 흐름과 비슷하다.
- **만들지 않는 칸이 있다.** 스테이지 분할 비트(7월 b5: 호감 단계마다 반응이 갈리는데 원고·시드에 단계 칸이 아직 없다. DB-03, `linesonly` R012)와 규칙 점수가 없는 선택지(7월 b2 a: 기억 선택지)는 후보로 만들지 않는다. 승격할 자리나 점수가 없기 때문이다.
- **규칙 점수가 없는 선택지를 모델에 묻는 것이 형식 오류를 낸다.** 7월 b2 세 호출이 `affectionDelta: null`로 F005를 냈고(오늘의 `generate`도 같다), 한 번 다시 불러 둘은 풀리고 루아 b2는 같은 오류로 두 줄이 비었다. 점수가 없는 선택지를 패킷에서 빼는 것을 제안한다(검토할 것 2).
- **새 후보는 이미 승격된 줄과 같은 칸에 `pending`으로 들어온다.** 사이트에서 통과시키면 기존 `gate promote`가 이전 줄을 교체하고 `gate revert`로 되돌릴 수 있다. 이번 실행은 아무것도 승인·승격·결정하지 않았다.
- **그래프는 `python3.14`에서만 돈다.** LangGraph가 그 해석기에만 있다. 나머지 `agentq` 도구와 노드 코드는 어느 Python에서도 돈다.
- **검토는 초안, 읽기 수정은 그 뒤.** 읽기가 고친 줄은 다시 검토하지 않는다(오늘의 흐름도 같다). 읽기 수정이 말투 재검사를 못 넘으면 그 후보는 사이트에 가지 않는다(7월 `#82`).
- **배포는 병합 전에 했다**(옛 코드 `gate export`가 이 브랜치의 내보내기와 같은 36건을 낸다는 것을 대기열 사본에서 확인했다). **한 가지 다르다**: 옛 코드는 `needs_human`을 모르므로 「사람 확인」 열 줄이 병합 전 사이트에는 `pass`로 보이고 라벨이 없다(점수·메모는 그대로). 병합 뒤 메인 체크아웃에서 다시 배포하면 붙는다.
- 사이트·`gate export`는 현재 읽기 프롬프트(`editor_reading.v5`)로 읽은 후보만 보인다.

## 검토할 것

1. 스테이지 분할 비트의 반응을 어떻게 원고·시드에 둘지(본문 생성 PR의 선행 일).
2. 규칙 점수가 없는 선택지를 비트 패킷에서 뺄지, 재시도 안내에 「점수 없는 선택지는 0」을 적을지.
3. 점수 3 이하 → 사람 확인의 문턱과 자연스러움 축이 지금 정도로 엄한지(37줄 중 13줄에 걸림, 사람 확인 10줄).
4. 기계 거절(말투가 막은 줄·읽기가 reject한 줄을 한 번 다시 쓴 뒤)의 범위가 지금 정도면 되는지.

## 문서

- [기능명세](docs/specs/FUNCTIONAL_SPEC.md)
- [요구사항](docs/specs/REQUIREMENTS.md)
- [아키텍처](docs/ARCHITECTURE.md)
- [DB 아키텍처](docs/DB_ARCHITECTURE.md)
- [제작 지도](docs/design-book/db-graph.html)
