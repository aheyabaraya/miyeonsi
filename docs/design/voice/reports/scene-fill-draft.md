# 말투 검사 결과: 장면 채우기 대사 초안

자동 생성 파일이다. 고치지 말고 `python3 -m db.tools.voice scene-report`로 다시 만든다. 대사는 고치지 않았다(판정만).

검사기 0.1.0 · 프로필 `voice.player` 0.1.0 `be3cc78803d6`, `voice.type.ENFP` 0.1.0 `3f3fbefe4d29`, `voice.type.INFP` 0.1.0 `61966bf24322`, `voice.type.ISTP` 0.1.0 `0a1cb5f6a2a0`

## 가정 (ctx)

| 칸 | 값 | 이유 |
|---|---|---|
| 상대 | 플레이어 | 초안 줄에 상대 표시가 없다 |
| 관계 | 세 사람 모두 동기 `peer` | `cast.relation`이 비어 있다(V4·P2 미정) |
| 닿는 호감 단계 | 2024-03: 0,20,40,60,80 · 2024-05: 20,40,60,80 · 2024-07: 40,60,80 · 2024-10: 60,80 | 3월은 0부터, 이후는 등장 하한(F18 5월 20·7월 40·10월 75)의 근사. 단계 범위 파일은 아직 없다 |
| 말투 수준 | 원고 파일 `registers`의 한 변형 | 원고는 줄마다 한 변형만 썼다 |
| 검사하지 않음 | naingi 46줄, narrator 98줄 | 서술·나인기 말투 프로필이 없다 |

## 판정 수

| 누구 | 줄 | 통과 | 경고 | 실패 |
|---|---:|---:|---:|---:|
| 새얀 cast.01 (ENFP) | 91 | 85 | 6 | 0 |
| 루아 cast.04 (INFP) | 77 | 59 | 0 | 18 |
| 나츠 cast.08 (ISTP) | 25 | 16 | 0 | 9 |
| 선택지 글 | 66 | 63 | 3 | 0 |
| 플레이어 대사 | 13 | 13 | 0 | 0 |

## 사유 코드별 줄 수

| 누구 | 코드 | 심각도 | 줄 |
|---|---|---|---:|
| 새얀 cast.01 (ENFP) | `LEN_TOO_MANY_SENTENCES` | warn | 1 |
| 새얀 cast.01 (ENFP) | `PUNCT_EXCL_OVER` | warn | 5 |
| 루아 cast.04 (INFP) | `LEN_TOO_MANY_SENTENCES` | warn | 1 |
| 루아 cast.04 (INFP) | `VARIANT_MISSING` | fail | 18 |
| 나츠 cast.08 (ISTP) | `FORBID_SLANG` | fail | 1 |
| 나츠 cast.08 (ISTP) | `VARIANT_MISSING` | fail | 8 |
| 선택지 글 | `LEN_TOO_MANY_SENTENCES` | warn | 3 |

## 배치 검사 (히로인별, 경고만)

| 누구 | 코드 | 값 | 기준 |
|---|---|---|---|
| 새얀 cast.01 (ENFP) | `BATCH_EXCL_RATE`  | 0.462 | [0.4] |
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
| fail | `p3.common.m03.b2.choice.a.line.003` | polite | 시작도 전에 시간표부터 생기는 기분이네요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b2.choice.b.line.003` | polite | 정해진 것 없이 시작하는 거, 저는 좋아요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b2.choice.c.line.002` | polite | 박수 소리가 꽤 크네요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b3.choice.a.line.003` | polite | 아, 네… 그게 빠르긴 하겠네요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b3.choice.b.line.003` | polite | 기분으로 고르는 거, 좋네요. 저는… 따뜻한 거요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b3.choice.c.line.002` | polite | 그럼 저도… 그 옆에 거로 할게요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b3.line.003` | polite | …먼저 고르셔도 돼요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b3.line.004` | polite | 뒤에 줄 길어요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b4.choice.a.line.003` | polite | 숫자만 보니까, 그림이 갑자기 작아 보이네요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b4.choice.b.line.003` | polite | 이 그림처럼, 아직 없는 장면을 상상하게 되네요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b4.choice.c.line.002` | polite | 저도 한 장 받아 둘게요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b5.choice.a.line.002` | polite | 그럼 두 분, 조심히 들어가세요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b5.choice.b.line.001` | polite | 아… 네. 혼자 걷는 것보다 좋을 것 같아요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b5.choice.c.line.002` | polite | 좋아요. 같이 가요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b5.line.003` | polite | 저는 도서관 쪽이요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b5.line.004` | polite | 기숙사요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b6.choice.a.line.005` | polite | 아… 오늘은 좀 지쳐서요. 다음에… 같이 가요. | LEN_TOO_MANY_SENTENCES(warn); VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b6.choice.a.line.006` | polite | 오늘은 그냥 들어갈게요. 다음에요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b6.choice.b.line.005` | polite | 좋아요. 창가 자리가 아직 비어 있으면 좋겠네요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b6.choice.b.line.006` | polite | 좋아요. 조용한 데면 괜찮아요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b6.choice.c.line.005` | polite | 네, 조심히 들어가세요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b6.choice.c.line.006` | polite | 네. 들어가세요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b6.line.006` | polite | 불이 하나씩 켜지니까, 길이 이어지는 것 같아요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.b6.line.009` | polite | 저기 가로등 하나, 깜빡거리네요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.entry.line.004` | polite | 아, 안녕하세요. …또 뵙네요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m03.entry.line.006` | polite | 아, 안녕하세요. 선이 좀 꼬여서요. | VARIANT_MISSING(fail) |
| fail | `p3.common.m10.b5.line.003` | casual | ㅇㅋ | FORBID_SLANG(fail) |
| warn | `p3.common.m03.b2.choice.b` | choice | 저요. 일단 하면서 맞춰 볼게요. | LEN_TOO_MANY_SENTENCES(warn) |
| warn | `p3.common.m03.b5.choice.b.line.002` | casual | 오, 그럼 난 호수 쪽! 다들 잘 가! | PUNCT_EXCL_OVER(warn) |
| warn | `p3.common.m03.b5.choice.c.line.003` | casual | 오, 기숙사 팀이네. 난 호수 쪽! 잘 가! | PUNCT_EXCL_OVER(warn) |
| warn | `p3.common.m03.b6.choice.b.line.004` | casual | 도서관? 음… 오늘은 좀. 다음에 가자! | LEN_TOO_MANY_SENTENCES(warn) |
| warn | `p3.common.m05.b1.choice.b.line.002` | casual | 좋아! 이건 아침 바람 편, 이건 벚꽃 편. 벌써 재밌다! | PUNCT_EXCL_OVER(warn) |
| warn | `p3.common.m05.b4.choice.b` | choice | 앞은 내가 할게. 너희는 뒤에서 짐 싸 줘. | LEN_TOO_MANY_SENTENCES(warn) |
| warn | `p3.common.m07.b3.choice.a.line.002` | casual | 좋아! 첫 곡은 내가 고를게. 다들 들어와! | PUNCT_EXCL_OVER(warn) |
| warn | `p3.common.m07.b5.choice.a.line.002` | casual | 좋아! 정류장까지 누가 먼저 가나 내기야! | PUNCT_EXCL_OVER(warn) |
| warn | `p3.common.m10.b2.choice.b` | choice | 많이 지쳤지? 잠깐 쉬었다 하자. | LEN_TOO_MANY_SENTENCES(warn) |
