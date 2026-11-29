## 무엇
Founder 목표(2026-11-29): 「현재를 유지하며 LangGraph를 추가하고 DB를 개선해서, 사건이 있으면 그 사건에 맞게 대사들이 쭉 뽑혀 나오게 하고, 실제로 테스트해 보자.」

**Founder 결정 (2026-11-29, 이 PR에 반영)**
1. **생성 프롬프트는 `heroine_reaction.v5` 그대로**다. v8이 더한 −5 한 문장은 줄이 감정을 이름으로 말하게 해서(속상해요 · 아파요) 뺐다(v8 파일은 기록으로만 남고 읽히지 않는다). v5와 v8의 패킷은 바이트까지 같았고 차이는 그 한 문장과 표본 변동이었다.
2. **best of 3**: 한 (히로인, 비트)마다 독립 초안 셋(`sample_index` 0~2)을 쓰고, 검토가 모든 초안을 본 뒤 칸마다 검토 상태 → 점수 → grok 점수 → 낮은 초안 번호 순으로 하나를 남긴다. 남은 것만 읽혀 사이트로 간다. 나머지는 `superseded`(사유는 `review_log`), 고름은 `graph_step`에 기록.
3. **점수 계급마다 다른 기준의 검토**(`manuscript_gate.v3`): +5는 그녀의 목소리로 정말 기쁘고 플레이어가 방금 한 말에 반응(과장·일반 감사 아님), 0은 담담하고 장면을 이어 감(차갑지도 몰래 상처받지도 않음), −5는 서운함이 반응(주저·물러남·작은 반박·바뀐 계획)으로 드러나며 감정을 이름으로 말하면 적어도 weak, 그냥 받아들임은 misfit. 두 길(grok·Claude)이 같은 프롬프트이고 −5는 둘 다 필요(F127), 점수 3 이하는 「사람 확인」.
4. **읽기의 수정은 감정 방향을 약하게 하지 않는다**(`editor_reading.v6`: −5 줄은 상처를 지킨다, v5 파일은 그대로).
5. **규칙 점수가 없는 선택지는 생성 패킷에서 뺀다**(F005가 날 수 없다). 보고에 `NOT_GENERATED`와 이유로 적는다. 입력 해시가 바뀌어 다시 녹음했다.

1. **LangGraph 그래프**(`python3.14 -m db.tools.agentq.graph run --event <사건 ID>`): 사건 표의 사건 하나를 주면 모든 비트 · 모든 선택지(+5·0·−5) · 나오는 모든 히로인의 반응 대사 후보가 한 번의 실행으로 후보 대기열까지 나온다. 기존 검사는 하나의 구현으로 남는다(형식 파서 · 말투 검사 · 점수·꼬리표 검사 · F127 두 경로 검토 · 읽기 · 내보내기 필터 · DB-06 job의 승격). 그래프는 순서·재시도·실행 기록·사람 결정 중단만 맡는다.
2. **DB 개선**(더하기만, `review verify`가 읽음): `graph_run`·`graph_step`·`graph_candidate`(`select` 단계는 칸마다 초안 셋과 고른 후보를 남김), 내보내기 필터(현재 읽기 프롬프트 `editor_reading.v6`, 감사 5번), `decidedBy`는 검토자 이름이고 계정은 따로(감사 8번), 후보 `unit_kind`, 검토 행의 `prompt_id`(현재 프롬프트의 검토만 자동 상태를 계산).
3. **실제 실행**(grok-4.6 xhigh, 두 번째 경로 claude-opus-5-5 xhigh): 모아 첫 만남(`ev.2024-04.m16.meet`)과 7월(`ev.2024-07.summer`)을 사람 결정 중단 지점까지 다시 돌렸고 사이트를 배포했다. **아무것도 승인·승격·결정하지 않았다.** 이전 판의 후보 61~100(37건 대기 중)은 철회했다(승인·승격 줄은 그대로).

## 설계도
- 펼쳐 보기(비공개 페이지): https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#line-graph
- 저장소 안 장: `docs/design-book/parts/line-graph.md` · 실행 기록: `docs/portfolio/2026-11-29-line-graph.md` · 위키: `docs/wiki/rules/line-graph.md`

```mermaid
flowchart TB
  CTX["context · 0회<br/>사건·비트·선택지·규칙 계획·관계·말투·페르소나 고정"] --> GEN["generate · 히로인 × 비트 × 초안 3<br/>호출마다 1회 (나란히)<br/>heroine_reaction.v5 그대로"]
  GEN --> CHK["checks · 0회<br/>형식 · 말투 · 점수 · 꼬리표"]
  CHK -- "형식이 틀린 호출 (길 실패 포함)" --> RET["retry_format · 그 호출마다 최대 1회"]
  RET --> CHK
  CHK -- "어떤 초안도 검사를 못 넘은 칸" --> REG["regen_line · 칸마다 1회"]
  REG --> CHK
  CHK --> REV["review · 모든 초안 · 히로인마다 1회<br/>manuscript_gate.v3 (점수 계급 +5·0·−5 기준 + 자연스러움)"]
  REV -- "−5 초안이 있을 때만" --> SEC["review_second · Claude · 히로인마다 1회<br/>같은 프롬프트 (F127)"]
  SEC --> SEL["select · 0회<br/>칸마다 가장 나은 초안 하나<br/>나머지는 superseded"]
  REV --> SEL
  SEL --> RD["read · 고른 후보마다 1회<br/>editor_reading.v6 · 감정을 약하게 하지 않음"]
  RD -- "읽기가 reject한 줄" --> REG
  RD --> EXP["export · 0회<br/>gate export"]
  EXP --> HUM(["human · 중단<br/>점수 3 이하는 「사람 확인」"])
  HUM -- "collab pull --accept-reviews 뒤 resume" --> PRO["promote · 0회<br/>gate promote job → seed-scenes → yeardb export → verify"]
```

### 호출 수: 오늘의 흐름과 그래프

「오늘」은 이 PR 전의 명령이 같은 줄을 만들 때 부르는 횟수를 센 값이다(실행해 재지 않았다). 그래프 열은 이번 실제 실행이다. **호출 수가 늘어난 이유**: 줄 품질을 프롬프트 대신 초안 셋과 고르기에서 얻기로 해서 생성이 세 배이고 검토가 모든 초안을 본다. 읽기는 고른 후보마다 1회다.

| 사건 | 칸(줄) | 오늘 | 그래프 (이번 실행) | 시간 |
|---|---|---|---|---|
| 모아 첫 만남 `ev.2024-04.m16.meet` | 6 | 생성 2 + 검토 2 + 읽기 6 = **10** | **14** = 생성 6(2 비트 × 초안 3) · 검토 1 · Claude 1 · 읽기 6 | 925.1초 |
| 7월 `ev.2024-07.summer` (히로인 3명) | 33 | 생성 12 + 검토 2 + 읽기 33 = **47** | **84** = 생성 36(12 비트 × 초안 3) · 길 실패 재시도 5 · 검토 4(히로인 3 + 다시 쓴 줄 1) · Claude 4 · 읽기 34(고른 33 + 다시 쓴 줄 1) · 다시 쓰기 1 | 3094.8초 |

(7월 재시도 5는 네트워크 오류로 막힌 생성 호출을 다시 부른 것이다.)

| 노드 | 모아 호출 | 모아 초 | 7월 호출 | 7월 초 |
|---|---|---|---|---|
| context · checks · select · export · human | 0 | 0.7 | 0 | 3.4 |
| generate (초안마다 1회) | 6 | 379.0 | 36 | 1436.0 |
| retry_format | 0 | – | 5 | 185.1 |
| review (모든 초안, 히로인마다) | 1 | 309.7 | 4 | 484.0 |
| review_second (Claude, −5 초안) | 1 | 56.0 | 4 | 178.7 |
| read (고른 후보마다) | 6 | 179.8 | 34 | 688.3 |
| regen_line | 0 | – | 1 | 119.1 |
| **합계** | **14** | **925.1** | **84** | **3094.8** |

### 결과

| 항목 | 모아 | 7월 | 합 |
|---|---|---|---|
| 칸(고른 줄) | 6 | 33 | 39 |
| 초안(검토한 것) | 18 | 100 | 118 |
| 초안의 상태: 통과 / 사람 확인 / 실패 / 검사에 막혀 검토 못 함 | 7 / 11 / 0 / 0 | 63 / 26 / 7 / 4 | 70 / 37 / 7 / 4 |
| 고른 줄의 상태: 통과 / 사람 확인 / 실패 | 5 / 1 / 0 | 30 / 3 / 0 | 35 / 4 / 0 |
| 고름이 초안 0보다 나은 칸 / 같은 칸 | 2 / 4 | 9 / 24 | 11 / 28 |
| 검토 grok 통과 / 실패 (모든 초안) | 18 / 0 | 90 / 6 | 108 / 6 |
| 검토 Claude 통과 / 실패 (−5 초안) | 6 / 0 | 29 / 1 | 35 / 1 |
| 읽기(고른 줄) pass / revise / reject | 5 / 1 / 0 | 29 / 4 / 1 | 34 / 5 / 1 |
| 수정 줄이 말투 재검사 실패 | 0 | 0 | 0 |
| 다시 쓴 줄(읽기가 reject) | 0 | 1 | 1 |
| 사이트로 | 6 | 33 | 39 |

### 칸마다 초안 셋과 고름: 모아 6칸

점수 G=grok, C=Claude. 7월 33칸의 같은 표는 `docs/portfolio/2026-11-29-line-graph.md`에 있다.

| 칸 | 점수 | 초안 0 | 초안 1 | 초안 2 | 고름 |
|---|---|---|---|---|---|
| 모아 b1a | +5 | #101 그래요, 이 순서대로 하면 마음이 놓여요. 적어 둔 대로 맞춰 가 봐요. (G3) 남지 못함 | #104 아, 그러면 저도 마음이 놓여요. 적어 둔 대로 가는 게 편하거든요. (G5) **고름** | #107 맞아요, 저도 그 순서가 마음이 놓여요. 적어 둔 대로 가면 준비도 편하거든요. (G3) 남지 못함 | #104 |
| 모아 b1b | -5 | #102 갑자기 바꾸면 다음이 잘 안 보여요. 조금만 천천히 해도 될까요? (G3/C3) **고름** | #105 지금은 갑자기라서 조금 조급해져요. 다음이 잘 안 보이거든요. (G2/C2) 남지 못함 | #108 지금 바꾸면 제가 좀 흔들려요. 순서가 갑자기 바뀌는 게 아직 익숙하지 않아서요. (G3/C3) 남지 못함 | #102 |
| 모아 b1c | +0 | #103 아직 어느 쪽인지 잘 모르겠어요. 종이 보면서 천천히 생각해 봐요. (G3) 남지 못함 | #106 같이 봐 주시네요. 어느 쪽이 나을지는 조금만 더 봐야겠어요. (G4) **고름** | #109 지금은 고르지 않고 먼저 보자는 거죠. 그럼 저도 같이 읽어 볼게요. (G4) 남지 못함 | #106 |
| 모아 b2a | -5 | #110 제가 너무 대충 붙였나 봐요. 지금 다시 맞춰 볼게요. (G4/C4) **고름** | #113 제가 붙일 때 손을 잘못 댔나 봐요. 더 조심했어야 했어요. (G4/C3) 남지 못함 | #116 제가 손을 너무 서둘렀나 봐요. 미안해요. (G4/C3) 남지 못함 | #110 |
| 모아 b2b | +5 | #111 손으로 붙인 티가 나서 걱정했어요. 그렇게 봐 주시니까 정말 고마워요. (G5) **고름** | #114 이렇게 봐 주시니까 마음이 놓여요. 정말 고마워요. (G3) 남지 못함 | #117 이렇게 봐 줘서요. 정말 고마워요. (G2) 남지 못함 | #111 |
| 모아 b2c | +0 | #112 어떤지 조금 더 듣고 싶긴 해요. 편하게 말씀해 주셔도 돼요. (G4) **고름** | #115 표정이 잘 안 읽혀서요. 어디가 괜찮은지 조금만 더 말씀해 주실래요? (G3) 남지 못함 | #118 어떤지 잘 모르겠어요. 천천히 보셔도 괜찮아요. (G4) 남지 못함 | #112 |

### 고른 줄과 v5 줄 나란히 (모아 모든 칸 · 새얀 b3)

「v5」는 같은 칸의 후보 7~21(승인·거절 표시). 줄은 한 판만 적는다(모아 해요체, 새얀 반말).

| 칸 | 점수 | 고른 줄 | v5 줄 (7~21) |
|---|---|---|---|
| 모아 b1a | +5 | #104 (초안 1) 아, 그러면 저도 마음이 놓여요. 적어 둔 대로 가는 게 편하거든요.<br>검토 G5 | #16 (승인) 그래요, 원래 순서대로면 저도 마음이 놓여요. 적어 둔 대로 같이 가요. |
| 모아 b1b | -5 | #102 (초안 0) 갑자기 바꾸면 다음이 잘 안 보여요. 조금만 천천히 해도 될까요?<br>검토 G3/C3 | #17 (승인) 지금 바꾸면 손이 꼬일 것 같아서요. 적어 둔 순서부터 가면 안 될까요? |
| 모아 b1c | +0 | #106 (초안 1) 같이 봐 주시네요. 어느 쪽이 나을지는 조금만 더 봐야겠어요.<br>검토 G4 | #18 (승인) 천천히 보셔도 돼요. 어느 쪽이 나을지, 같이 정해 주면 좋겠어요. |
| 모아 b2a | -5 | #110 (초안 0) 제가 너무 대충 붙였나 봐요. 지금 다시 맞춰 볼게요.<br>검토 G4/C4 | #19 (승인) 제가 간격을 덜 봤나 봐요. 다시 맞춰 볼게요. |
| 모아 b2b | +5 | #111 (초안 0) 손으로 붙인 티가 나서 걱정했어요. 그렇게 봐 주시니까 정말 고마워요.<br>검토 G5 | #20 (승인) 손으로 붙인 티가 나서 걱정했어요. 그렇게 봐 주시니 정말 고마워요! |
| 모아 b2c | +0 | #112 (초안 0) 어떤지 조금 더 듣고 싶긴 해요. 편하게 말씀해 주셔도 돼요.<br>읽기 수정: 어떤지 조금 듣고 싶긴 해요. 편하게 말씀해 주셔도 돼요.<br>검토 G4 | #21 (승인) 이 쪽에서 보니까 또 다르네요. 천천히 보셔도 괜찮아요. |
| 새얀 b3a | +5 | #140 (초안 2) 와, 그거 좋지! 첫 곡은 내가 신나는 걸로 고를게.<br>검토 G5 | #7 (승인) 와, 더운데 거긴 딱이지! 지금 다 같이 들어가자. |
| 새얀 b3b | -5 | #141 (초안 2) 아, 진짜? 난 좀 더 떠들고 싶었는데, 다음에 하자.<br>검토 G4/C4 | #8 (거절) 아, 그래. 노래방은 다음에 해도 되지. |
| 새얀 b3c | +0 | #142 (초안 2) 어, 그럼 각자 정하자. 난 이 간판 앞에서 기다릴게.<br>읽기 수정: 어, 그럼 각자 정하자. 난 저 간판 앞에서 기다릴게.<br>검토 G5 | #9 (승인) 음, 그럼 각자 정하자. 난 저 간판 쪽에서 기다릴게. |

### 사람 확인으로 가는 고른 줄 4개

| 후보 | 칸 | 점수 | 메모 |
|---|---|---|---|
| #102 | 모아 b1 b (−5) | G3 / C3 | grok: 머뭇거림은 있으나 「다음이 안 보여요」가 글처럼 들려 약하다. Claude: 조심스럽게 되묻는 반응은 −5에 맞지만 「다음이 잘 안 보여요」가 어색해 원고보다 약하다. (세 초안 모두 3점 이하였다: 고른 것은 그중 낮은 초안 번호) |
| #122 | 새얀 b1 a (−5) | G5 / C3 | Claude: 반발은 살지만 「느껴지거든」이 아직 없는 계획을 겪은 듯 말해 어색하다(자연스러움 weak) |
| #162 | 루아 b2 c (−5) | G4 / C3 | Claude: 말줄임과 화제 접기로 무시당한 서운함이 잘 보인다. 다만 창밖을 보겠다는 말이 지문처럼 들린다(자연스러움 weak) |
| #218 | 새얀 b2 c (−5, 다시 쓴 줄) | G3 / C2 | grok: 서운함은 되물음으로 드러나지만 한 박자 정리된 구어 느낌. Claude: 루아를 대신 나무라는 방향이라 새얀의 −5 반응이 흐리고 첫 문장이 어색하다(tone weak, 자연스러움 weak) |

## 알아야 할 것
- **플레이어에게 보이는 변화: 없음.** 후보가 대기열에 `pending`으로 들어왔을 뿐 원고·시드·게임 파일은 바뀌지 않았다. 이미 승격된 줄과 같은 칸의 새 후보가 있다: 사이트에서 통과시키면 기존 `gate promote`가 이전 줄을 교체하고 `gate revert`로 되돌릴 수 있다.
- **고르기 결과**: 고른 39줄은 통과 35 · 사람 확인 4 · 실패 0이다(초안 전체는 통과 70 · 사람 확인 37 · 실패 7 · 검사에 막힘 4). 고름이 초안 0보다 나은 칸은 39칸 중 11칸이다. 이 비교는 검토 프롬프트가 같은 실행 안의 비교이고, 직전 판(통과 20 · 실패 7 · 사람 확인 10)과는 검토 프롬프트가 달라 직접 비교가 아니다.
- **계급별 검토가 잡은 것**: −5 초안의 tone 표시 12건 — misfit 다섯은 모두 「그냥 받아들임」(「어, 그래. 난 사진이나 찍고 있을게.」), weak는 대부분 감정을 이름으로 말한 줄(「조급해져요」 「흔들려요」 「아쉬운데」). 새얀 b2 c는 세 초안이 모두 받아들임이라 fail이었고 읽기도 reject해서 그 칸만 한 번 다시 썼으며(`#218`) 그 줄은 「사람 확인」이다.
- **−5 줄의 읽기 수정은 한 번도 없었다**: 수정 5줄은 모두 0점 줄이어서 「감정을 약하게 하지 않는다」 규칙이 실제로 눌린 적은 없다.
- **v5 입력 해시가 이전 실행과 같았다.** 모아 b1·b2의 v5 패킷은 이전 사이클(후보 16~21)과 바이트까지 같았다. 초안 번호를 입력 해시에 넣지 않았다면 첫 초안이 승인된 줄로 캐시되었을 것이다. 초안마다 `draft`를 번들에 넣는다(프롬프트 글은 그대로).
- **네트워크 오류로 7월 생성 호출 5개가 막혔다**(300초 재시도 기한). 그래프가 한 번씩 다시 불러 모두 풀렸다. 다만 길 실패한 호출을 형식 실패처럼 정정 문단을 붙여 다시 불렀다(제안 5). 이 때문에 7월은 끝까지 오프라인 재생할 수 없어 녹음의 존재·파싱만 시험하고, 모아는 끝까지 재생한다.
- **「사람 확인」 라벨은 병합 뒤에 사이트에 붙는다.** 사이트는 메인 체크아웃의 옛 코드(`1b48ea9`)로 배포했다. 옛 코드의 `gate export`는 같은 39건을 내지만 `needs_human`을 몰라 네 줄(`#102 #122 #162 #218`)을 `pass`로 낸다(점수와 메모는 그대로). 병합 뒤 메인 체크아웃에서 다시 배포하면 라벨이 붙는다.
- **만들지 않는 칸이 있다**: 스테이지 분할 비트(7월 b5, DB-03)와 규칙 점수가 없는 선택지(7월 b2 a). 후자는 생성 패킷에서 뺐으므로 F005가 날 수 없고 보고에 `NOT_GENERATED`와 이유로 적힌다.
- **현재 프롬프트 규칙**: 자동 상태는 현재 검토 프롬프트(`manuscript_gate.v3`)의 검토만 본다. v1·v2로만 검토된 후보는 자동 검토가 없는 것으로 보고 사이트·`gate export`에 가지 않는다. 옛 검토 행은 남는다.
- **「사람 확인」은 사람의 결정이 해소다.** `needs_human` 줄은 `--over-auto` 없이 결정·승격할 수 있다(기계 fail 줄은 `--over-auto` 필요). F127과 같은 결이다.
- **사이트를 병합 전에 배포했다**(https://miyeonsi-collab.vercel.app, `review` 39건: 후보 102~218, 읽기 pass 34 · revise 5). 기준 커밋의 `gate export`를 대기열 사본에 돌려 같은 39건을 낸 것을 먼저 확인했다. 메인 체크아웃은 건드리지 않았다.
- **사람이 결정한 뒤**: `MIYEONSI_SEED_AUTHORITY=db-seed python3 -m db.tools.collab pull --accept-reviews` → `python3.14 -m db.tools.agentq.graph resume --event <사건 ID>`.
- **그래프는 `python3.14`에서만 돈다.** LangGraph가 그 해석기에만 설치돼 있다. 나머지 `agentq` 도구와 노드 코드는 어느 Python에서도 돈다.
- **DB 변경(공유 `agent.db`)은 더하기만**: 표 셋(`graph_*`), 열 넷(`candidate.unit_kind`, `gate_reading.rules_hash`, `gate_decision.reviewer`, `gate_review.prompt_id`), 슬롯 유일 색인 둘에 `unit_kind`, 검토 유일 색인에 `coalesce(prompt_id, 'manuscript_gate.v1')`. `user_version` 3 그대로, 시드·세이브 영향 없음.
- **프롬프트**: `heroine_reaction.v5`(기본, 그대로), `heroine_reaction.v8`(기록, 읽지 않음), `manuscript_gate.v3`(기본)·`v2`, `editor_reading.v6`(기본)·`v5`. 쓰지 않는 선택 길로 `heroine_reaction.v7`·`editor_reading.v4`(`batch.py`·`readbatch.py`)와 v6(규칙 블록)·v3(span 검사)가 남는다.
- **Ren'Py는 실행하지 않았다.** `.env` 파일은 열지 않았고(배포 스크립트가 안에서 읽는다), 원격 쓰기는 사이트 배포뿐이다.
- **제작 지도**: 흐름 노드 「줄 그래프」·「gate」·「read」 설명과 항상 확인할 것, DB 아키텍처 3-3c 갱신. 사건·비트 그래프 변경 없음.

## 바뀐 것
- 설계·코드: `db/tools/agentq/graph.py`(select 노드 · 초안 수 · 칸 보고 · 매니페스트의 `recorded`), `graphnodes.py`(초안 셋 · `select` · 칸 단위 regen · 히로인별 검토), `beatgen.py`(초안 · 점수 없는 선택지 제외), `graphdb.py`(`line_graph.v3`, select), `gate.py`(검토 v3 · 읽기 v6 · `cmd_review`의 `split_by_cast`·`workers`), `packet.py`(`scored_only` · `draft` · 기본 프롬프트 v5), `linereview.py`, 프롬프트 `manuscript_gate.v3.md`·`editor_reading.v6.md`(새), 이전 PR 커밋에서 이어진 `batch.py`·`readbatch.py`·`ingest.py`·`output.py`·`store.py`·`runner.py`·`verify.py`·사이트 `app.js`·`styles.css`.
- 기능명세 `FS-LGR-01~17` / 요구사항 `FR-LGR-01~15`·`NFR-LGR-01·02` / 아키텍처 「줄 그래프 구조」 / DB 아키텍처 3-3c / 설계도 장 `line-graph` / 위키 / 제작 지도 / 진행 방식 표 15행 / `db/README.md`
- 데이터: 실제 실행 녹음(`db/tests/fixtures/agentq_canned/`)과 `line-graph-runs.json`(이전 판의 녹음은 지움)
- 시험: `test_line_batch`(`GenerationInputs`), `test_line_graph`(`BestOfThree` · `UnscoredOptions` · 이번 실행의 재생), `test_review_gate`, `test_generation_pipeline`, `test_model_context`, `test_new_heroine_cycle`

## 확인
`scripts/premerge.sh` (python3.15):

```
 #  step                              status  exit    sec  detail
 1  yeardb check                      PASS       0    1.2  OK: seed export is byte-identical to renpy/phase3-year-runtime/game/data/story.notes.json
 2  migrate --check                   PASS       0    0.2  OK migration: seed_format_version=15 pending=0
 3  save_compat check                 PASS       0    0.4  save compatibility OK: 16 inventories, 2 released, 2 legacy, 10 migrations
 4  eventsys budget R1-R13            PASS       0    1.1  R1-R13 all PASS
 5  eventsys budget --heroines        PASS       0    0.1  2 heroine events: R11, R12, R3 PASS
 6  eventsys ranges --check           PASS       0    0.2  RANGES OK: 79 rows current
 7  eventsys score-table --check      PASS       0    0.1  SCORE TABLE OK
 8  voice relations --check           PASS       0    0.1  OK relation source agrees with seed, profiles and manuscript
 9  voice scene-report --check        PASS       0    0.3  OK voice scene report up to date, 0 real voice failures
10  modelctx check                    PASS       0    0.0  MODELCTX_OK
11  agentq persona check              PASS       0    0.2  PERSONA OK
12  review verify (read-only)         PASS       0    0.2  OK
13  event-table consistency           PASS       0    0.1  EVENT TABLE OK: 6 events
14  collab chapters (offline)         PASS       0    0.1  6 chapters pass the change-store rule (remote not checked)
15  unit: event table                 PASS       0    0.1  OK
16  unit: line batch                  PASS       0   21.6  OK
17  unit: line graph (python3.14)     PASS       0   49.3  OK
18  runtime phase9 scene_fill_flow    PASS       0    1.2  OK
19  runtime phase9 event_flow         PASS       0    3.2  OK
20  runtime phase9 save_contract      PASS       0    7.1  OK
21  runtime phase9 format5            PASS       0    6.6  OK
22  runtime phase7 all_event_modules  PASS       0    5.2  OK
23  runtime phase5 annual_module      PASS       0    6.5  OK

23 PASS, 0 FAIL, 0 HOLD, 0 SKIP in 105s; restored 1 rewritten file(s): renpy/phase3-year-runtime/evidence/phase5/annual-module-parity.json
```

- db 시험 전체: python3.15 `Ran 565 tests, OK (skipped=33)`(건너뜀에 그래프 시험 포함) · python3.14 `Ran 565 tests, OK (skipped=4)`.
- `review verify`: 새 실행 기록(`graph_run`·`graph_step`·`graph_candidate`)이 들어 있는 실제 대기열에서 OK(premerge 12단계).
- 실제 실행: 모아 14호출 · 7월 84호출(위 표). 오프라인 재생: 모아는 끝까지(호출 0), 7월은 녹음이 모두 있고 파싱됨을 시험.
- 안 한 것: Ren'Py 실행, 게임 화면 확인, 사이트 브라우저 조작(배포 스크립트의 응답 코드·설정 확인과 `site.json` 개수 확인까지만), 사람 결정 이후의 승격(`promote` 노드)을 실제 저장소로 돌리는 것(임시 복사본으로만 시험), 설계도 아티팩트 재게시.

## 검토할 것 (결정 제안)
1. 생성은 v5 프롬프트 그대로, 초안 셋, 검토가 칸마다 하나를 고른다(Founder 확정의 기록). 초안이 셋이면 되는지(이번 실행에서 고름이 초안 0보다 나은 칸은 39칸 중 11칸), 이미 pass인 칸은 줄일지.
2. 점수 계급별 검토 기준과 문턱: 「이름으로 말함 = weak」, 점수 3 이하 = 사람 확인. 고른 줄 중 사람 확인은 4줄이다.
3. 읽기의 「감정을 약하게 하지 않음」 규칙은 −5 수정이 없어서 아직 검증되지 않았다.
4. 규칙 점수가 없는 선택지는 패킷에서 뺐다(기억 선택지는 반응을 만들지 않는다).
5. 길 실패(네트워크)와 형식 실패를 가르기: 정정 문단 없이 같은 입력으로 다시 부르게.
6. 스테이지 분할 비트의 반응을 어떻게 원고·시드에 둘지(본문 생성 PR의 선행 일).
7. 기계 거절의 범위: 검사가 막은 초안과 reject된 줄만 다시 쓴다. 검토가 fail한 칸은 사람에게 간다(이번에는 고른 줄에 fail이 없다).
8. 내보내기 필터: 현재 읽기 프롬프트(`editor_reading.v6`)의 읽기만 사이트에 간다.
9. `decidedBy` = 검토자 이름, `pulledBy` = `collab pull`을 돌린 계정. 이전 승격 줄은 그대로 둔다.
10. `unit_kind`를 슬롯 유일 색인에 넣었다. 본문 단위는 `option_id`·`cast_id`를 풀어 주는 자기 마이그레이션이 필요하다.
11. LangGraph를 기본 `python3`(3.15)에도 설치할지, 아니면 `python3.14`로 고정하고 `verify`가 SKIP하게 둘지.
12. `collab pull --accept-reviews`(시드 권한·자격 증명)는 그래프 밖에서 사람이 돌린다.

## 남은 일 (본문 생성 다음)
본문 생성(도입 · 비트 서술 · 선택지 글 · 결론)을 같은 길(`unit_kind`, 비트 패킷, 같은 `checks → review → select → read → export`)로 붙이는 것, 스테이지별 반응 칸, 본문 단위의 `option_id`·`cast_id` 완화 마이그레이션.

## 기대는 PR
없음(`main` `1b48ea9` 기준).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
