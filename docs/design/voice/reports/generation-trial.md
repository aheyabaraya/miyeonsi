# 다중 모델 대사 생성 시험

자동 생성 보고. `python3 db/tools/agentq.py trial --canned db/tests/fixtures/agentq_canned_trial ...`로 녹음만으로 다시 만든다. 시험 후보는 승인하지 않았고 시드·원고에 들어가지 않았다. 등록부 기본 binding은 그대로 `grok-4.6`·`xhigh`.

## 같은 입력

| 사건 | 비트 | 히로인 | 말투 수준 (첫째 = 관계 원본의 기본 판) |
|---|---|---|---|
| p3.common.m05 | b3 | 새얀 `cast.01` | casual |
| p3.common.m05 | b1 | 루아 `cast.04` | casual, polite |
| p3.common.m03 | b4 | 나츠 `cast.08` | polite |

같은 패킷 v3(장면 맥락·규칙 점수·관계 원본 블록), 프롬프트 `heroine_reaction.v5`, 같은 형식 검사 F001~F021, 말투 검사기, 점수 규칙 검사. 모델만 다르다(입력 해시는 실행 binding을 포함해 경로마다 다름).

## 경로별 결과

| 생성 경로 | 형식 통과 (실행) | 후보 | 말투 pass·warn·fail | 규칙 점수 일치 | 감정 꼬리표 ok | 검토 claude-opus-5-5: 모델 통과 · 자동 통과 · 평균 점수 | 검토 grok-4.6: 모델 통과 · 자동 통과 · 평균 점수 | 걸린 시간 합 | 비용 (보이는 것) |
|---|---:|---:|---|---:|---:|---|---|---:|---:|
| `grok:grok-4.6:xhigh` | 3/3 | 9 | 7·1·1 | 9/9 | 9/9 | 8/9 · 7/9 · 3.56 | 7/9 · 7/9 · 3.56 | 384.4초 | 보이지 않음 (Grok 영수증에 없음) |
| `grok:grok-4.7:xhigh` | 2/3 | 6 | 6·0·0 | 6/6 | 6/6 | 6/6 · 6/6 · 3.67 | 6/6 · 6/6 · 4.5 | 773.7초 | 보이지 않음 (Grok 영수증에 없음) |
| `claude:claude-opus-5-5:xhigh` | 2/3 | 6 | 6·0·0 | 6/6 | 6/6 | 6/6 · 6/6 · 4.17 | 4/6 · 4/6 · 3.33 | 75.7초 | $0.6521 |
| `claude:claude-sonnet-5-5:xhigh` | 2/3 | 6 | 5·0·1 | 6/6 | 6/6 | 6/6 · 5/6 · 4.33 | 5/6 · 5/6 · 4 | 103.0초 | $0.3827 |
| `claude:claude-haiku-5-5:xhigh` | 3/3 | 9 | 7·1·1 | 9/9 | 9/9 | 8/9 · 7/9 · 3.44 | 7/9 · 7/9 · 3.22 | 130.9초 | $0.0269 |

- 자동 통과 = 검토 모델 통과 + 말투 검사기 fail 아님 + 감정 꼬리표 ok(관문 규칙). 점수 규칙 불일치는 승인을 막지 않는다(점수는 규칙이 정하고 대사는 점수를 쓰지 않는다).
- 형식 실패 실행은 후보가 없다(관문으로 가지 않음).

## 형식 실패

- `grok:grok-4.7:xhigh` cast.01 b3: F019 lines tiers differ from packet
- `claude:claude-opus-5-5:xhigh` cast.08 b4: F019 lines tiers differ from packet
- `claude:claude-sonnet-5-5:xhigh` cast.08 b4: F005 output shape mismatch: $.reactions

## 대사 견본

### m05 b3 · 새얀

| 경로 | 선택지 | 규칙 | 대사 (기본 판 먼저) | 말투 | claude-opus-5-5 판정 | grok-4.6 판정 |
|---|---|---:|---|---|---|---|
| `grok:grok-4.6:xhigh` | a | -5 hurt | 어... 상자부터가 맞긴 하지. 또 쏟아지면 내가 주운 게 다 섞여서 웃기잖아. | fail | pass 2 (tone:weak) | fail 2 (tone:misfit) |
| `grok:grok-4.6:xhigh` | b | +0 | 오, 만든 사람 생각해서? 난 젤만 이쪽에 모아 둘게. | pass | pass 4 | pass 3 |
| `grok:grok-4.6:xhigh` | c | +0 | 어, 선배한테 물어볼 거야? 난 그동안 젤 색깔 맞추고 있을게. | pass | pass 4 | pass 4 |
| `grok:grok-4.7:xhigh` | - | - | 형식 실패 F019 | - | - | - |
| `claude:claude-opus-5-5:xhigh` | a | -5 hurt | 아, 응, 그게 맞지. 그럼 난 젤이나 마저 주울게. | pass | pass 4 (flow:weak) | fail 2 (tone:misfit) |
| `claude:claude-opus-5-5:xhigh` | b | +0 | 그래, 찢어진 채로 두긴 좀 아깝지. 젤은 내가 계속 주워 둘게. | pass | pass 4 | pass 3 |
| `claude:claude-opus-5-5:xhigh` | c | +0 | 어, 그래. 가는 김에 이 젤 무슨 색인지도 물어봐 줘. | pass | pass 5 | pass 4 |
| `claude:claude-sonnet-5-5:xhigh` | a | -5 hurt | 아… 응, 맞는 말이야. 그럼 난 젤이나 마저 주울게! | fail | pass 3 (tone:weak) | fail 2 (tone:misfit) |
| `claude:claude-sonnet-5-5:xhigh` | b | +0 | 어, 장식부터? 응, 그럼 젤 마저 줍고 나도 거들게. | pass | pass 5 | pass 4 |
| `claude:claude-sonnet-5-5:xhigh` | c | +0 | 응, 얼른 물어보고 와. 돌아올 땐 젤 색깔 구분 다 끝나 있을걸? | pass | pass 5 | pass 4 |
| `claude:claude-haiku-5-5:xhigh` | a | -5 hurt | 어... 괜찮아! 나는 젤부터 주울게. | fail | pass 3 (tone:weak) | fail 2 (tone:misfit, flow:misfit) |
| `claude:claude-haiku-5-5:xhigh` | b | +0 | 오, 장식 살리면 무대가 더 예뻐질걸! 근데 공연 얼마나 남았지? | pass | pass 4 | pass 3 (tone:weak) |
| `claude:claude-haiku-5-5:xhigh` | c | +0 | 그래, 물어보고 와! 나는 젤부터 색깔별로 주워 둘게. | pass | pass 4 | pass 4 |

### m05 b1 · 루아

| 경로 | 선택지 | 규칙 | 대사 (기본 판 먼저) | 말투 | claude-opus-5-5 판정 | grok-4.6 판정 |
|---|---|---:|---|---|---|---|
| `grok:grok-4.6:xhigh` | a | -5 | 가격별로만 나누면 뒷면 문구가 자리를 잃을 것 같아. 숫자부터 보이면 고르던 말이 좀 시들해져. / 가격별로만 나누면 뒷면 문구가 자리를 잃을 것 같아요. 숫자부터 보이면 고르던 말이 좀 시들해져요. | pass | pass 4 | pass 4 |
| `grok:grok-4.6:xhigh` | b | +5 flutter | 그 편이 마음에 닿아. 엽서마다 이야기를 붙이면, 뒷면이 그 장면의 속삭임처럼 이어지거든. / 그 편이 마음에 닿아요. 엽서마다 이야기를 붙이면, 뒷면이 그 장면의 속삭임처럼 이어지거든요. | pass | pass 4 | pass 5 |
| `grok:grok-4.6:xhigh` | c | +0 | 응, 알겠어. 나는 뒷면 문구만 마저 고를게. / 네, 알겠어요. 저는 뒷면 문구만 마저 고를게요. | warn | pass 4 | pass 4 |
| `grok:grok-4.7:xhigh` | a | -5 | 가격으로 나누면, 그 자리엔 문구가 안 맞을 것 같아. 고르던 건 잠깐 내려놓을게. / 가격으로 나누면, 그 자리엔 문구가 안 맞을 것 같아요. 고르던 건 잠깐 내려놓을게요. | pass | pass 4 | pass 4 |
| `grok:grok-4.7:xhigh` | b | +5 flutter | 한 장마다 작은 이야기가 열리는 거네. 문구도 그 결에 맞춰 고를게. / 한 장마다 작은 이야기가 열리는 거네요. 문구도 그 결에 맞춰 고를게요. | pass | pass 4 | pass 5 |
| `grok:grok-4.7:xhigh` | c | +0 | 응. 자리가 정해지면, 문구는 거기에 맞출게. / 네. 자리가 정해지면, 문구는 거기에 맞출게요. | pass | pass 4 | pass 5 |
| `claude:claude-opus-5-5:xhigh` | a | -5 | 그래, 그렇게 하자. 그럼 뒷면 문구는 아무거나 골라도 되겠네. / 네, 그렇게 해요. 그럼 뒷면 문구는 아무거나 골라도 되겠네요. | pass | pass 3 (tone:weak) | fail 2 (tone:misfit) |
| `claude:claude-opus-5-5:xhigh` | b | +5 flutter | 좋다, 그럼 뒷면 문구가 이야기의 마지막 줄이 되겠네. 바람 불 때마다 한 장씩 넘어가는 짧은 책 같을 거야. / 좋아요, 그럼 뒷면 문구가 이야기의 마지막 줄이 되겠네요. 바람 불 때마다 한 장씩 넘어가는 짧은 책 같을 거예요. | pass | pass 5 | pass 5 |
| `claude:claude-opus-5-5:xhigh` | c | +0 | 알았어. 놓이는 거 보고 거기 맞는 문구로 골라 볼게. / 알겠어요. 놓이는 거 보고 거기 맞는 문구로 골라 볼게요. | pass | pass 4 | pass 4 |
| `claude:claude-sonnet-5-5:xhigh` | a | -5 | 그렇게 놓으면 문구 고르기가 좀 막막해지네. …일단 알겠어. / 그렇게 놓으면 문구 고르기가 좀 막막해지네요. …일단 알겠어요. | pass | pass 4 | pass 4 |
| `claude:claude-sonnet-5-5:xhigh` | b | +5 flutter | 이야기를 붙이면 뒷면 문구가 엽서마다 작은 창문이 될 것 같아. 바람 부는 날 읽으면 더 좋겠다. / 이야기를 붙이면 뒷면 문구가 엽서마다 작은 창문이 될 것 같아요. 바람 부는 날 읽으면 더 좋겠어요. | pass | pass 5 | pass 5 |
| `claude:claude-sonnet-5-5:xhigh` | c | +0 | 응, 알겠어. 놓이는 걸 보고 문구를 맞춰 볼게. / 네, 알겠어요. 놓이는 걸 보고 문구를 맞춰 볼게요. | pass | pass 4 | pass 5 |
| `claude:claude-haiku-5-5:xhigh` | a | -5 | 그럼 그렇게 해. 빨리 끝나긴 하겠다. / 그럼 그렇게 해요. 빨리 끝나긴 하겠네요. | pass | pass 3 | pass 3 (tone:weak, flow:weak) |
| `claude:claude-haiku-5-5:xhigh` | b | +5 flutter | 엽서 한 장이 작은 창문 같아지겠다. 그 창을 하나씩 열어 볼 사람이 생기면 기대돼. / 엽서 한 장이 작은 창문 같아지겠어요. 그 창을 하나씩 열어 볼 사람이 생기면 기대돼요. | pass | pass 4 | pass 4 |
| `claude:claude-haiku-5-5:xhigh` | c | +0 | 알겠어. 그럼 나는 하던 거 마저 끝낼게. / 알겠어요. 그럼 저는 하던 거 마저 끝낼게요. | warn | pass 3 | pass 3 |

### m03 b4 · 나츠

| 경로 | 선택지 | 규칙 | 대사 (기본 판 먼저) | 말투 | claude-opus-5-5 판정 | grok-4.6 판정 |
|---|---|---:|---|---|---|---|
| `grok:grok-4.6:xhigh` | a | +5 flutter | 실제 날짜가 있으면 편해요. 같이 볼게요. | pass | pass 4 | pass 4 |
| `grok:grok-4.6:xhigh` | b | -5 | 1년은 아직 멀어요. 접는 거나 할게요. | pass | fail 2 (flow:misfit) | fail 2 (flow:misfit) |
| `grok:grok-4.6:xhigh` | c | +0 | 안내지만 있으면 돼요. 접는 건 마저 할게요. | pass | pass 4 | pass 4 |
| `grok:grok-4.7:xhigh` | a | +5 flutter | 일정표 같이 볼게요. 날짜가 적혀 있어요. | pass | pass 3 (tone:weak) | pass 4 |
| `grok:grok-4.7:xhigh` | b | -5 | 1년은 너무 멀어요. | pass | pass 3 (flow:weak) | pass 5 |
| `grok:grok-4.7:xhigh` | c | +0 | 안내지는 받았군요. 그거면 돼요. | pass | pass 4 | pass 4 |
| `claude:claude-opus-5-5:xhigh` | - | - | 형식 실패 F019 | - | - | - |
| `claude:claude-sonnet-5-5:xhigh` | - | - | 형식 실패 F005 | - | - | - |
| `claude:claude-haiku-5-5:xhigh` | a | +5 flutter | 네, 날짜랑 장소부터 보면 돼요. 그게 제일 빨라요. | pass | pass 4 | pass 4 |
| `claude:claude-haiku-5-5:xhigh` | b | -5 | 그건 막연해요. 뭘 만들지 정해야 얘기가 되죠. | pass | fail 2 (flow:misfit) | fail 2 (flow:misfit) |
| `claude:claude-haiku-5-5:xhigh` | c | +0 | 알겠어요. 다리는 제가 마저 접을게요. | pass | pass 4 | pass 4 |

## 실행 영수증

| 경로 | 비트·히로인 | 실행 ID | 보고된 모델 | 걸린 시간 | 비용 | 입력 해시 | 출력 sha256 | 형식 |
|---|---|---|---|---:|---:|---|---|---|
| `grok:grok-4.6:xhigh` | b3 새얀 | `9431f237-2152-4239-9ea9-45ddb5aa6d6a` | grok-4.6-build | 192.55초 | - | `2d657c6b66d5e387` | `75003bbb0cb66839` | ok |
| `grok:grok-4.6:xhigh` | b1 루아 | `b9de469f-3a3c-4b98-975d-f062814d031d` | grok-4.6-build | 100.944초 | - | `e33009970b9174e7` | `6f50ec63a16effbb` | ok |
| `grok:grok-4.6:xhigh` | b4 나츠 | `ac6ee23c-8218-4b23-ab37-89b6c5b5e537` | grok-4.6-build | 90.935초 | - | `f0103ffa2247a4b0` | `3863eb5fb9fc4b2e` | ok |
| `grok:grok-4.7:xhigh` | b3 새얀 | `9756e041-6b91-427d-bad5-0e9412da8688` | grok-4.7-build | 350.298초 | - | `a101513542224358` | `f763d18af88cd788` | failed |
| `grok:grok-4.7:xhigh` | b1 루아 | `66779c2c-db00-4410-af8e-1201fe2f1456` | grok-4.7-build | 201.103초 | - | `7718ed6dd14176d5` | `a1d396b03be39073` | ok |
| `grok:grok-4.7:xhigh` | b4 나츠 | `df00676c-ce28-40ff-ab74-113dcae27278` | grok-4.7-build | 222.273초 | - | `1e281a346b281272` | `c500e745d65bd637` | ok |
| `claude:claude-opus-5-5:xhigh` | b3 새얀 | `f516ddb7-e353-4613-9293-84b5efc11b44` | claude-opus-5-5 | 26.6초 | $0.2158 | `a44f9f863d45c903` | `4291d1a7d4dbbfdb` | ok |
| `claude:claude-opus-5-5:xhigh` | b1 루아 | `7bbfa36d-39e8-460a-8982-9f24d329e985` | claude-opus-5-5 | 28.9초 | $0.2241 | `0eb1b204c76272d8` | `309042097b8c9c55` | ok |
| `claude:claude-opus-5-5:xhigh` | b4 나츠 | `a35c319b-f404-4b1a-8d65-f5d549f6b07e` | claude-opus-5-5 | 20.2초 | $0.2122 | `5060b2bc3bb4a8bf` | `5bb3212e807216d2` | failed |
| `claude:claude-sonnet-5-5:xhigh` | b3 새얀 | `70c48f18-2fd9-4c4b-bd2e-c23700e23872` | claude-sonnet-5-5 | 38.2초 | $0.1309 | `048d05ff4b132929` | `3867619eb48010ab` | ok |
| `claude:claude-sonnet-5-5:xhigh` | b1 루아 | `aaa1ec94-559e-4cd3-8de7-8bdc3468aec7` | claude-sonnet-5-5 | 25.5초 | $0.1134 | `5e2f1374754778c8` | `dd92ace335692055` | ok |
| `claude:claude-sonnet-5-5:xhigh` | b4 나츠 | `ef0f2095-e091-4edf-b041-596cbad3dd42` | claude-sonnet-5-5 | 39.3초 | $0.1384 | `e7ec40353802b430` | `85a90d9f8e462aa4` | failed |
| `claude:claude-haiku-5-5:xhigh` | b3 새얀 | `ee1df81e-9034-4197-8b28-b77b2b3c7c1b` | claude-haiku-5-5 | 50.1초 | $0.0096 | `8dc9735a1d5fb4f4` | `11f9e2c5cf2efb86` | ok |
| `claude:claude-haiku-5-5:xhigh` | b1 루아 | `708f6fc6-4b92-4fa4-a683-debcf3581239` | claude-haiku-5-5 | 39.4초 | $0.0084 | `04922cf5f09c3cf8` | `7555e71f802c826f` | ok |
| `claude:claude-haiku-5-5:xhigh` | b4 나츠 | `980ae05c-f7c3-4b65-9376-103f5bad4d3b` | claude-haiku-5-5 | 41.4초 | $0.0089 | `771031d8f0e0da11` | `ed167b9c88c9add3` | ok |
