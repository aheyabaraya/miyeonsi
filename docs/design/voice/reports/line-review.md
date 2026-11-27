# 대사 자동 검토: 장면 채우기 4개 사건

자동 생성 파일이다. 고치지 말고 `python3 db/tools/agentq.py line-review`로 다시 만든다. 사람 검토가 아니다. 대사는 고치지 않았다.

## 기준

| 축 | 무엇으로 | 판정 |
|---|---|---|
| 말투 수준 ↔ 단계 범위 | 말투 검사기(`voice scene-report`와 같은 줄), 계산기 단계 범위(`eventsys ranges`), 말투 프로필, 첫 만남 규칙 | 닿는 단계에서 높임·단계 어긋남 코드가 나오면 「안 맞음」, 판 변형만 없으면 「일부」 |
| 어조 ↔ 장면 분위기·사건 흐름 | 장면 `situationKo`·`moodKo`·시각·장소·자리 역할(사건 순서대로), 줄마다 규칙 점수·감정 꼬리표·단계·말투 판정, 말투 프로필 → 모델 한 번(사건마다) | 모델이 낸 표시만(안 맞음/약함). 형식·줄 ID를 검사한 출력만 씀 |

말투 검사기 0.1.0 · 단계 범위 입력 해시 `sha256:d0436a095b2a`

## 모델 실행

| 사건 | 상태 | 실행 | 공급자/모델/노력 | 입력 해시 |
|---|---|---|---|---|
| ev.2024-03.opening | ok | 35414772-8c62-4400-b33c-cfb073f7815e | grok/grok-4.7/xhigh | `abfd6212ab958f35` |
| ev.2024-05.festival | not_run — G001: no canned output for review.ev.2024-05.festival (input hash 7a8c6d4b0b66f1b04a28bb79369cb30007903931dfd842dae2d5e686b3c91532); run live with --record | - | -/-/- | `7a8c6d4b0b66f1b0` |
| ev.2024-07.summer | not_run — G001: no canned output for review.ev.2024-07.summer (input hash 9a8db1d669ce8269e1931fee5b773cbba70e23e6f00394467064db4c3a82da05); run live with --record | - | -/-/- | `9a8db1d669ce8269` |
| ev.2024-10.exam | not_run — G001: no canned output for review.ev.2024-10.exam (input hash 49159dc1ead7ec19321f8e0ae3ad8471d70d731dbf78e36e38ad56eb3374c2d3); run live with --record | - | -/-/- | `49159dc1ead7ec19` |

## 수

| 줄 | 단계 안 맞음 | 단계 일부 | 분위기 안 맞음 | 분위기 약함 | 분위기 미실행 | 둘 다 안 맞음 |
|---:|---:|---:|---:|---:|---:|---:|
| 350 | 0 | 38 | 2 | 0 | 249 | 0 |

## 둘 다 안 맞음

없음.

## 한쪽만 걸린 줄

| 줄 ID | 누구 | 문장 | 단계 | 분위기 | 이유 |
|---|---|---|---|---|---|
| `p3.common.m03.b6.line.001` | 서술 | 다른 둘과 헤어지고 {cast:cast.01\|과} 둘만 남았다. 가로등이 하나씩 켜졌다. | n/a | misfit | flow: 앞 장면에서 같이 걸을 사람이 갈리는데, 이 대사는 항상 새얀과 둘만 남았다고 정해 버린다. |
| `p3.common.m03.b6.choice.c.line.004` | 새얀 | 응, 너도 잘 가! 오늘 재밌었어. | fit | misfit | tone: 실망으로 찍힌 말인데, 아쉬움 없이 오늘이 재미있었다고 밝게 끝낸다. |
| `p3.common.m05.entry.line.004` | 루아 | 안쪽 그늘은 좀 괜찮아. 가격표를 쓰는데, 종이가 자꾸 들썩여. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b1.line.003` | 루아 | 뒷면 문구는 고르고 있어. 어디에 놓느냐에 따라 달라질 것 같아. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b2.line.003` | 루아 | 벌써 5월이네. 다들 3월부터 어떻게 지냈어? | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b2.line.004` | 나츠 | 부스 줄, 아직 길어. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b2.choice.a.line.003` | 루아 | 그때 일, 아직 마음속에 조용히 남아 있어. 꺼내 줘서 고마워. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b2.choice.a.line.004` | 루아 | 지난 일을 천천히 떠올리는 거, 나는 좋아해. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b2.choice.a.line.005` | 나츠 | 그때. 나쁘지 않았어. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b2.choice.b.line.002` | 루아 | 응, 바람 얘기만 해도 충분하겠다. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b2.choice.c.line.003` | 루아 | 아, 바쁜가 보구나. 나는 그냥 듣고만 있을게. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b3.line.003` | 루아 | 이 종이 장식, 찢어졌네. 누가 하나하나 오린 걸 텐데. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b3.line.004` | 나츠 | 경첩 빠졌어. 이거부터. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b3.choice.a.line.003` | 루아 | 응, 상자가 먼저겠지. 이 장식은 그냥 버려지려나. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b3.choice.b.line.003` | 루아 | 고마워. 이 장식, 그냥 지나치지 않아 줘서. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b3.choice.c.line.002` | 루아 | 응, 다녀와. 여기는 우리가 정리하고 있을게. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b4.line.003` | 루아 | 엽서는 젖으면 안 되니까, 비닐부터 씌울게. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b4.line.004` | 나츠 | 학생회 무전 들었어. 철수 시간 정해서 알려 달래. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b4.choice.a.line.003` | 루아 | 앞에서 사람들한테 말하는 거, 나는 좀 자신 없는데. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b4.choice.b.line.002` | 루아 | 응, 뒤에서 차분히 싸는 게 나는 편해. 엽서는 맡겨 줘. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b4.choice.b.line.003` | 나츠 | 학생회 얘기는 내가 이미 듣고 있었는데. 알았어. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b4.choice.c.line.002` | 루아 | 알았어. 손이 모자라면 불러 줘. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b5.choice.b.line.002` | 루아 | 여기 오길 잘했다. 뒤에서 보면 무대가 한 장의 그림 같아. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b5.choice.b.line.003` | 나츠 | 여기가 조명 제일 잘 보여. 앉아. | partial | not_run | VARIANT_MISSING |
| `p3.common.m05.b5.choice.c.line.002` | 루아 | 거기도 괜찮겠다. | partial | not_run | VARIANT_MISSING |
| `p3.common.m07.b2.line.004` | 루아 | 운동장이 텅 비니까, 축제 때랑 다른 곳 같아. | partial | not_run | VARIANT_MISSING |
| `p3.common.m07.b2.choice.a.line.004` | 루아 | 그때 옆에 네가 있어서, 생각보다 편했어. | partial | not_run | VARIANT_MISSING |
| `p3.common.m07.b2.choice.a.line.005` | 루아 | 응. 그날 밤 공기가 아직 조금 생각나. | partial | not_run | VARIANT_MISSING |
| `p3.common.m07.b2.choice.b.line.002` | 루아 | 시원해. 오늘은 이걸로 충분한 것 같아. | partial | not_run | VARIANT_MISSING |
| `p3.common.m07.b2.choice.c.line.003` | 루아 | 아니야. 별 얘기 아니었어. | partial | not_run | VARIANT_MISSING |
| `p3.common.m07.b3.choice.a.line.003` | 루아 | 큰 소리 나는 방은, 난 좀 힘들 것 같은데. | partial | not_run | VARIANT_MISSING |
| `p3.common.m07.b3.choice.b.line.003` | 루아 | 응, 그게 좋겠어. 이 정도 인원이 편해. | partial | not_run | VARIANT_MISSING |
| `p3.common.m07.b3.choice.c.line.002` | 루아 | 그럼 난 조금만 더 생각해 볼게. | partial | not_run | VARIANT_MISSING |
| `p3.common.m07.b4.line.004` | 루아 | 마감이 8월 말이네. 시간은 있어 보여. | partial | not_run | VARIANT_MISSING |
| `p3.common.m07.b4.choice.a.line.003` | 루아 | 표까지 짜면, 난 좀 숨이 막힐 것 같아. | partial | not_run | VARIANT_MISSING |
| `p3.common.m07.b4.choice.b.line.003` | 루아 | 응, 찍고 싶을 때 찍은 사진이 더 너다울 것 같아. | partial | not_run | VARIANT_MISSING |
| `p3.common.m07.b4.choice.c.line.002` | 루아 | 나도 안내문은 같이 봐 줄게. | partial | not_run | VARIANT_MISSING |
| `p3.common.m07.b5.choice.a.line.003` | 루아 | 난 여기 조금 더 있을게. 다 젖는 건 좀 그래. | partial | not_run | VARIANT_MISSING |
| `p3.common.m07.b5.choice.b.line.003` | 루아 | 응. 빗소리 듣고 있으니까 좋다. | partial | not_run | VARIANT_MISSING |
| `p3.common.m07.b5.choice.c.line.002` | 루아 | 고마워. 여기서 기다리고 있을게. | partial | not_run | VARIANT_MISSING |

## 사건 흐름 메모 (모델)

- **ev.2024-03.opening**: 설렘으로 시작한 하루가 창가의 지친 숨과 총회의 소란, 식당의 망설임을 지나 노을의 갈림으로 잦아든 뒤 방에서 정리된다. 장면마다 감정의 높이가 바뀌고, 다음 장면이 앞의 긴장을 미리 풀지 않아 흐름은 대체로 유지된다. 다만 둘만 남는 첫 서술이 함께 걷는 사람을 새얀으로 고정해, 바로 앞에서 갈라 둔 선택을 지운다. 그 작별은 실망 대신 즐거운 하루로 끝나, 노을의 아쉬움과도 어긋난다.
- **ev.2024-05.festival**: 미실행 (not_run)
- **ev.2024-07.summer**: 미실행 (not_run)
- **ev.2024-10.exam**: 미실행 (not_run)
