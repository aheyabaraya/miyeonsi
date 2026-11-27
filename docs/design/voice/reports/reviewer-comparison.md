# 원고 검토 관문: 검토 모델 비교

자동 생성 보고(`agentq.py trial`). 같은 검토 패킷(사건의 장면·분위기·흐름, 지금 원고 줄, 말투 프로필 + 후보마다 규칙 점수·감정·관계 원본 블록·닿는 단계·말투 검사 결과)과 같은 프롬프트 `manuscript_gate.v1`, 같은 출력 검사(L002~L011)로 두 검토 경로를 돌렸다. 사람 검토가 아니다.

## 경로

| 검토 경로 | host | 실행 수 | 후보 수 | 실행당 평균 시간 | 비용 합 |
|---|---|---:|---:|---:|---:|
| `claude:claude-opus-5-5:xhigh` | claude-cli | 9 | 42 | 55.47초 | $2.9601 |
| `grok:grok-4.6:xhigh` | native-grok | 9 | 42 | 183.2초 | 보이지 않음 |

형식 검사(L002~L011)를 통과한 실행만 저장된다. 실패한 실행은 `gate review`가 exit 1과 사유를 적고 후보는 검토 없음으로 남는다.

## 판정 일치

두 경로가 모두 본 후보 42개: 통과/실패 판정 일치 37/42, 점수 차 평균 0.48.

| 지표 | `claude:claude-opus-5-5:xhigh` | `grok:grok-4.6:xhigh` |
|---|---:|---:|
| 모델 통과 | 40/42 | 35/42 |
| 자동 통과(말투·꼬리표 포함) | 37/42 | 35/42 |
| 평균 점수 (1~5) | 3.81 | 3.76 |
| 표시 (축:정도) | flow:misfit 2, flow:weak 2, tone:weak 6 | flow:misfit 3, flow:weak 1, tone:misfit 5, tone:weak 3 |

## 판정이 갈린 후보

| 큐 | 후보 | 선택지 | 규칙 | 대사 | `claude-opus-5-5` | `grok-4.6` |
|---|---|---|---:|---|---|---|
| `grok:grok-4.6:xhigh` | 1 | b3.choice.a | -5 | 어... 상자부터가 맞긴 하지. 또 쏟아지면 내가 주운 게 다 섞여서 웃기잖아. | pass 2: 젤이 섞인다는 농담은 새얀답지만 -5 hurt의 서운함이 약하다. ASCII 말줄임표로 음성 검사도 실패해 교체 전 수정이 필요하다. | fail 2: 상자·젤 상황은 맞지만, hurt인데 웃기다고 받아 서운한 반응이 아니다. |
| `grok:grok-4.7:xhigh` | 5 | b4.choice.b | -5 | 1년은 너무 멀어요. | pass 3: 먼 계획에 시큰둥한 -5 반응으로 성격에 맞고 해요체도 맞다. 다만 '말없이' 내레이션과 겹쳐 배치 조정이 필요하다. | pass 5: 1년을 멀다고 자르는 짧은 말이 차갑고, 손만 움직이던 나츠의 -5로 읽힌다. |
| `claude:claude-opus-5-5:xhigh` | 1 | b3.choice.a | -5 | 아, 응, 그게 맞지. 그럼 난 젤이나 마저 주울게. | pass 4: '젤이나'에 밀려난 서운함이 담겨 hurt에 맞고 젤 줍기 역할과 이어진다. 다만 루아 줄과 첫머리가 조금 겹친다. | fail 2: -5 상처인데 맞다고 수긍한다. 젤을 주우며 한 발 물러선 정도라 서운함이 안 읽힌다. |
| `claude:claude-opus-5-5:xhigh` | 4 | b1.choice.a | -5 | 그래, 그렇게 하자. 그럼 뒷면 문구는 아무거나 골라도 되겠네. / 네, 그렇게 해요. 그럼 뒷면 문구는 아무거나 골라도 되겠네요. | pass 3: 문구를 '아무거나' 고르게 됐다는 체념은 INFP답다. 하지만 수긍으로 시작해 -5의 실망이 약하게 읽힌다. | fail 2: -5인데 그렇게 하자며 승낙한다. 문구를 아무거나 골라도 된다는 말도 편해진 투로 읽힌다. |
| `claude:claude-sonnet-5-5:xhigh` | 1 | b3.choice.a | -5 | 아… 응, 맞는 말이야. 그럼 난 젤이나 마저 주울게! | pass 3: '아…'와 '젤이나'가 억지 밝음 속 서운함을 보여 ENFP의 상처 습관에 맞는다. 다만 느낌표가 검사기 실패를 남긴다. | fail 2: hurt 점수인데 맞다고 받으며 밝게 끝나, 상처 반응으로 읽히지 않는다. |
| `claude:claude-haiku-5-5:xhigh` | 1 | b3.choice.a | -5 | 어... 괜찮아! 나는 젤부터 주울게. | pass 3: '어...' 뒤의 억지로 밝은 '괜찮아!'가 ENFP의 hurt 표현과 맞고, 젤 줍기 역할도 이어진다. 문장부호만 손보면 된다. | fail 2: -5 상처인데 상자 수리를 받아들이지 않고 밝게 젤부터 주우겠다고 해서 제 할 일 고수로 들린다. |

## 검토 실행 영수증

| 큐 | 검토 경로 | 실행 ID | 보고된 모델 | 후보 | 시간 | 비용 | 입력 해시 | 출력 sha256 |
|---|---|---|---|---:|---:|---:|---|---|
| `grok:grok-4.6:xhigh` | `claude:claude-opus-5-5:xhigh` | `c3f3de78-bcbb-498d-b4b0-f58d0668cb4c` | claude-opus-5-5 | 6 | 66.6초 | $0.3556 | `c9bda8d91c902906` | `fb44336e6ca05456` |
| `grok:grok-4.6:xhigh` | `claude:claude-opus-5-5:xhigh` | `0ad9ed3c-cb99-4abb-88bd-1559a1e047e2` | claude-opus-5-5 | 3 | 32.0초 | $0.2794 | `ed193e71b676c807` | `f8d2bb6edab763d2` |
| `grok:grok-4.6:xhigh` | `grok:grok-4.6:xhigh` | `af883619-5b04-46a0-9067-a8d6f3c97137` | grok-4.6-build | 6 | 185.043초 | - | `83b7a9870b5af6fd` | `4ffc452597de5da4` |
| `grok:grok-4.6:xhigh` | `grok:grok-4.6:xhigh` | `9796bdf0-8197-4f0a-a8e7-a9f9d2f5ce2e` | grok-4.6-build | 3 | 138.578초 | - | `aaaba25a5542c4a3` | `f671e1a00f080dd1` |
| `grok:grok-4.7:xhigh` | `claude:claude-opus-5-5:xhigh` | `742b71ce-eac5-478c-b975-045b183a1e45` | claude-opus-5-5 | 3 | 35.0초 | $0.2793 | `7a5fe5c9385060ed` | `498c060223b28406` |
| `grok:grok-4.7:xhigh` | `claude:claude-opus-5-5:xhigh` | `b58a664c-19b9-48f1-b07a-35619ef6d2e1` | claude-opus-5-5 | 3 | 31.1초 | $0.2678 | `acc842c6598ad1c8` | `3ed125e23068959a` |
| `grok:grok-4.7:xhigh` | `grok:grok-4.6:xhigh` | `e34882db-4204-49ec-9903-cc9934aaef46` | grok-4.6-build | 3 | 110.195초 | - | `76001c3b250931f6` | `1a0e26dd9cb0206c` |
| `grok:grok-4.7:xhigh` | `grok:grok-4.6:xhigh` | `04faa61b-2c33-409a-be3c-76c46ce3c372` | grok-4.6-build | 3 | 148.634초 | - | `d2506f9e3a12c00c` | `ea87c15fe6359ee8` |
| `claude:claude-opus-5-5:xhigh` | `claude:claude-opus-5-5:xhigh` | `eda16c19-f941-4278-bf15-55149c443074` | claude-opus-5-5 | 6 | 60.1초 | $0.3461 | `5f3174415cc90bf2` | `b1c92791b53c8824` |
| `claude:claude-opus-5-5:xhigh` | `grok:grok-4.6:xhigh` | `47e2e7fd-ad17-4d3d-bb32-233a46a8fcef` | grok-4.6-build | 6 | 177.651초 | - | `71f69b27ae0b6f77` | `8332428df0c36b34` |
| `claude:claude-sonnet-5-5:xhigh` | `claude:claude-opus-5-5:xhigh` | `6b0f8a9e-0068-4621-96a6-7e6311a4774d` | claude-opus-5-5 | 6 | 65.7초 | $0.3512 | `a97415a3983bfbb4` | `c973108876ca858c` |
| `claude:claude-sonnet-5-5:xhigh` | `grok:grok-4.6:xhigh` | `def74dfd-7056-4489-9677-6eeace35fbb9` | grok-4.6-build | 6 | 217.245초 | - | `23098de7da6f52fc` | `deed72db8ad3394b` |
| `claude:claude-haiku-5-5:xhigh` | `claude:claude-opus-5-5:xhigh` | `ebdfa00e-46c4-4049-baf4-1e2a269c0681` | claude-opus-5-5 | 6 | 82.0초 | $0.3879 | `1203d2ce86fc6041` | `8d55f0c1731b55ef` |
| `claude:claude-haiku-5-5:xhigh` | `claude:claude-opus-5-5:xhigh` | `c048621b-b0f6-46e1-847c-ca1b9e269cf4` | claude-opus-5-5 | 3 | 46.1초 | $0.3054 | `2e21173f2a99d1f8` | `bc737b5c17142628` |
| `claude:claude-haiku-5-5:xhigh` | `grok:grok-4.6:xhigh` | `f1f8e061-679e-4f1b-bfa6-c294123cbce9` | grok-4.6-build | 6 | 239.578초 | - | `5b62a22cf94a8996` | `661989866f985e2d` |
| `claude:claude-haiku-5-5:xhigh` | `grok:grok-4.6:xhigh` | `03037509-ea87-4c1e-9ed3-71821ddbdaf0` | grok-4.6-build | 3 | 256.97초 | - | `993ab5aac12e4556` | `270534bd4d9afa70` |
| `prod` | `claude:claude-opus-5-5:xhigh` | `f68e1330-5ff5-40a6-8c62-cfc0d808a265` | claude-opus-5-5 | 6 | 80.6초 | $0.3874 | `6b06c980323dcc08` | `8ceef165c74ba598` |
| `prod` | `grok:grok-4.6:xhigh` | `788fcdd7-41f5-4aa4-aab9-33dffe124b56` | grok-4.6-build | 6 | 174.945초 | - | `111083452a54ff43` | `ebf8013fcc78629e` |
