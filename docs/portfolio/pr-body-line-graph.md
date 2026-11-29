## 무엇
Founder 목표(2026-11-29): 「현재를 유지하며 LangGraph를 추가하고 DB를 개선해서, 사건이 있으면 그 사건에 맞게 대사들이 쭉 뽑혀 나오게 하고, 실제로 테스트해 보자.」

**기본 길은 v5 때의 길이다**(Founder 2026-11-29, 최종). 줄 품질을 프롬프트를 늘리거나 초안을 여럿 쓰고 고르는 것으로 얻으려던 이전 판(−5 한 문장의 v8, best of 3)은 되돌렸다.

1. **생성**: 히로인 × 비트마다 모델 1회, **초안 하나**, 프롬프트 `heroine_reaction.v5` 그대로. 규칙 점수가 없는 선택지는 패킷에서 뺀다(F005가 날 수 없다).
2. **검토는 걸러내기만 한다**(`manuscript_gate.v3`, 사건 1회): 점수 계급(+5·0·−5)마다 기준이 다른 `tone`과 자연스러움 축. fail인 줄은 검토자의 글을 붙여 **한 번만 다시 쓰고**, 점수 3 이하는 「사람 확인」으로 사이트에 간다. 초안 사이의 선택에는 쓰지 않는다.
3. **읽기**(`editor_reading.v7` = v5 때의 읽기 `editor_reading.v1`의 글, 후보마다 1회): 판마다 고친 줄을 낸다. 그 수정은 **사이트에 초안 옆 제안 줄**로 가고 사람이 결정한다(읽기가 줄을 마음대로 바꾸지 않는다).
4. **효율을 잰다**: 호출·벽시계·직렬 시간·토큰(grok은 이벤트, Claude는 영수증)·캐시 적중·재시도 이유(길/형식)를 `graph_step`에 남기고 보고에 `EFFICIENCY`로 보인다. 모델 입력 글은 하나도 바꾸지 않았다. 길 실패는 같은 입력으로 다시, 형식 실패는 정정 문단을 붙여 다시 부른다.
5. best of N(`--drafts N`, `--draft-base B`)은 선택으로 남아 있다(기본 아님).

6. **LangGraph 그래프**(`python3.14 -m db.tools.agentq.graph run --event <사건 ID>`): 사건 표의 사건 하나를 주면 모든 비트 · 모든 선택지(+5·0·−5) · 나오는 모든 히로인의 반응 대사 후보가 한 번의 실행으로 후보 대기열까지 나온다. 기존 검사는 하나의 구현으로 남는다(형식 파서 · 말투 검사 · 점수·꼬리표 검사 · 두 경로 검토 · 읽기 · 내보내기 필터 · 승격 job). 그래프는 순서와 호출 예산만 맡는다. SQLite 체크포인트(`graph.db`)로 멈춘 노드에서 이어 가고 같은 입력은 입력 해시 캐시로 호출 0이다.
7. **DB 개선**(더하기만, `review verify`가 읽음): `graph_run`·`graph_step`·`graph_candidate`(그래프 판 `line_graph.v4`), 내보내기 필터(현재 읽기 프롬프트 `editor_reading.v7`, 감사 5번), `decidedBy`는 검토자 이름이고 계정은 따로(감사 8번), 후보 `unit_kind`, 검토 행의 `prompt_id`.
8. **실제 실행**(grok-4.6 xhigh, 두 번째 경로 claude-opus-5-5 xhigh): 모아 첫 만남(`ev.2024-04.m16.meet`)과 7월(`ev.2024-07.summer`)을 사람 결정 중단 지점까지 새로 돌렸고(후보 219~259) 사이트를 배포했다. **아무것도 승인·승격·결정하지 않았다.** 이전 판의 후보 39건(102~218)은 철회했다(승인·승격 줄은 그대로).

## 설계도
- 펼쳐 보기(비공개 페이지): https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#line-graph (이 판으로 재게시하지 않았다)
- 저장소 안 장: `docs/design-book/parts/line-graph.md` · 실행 기록: `docs/portfolio/2026-11-29-line-graph.md` · 위키: `docs/wiki/rules/line-graph.md`

```mermaid
flowchart TB
  CTX["context · 0회<br/>사건·비트·선택지·규칙 계획·관계·말투·페르소나 고정"] --> GEN["generate · 히로인 × 비트마다 1회 (나란히)<br/>초안 하나 · heroine_reaction.v5 그대로"]
  GEN --> CHK["checks · 0회<br/>형식 · 말투 · 점수 · 꼬리표"]
  CHK -- "호출이 실패 / 답이 형식 오류" --> RET["retry_format · 호출마다 최대 1회<br/>길 실패 = 같은 입력 · 형식 실패 = 정정 문단"]
  RET --> CHK
  CHK -- "어떤 초안도 검사를 못 넘은 칸" --> REG["regen_line · 칸마다 1회"]
  REG --> CHK
  CHK --> REV["review · 사건 1회<br/>manuscript_gate.v3 · 걸러내기만"]
  REV -- "−5 줄이 있을 때만" --> SEC["review_second · Claude · 1회<br/>같은 프롬프트 (F127)"]
  SEC --> SEL["select · 0회<br/>검토가 fail한 줄을 알림"]
  REV --> SEL
  SEL -- "fail한 줄" --> REG
  SEL --> RD["read · 후보마다 1회 (나란히)<br/>editor_reading.v7 · 판마다 고친 줄"]
  RD -- "답이 실패한 읽기" --> RD
  RD -- "읽기가 reject한 줄" --> REG
  RD --> EXP["export · 0회<br/>gate export · 수정 = 제안 줄"]
  EXP --> HUM(["human · 중단<br/>점수 3 이하는 「사람 확인」"])
  HUM -- "collab pull --accept-reviews 뒤 resume" --> PRO["promote · 0회<br/>gate promote job → seed-scenes → yeardb export → verify"]
```

### 호출 수: 오늘의 흐름과 그래프

「오늘」은 이 PR 전의 명령이 같은 줄을 만들 때 부르는 횟수를 센 값이다(실행해 재지 않았다). 그래프 열은 이번 실제 실행이다. 늘어난 호출은 걸러내기와 재시도뿐이다.

| 사건 | 칸(줄) | 오늘 | 그래프 (이번 실행) | 벽시계 / 직렬 |
|---|---|---|---|---|
| 모아 첫 만남 `ev.2024-04.m16.meet` | 6 | 생성 2 + 검토 1 + Claude 1 + 읽기 6 = **10** | **13** = 생성 2 · 검토 2 · Claude 2 · 다시 쓰기 1 · 읽기 6 | 881.6초 / 1216.3초 |
| 7월 `ev.2024-07.summer` (히로인 3명) | 33 | 생성 12 + 검토 1 + Claude 1 + 읽기 33 = **47** | **54** = 생성 12 · 검토 2 · Claude 2 · 다시 쓰기 1 · 읽기 37(33 + 재호출 4) | 2240.3초 / 7123.7초 |

### 효율: 잰 것

| 노드 | 사건 | 호출 | 벽시계 초 | 직렬 초 | 입력 토큰 | 출력 토큰(추론) | 캐시 읽기 | 캐시 적중 |
|---|---|---|---|---|---|---|---|---|
| generate | 모아 | 2 | 137.4 | 236.1 | 44463 | 16986(16159) | 640 | 0 |
| generate | 7월 | 12 | 494.6 | 2173.0 | 144529 | 118911(114351) | 112640 | 0 |
| review | 모아 | 2 | 292.2 | 290.8 | 37631 | 19774(18760) | 1024 | 5 |
| review | 7월 | 2 | 382.3 | 381.2 | 47914 | 29232(26793) | 12928 | 32 |
| review_second | 모아 | 2 | 52.0 | 51.4 | 4 | 4195(–) | 0 | 0 |
| review_second | 7월 | 2 | 182.7 | 181.9 | 4 | 18156(–) | 0 | 0 |
| regen_line | 모아 | 1 | 95.9 | 95.8 | 22268 | 6820(6421) | 512 | 0 |
| regen_line | 7월 | 1 | 131.4 | 131.2 | 19837 | 8809(8436) | 1408 | 0 |
| read | 모아 | 6 | 301.8 | 542.2 | 71686 | 37219(35633) | 59520 | 0 |
| read | 7월 | 37 | 1048.3 | 4256.4 | 498701 | 247232(237622) | 694016 | 0 |
| **합계** | 모아 | 13 | 881.6 | 1216.3 | | | | 5 |
| **합계** | 7월 | 54 | 2240.3 | 7123.7 | | | | 32 |

- 길 실패 0 · 형식 재시도 0 · 읽기 재호출 4(7월: 답 앞의 서술로 `F002`, JSON은 정상). 캐시 적중: 검토 5(모아)·32(7월). grok 출력 토큰의 95~96%가 추론이다. Claude(둘째 길) 비용: 모아 $0.35 · 7월 $0.81.
- **줄일 곳**(제안, 아무것도 적용하지 않았다; 근거와 위험은 설계도 장 「줄일 곳」): ① 일꾼 수를 호출 수에 맞춘다(모아 읽기 302 → 약 158초, 7월 일꾼 8이면 약 −600초) ② 읽기를 검토와 함께 돌린다(모아 약 −23%, 7월 약 −31%) ③ Claude 둘째 길을 첫 검토와 함께 부른다(모아 −52초, 7월 −183초, 호출 수 같음) ④ 읽기 답의 앞 서술을 허용한다(7월 호출 −4, 벽시계 −192초; 파서 계약 변경) ⑤ 읽기·검토의 추론 노력을 낮춘다(품질 A/B 전에는 하지 않음) ⑥ 같은 앞부분 호출은 먼저 하나로 캐시를 데운다(토큰만).

### 결과

| 항목 | 모아 | 7월 | 합 |
|---|---|---|---|
| 칸(고른 줄) | 6 | 33 | 39 |
| 검토 grok 통과 / 실패 (첫 검토) | 5 / 1 | 32 / 1 | 37 / 2 |
| 검토 fail → 한 번 다시 씀 → 점수 | #222 → #225 (G3/C3) | #230 → #259 (G3/C3) | 2 |
| 줄의 상태: 통과 / 사람 확인 | 4 / 2 | 23 / 10 | 27 / 12 |
| 읽기 pass / revise (수정 제안) / reject | 1 / 5 / 0 | 16 / 17 / 0 | 17 / 22 / 0 |
| 읽기 재호출(답 실패) | 0 | 4 | 4 |
| 사이트로(후보 번호) | 6 (219~225) | 33 (226~259) | 39 (219~259) |

### 칸마다: 초안 → 읽기의 제안 → v5 때 (모아 모든 칸 · 새얀 b3)

「v5 때」는 같은 칸의 이전 후보(모아 #16~#21, 새얀 b3 #7~#9)와 그때 사람의 결정이다. 줄은 한 판만 적는다(모아 해요체, 새얀 반말). 7월 33칸 전체는 `docs/portfolio/2026-11-29-line-graph.md`에 있다.

| 칸 | 점수 | 초안 (이번 실행) | 검토 | 읽기: 제안 줄 | v5 때: 초안 → 읽기 → 사람 결정 |
|---|---|---|---|---|---|
| 모아 b1a #219 | +5 | 맞아요, 적어 둔 대로 가는 게 마음이 놓여요. 같이 정해 주셔서 고마워요. | G5 통과 | **제안** 맞아요, 적어 둔 대로 가면 마음이 놓여요. 같이 정해 주셔서 고마워요. | #16 그래요, 원래 순서대로면 저도 마음이 놓여요. 적어 둔 대로 같이 가요. → 통과 → 그대로 승인 |
| 모아 b1b #220 | -5 | 지금 순서를 바꾸면 다음이 잘 안 보여요. 마음이 조금 급해지네요. | G3/C2 사람 확인 | **제안** 지금 순서를 바꾸면 다음이 안 보여서요. 마음이 조금 급해지네요. | #17 지금 바꾸면 손이 꼬일 것 같아서요. 적어 둔 순서부터 가면 안 될까요? → 「손이 꼬일」→「일이 꼬일」 제안 → 제안대로 고쳐 승인: 지금 바꾸면 일이 꼬일 것 같아서요. 적어 둔 순서대로 가면 안 될까요? |
| 모아 b1c #221 | +0 | 아직 어느 쪽이 나은지 잘 모르겠어요. 일단 이 종이부터 같이 볼게요. | G5 통과 | **제안** 아직 어느 쪽이 나은지 잘 모르겠어요. 일단 이 종이 천천히 같이 볼게요. | #18 천천히 보셔도 돼요. 어느 쪽이 나을지, 같이 정해 주면 좋겠어요. → 「같이 정하면 좋겠어요」 제안(재읽기는 통과) → 초안 그대로 승인 |
| 모아 b2a #225 (검토 fail #222를 다시 씀) | -5 | 제가 글씨 사이를 못 맞춘 것 같아요. 다시 고칠게요. | G3/C3 사람 확인 | **제안** 제가 글씨 간격을 못 맞춘 것 같아요. 다시 고쳐 볼게요. | #19 제가 간격을 덜 봤나 봐요. 다시 맞춰 볼게요. → 「덜 봤나」→「잘 못 봤나」 제안 → 제안대로 고쳐 승인: 제가 간격을 잘 못 봤나 봐요. 다시 맞춰 볼게요. |
| 모아 b2b #223 | +5 | 손으로 만든 느낌을 알아봐 주시니까 고마워요. 마음이 놓이네요. | G4 통과 | **제안** 손으로 만든 걸 알아봐 주시니까 고마워요. 마음이 놓여요. | #20 손으로 붙인 티가 나서 걱정했어요. 그렇게 봐 주시니 정말 고마워요! → 통과 → 그대로 승인 |
| 모아 b2c #224 | +0 | 천천히 보셔도 괜찮아요. 저도 이쪽에서 같이 볼게요. | G4 통과 | 통과 (제안 없음) | #21 이 쪽에서 보니까 또 다르네요. 천천히 보셔도 괜찮아요. → 통과 → 그대로 승인 |

| 칸 | 점수 | 초안 (이번 실행) | 검토 | 읽기: 제안 줄 | v5 때: 초안 → 읽기 → 사람 결정 |
|---|---|---|---|---|---|
| 새얀 b3a #231 | +5 | 와, 바로 그거지! 이 더운 날에 다 같이 들어가면 분위기 장난 아닐걸. | G4 통과 | **제안** 와, 바로 그거지! 이 더위에 다 같이 들어가면 분위기 장난 아닐걸. | #7 와, 더운데 거긴 딱이지! 지금 다 같이 들어가자. → 「와, 더운데 노래방이 딱이지! 자, 지금…」 제안 → 고쳐 승인: 와, 더운데 거긴 딱이지! 자, 지금 다 같이 들어가자. |
| 새얀 b3b #232 | -5 | 어, 그래 조용한 데도 괜찮지. 저 간판 보고 좀 아쉽긴 하다. | G3/C2 사람 확인 | **제안** 어, 그래. 조용한 데도 괜찮지. 저 간판 보니까 좀 아쉽긴 하네. | #8 아, 그래. 노래방은 다음에 해도 되지. → 거절 → 거절 |
| 새얀 b3c #233 | +0 | 아, 그럼 원하는 사람만 가면 되지. 난 아직 저 앞이 궁금하긴 해. | G4 통과 | 통과 (제안 없음) | #9 음, 그럼 각자 정하자. 난 저 간판 쪽에서 기다릴게. → 통과 → 그대로 승인 |

읽기의 제안 22줄 가운데 11줄은 바뀐 어절이 2개 이하, 17줄은 3개 이하이고 5줄은 4개 이상이다(새얀 b1 a −5가 8어절). v5 때의 제안은 한 낱말이었다.

### 사람 확인으로 가는 줄 12개
`#220 #225`(모아 b1 b · b2 a, 둘 다 −5, 사람이 고친 v5 때 두 줄과 같은 칸) · `#226 #227 #232 #235`(새얀 b1 a · b1 b · b3 b · b4 b) · `#241 #245`(루아 b2 c · b4 a) · `#248 #249 #252`(나츠 b1 a · b1 b · b2 c) · `#259`(새얀 b2 c, 다시 쓴 줄). 열 줄은 −5, 둘(#227 0, #249 +5)은 점수에 비해 굳거나 기쁜 티가 없다는 지적이다. 메모 전체는 실행 기록에 있다.

## 알아야 할 것
- **플레이어에게 보이는 변화: 없음.** 후보가 대기열에 `pending`으로 들어왔을 뿐 원고·시드·게임 파일은 바뀌지 않았다. 이미 승격된 줄과 같은 칸의 새 후보가 있다: 사이트에서 통과시키면 기존 `gate promote`가 이전 줄을 교체하고 `gate revert`로 되돌릴 수 있다.
- **읽기의 수정은 사이트의 제안 줄이다.** 읽기가 고친 22줄(−5 줄 9줄 포함)은 초안 옆에 제안으로 보이고 사람이 가져가거나 버린다. 「감정을 약하게 하지 않는다」를 지키게 하는 문장(v6)은 이 길에서 쓰지 않으므로 −5 줄의 제안은 사람이 본다.
- **새 초안은 새 입력이다.** v5 입력 해시가 이전 승인된 줄(#7~#21)과 바이트까지 같아서 그대로 부르면 캐시가 승인된 줄을 돌려준다. `--draft-base 3`으로 초안 번호를 달리했다(프롬프트 글은 그대로).
- **「사람 확인」 라벨은 병합 뒤에 사이트에 붙는다.** 사이트는 메인 체크아웃의 옛 코드(`1b48ea9`)로 배포했다. 옛 코드의 `gate export`는 같은 39건을 내지만 `needs_human`을 몰라 열두 줄을 `pass`로 낸다(점수와 메모는 그대로; 대기열 사본에서 두 코드의 내보내기를 비교해 `auto.verdict`만 다름을 확인하고 배포했다). 병합 뒤 메인 체크아웃에서 다시 배포하면 라벨이 붙는다.
- **이번 실행에는 네트워크 오류가 없었다.** 그래서 두 실행 모두 끝까지 오프라인 재생된다(호출 0). 길 실패(같은 입력으로 다시)와 형식 실패(정정 문단)를 가르는 규칙은 시험으로 확인했고 이번 실행에서는 나오지 않았다.
- **모아의 첫 시도는 디스크가 가득 차서 끊겼다**(`context` 뒤, 모델 호출 0). 같은 명령을 다시 불러 체크포인트에서 이어 갔다.
- **만들지 않는 칸이 있다**: 스테이지 분할 비트(7월 b5, DB-03)와 규칙 점수가 없는 선택지(7월 b2 a). 후자는 생성 패킷에서 뺐으므로 F005가 날 수 없고 보고에 `NOT_GENERATED`와 이유로 적힌다.
- **현재 프롬프트 규칙**: 자동 상태는 현재 검토 프롬프트(`manuscript_gate.v3`)의 검토만 본다. v1·v2로만 검토된 후보는 자동 검토가 없는 것으로 보고 사이트·`gate export`에 가지 않는다. 옛 검토 행은 남는다.
- **「사람 확인」은 사람의 결정이 해소다.** `needs_human` 줄은 `--over-auto` 없이 결정·승격할 수 있다(기계 fail 줄은 `--over-auto` 필요). F127과 같은 결이다.
- **사이트를 병합 전에 배포했다**(https://miyeonsi-collab.vercel.app, `review` 39건: 후보 219~259, 읽기 pass 17 · revise 22). 이전 판의 102~218은 사이트에서 빠졌다. 메인 체크아웃은 건드리지 않았다.
- **사람이 결정한 뒤**: `MIYEONSI_SEED_AUTHORITY=db-seed python3 -m db.tools.collab pull --accept-reviews` → `python3.14 -m db.tools.agentq.graph resume --event <사건 ID>`.
- **그래프는 `python3.14`에서만 돈다.** LangGraph가 그 해석기에만 설치돼 있다. 나머지 `agentq` 도구와 노드 코드는 어느 Python에서도 돈다.
- **DB 변경(공유 `agent.db`)은 더하기만**: 표 셋(`graph_*`), 열 넷(`candidate.unit_kind`, `gate_reading.rules_hash`, `gate_decision.reviewer`, `gate_review.prompt_id`), 슬롯 유일 색인 둘에 `unit_kind`, 검토 유일 색인에 `coalesce(prompt_id, 'manuscript_gate.v1')`. `user_version` 3 그대로, 시드·세이브 영향 없음.
- **프롬프트**: `heroine_reaction.v5`(기본, 그대로), `heroine_reaction.v8`(기록, 읽지 않음), `manuscript_gate.v3`(기본)·`v2`, `editor_reading.v7`(기본, v1 글에서 형식 설명 네 줄만 다름)·`v6`·`v5`. 쓰지 않는 선택 길로 `heroine_reaction.v7`·`editor_reading.v4`(`batch.py`·`readbatch.py`)가 남는다.
- **Ren'Py는 실행하지 않았다.** `.env` 파일은 열지 않았고(배포 스크립트가 안에서 읽는다), 원격 쓰기는 사이트 배포뿐이다.
- **제작 지도**: 흐름 노드 「줄 그래프」·「gate」·「read」 설명과 항상 확인할 것, DB 아키텍처 3-3c 갱신. 사건·비트 그래프 변경 없음.

## 바뀐 것
- 설계·코드: `db/tools/agentq/graph.py`(`efficiency` 보고 · `--drafts`·`--draft-base` · 매니페스트의 `recorded`), `graphnodes.py`(생성 초안 하나 · `select`(걸러내기) · 검토 fail 다시 쓰기 · 호출 측정 · 읽기 재호출), `graphdb.py`(`line_graph.v4`, 측정 열), `runner.py`(`usage_of`), `beatgen.py`(초안 · 점수 없는 선택지 제외), `gate.py`(검토 v3 · 읽기 v7 기본 · 판마다 고친 줄 검증), `packet.py`(`scored_only` · `draft` · 정정 문단), `linereview.py`, 프롬프트 `editor_reading.v7.md`(새), `manuscript_gate.v3.md`, 이전 PR 커밋에서 이어진 `batch.py`·`readbatch.py`·`ingest.py`·`output.py`·`store.py`·`verify.py`·사이트 `app.js`·`styles.css`.
- 기능명세 `FS-LGR-01~18` / 요구사항 `FR-LGR-01~17`·`NFR-LGR-01·02` / 아키텍처 「줄 그래프 구조」 / DB 아키텍처 3-3c / 설계도 장 `line-graph` · `editor-reading` · `local-edit-revisions` · `review-gate` / 위키 / 제작 지도 / 진행 방식 표 15행 / `db/README.md`
- 데이터: 실제 실행 녹음(`db/tests/fixtures/agentq_canned/`)과 `line-graph-runs.json`(이전 판의 녹음은 지움)
- 시험: `test_line_graph`(`FinalChain` · 길/형식 실패 · 호출 측정 · 읽기 재호출 · `RecordedRuns` 두 사건 끝까지 재생), `test_line_batch`, `test_review_gate`, `test_generation_pipeline`, `test_model_context`

## 확인
`scripts/premerge.sh` (python3.15):

```
 #  step                              status  exit    sec  detail
 1  yeardb check                      PASS       0    0.6  OK: seed export is byte-identical to renpy/phase3-year-runtime/game/data/story.notes.json
 2  migrate --check                   PASS       0    0.1  OK migration: seed_format_version=15 pending=0
 3  save_compat check                 PASS       0    0.3  save compatibility OK: 16 inventories, 2 released, 2 legacy, 10 migrations
 4  eventsys budget R1-R13            PASS       0    0.9  R1-R13 all PASS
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
16  unit: line batch                  PASS       0   18.3  OK
17  unit: line graph (python3.14)     PASS       0   54.4  OK
18  runtime phase9 scene_fill_flow    PASS       0    1.1  OK
19  runtime phase9 event_flow         PASS       0    3.1  OK
20  runtime phase9 save_contract      PASS       0    7.0  OK
21  runtime phase9 format5            PASS       0    6.2  OK
22  runtime phase7 all_event_modules  PASS       0    4.8  OK
23  runtime phase5 annual_module      PASS       0    6.4  OK

23 PASS, 0 FAIL, 0 HOLD, 0 SKIP in 105s; restored 1 rewritten file(s): renpy/phase3-year-runtime/evidence/phase5/annual-module-parity.json
```

- db 시험 전체: python3.15 `Ran 573 tests, OK (skipped=40)`(건너뜀에 그래프 시험 포함) · python3.14 `Ran 573 tests, OK (skipped=4)`.
- `review verify`: 새 실행 기록(`graph_run`·`graph_step`·`graph_candidate`)이 들어 있는 실제 대기열에서 OK(premerge 12단계).
- 실제 실행: 모아 13호출 · 7월 54호출(위 표). 오프라인 재생(`RecordedRuns`): 두 사건 모두 끝까지(호출 0).
- 안 한 것: Ren'Py 실행, 게임 화면 확인, 사이트 브라우저 조작(배포 스크립트의 응답 코드·설정 확인과 `site.json`의 후보 번호·개수 확인까지만), 사람 결정 이후의 승격(`promote` 노드)을 실제 저장소로 돌리는 것(임시 복사본으로만 시험), 설계도 아티팩트 재게시, 「줄일 곳」의 적용.

## 검토할 것 (결정 제안)
1. 「줄일 곳」 ①~④를 적용할지. ①·③은 모델 입력도 호출 수도 바꾸지 않는다. ②는 그래프 모양이 바뀐다. ④는 파서 계약(`F002`)이다. ⑤는 A/B 뒤에.
2. 읽기 제안이 길어지는 것(새얀 b1 a −5가 한 문장을 더함): 국소 수정 검사(`localedit`)를 기본 길에 표시용으로 되살릴지.
3. 점수 3 이하 = 사람 확인의 문턱과 「이름으로 말함 = weak」의 엄격함. 이번 열두 줄 가운데 열이 −5다.
4. 읽기 제안의 −5 줄은 사람이 본다. 감정 방향을 지키게 하는 문장(v6)을 다시 쓸지는 이번에 묻지 않았다.
5. 규칙 점수가 없는 선택지는 패킷에서 뺐다(기억 선택지는 반응을 만들지 않는다).
6. 스테이지 분할 비트의 반응을 어떻게 원고·시드에 둘지(본문 생성 PR의 선행 일).
7. `decidedBy` = 검토자 이름, `pulledBy` = `collab pull`을 돌린 계정. 이전 승격 줄은 그대로 둔다.
8. `unit_kind`를 슬롯 유일 색인에 넣었다. 본문 단위는 `option_id`·`cast_id`를 풀어 주는 자기 마이그레이션이 필요하다.
9. LangGraph를 기본 `python3`(3.15)에도 설치할지, 아니면 `python3.14`로 고정하고 `verify`가 SKIP하게 둘지.
10. `collab pull --accept-reviews`(시드 권한·자격 증명)는 그래프 밖에서 사람이 돌린다.

## 남은 일 (본문 생성 다음)
본문 생성(도입 · 비트 서술 · 선택지 글 · 결론)을 같은 길(`unit_kind`, 비트 패킷, 같은 `checks → review → select → read → export`)로 붙이는 것, 스테이지별 반응 칸, 본문 단위의 `option_id`·`cast_id` 완화 마이그레이션.

## 기대는 PR
없음(`main` `1b48ea9` 기준).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
