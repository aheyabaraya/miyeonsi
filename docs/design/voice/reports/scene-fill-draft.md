# 말투 검사 결과: 장면 채우기 대사 초안

자동 생성 파일이다. 고치지 말고 `python3 -m db.tools.voice scene-report`로 다시 만든다. 대사는 고치지 않았다(판정만).

검사기 0.1.0 · 프로필 `voice.cast.cast.04` 0.2.0 `0b9bd009e123`, `voice.player` 0.1.0 `c6d74a95b245`, `voice.type.ENFP` 0.2.0 `262e9d4a049c`, `voice.type.ESFJ` 0.1.1 `b78983fd532a`, `voice.type.INTJ` 0.1.0 `7b446da9be47`, `voice.type.ISTP` 0.2.0 `4594da32e073`

## 가정 (ctx)

| 칸 | 값 | 이유 |
|---|---|---|
| 상대 | 플레이어 | 초안 줄에 상대 표시가 없다 |
| 관계 | 새얀 cast.01: `peer` · 루아 cast.04: `senior` · 나츠 cast.08: `peer` · 시온 cast.13: `peer` · 모아 cast.16: `peer` | 시드 `cast.relation`. 비어 있으면 동기로 본다 |
| 닿는 호감 단계 | 계산기 단계 범위(`ranges.rows()`를 이 실행 안에서 계산, `build/` 파일은 읽지 않음, 입력 해시 `25dada0a0b43, 48f735b47b43`). 범위 줄이 없는 장면만 달별 표 「어림」: 2024-03: 0,20,40,60,80 · 2024-05: 20,40,60,80 · 2024-07: 40,60,80 · 2024-10: 60,80 | 이번 실행: range 202줄. 범위 입력(사건·문턱·달력·관계)이 바뀌면 해시가 바뀌어 `--check`가 오래됨으로 잡는다(F43) |
| 말투 수준 | 원고 파일 `registers`의 한 변형 | 원고는 줄마다 한 변형만 썼다 |
| 화면 | `scenes.json` 장면의 `dialogueChannel`(없으면 말 `spoken`). 지금 `message`: m10.b5 | 문자·단체방 화면 규칙(F40) |
| 첫 만남 (F39) | 새얀 cast.01: p3.saeyan.meet (2024-03-08) 끝까지 해요체 · 루아 cast.04: p3.saeyan.meet (2024-03-08) 끝까지 해요체 · 나츠 cast.08: ev.2024-03.opening (2024-03-29) 끝까지 해요체 · 모아 cast.16: ev.2024-04.m16.meet (2024-04-05) 끝까지 해요체 | 그 히로인의 `introduced`를 켜는 사건이 끝날 때까지는 해요체만 닿는다(프로필 `speechTiers.firstMeeting`) |
| 검사하지 않음 | naingi 48줄, narrator 110줄 | 서술·나인기 말투 프로필이 없다 |

## 판정 수

「실패」는 진짜 말투 실패(높임 어긋남, 금지 표현 등)만 센다. 말투 수준 변형이 아직 없는 것(`VARIANT_MISSING`·`VARIANT_EXTRA`)은 「콘텐츠 할 일」로 따로 센다(F43). 할 일이 있는 줄도 말투 판정은 통과·경고일 수 있다. 작가가 원고 줄의 `voiceOff`로 끈 규칙은 「작가 예외」로 따로 센다(판정에 넣지 않는다).

| 누구 | 줄 | 통과 | 경고 | 실패 | 콘텐츠 할 일 | 작가 예외 |
|---|---:|---:|---:|---:|---:|---:|
| 새얀 cast.01 (ENFP) | 91 | 85 | 6 | 0 | 0 | 0 |
| 루아 cast.04 (INFP) | 77 | 76 | 1 | 0 | 32 | 0 |
| 나츠 cast.08 (ISTP) | 25 | 25 | 0 | 0 | 6 | 0 |
| 모아 cast.16 (ESFJ) | 9 | 9 | 0 | 0 | 0 | 0 |
| 선택지 글 | 72 | 67 | 5 | 0 | 0 | 0 |
| 플레이어 대사 | 14 | 14 | 0 | 0 | 0 | 0 |

## 사유 코드별 줄 수

| 누구 | 코드 | 심각도 | 줄 |
|---|---|---|---:|
| 새얀 cast.01 (ENFP) | `LEN_TOO_MANY_SENTENCES` | warn | 1 |
| 새얀 cast.01 (ENFP) | `NAME_LITERAL` | warn | 1 |
| 새얀 cast.01 (ENFP) | `PUNCT_EXCL_OVER` | warn | 4 |
| 루아 cast.04 (INFP) | `LEN_TOO_MANY_SENTENCES` | warn | 1 |
| 선택지 글 | `LEN_LINE_LONG` | warn | 1 |
| 선택지 글 | `LEN_TOO_MANY_SENTENCES` | warn | 5 |

## 배치 검사 (히로인별, 경고만)

| 누구 | 코드 | 값 | 기준 |
|---|---|---|---|
| 새얀 cast.01 (ENFP) | 없음 | | |
| 루아 cast.04 (INFP) | `BATCH_END_DRIFT` haeyo.yo | 0.239 | [0.04] |
| 나츠 cast.08 (ISTP) | `BATCH_END_DRIFT` haeyo.yo | 0.353 | [0.04] |
| 모아 cast.16 (ESFJ) | 없음 | | |
| 시온 cast.13 (INTJ) | 없음 | | |

어미 비율(중립 문장 제외):

- 새얀 cast.01 (ENFP): `hae.eo` 0.373, `haera.ja` 0.105, `hae.ji` 0.092, `haera.da` 0.092, `hae.ya` 0.085, `hae.lge` 0.065
- 루아 cast.04 (INFP): `hae.eo` 0.444, `haeyo.yo` 0.239, `hae.lge` 0.077, `haera.da` 0.06, `hae.ne` 0.043, `hae.conn` 0.034
- 나츠 cast.08 (ISTP): `hae.eo` 0.441, `haeyo.yo` 0.353, `hae.ne` 0.088, `hae.ji` 0.029, `hae.llae` 0.029, `hae.neunde` 0.029
- 모아 cast.16 (ESFJ): `haeyo.yo` 1.0
- 시온 cast.13 (INTJ): 

## 콘텐츠 할 일: 판 필요

38줄. 그 줄이 보일 수 있는 호감 단계에서 원고에 없는 말투 수준 변형이 필요하다(또는 닿지 않는 변형이 있다). 도구 실패가 아니라 쓸 일이다. 단계 근거가 「어림」이면 그 장면의 계산 범위가 생긴 뒤 다시 본다.

| 줄 ID | 있는 판 | 필요한 판 (단계) | 단계 근거 | 문장 |
|---|---|---|---|---|
| `p3.common.m05.b1.line.003` | casual | 없음 polite (20) | range | 뒷면 문구는 고르고 있어. 어디에 놓느냐에 따라 달라질 것 같아. |
| `p3.common.m05.b2.choice.a.line.003` | casual | 없음 polite (0,20) | range | 그때 일, 아직 마음속에 조용히 남아 있어. 꺼내 줘서 고마워. |
| `p3.common.m05.b2.choice.a.line.004` | casual | 없음 polite (0,20) | range | 지난 일을 천천히 떠올리는 거, 나는 좋아해. |
| `p3.common.m05.b2.choice.a.line.005` | casual | 없음 polite (0) | range | 그때. 나쁘지 않았어. |
| `p3.common.m05.b2.choice.b.line.002` | casual | 없음 polite (0,20) | range | 응, 바람 얘기만 해도 충분하겠다. |
| `p3.common.m05.b2.choice.c.line.003` | casual | 없음 polite (0,20) | range | 아, 바쁜가 보구나. 나는 그냥 듣고만 있을게. |
| `p3.common.m05.b2.line.003` | casual | 없음 polite (0,20) | range | 벌써 5월이네. 다들 3월부터 어떻게 지냈어? |
| `p3.common.m05.b2.line.004` | casual | 없음 polite (0) | range | 부스 줄, 아직 길어. |
| `p3.common.m05.b3.choice.a.line.003` | casual | 없음 polite (0,20) | range | 응, 상자가 먼저겠지. 이 장식은 그냥 버려지려나. |
| `p3.common.m05.b3.choice.b.line.003` | casual | 없음 polite (0,20) | range | 고마워. 이 장식, 그냥 지나치지 않아 줘서. |
| `p3.common.m05.b3.choice.c.line.002` | casual | 없음 polite (0,20) | range | 응, 다녀와. 여기는 우리가 정리하고 있을게. |
| `p3.common.m05.b3.line.003` | casual | 없음 polite (0,20) | range | 이 종이 장식, 찢어졌네. 누가 하나하나 오린 걸 텐데. |
| `p3.common.m05.b3.line.004` | casual | 없음 polite (0) | range | 경첩 빠졌어. 이거부터. |
| `p3.common.m05.b4.choice.a.line.003` | casual | 없음 polite (0,20) | range | 앞에서 사람들한테 말하는 거, 나는 좀 자신 없는데. |
| `p3.common.m05.b4.choice.b.line.002` | casual | 없음 polite (0,20) | range | 응, 뒤에서 차분히 싸는 게 나는 편해. 엽서는 맡겨 줘. |
| `p3.common.m05.b4.choice.b.line.003` | casual | 없음 polite (0) | range | 학생회 얘기는 내가 이미 듣고 있었는데. 알았어. |
| `p3.common.m05.b4.choice.c.line.002` | casual | 없음 polite (0,20) | range | 알았어. 손이 모자라면 불러 줘. |
| `p3.common.m05.b4.line.003` | casual | 없음 polite (0,20) | range | 부스에 내놓은 엽서는 젖으면 안 되니까, 비닐부터 씌울게. |
| `p3.common.m05.b4.line.004` | casual | 없음 polite (0) | range | 학생회 무전 들었어. 철수 시간 정해서 알려 달래. |
| `p3.common.m05.b5.choice.b.line.002` | casual | 없음 polite (0,20) | range | 여기 오길 잘했다. 뒤에서 보면 무대가 한 장의 그림 같아. |
| `p3.common.m05.b5.choice.b.line.003` | casual | 없음 polite (0) | range | 여기가 조명 제일 잘 보여. 앉아. |
| `p3.common.m05.b5.choice.c.line.002` | casual | 없음 polite (0,20) | range | 거기도 괜찮겠다. |
| `p3.common.m05.entry.line.004` | casual | 없음 polite (20) | range | 안쪽 그늘은 좀 괜찮아. 가격표를 쓰는데, 종이가 자꾸 들썩여. |
| `p3.common.m07.b2.choice.a.line.004` | casual | 없음 polite (20) | range | 그때 옆에 네가 있어서, 생각보다 편했어. |
| `p3.common.m07.b2.choice.a.line.005` | casual | 없음 polite (20) | range | 응. 그날 밤 공기가 아직 조금 생각나. |
| `p3.common.m07.b2.choice.b.line.002` | casual | 없음 polite (20) | range | 시원해. 오늘은 이걸로 충분한 것 같아. |
| `p3.common.m07.b2.choice.c.line.003` | casual | 없음 polite (20) | range | 아니야. 별 얘기 아니었어. |
| `p3.common.m07.b2.line.004` | casual | 없음 polite (20) | range | 운동장이 텅 비니까, 축제 때랑 다른 곳 같아. |
| `p3.common.m07.b3.choice.a.line.003` | casual | 없음 polite (20) | range | 큰 소리 나는 방은, 난 좀 힘들 것 같은데. |
| `p3.common.m07.b3.choice.b.line.003` | casual | 없음 polite (20) | range | 응, 그게 좋겠어. 이 정도 인원이 편해. |
| `p3.common.m07.b3.choice.c.line.002` | casual | 없음 polite (20) | range | 그럼 난 조금만 더 생각해 볼게. |
| `p3.common.m07.b4.choice.a.line.003` | casual | 없음 polite (20) | range | 표까지 짜면, 난 좀 숨이 막힐 것 같아. |
| `p3.common.m07.b4.choice.b.line.003` | casual | 없음 polite (20) | range | 응, 찍고 싶을 때 찍은 사진이 더 너다울 것 같아. |
| `p3.common.m07.b4.choice.c.line.002` | casual | 없음 polite (20) | range | 나도 안내문은 같이 봐 줄게. |
| `p3.common.m07.b4.line.004` | casual | 없음 polite (20) | range | 마감이 8월 말이네. 시간은 있어 보여. |
| `p3.common.m07.b5.choice.a.line.003` | casual | 없음 polite (20) | range | 난 여기 조금 더 있을게. 다 젖는 건 좀 그래. |
| `p3.common.m07.b5.choice.b.line.003` | casual | 없음 polite (20) | range | 응. 빗소리 듣고 있으니까 좋다. |
| `p3.common.m07.b5.choice.c.line.002` | casual | 없음 polite (20) | range | 고마워. 여기서 기다리고 있을게. |

## 작가 예외 (줄별로 끈 규칙)

0줄. 원고 줄의 `voiceOff`로 작가가 끈 규칙이다. 검사기는 찾은 내용을 그대로 보이고 판정에는 넣지 않는다.


## 고쳐 써야 할 줄 (사람 또는 에이전트, Founder 결정)

실패와 경고 줄 전부. 위에서부터 나쁜 순. 기계적으로 고칠 수 있는 토큰·조사 오류(`TOKEN_*`): 0건.

| 판정 | 줄 ID | 말투 | 단계 근거 | 문장 | 사유 |
|---|---|---|---|---|---|
| warn | `p3.common.m03.b2.choice.b` | choice | - | 저요. 일단 하면서 맞춰 볼게요. | LEN_TOO_MANY_SENTENCES(warn) |
| warn | `p3.common.m03.b5.choice.b.line.002` | casual | range | 오, 그럼 난 호수 쪽! 다들 잘 가! | PUNCT_EXCL_OVER(warn) |
| warn | `p3.common.m03.b5.choice.c.line.003` | casual | range | 오, 기숙사 팀이네. 난 호수 쪽! 잘 가! | PUNCT_EXCL_OVER(warn) |
| warn | `p3.common.m03.b6.choice.a.line.005` | polite | range | 아… 오늘은 좀 지쳐서요. 다음에… 같이 가요. | LEN_TOO_MANY_SENTENCES(warn) |
| warn | `p3.common.m03.b6.choice.b.line.004` | casual | range | 도서관? 음… 오늘은 좀. 다음에 가자! | LEN_TOO_MANY_SENTENCES(warn) |
| warn | `p3.common.m05.b1.choice.b.line.002` | casual | range | 좋아! 이건 아침 바람 편, 이건 벚꽃 편. 벌써 재밌다! | PUNCT_EXCL_OVER(warn) |
| warn | `p3.common.m05.b3.choice.b.line.002` | casual | range | 어, 응. 장식 옆에 비슷한 색 젤을 모아 둘게. | NAME_LITERAL(warn) |
| warn | `p3.common.m05.b4.choice.b` | choice | - | 앞은 내가 할게. 너희는 뒤에서 짐 싸 줘. | LEN_TOO_MANY_SENTENCES(warn) |
| warn | `p3.common.m07.b5.choice.a.line.002` | casual | range | 좋아! 정류장까지 누가 먼저 가나 내기야! | PUNCT_EXCL_OVER(warn) |
| warn | `p3.common.m10.b2.choice.b` | choice | - | 많이 지쳤지? 잠깐 쉬었다 하자. | LEN_TOO_MANY_SENTENCES(warn) |
| warn | `p3.m16.meet.b1.choice.b` | choice | - | 새 안이 재밌어 보여요. 한번 바꿔 봐요. | LEN_TOO_MANY_SENTENCES(warn) |
| warn | `p3.m16.meet.b2.choice.a` | choice | - | 글씨 간격이 비뚤어졌어요. 다시 맞추는 게 좋겠어요. | LEN_LINE_LONG(warn); LEN_TOO_MANY_SENTENCES(warn) |
