# 말투 검사 결과: 장면 채우기 대사 초안

자동 생성 파일이다. 고치지 말고 `python3 -m db.tools.voice scene-report`로 다시 만든다. 대사는 고치지 않았다(판정만).

검사기 0.1.0 · 프로필 `voice.player` 0.1.0 `c6d74a95b245`, `voice.type.ENFP` 0.2.0 `262e9d4a049c`, `voice.type.INFP` 0.2.0 `4888b49fb642`, `voice.type.ISTP` 0.2.0 `4594da32e073`

## 가정 (ctx)

| 칸 | 값 | 이유 |
|---|---|---|
| 상대 | 플레이어 | 초안 줄에 상대 표시가 없다 |
| 관계 | 새얀 cast.01: `peer` · 루아 cast.04: `senior` · 나츠 cast.08: `peer (default, seed null)` | 시드 `cast.relation`. 비어 있으면 동기로 본다 |
| 닿는 호감 단계 | 2024-03: 0,20,40,60,80 · 2024-05: 20,40,60,80 · 2024-07: 40,60,80 · 2024-10: 60,80 | 3월은 0부터, 이후는 등장 하한(F18 5월 20·7월 40·10월 75)의 근사. 단계 범위 파일은 아직 없다 |
| 말투 수준 | 원고 파일 `registers`의 한 변형 | 원고는 줄마다 한 변형만 썼다 |
| 화면 | `scenes.json` 장면의 `dialogueChannel`(없으면 말 `spoken`). 지금 `message`: m10.b5 | 문자·단체방 화면 규칙(F40) |
| 첫 만남 (F39) | 새얀 cast.01: p3.saeyan.meet (2024-03-08) 끝까지 해요체 · 루아 cast.04: p3.saeyan.meet (2024-03-08) 끝까지 해요체 · 나츠 cast.08: ev.2024-03.opening (2024-03-29) 끝까지 해요체 ⚠ 시드에 `introduced` 효과 없음, 첫 등장 사건으로 봄 | 그 히로인의 `introduced`를 켜는 사건이 끝날 때까지는 해요체만 닿는다(프로필 `speechTiers.firstMeeting`) |
| 검사하지 않음 | naingi 46줄, narrator 98줄 | 서술·나인기 말투 프로필이 없다 |

## 판정 수

| 누구 | 줄 | 통과 | 경고 | 실패 |
|---|---:|---:|---:|---:|
| 새얀 cast.01 (ENFP) | 91 | 85 | 6 | 0 |
| 루아 cast.04 (INFP) | 77 | 56 | 1 | 20 |
| 나츠 cast.08 (ISTP) | 25 | 25 | 0 | 0 |
| 선택지 글 | 66 | 63 | 3 | 0 |
| 플레이어 대사 | 13 | 13 | 0 | 0 |

## 사유 코드별 줄 수

| 누구 | 코드 | 심각도 | 줄 |
|---|---|---|---:|
| 새얀 cast.01 (ENFP) | `LEN_TOO_MANY_SENTENCES` | warn | 1 |
| 새얀 cast.01 (ENFP) | `PUNCT_EXCL_OVER` | warn | 5 |
| 루아 cast.04 (INFP) | `LEN_TOO_MANY_SENTENCES` | warn | 1 |
| 루아 cast.04 (INFP) | `VARIANT_EXTRA` | warn | 20 |
| 루아 cast.04 (INFP) | `VARIANT_MISSING` | fail | 20 |
| 선택지 글 | `LEN_TOO_MANY_SENTENCES` | warn | 3 |

## 배치 검사 (히로인별, 경고만)

| 누구 | 코드 | 값 | 기준 |
|---|---|---|---|
| 새얀 cast.01 (ENFP) | 없음 | | |
| 루아 cast.04 (INFP) | `BATCH_END_DRIFT` haeyo.yo | 0.191 | [0.04] |
| 나츠 cast.08 (ISTP) | `BATCH_END_DRIFT` haeyo.yo | 0.353 | [0.04] |

어미 비율(중립 문장 제외):

- 새얀 cast.01 (ENFP): `hae.eo` 0.377, `hae.ji` 0.097, `haera.da` 0.097, `hae.ya` 0.091, `haera.ja` 0.091, `hae.neunde` 0.058
- 루아 cast.04 (INFP): `hae.eo` 0.47, `haeyo.yo` 0.191, `hae.lge` 0.096, `haera.da` 0.061, `hae.ne` 0.043, `hae.conn` 0.035
- 나츠 cast.08 (ISTP): `hae.eo` 0.441, `haeyo.yo` 0.353, `hae.ne` 0.088, `hae.ji` 0.029, `hae.llae` 0.029, `hae.neunde` 0.029

## 고쳐 써야 할 줄 (사람 또는 에이전트, Founder 결정)

실패와 경고 줄 전부. 위에서부터 나쁜 순. 기계적으로 고칠 수 있는 토큰·조사 오류(`TOKEN_*`): 0건.

| 판정 | 줄 ID | 말투 | 문장 | 사유 |
|---|---|---|---|---|
| fail | `p3.common.m05.b1.choice.a.line.003` | casual | 그렇게 놓으면 엽서가 다 비슷해 보일 것 같아. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b1.choice.b.line.003` | casual | 그럼 뒷면 문구도 이야기에 맞춰 고를게. 그게 더 잘 어울려. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b1.choice.c.line.002` | casual | 응, 나는 문구만 마저 고를게. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b1.line.003` | casual | 뒷면 문구는 고르고 있어. 어디에 놓느냐에 따라 달라질 것 같아. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b2.choice.a.line.003` | casual | 그때 일, 아직 마음속에 조용히 남아 있어. 꺼내 줘서 고마워. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b2.choice.a.line.004` | casual | 지난 일을 천천히 떠올리는 거, 나는 좋아해. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b2.choice.b.line.002` | casual | 응, 바람 얘기만 해도 충분하겠다. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b2.choice.c.line.003` | casual | 아, 바쁜가 보구나. 나는 그냥 듣고만 있을게. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b2.line.003` | casual | 벌써 5월이네. 다들 3월부터 어떻게 지냈어? | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b3.choice.a.line.003` | casual | 응, 상자가 먼저겠지. 이 장식은 그냥 버려지려나. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b3.choice.b.line.003` | casual | 고마워. 이 장식, 그냥 지나치지 않아 줘서. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b3.choice.c.line.002` | casual | 응, 다녀와. 여기는 우리가 정리하고 있을게. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b3.line.003` | casual | 이 종이 장식, 찢어졌네. 누가 하나하나 오린 걸 텐데. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b4.choice.a.line.003` | casual | 앞에서 사람들한테 말하는 거, 나는 좀 자신 없는데. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b4.choice.b.line.002` | casual | 응, 뒤에서 차분히 싸는 게 나는 편해. 엽서는 맡겨 줘. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b4.choice.c.line.002` | casual | 알았어. 손이 모자라면 불러 줘. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b4.line.003` | casual | 엽서는 젖으면 안 되니까, 비닐부터 씌울게. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b5.choice.b.line.002` | casual | 여기 오길 잘했다. 뒤에서 보면 무대가 한 장의 그림 같아. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.b5.choice.c.line.002` | casual | 거기도 괜찮겠다. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m05.entry.line.004` | casual | 안쪽 그늘은 좀 괜찮아. 가격표를 쓰는데, 종이가 자꾸 들썩여. | VARIANT_EXTRA(warn); VARIANT_MISSING(fail) |
| warn | `p3.common.m03.b2.choice.b` | choice | 저요. 일단 하면서 맞춰 볼게요. | LEN_TOO_MANY_SENTENCES(warn) |
| warn | `p3.common.m03.b5.choice.b.line.002` | casual | 오, 그럼 난 호수 쪽! 다들 잘 가! | PUNCT_EXCL_OVER(warn) |
| warn | `p3.common.m03.b5.choice.c.line.003` | casual | 오, 기숙사 팀이네. 난 호수 쪽! 잘 가! | PUNCT_EXCL_OVER(warn) |
| warn | `p3.common.m03.b6.choice.a.line.005` | polite | 아… 오늘은 좀 지쳐서요. 다음에… 같이 가요. | LEN_TOO_MANY_SENTENCES(warn) |
| warn | `p3.common.m03.b6.choice.b.line.004` | casual | 도서관? 음… 오늘은 좀. 다음에 가자! | LEN_TOO_MANY_SENTENCES(warn) |
| warn | `p3.common.m05.b1.choice.b.line.002` | casual | 좋아! 이건 아침 바람 편, 이건 벚꽃 편. 벌써 재밌다! | PUNCT_EXCL_OVER(warn) |
| warn | `p3.common.m05.b4.choice.b` | choice | 앞은 내가 할게. 너희는 뒤에서 짐 싸 줘. | LEN_TOO_MANY_SENTENCES(warn) |
| warn | `p3.common.m07.b3.choice.a.line.002` | casual | 좋아! 첫 곡은 내가 고를게. 다들 들어와! | PUNCT_EXCL_OVER(warn) |
| warn | `p3.common.m07.b5.choice.a.line.002` | casual | 좋아! 정류장까지 누가 먼저 가나 내기야! | PUNCT_EXCL_OVER(warn) |
| warn | `p3.common.m10.b2.choice.b` | choice | 많이 지쳤지? 잠깐 쉬었다 하자. | LEN_TOO_MANY_SENTENCES(warn) |
