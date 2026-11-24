# 새얀 voice 프로필 초안

Status: **초안 · Founder 승인 대기** (2026-11-25, voice-rules 세션)
스키마와 사유 코드: [README.md](README.md)

| 항목 | 값 |
|---|---|
| speakerID / 배역 | `saeyan` / `cast.01` (assignmentStatus `pilot_provisional`) |
| 원본 멤버 | M01 새얀, MBTI ENFP |
| 대본 근거 | `year.json` sha256 `44e5af48b3f4f12688c0a6dfcc18a4ce4ae3bd62003576a641feb6cc65596592` (main `ddde144`), 새얀 대사 258줄 · 574문장 |
| 멤버 설정 근거 | IDOL `assets/member-registry.yaml` @ `9f35dc3`, sha256 `cf83008e…` (읽기 전용) |

## 1. 근거 요약

**원본 멤버 설정(M01)에서 쓰는 것.** 말투 필드는 원본에 없다. 성격 리듬 「open, luminous, emotionally quick」, 취미(비 오는 날 반사 사진, 음성 메모, 구슬 모으기), 애착 물건(투명 구슬 팔찌). 대본의 사진·소리·구슬 소재가 여기서 나왔고, 말투에서는 「밝지만 감정 전환이 빠르다」를 지킨다. `saeyan_actor.json`도 「원본에 일상 말투 규칙은 없어서 만들지 않았다」고 적고 있다.

**대본에서 잰 것.** 아래 수치는 모두 대본 실측이다. 장난 흉내 7줄을 빼면 높임은 전부 반말이다.

**MBTI(ENFP)에서 쓰는 것.** 작은 일을 이야기로 키우기, 새 가능성에 대한 반응, 비판보다 격려가 통함, 혼자 정리할 시간이 필요함(교차 주의). 「느낌표·물결·애교」 고정관념은 대본과 맞지 않아 쓰지 않는다.

## 2. 대본 실측

| 지표 | 값 |
|---|---|
| 줄 길이(글자) | 중앙값 43 · 90% 61 · 95% 64 · 최대 71 |
| 문장 길이 | 10% 4 · 중앙값 18 · 90% 33 · 최대 56 |
| 한 줄 문장 수 | 1문장 36줄 · 2문장 141줄 · 3문장 68줄 · 4문장 13줄 · 5문장 이상 0 |
| 느낌표 있는 줄 | 9줄(3.5%), 줄당 최대 1 |
| 물음표 있는 줄 | 23줄(8.9%) |
| 말줄임 있는 줄 | 9줄. `…` 7줄, `……` 2줄(빙의 직후 장면) |
| 물결 · 이모티콘 · `...` | 0 · 0 · 0 |
| 「 」 제목 | 5줄 |
| 쉼표 있는 줄 | 75줄(29%) |
| 자기 지칭 | 내가 48 · 나는 24 · 내 21 · 난 9 · 나도 7 · 나한테 5 · 날 1 · 저/제 0 |
| 플레이어 지칭 | 네가 33 · 네 18 · 너는 4 · 너랑 4 · 넌 3 · 너도 3 · 이름 부름 0 |
| 첫 어절 상위 | 응 20 · 좋아 12 · 그럼 10 · 나는 8 · 지금 6 · 오늘은 5 · 네가 5 · 알았어 4 |

종결어미 분포(574문장):

| endingID | 비율 | | endingID | 비율 |
|---|---|---|---|---|
| hae.eo (-어/-아) | 35.4% | | hae.neunde (-는데) | 1.9% |
| frag.noun (명사 끝맺음) | 10.1% | | hae.llae (-ㄹ래) | 1.7% |
| hae.ne (-네) | 9.2% | | hae.lkka (-ㄹ까) | 1.6% |
| hae.lge (-ㄹ게) | 7.1% | | hapsho.decl (장난 흉내) | 1.2% |
| haera.ja (-자) | 6.4% | | hae.geodeun (-거든) | 0.7% |
| hae.conn (연결어미 끝맺음) | 5.6% | | hae.jana (-잖아) | 0.5% |
| hae.ya (-야/-이야) | 5.2% | | hae.guna (-구나) | 0.3% |
| haera.da (-다 감탄·서술) | 4.5% | | haeyo.yo (장난 흉내) | 0.3% |
| hae.ji (-지) | 4.0% | | hae.geol (-ㄹ걸) | 0.2% |
| interj (응·잠깐·아니) | 3.8% | | haera.imp, haera.nya | 0 |

읽는 법: 새얀의 결은 「-네」(알아차림), 「-ㄹ게」(자기가 맡겠다), 「-자」(같이 하자), 해라체 감탄 「-다」(찾았다!, 하늘이 두 개다)다. ENFP 고정관념에서 흔한 「-잖아·-거든」은 1% 미만이다.

## 3. 프로필 초안 (`voice/profiles/saeyan.voice.json` 예정)

```json
{
  "schema": "miyeonsi.voice_profile.v1",
  "profileID": "voice.saeyan",
  "version": "0.1.0",
  "status": "draft",
  "speakerID": "saeyan",
  "gameCastID": "cast.01",
  "canonicalMemberID": "M01",
  "roleMBTI": "ENFP",
  "extends": "voice.global",
  "sources": [
    {"kind": "member_registry", "ref": "idol@9f35dc3:assets/member-registry.yaml#M01", "fields": ["personality_rhythm", "hobby", "favorite_item"]},
    {"kind": "approved_script", "ref": "renpy/phase3-year-runtime/game/data/year.json", "sha256": "44e5af48b3f4f12688c0a6dfcc18a4ce4ae3bd62003576a641feb6cc65596592", "lines": 258},
    {"kind": "mbti_research", "ref": "9f6f77d:docs/research/mbti/02-type-criteria.md#ENFP"}
  ],
  "speechLevel": {
    "default": "banmal",
    "byAddressee": {"player": "banmal", "naingi": "banmal", "peer": "banmal", "senior": "haeyo", "elder": "haeyo", "stranger": "haeyo", "otherHeroine": "pending"},
    "playRegister": {"allowedLevels": ["haeyo", "hapsho"], "batchShareMax": 0.05, "forbiddenEmotions": ["sulk", "hurt", "firm"]}
  },
  "endings": {
    "reference": {
      "hae.eo": 0.354, "frag.noun": 0.101, "hae.ne": 0.092, "hae.lge": 0.071, "haera.ja": 0.064,
      "hae.conn": 0.056, "hae.ya": 0.052, "haera.da": 0.045, "hae.ji": 0.040, "interj": 0.038,
      "hae.neunde": 0.019, "hae.llae": 0.017, "hae.lkka": 0.016, "hapsho.decl": 0.012,
      "hae.geodeun": 0.007, "hae.jana": 0.005, "hae.guna": 0.003, "haeyo.yo": 0.003, "hae.geol": 0.002
    },
    "forbidden": ["haera.imp", "haera.nya", "hao", "hage"],
    "driftFactor": 2.0,
    "minBatchSentences": 30
  },
  "punctuation": {
    "exclaim": {"perLineWarn": 1, "perLineFail": 2, "batchLineShareMax": 0.10},
    "question": {"perLineWarn": 2, "perLineFail": 3},
    "ellipsis": {"char": "…", "perLineWarn": 1, "perLineFail": 2},
    "tilde": {"perLineFail": 1},
    "multiMark": false,
    "titleBrackets": "「」"
  },
  "emoticon": {"spoken": {"max": 0}, "message": {"max": 0, "allowed": []}},
  "length": {
    "sentenceChars": {"warn": 45, "fail": 60},
    "lineChars": {"warn": 72, "fail": 90},
    "sentencesPerLine": {"warn": 4, "fail": 5}
  },
  "reference": {
    "self": ["나", "난", "내", "내가", "나는", "나도", "나한테", "날"],
    "selfForbidden": ["저는", "제가", "저도", "저를", "저한테"],
    "toPlayer": ["너", "넌", "네", "네가", "너는", "너랑", "너도", "너한테"],
    "addressForbidden": ["오빠", "자기야", "당신", "선배님"],
    "playerName": "pending"
  },
  "interjections": ["응", "아", "앗", "와", "오", "어", "잠깐", "좋아", "저기", "알았어", "아니"],
  "habits": [
    "사진·물건·상황에 제목을 붙이고 「」로 말한다",
    "작은 실패를 중계·대회·안내방송처럼 장난스럽게 말한다(장난 흉내, register=play)",
    "자기가 벌인 일을 스스로 줄이겠다고 말한다(-ㄹ게)",
    "사물을 사람처럼 말한다(잎 씨, 구슬한테 말 걸기)",
    "숫자로 범위를 줄인다(한 칸만, 세 장, 십 분)"
  ],
  "emotions": {
    "excited":   {"punctuation.exclaim.perLineWarn": 2},
    "flutter":   {"punctuation.ellipsis.perLineWarn": 2},
    "flustered": {"punctuation.ellipsis.perLineWarn": 2},
    "afraid":    {"punctuation.ellipsis.perLineWarn": 2, "length.sentenceChars.warn": 30},
    "sulk":      {"punctuation.exclaim.perLineFail": 1, "length.sentenceChars.warn": 55},
    "hurt":      {"punctuation.exclaim.perLineFail": 1, "length.sentenceChars.warn": 55},
    "firm":      {"punctuation.exclaim.perLineFail": 1, "length.sentencesPerLine.warn": 3}
  },
  "forbidden": [
    {"code": "FORBID_AEGYO", "severity": "fail", "pattern": "헤헤|꺄|히잉|뿌잉|우와아|(용|당|뿡)[.!?~]*$"}
  ]
}
```

`emotions`의 `perLineFail: 1`은 「1개부터 실패」, 곧 느낌표 금지다.

## 4. 감정별 변화 (대본 근거)

| 감정 | 대본에서 보이는 모양 | 규칙 |
|---|---|---|
| 기본 | 2문장, 「-네」 알아차림 + 「-자/-ㄹ게」 제안, 가벼운 비유 | 기본값 |
| 신남 | 해라체 감탄 「찾았다!」「해냈다!」, 장난 흉내가 나옴 | 느낌표 줄당 2까지 경고 없음 |
| 설렘 | 고백을 길게 설명하다 스스로 짚음(「…덜 떨릴 줄 알았는데 더 길어졌네」) | 말줄임 2까지 |
| 당황 | 「잠깐,」「아,」로 시작해 자기 말을 고침(「내가 옆 칸을 봤네」) | 말줄임 2까지 |
| 불안(빙의 직후) | 짧은 문장, `……`, 부탁(「지금 잡지는 말아 줘」) | 말줄임 2까지, 문장 30자 넘으면 경고 |
| 삐짐·서운 | 농담이 사라진다. 「-는데」로 받아 놓고 느낌을 말함(「…끝난 기분이야」, 「…별것 아닌 것 같네」). **문장이 오히려 길어진다**: 문장 길이 경고 7건 중 4건이 이런 줄 | 느낌표 금지, 장난 흉내 금지, 문장 경고 기준 55자 |
| 단호 | 짧은 거절 「쓰지 마.」, 경계 「-지는 말아 줘」 | 느낌표 금지, 장난 흉내 금지, 문장 3개 넘으면 경고 |

## 5. 시험 결과

시제품: README 2절의 어미 사전과 4절의 검사 순서를 따른 일회용 스크립트. 저장소에 넣지 않았고, 세션 공유 메모 폴더 `voice-rules-proto/`(`vcheck.py`, 시험 프로필, 시험 문장)에 남겼다. 위 프로필 값으로 돌렸다. 감정 덮어쓰기는 시제품에 넣지 않았다(대본 줄에 감정 표시가 없다).

### 5.1 실제 새얀 대사 258줄

| 판정 | 줄 수 |
|---|---|
| pass | 245 (95.0%) |
| warn | 13 (5.0%) |
| fail | **0** |

경고 내용:

- `HON_PLAY_UNTAGGED` 7줄(9문장): 모두 장난 흉내. 예 「아무도 없는 축제에 오신 여러분, 돌아가시는 길은 입장하신 길입니다.」, 「공동 실패군요. 승객 여러분, …」, 「철수합니다. …」. 대본에 `register` 표시가 없어서 생기는 경고로, 의도된 동작이다. 새로 만드는 대사는 에이전트가 `register: play`를 붙이면 통과한다.
- `LEN_SENTENCE_LONG` 7줄: 45자 넘는 문장. 예 「도와줄 수 있냐고 물은 건데, 더 볼 게 없다는 말로 끝내니까 내가 하는 일까지 별것 아닌 것 같네.」(서운). 7줄 중 4줄이 서운·갈등 장면이라 감정 덮어쓰기에서 기준을 55자로 올렸다.

보정 과정: 처음 값(문장 경고 40자, 줄 경고 70자)에서는 경고 21줄이었다. 대본 90%·최대값을 보고 45자/72자로 올려 13줄이 됐다. 「아니.」가 `-니` 의문으로, 「…텐데.」가 명사 끝맺음으로 잘못 잡히던 것은 감탄사 목록과 `-텐데` 추가로 고쳤다. 「 」 안 인용문(「…청소가 됩니다.」)이 높임 판정에 걸리던 것도 인용 가리기로 고쳤다.

어미 분류 정확도: 무작위 50문장을 손으로 대조해 50개 모두 맞는 분류였다.

### 5.2 다른 말투로 일부러 바꾼 문장

모두 `register: normal`, 상대 `player`.

| 시험 | 문장 | 판정 | 코드 |
|---|---|---|---|
| A01 해요체(ISFJ식) | 오늘은 밖에서 좀 움직이고 싶어요. 책 읽는 건 다음에 해요. | fail | HON_LEVEL_MISMATCH |
| A02 하십시오체 | 확인했습니다. 내일 다시 말씀드리겠습니다. | fail | HON_LEVEL_MISMATCH |
| A03 ENFP 고정관념 애교 | 우와아~ 진짜 대박이다!! 같이 가자~ ㅎㅎ | fail | FORBID_AEGYO, PUNCT_TILDE, PUNCT_MULTI, PUNCT_EXCL_OVER, EMOTICON_NOT_ALLOWED |
| A04 해라 명령(ENTJ식) | 그건 비효율적이야. 당장 정리해라. | fail | END_FORBIDDEN |
| A05 -냐 반문 | 그게 말이 되냐? | fail | END_FORBIDDEN |
| A06 문어체 장문(INTJ식) | 근거가 부족한 추론은 결론으로 인정할 수 없으며, 따라서 … 수립해야 한다고 본다. | fail | LEN_SENTENCE_LONG, LEN_LINE_LONG, STYLE_WRITTEN |
| A07 겸양 자기지칭(ISFJ식) | 괜찮아요? 많이 힘들었죠. 제가 도와줄게요. | fail | HON_LEVEL_MISMATCH, REF_SELF_MISMATCH |
| A08 신조어(ESTP식) | ㅋㅋ 개웃기네 진짜 레전드다. | fail | FORBID_SLANG, EMOTICON_NOT_ALLOWED |
| A09 말줄임 과다(INFP식) | 그게…… 나는…… 잘 모르겠어…… 미안…… | fail | PUNCT_ELLIPSIS_OVER |
| A10 호칭 | 오빠, 같이 가자. | fail | REF_ADDRESS_FORBIDDEN |
| A11 영어 섞기 | 오늘 vibe 완전 좋다. | warn | STYLE_LATIN |
| A12 메타 발언 | 호감도가 오른 것 같아. 이번 선택지 좋았어. | fail | FORBID_META |
| A13 문장 과다 | 좋아. 가자. 근데 잠깐. 사진기 챙겼어? 아, 내가 챙겼네. 그럼 출발. | fail | LEN_TOO_MANY_SENTENCES |
| A14 이모지 | 오늘 사진 잘 나왔어 📸 | fail | EMOTICON_NOT_ALLOWED |
| A15 ASCII 말줄임 | 그게... 아니야. | fail | PUNCT_ASCII_ELLIPSIS |

15개 중 14개 fail, 1개 warn(영어 섞기는 「OT」 같은 약어 때문에 경고에 둔다).

### 5.3 새로 쓴 새얀풍 문장 (오탐 확인)

대본에 없는 새 문장 10개를 새얀 결로 써서 넣었다. 10개 모두 pass.

예: 「비 그치면 호수 쪽부터 가 보자. 물웅덩이에 하늘이 두 장쯤 떨어져 있을 거야.」 / 「그 말은 좀 섭섭한데. 내가 하던 걸 끝낸 다음에 얘기하자.」(삐짐) / 「여러분, 오늘의 우승자는 젖은 신발입니다. 박수는 생략해 주세요.」(`register: play`) / 「나 지금…… 무슨 말 하려고 했지? 잊어버렸어.」(당황)

### 5.4 못 잡는 것

높임·어미·부호·길이가 맞으면 다른 성격의 말도 통과한다. 예: ISTP식 단답 「응. 됐어.」, INTJ식 「그건 틀렸어. 근거부터 말해.」는 한 줄 검사에서 pass다. 여러 줄을 모으면 배치 분포 검사(`BATCH_END_DRIFT`)가 일부 잡고, 나머지는 사람 검토가 본다.

## 6. 남은 빈칸

- 새얀과 다른 히로인 사이 관계(선배/동기)와 높임: `otherHeroine: pending`. 루아·나츠 등장(F9) 전에 정해야 한다.
- 새얀이 플레이어 이름을 부르는 장면: `playerName: pending`(README V6).
- 문자 화면의 이모티콘: 대본에 문자 장면이 없다. 정하기 전까지 0.
