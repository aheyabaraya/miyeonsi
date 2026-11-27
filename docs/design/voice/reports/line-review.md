# 대사 자동 검토: 장면 채우기 4개 사건

자동 생성 파일이다. 고치지 말고 `python3 db/tools/agentq.py line-review`로 다시 만든다. 사람 검토가 아니다. 대사는 고치지 않았다.

## 기준

| 축 | 무엇으로 | 판정 |
|---|---|---|
| 말투 수준 ↔ 단계 범위 | 말투 검사기(`voice scene-report`와 같은 줄), 계산기 단계 범위(`eventsys ranges`), 말투 프로필, 첫 만남 규칙 | 닿는 단계에서 높임·단계 어긋남 코드가 나오면 「안 맞음」, 판 변형만 없으면 「일부」 |
| 어조 ↔ 장면 분위기·사건 흐름 | 장면 `situationKo`·`moodKo`·시각·장소·자리 역할(사건 순서대로), 줄마다 규칙 점수·감정 꼬리표·단계·말투 판정, 말투 프로필 → 모델 한 번(사건마다) | 모델이 낸 표시만(안 맞음/약함). 형식·줄 ID를 검사한 출력만 씀 |

말투 검사기 0.1.0 · 단계 범위 입력 해시 `sha256:430c84666250`

## 모델 실행

| 사건 | 상태 | 실행 | 공급자/모델/노력 | 입력 해시 |
|---|---|---|---|---|
| ev.2024-03.opening | ok | 210fea91-3bf6-40f8-8e40-2513a03d3ca3 | grok/grok-4.6/xhigh | `69eb1c6a793a81b6` |
| ev.2024-05.festival | ok | 221ff1e6-4fb9-4bee-8d4c-e933ac656091 | grok/grok-4.6/xhigh | `e9aedd5caa311149` |
| ev.2024-07.summer | ok | a632ea6c-65b4-42b9-99f9-b6be17e13297 | grok/grok-4.6/xhigh | `9dada2ea8de36b91` |
| ev.2024-10.exam | ok | ad76c3a5-dec0-43ce-8e17-876758750f96 | grok/grok-4.6/xhigh | `638252d66fd8c5b8` |

## 수

| 줄 | 단계 안 맞음 | 단계 일부 | 분위기 안 맞음 | 분위기 약함 | 분위기 미실행 | 둘 다 안 맞음 |
|---:|---:|---:|---:|---:|---:|---:|
| 350 | 0 | 38 | 2 | 7 | 0 | 0 |

## 둘 다 안 맞음

없음.

## 한쪽만 걸린 줄

| 줄 ID | 누구 | 문장 | 단계 | 분위기 | 이유 |
|---|---|---|---|---|---|
| `p3.common.m03.b1.choice.a.line.002` | 새얀 | 어? 아, 응… 그래, 가자. | fit | weak | tone: 상처 반응인데 놀라다가 따라가겠다는 말에 가깝다. |
| `p3.common.m03.b5.choice.b.line.002` | 새얀 | 오, 그럼 난 호수 쪽! 다들 잘 가! | fit | weak | tone: 질투 반응인데 호수로 밝게 가겠다는 말만 있다. |
| `p3.common.m03.b5.choice.c.line.003` | 새얀 | 오, 기숙사 팀이네. 난 호수 쪽! 잘 가! | fit | weak | tone: 질투 반응인데 기숙사 팀이라고 넘기며 밝게 보낸다. |
| `p3.common.m03.b6.choice.c.line.004` | 새얀 | 응, 너도 잘 가! 오늘 재밌었어. | fit | misfit | tone: 섭섭한 반응인데 오늘이 재밌었다고 밝게 하루를 닫는다. |
| `p3.common.m05.entry.line.004` | 루아 | 안쪽 그늘은 좀 괜찮아. 가격표를 쓰는데, 종이가 자꾸 들썩여. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b1.line.003` | 루아 | 뒷면 문구는 고르고 있어. 어디에 놓느냐에 따라 달라질 것 같아. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b2.line.003` | 루아 | 벌써 5월이네. 다들 3월부터 어떻게 지냈어? | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b2.line.004` | 나츠 | 부스 줄, 아직 길어. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b2.choice.a.line.003` | 루아 | 그때 일, 아직 마음속에 조용히 남아 있어. 꺼내 줘서 고마워. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b2.choice.a.line.004` | 루아 | 지난 일을 천천히 떠올리는 거, 나는 좋아해. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b2.choice.a.line.005` | 나츠 | 그때. 나쁘지 않았어. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b2.choice.b.line.002` | 루아 | 응, 바람 얘기만 해도 충분하겠다. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b2.choice.c.line.003` | 루아 | 아, 바쁜가 보구나. 나는 그냥 듣고만 있을게. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b3.line.003` | 루아 | 이 종이 장식, 찢어졌네. 누가 하나하나 오린 걸 텐데. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b3.line.004` | 나츠 | 경첩 빠졌어. 이거부터. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b3.choice.a.line.003` | 루아 | 응, 상자가 먼저겠지. 이 장식은 그냥 버려지려나. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b3.choice.b.line.003` | 루아 | 고마워. 이 장식, 그냥 지나치지 않아 줘서. | partial | weak | tone: 0점인데도 장식을 봐 줘서 고맙다고 분명히 말해, 점수가 올라간 반응에 가깝다. |
| `p3.common.m05.b3.choice.c.line.002` | 루아 | 응, 다녀와. 여기는 우리가 정리하고 있을게. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b4.line.003` | 루아 | 부스에 내놓은 엽서는 젖으면 안 되니까, 비닐부터 씌울게. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b4.line.004` | 나츠 | 학생회 무전 들었어. 철수 시간 정해서 알려 달래. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b4.choice.a.line.003` | 루아 | 앞에서 사람들한테 말하는 거, 나는 좀 자신 없는데. | partial | weak | tone: 삐침(-5) 반응인데 토라진 기색 없이, 사람들 앞에서 말하기가 부담스럽다는 고백으로만 머문다. |
| `p3.common.m05.b4.choice.b.line.002` | 루아 | 응, 뒤에서 차분히 싸는 게 나는 편해. 엽서는 맡겨 줘. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b4.choice.b.line.003` | 나츠 | 학생회 얘기는 내가 이미 듣고 있었는데. 알았어. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b4.choice.c.line.002` | 루아 | 알았어. 손이 모자라면 불러 줘. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b5.choice.b.line.002` | 루아 | 여기 오길 잘했다. 뒤에서 보면 무대가 한 장의 그림 같아. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b5.choice.b.line.003` | 나츠 | 여기가 조명 제일 잘 보여. 앉아. | partial | fit | VARIANT_MISSING |
| `p3.common.m05.b5.choice.c.line.002` | 루아 | 거기도 괜찮겠다. | partial | fit | VARIANT_MISSING |
| `p3.common.m07.b2.line.004` | 루아 | 운동장이 텅 비니까, 축제 때랑 다른 곳 같아. | partial | fit | VARIANT_MISSING |
| `p3.common.m07.b2.choice.a.line.004` | 루아 | 그때 옆에 네가 있어서, 생각보다 편했어. | partial | fit | VARIANT_MISSING |
| `p3.common.m07.b2.choice.a.line.005` | 루아 | 응. 그날 밤 공기가 아직 조금 생각나. | partial | fit | VARIANT_MISSING |
| `p3.common.m07.b2.choice.b.line.002` | 루아 | 시원해. 오늘은 이걸로 충분한 것 같아. | partial | fit | VARIANT_MISSING |
| `p3.common.m07.b2.choice.c.line.003` | 루아 | 아니야. 별 얘기 아니었어. | partial | fit | VARIANT_MISSING |
| `p3.common.m07.b3.choice.a.line.002` | 새얀 | 좋아! 첫 곡은 내가 고를게. 다들 들어와! | fit | weak | tone: +5 flutter인데 설렘보다 노래방에 다 같이 들어가자는 단체 흥이 먼저 나온다. |
| `p3.common.m07.b3.choice.a.line.003` | 루아 | 큰 소리 나는 방은, 난 좀 힘들 것 같은데. | partial | fit | VARIANT_MISSING |
| `p3.common.m07.b3.choice.b.line.003` | 루아 | 응, 그게 좋겠어. 이 정도 인원이 편해. | partial | fit | VARIANT_MISSING |
| `p3.common.m07.b3.choice.c.line.002` | 루아 | 그럼 난 조금만 더 생각해 볼게. | partial | fit | VARIANT_MISSING |
| `p3.common.m07.b4.line.004` | 루아 | 마감이 8월 말이네. 시간은 있어 보여. | partial | fit | VARIANT_MISSING |
| `p3.common.m07.b4.choice.a.line.003` | 루아 | 표까지 짜면, 난 좀 숨이 막힐 것 같아. | partial | fit | VARIANT_MISSING |
| `p3.common.m07.b4.choice.b.line.003` | 루아 | 응, 찍고 싶을 때 찍은 사진이 더 너다울 것 같아. | partial | fit | VARIANT_MISSING |
| `p3.common.m07.b4.choice.c.line.002` | 루아 | 나도 안내문은 같이 봐 줄게. | partial | fit | VARIANT_MISSING |
| `p3.common.m07.b5.choice.a.line.003` | 루아 | 난 여기 조금 더 있을게. 다 젖는 건 좀 그래. | partial | fit | VARIANT_MISSING |
| `p3.common.m07.b5.choice.b.line.002` | 새얀 | 에이, 지금 뛰어야 제일 재밌는데. | fit | weak | tone: hurt(-5)인데 상처받은 기색보다 비를 맞고 뛰고 싶다는 가벼운 투정으로 들린다. |
| `p3.common.m07.b5.choice.b.line.003` | 루아 | 응. 빗소리 듣고 있으니까 좋다. | partial | fit | VARIANT_MISSING |
| `p3.common.m07.b5.choice.c.line.002` | 루아 | 고마워. 여기서 기다리고 있을게. | partial | fit | VARIANT_MISSING |
| `p3.common.m10.b5.line.004` | 서술 | {cast:cast.04\|은} 며칠째 혼자 공부한다며 단체방에 답이 없었다. | n/a | misfit | flow: 낮부터 자정까지 함께 공부한 직후인데 며칠째 혼자 공부했다고 해서 앞 장면과 어긋난다. |

## 사건 흐름 메모 (모델)

- **ev.2024-03.opening**: 복도에서 다시 만난 설렘과 어색함이 창가의 지침으로 이어진다. 총회와 식당과 부스 정리에서 사람이 많아졌다가, 노을 진 정문에서 한 사람만 남는다. 가로등이 켜지는 갈림길에서 하루의 긴장이 마지막으로 모인다. 기숙사 방에서 오늘 본 세 사람을 짚으며 하루가 끝난다.
- **ev.2024-05.festival**: 오전 바람이 제목을 날린 일이 점심 만남에 잠깐 남고, 오후 부스 준비로 넘어간다. 쉬는 벤치에서 지난 이야기를 꺼낼 틈이 생겼다가, 무대 뒤 상자 사고로 다시 바빠진다. 저녁에 하늘이 흐려져 철수가 급해지고, 공연 앞에서는 비를 아직 남겨 둔 채 누구 옆에 앉을지만 고른다. 밤 기숙사에 예보대로 비가 오며 하루가 닫히고, 앞 장면이 다음 장면에 필요한 긴장을 미리 끝내지는 않는다.
- **ev.2024-07.summer**: 한산한 더운 오전이 방학 이야기와 빈 운동장 기억으로 이어지고, 뜨거운 골목에서 같이 갈지가 한 번 갈린다. 도서관에 먹구름이 오며 사진 일을 남겨 두고, 밤 소나기와 우산 하나가 그 하루를 마지막 고르기로 닫는다. 기숙사 점검은 비를 맞은 결과를 말할 뿐 앞 장면의 긴장을 미리 풀어 버리지 않아, 감정 흐름은 유지된다.
- **ev.2024-10.exam**: 시험 전날 오후 도서관에서 만나 같이 공부하고, 저녁에 틀린 문제로 무거워졌다가, 열람실 자리를 정하고 자정 바람에 봄 얘기를 꺼내는 순서는 자연스럽다. 새벽 단체방에서 낮에 같이 있던 사람을 며칠째 혼자 공부한 사람으로 적어서 앞 장면과 어긋난다. 시험 날 아침 창가 복습과 시험장 앞 인사는 전날 밤의 기운을 받아 시험 직전으로 넘어간다.
