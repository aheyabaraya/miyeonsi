# 히로인 말투(voice) 규칙 — 스키마와 검증 규칙

Status: **설계 병합됨(PR #19) · 검사기 구현됨(제작 3단계, 2026-11-26) · 프로필 값은 초안** — 구현 내용과 설계와 다른 점은 [12절](#12-구현-제작-3단계-2026-11-26)
Owner: voice-rules 세션이 초안을 쓰고, 확정은 Founder가 한다. 확정 뒤 결정은 커맨더가 `docs/DECISIONS.md`에 옮긴다.
관련: [유형 말투 문서 틀](types/TEMPLATE.md) · [플레이어 문체 초안](player.md) · [사건 시스템 마스터 플랜](../../plans/2026-11-25-event-system-master-plan.md)(커맨더 체크아웃, 미커밋) F3·F7·F11·F13·**F14**, 6-1절

이 문서는 세 가지를 정한다.

1. **voice 프로필**: MBTI 유형 하나의 말투를 기계가 읽는 JSON으로 적는 형식. 히로인은 자기 배역 MBTI의 프로필을 그대로 쓴다.
2. **검사기**: 대사 한 줄이 그 유형의 말투에 맞는지 규칙으로 판정하는 단계, 통과·경고·실패 기준, 사유 코드.
3. **`ingest.py`와의 계약**: db-schema 세션의 `ingest.py`가 검사기를 부르는 함수와 결과 JSON.

검사기 코드는 제작 3단계에서 만들었다(`db/tools/voice/`, 12절). 아래 6절의 `tools/voice/`·`voice/profiles/` 위치는 설계 당시 제안이다.

> **2026-11-25 정정 (F14).** 첫 초안은 원본 멤버 설정과 기존 새얀 대사에서 말투 수치를 뽑았다. Founder 결정 F14로 그 방향은 버렸다. 말투의 근거는 MBTI 유형 문서뿐이다. 멤버 자산은 그림과 이름만 쓰고, 기존 새얀 대사는 근거가 아니라 **검사 대상**이다. 스키마·검사 순서·사유 코드·계약(2~4절, 6절)은 근거와 상관없는 틀이라 그대로 둔다.

---

## 1. 근거와 흐름

```
MBTI 웹 조사 원자료(git 밖) → 02 기준표
  → 유형 문서 docs/research/mbti/types/<MBTI>.md        (mbti-criteria 세션)
  → 유형 말투 문서 docs/design/voice/types/<MBTI>.voice.md (이 세션)
  → 기계용 프로필 voice/profiles/type.<MBTI>.voice.json + 검사기
  → 히로인 = 배역 자리 + roleMBTI → 그 유형 프로필 (새얀 = ENFP)
```

| 근거 | 쓰는 방식 |
|---|---|
| **유형 문서의 조사된 말투 정보**(출처 있음) | 있으면 1순위. 말투 문서에 「조사 근거」로 표시하고 출처를 단다 |
| **유형 문서의 성격 특징 + 기획서 배경** | 조사된 말투 정보가 없는 항목을 채운다. 말투 문서에 「초안」으로 표시한다 |
| **기획서** — 쪽수는 추출문의 `===== PAGE n =====` | 배경(미녀대 캠퍼스, 2024년 새내기 1년, 선배·동기·조교)과 아래 표 |
| 쓰지 않음 | Loom 멤버 설정(프로필 필드), 기존 대사의 어미·길이 분포 |

기획서에서 말투에 닿는 내용은 이것뿐이다.

| 쪽 | 내용 | 말투 규칙에 주는 것 |
|---|---|---|
| 3쪽 | 히로인 16명은 학교의 **선배, 동기, 조교**. 외형과 성격 역할은 MBTI를 반영 | 관계에 따라 높임 수준가 달라야 한다 |
| 12쪽 | 플레이어는 대사를 **고르지만 음성은 없다**. 다른 인물은 성우 더빙 | 플레이어 문체는 따로 정한다([player.md](player.md)) |
| 15쪽 | 호감 이벤트 예시: 히로인 대답 「좋아!」, 「나 일이 있어서, 다음에 시간 나면 하자!」, 「잘 가 다음에 봐!」 | 히로인이 플레이어에게 **반말**을 쓰는 예시 |

어미 목록, 비율, 문장부호 상한, 이모티콘 규칙, 감정별 변화, 금지 표현은 기획서에 없다. 유형 문서의 조사 근거가 없으면 모두 「초안」이다.

**같은 유형 히로인이 둘이면?** 지금 배역 초안은 16자리에 유형이 겹치지 않는다. 겹치는 경우가 생기면 결정 후보 V10.

---

## 2. 한국어 문법 틀

### 2.1 높임 수준

학교 문법의 상대 높임 6단계를 게임용 4분류로 묶는다.

| 게임 분류 `level` | 학교 문법 | 예 | 비고 |
|---|---|---|---|
| `banmal` | 해체 + 해라체 | 좋아 / 하자 / 찾았다! / 그렇구나 | 구어에서 해체와 해라체는 섞여 쓰인다. 「하늘이 두 개다」 같은 해라체 감탄은 반말이다 |
| `haeyo` | 해요체 | 좋아요 / 하죠 / 그렇군요 | |
| `hapsho` | 하십시오체 | 입니다 / 합니까 / 하십시오 | |
| `neutral` | 종결어미 없음 | 「응.」, 「그럼 나는 사진.」, 「잠깐.」 | 명사 끝맺음, 감탄사. 어느 단계와도 섞일 수 있어 판정에서 뺀다 |

하오체(「-오/-소」)와 하게체(「-게, -나?」)는 현대 대학생 구어에 맞지 않아 모든 히로인에게 `hao`, `hage`로 금지한다. 단, 「-네」는 해체 감탄(「크네」)으로 본다.

### 2.2 종결어미 사전 `endingID`

검사기는 문장의 마지막 어절에서 어미를 찾는다. 위에서부터 처음 맞는 것을 쓴다(긴 것 먼저).

| endingID | level | 형태 | 예 |
|---|---|---|---|
| `hapsho.decl` | hapsho | -습니다, ㅂ받침+니다 | 제한하겠습니다 |
| `hapsho.q` | hapsho | -습니까, ㅂ받침+니까 | |
| `hapsho.imp` | hapsho | -(으)십시오 | |
| `haeyo.yo` | haeyo | -요 (「필요·중요」 같은 명사 제외) | 확인해 주세요 |
| `haera.imp` | banmal | -어라/-아라/-거라 | 빨리 해라 |
| `hae.jana` | banmal | -잖아 | 하나만 하기로 했잖아 |
| `hae.geodeun` | banmal | -거든 | 생각했거든 |
| `hae.neunde` | banmal | -는데/-은데/-ㄴ데/-던데/-텐데 | 좋겠는데 |
| `hae.guna` | banmal | -구나 | 걸리는구나 |
| `hae.ne` | banmal | -네 | 딱 맞네 |
| `hae.ji` | banmal | -지 (?가 붙으면 확인 질문) | 기억나지 |
| `hae.geol` | banmal | -ㄹ걸 | 갔을걸 |
| `hae.lge` | banmal | -ㄹ게/-을게 | 내가 줄일게 |
| `hae.llae` | banmal | -ㄹ래 | 네 제목으로 할래 |
| `hae.lkka` | banmal | -ㄹ까 | 어디부터 갈까? |
| `hae.ya` | banmal | -야/-이야 | 나는 새얀이야 |
| `haera.ja` | banmal | -자 | 같이 정하자 |
| `haera.da` | banmal | -다/-ㄴ다/-었다/-겠다 (두 음절 이상) | 찾았다! |
| `haera.nya` | banmal | -냐/-니 | 그게 되냐? |
| `hae.conn` | banmal | 연결어미로 끝맺음: -고/-서/-면/-니까/-지만/-려고/-더라고 | 걸어 보려고 |
| `hae.eo` | banmal | 그 밖의 -아/-어/-여/-해/-워/-돼 (마지막 음절 받침 없음 + ㅏㅓㅕㅘㅝㅐㅙ) | 좋아 / 알았어 |
| `cute.ng` | banmal | ㅇ 받침을 붙인 끝맺음, 3.9 목록에 있는 모양만 | 갈랭? / 했엉 |
| `cute.stretch` | banmal | 마지막 모음 늘이기, 3.9 목록에 있는 모양만 | 아니이 / 좋아아 |
| `interj` | neutral | 감탄사·응답어 한 단어(웅·아닝 포함, 애교 표지로도 셈) | 응. / 잠깐. / 아니. |
| `frag.noun` | neutral | 위에 해당 없음 = 명사·부사 끝맺음 | 신발을 신은 하늘. |

받침 판정은 한글 음절을 초성·중성·종성으로 풀어 한다(표준 라이브러리만으로 가능). 「두 개니까」(받침 없음 → 연결어미)와 「합니까」(ㅂ받침 → 하십시오체)를 이렇게 가른다.

### 2.3 문장 분리와 인용

- 문장 끝: `.` `!` `?` `…` 묶음, 그 뒤의 닫는 괄호·따옴표까지. 쉼표는 문장을 끊지 않는다.
- 「 」·『 』 안은 **인용·제목**이다. 높임 판정과 자기 지칭 판정에서 뺀다. 제목이나 인용한 말을 「 」로 감싼다.
- 텍스트는 유니코드 NFC여야 한다. 검사기는 글자를 고치지 않고 판정만 한다.

---

## 3. voice 프로필 스키마 `miyeonsi.voice_profile.v1`

MBTI 유형마다 JSON 파일 하나. 위치 제안: `voice/profiles/type.<MBTI>.voice.json`(결정 후보 V3). 히로인은 `cast.roleMBTI`로 프로필을 찾는다. 아래 예시 값은 **틀을 보이려는 자리표시값**이며 ENFP 말투 초안이 아니다(ENFP 초안은 유형 문서를 받은 뒤 쓴다). 키 이름은 기존 데이터처럼 camelCase.

```jsonc
{
  "schema": "miyeonsi.voice_profile.v1",
  "profileID": "voice.type.ENFP",       // 안정 ID. 다른 의미로 재사용 금지
  "version": "0.1.0",                   // 규칙이 바뀌면 올린다. 결과 캐시 키에 들어간다
  "status": "draft",                    // draft | approved
  "mbti": "ENFP",                       // 이 프로필을 쓰는 배역은 cast.roleMBTI로 찾는다
  "extends": "voice.global",            // 공통 금지 표현을 상속 (3.2)
  "sources": [                          // 근거와 해시. 사람이 읽는 출처 기록
    {"kind": "mbti_type_doc", "ref": "docs/research/mbti/types/ENFP.md", "sha256": "…"},
    {"kind": "voice_type_doc", "ref": "docs/design/voice/types/ENFP.voice.md", "sha256": "…"}
  ],
  "basis": {                            // 항목별 근거 표시: research(조사 근거) | draft(초안)
    "speechLevel": "draft", "endings": "draft", "punctuation": "draft"
  },

  "speechLevel": {
    "default": "banmal",
    "byAddressee": {                    // 상대별 높임. 값: banmal | haeyo | hapsho | pending
      "player": "banmal",
      "naingi": "banmal",
      "peer": "banmal",
      "senior": "haeyo",
      "elder": "haeyo",
      "stranger": "haeyo",
      "otherHeroine": "pending"         // 히로인 사이 관계(선배/동기) 결정 전
    },
    "playRegister": {                   // 장난으로 하는 안내방송·사회자 흉내
      "allowedLevels": ["haeyo", "hapsho"],
      "batchShareMax": 0.05,            // 한 실행 결과에서 이 비율을 넘으면 경고
      "forbiddenEmotions": ["sulk", "jealousy", "hurt", "disappointment"]
    }
  },

  "endings": {
    "reference": {"hae.eo": 0.30, "hae.ne": 0.10},   // 말투 문서가 정한 목표 비율(배치 검사용)
    "forbidden": ["haera.imp", "haera.nya", "hao", "hage"],
    "driftFactor": 2.0,                 // 배치 비율이 기준의 2배 + 10%p를 넘으면 경고
    "minBatchSentences": 30             // 이보다 작은 배치는 분포 검사 생략
  },

  "punctuation": {
    "exclaim":  {"perLineWarn": 1, "perLineFail": 2, "batchLineShareMax": 0.10},
    "question": {"perLineWarn": 2, "perLineFail": 3},
    "ellipsis": {"char": "…", "perLineWarn": 1, "perLineFail": 2},   // "..."(ASCII)은 항상 실패
    "tilde":    {"perLineFail": 1},                                   // 0개만 허용
    "multiMark": false,                                               // !!, ?!, ?? 금지
    "titleBrackets": "「」"
  },

  "emoticon": {
    "spoken":  {"max": 0},
    "message": {"max": 0, "allowed": []}    // 문자 화면 규칙은 결정 후보 V5
  },

  "length": {                               // 글자 수(공백 포함)
    "sentenceChars":    {"warn": 45, "fail": 60},
    "lineChars":        {"warn": 72, "fail": 90},
    "sentencesPerLine": {"warn": 4,  "fail": 5},
    "nameChars": 4                          // 이름 토큰을 몇 글자로 셀지(9.1)
  },

  "reference": {
    "self":          ["나", "난", "내", "내가", "나도", "나한테", "날"],
    "selfForbidden": ["저는", "제가", "저도", "저를", "저한테"],
    "toPlayer":      ["너", "넌", "네가", "네", "너랑", "너한테"],
    "addressForbidden": ["오빠", "자기야", "당신", "선배님"],
    "playerName":    {"eventKinds": ["personal"], "maxPerEvent": 1}   // V6: 유형별로 가끔. 값은 유형 말투 문서
  },

  "interjections": ["응", "아", "앗", "와", "오", "어", "잠깐", "좋아", "저기", "알았어"],

  "habits": [                               // 작가·에이전트용 설명. 검사기는 보지 않는다
    "(유형 말투 문서의 입버릇·말버릇 항목)"
  ],

  "stages": {                               // 호감 단계별 덮어쓰기(3.4). 키는 0/20/40/60/80
    "0":  {"reference.addressByRelation.player": ["너"], "intimacy.maxLevel": 0},
    "60": {"reference.addressByRelation.player": ["너", "{player}", "{player|아/야}"], "intimacy.maxLevel": 2}
  },

  "speechTiers": {                          // 말투 수준 전환(3.7). 값은 유형 말투 문서
    "rules": {
      "senior": {"casual": {"minStage": 40, "minMonth": "2024-07"}},
      "peer":   {"casual": {"minStage": 20}},
      "ta":     {"casual": {"minStage": 60, "minMonth": "2024-07", "outsideClass": true}}
    }
  },

  "cute": {                                 // 애교 꾸밈(3.9). 목록에 있는 모양만 센다
    "minStage": 80,
    "allowedKinds": ["resp", "ng", "stretch", "emoticon"],
    "forbiddenEmotions": ["anger", "wariness", "disappointment"],
    "perLineMax": 1
  },

  "intimacy": {                             // 친밀 표현 사전(3.4). 단계가 낮은데 쓰면 경고
    "lexicon": [
      {"level": 1, "pattern": "보고 싶었|같이 있으면 좋|네 생각"},
      {"level": 2, "pattern": "좋아해|설레|두근"},
      {"level": 3, "pattern": "사랑해|사귀자|내 거"}
    ]
  },

  "emotions": {                             // 감정 꼬리표별 덮어쓰기(3.3). 없는 키는 기본값
    "sulk":   {"punctuation.exclaim.perLineFail": 1, "length.sentenceChars.warn": 55, "speechLevel.playRegister": "forbidden"},
    "flutter": {"punctuation.ellipsis.perLineWarn": 2}
  },

  "forbidden": [                            // 이 히로인만의 금지 표현(정규식)
    {"code": "FORBID_AEGYO", "severity": "fail", "pattern": "헤헤|꺄|히잉|뿌잉|(용|당)[.!?~]*$"}
  ]
}
```

### 3.1 상대·상황 값 `LineContext`

검사기는 대사 글자만으로는 상대와 상황을 모른다. 에이전트 출력(장면 패킷)이 아래 값을 같이 준다.

| 키 | 값 | 기본값 |
|---|---|---|
| `speakerID` | 말하는 배역. 검사기 호출 쪽이 `cast.roleMBTI`로 프로필을 골라 넘긴다 | 필수 |
| `roleMBTI` | 넘긴 프로필의 `mbti`와 같아야 함 | 필수 |
| `addressee` | `player` `naingi` `peer` `senior` `ta` `elder` `stranger` `otherHeroine:<castID>` `group` `self` `object` | `player` |
| `channel` | `spoken`(말) `message`(문자) `thought`(속마음) `memo`(손글씨) | `spoken` |
| `register` | `normal` `play`(장난 흉내) | 없음 = 표시 없는 기존 대사(레거시) |
| `lineKind` | 용어 사전의 대사 종류: `response`(반응) · `aside`(한마디, 3.5) · `entrance`(첫마디) · `beat_body`(본문) · `after`(마무리) | `response` |
| `asideKind` | `aside`일 때: `emotion` · `memory` · `stage` · `emotionShift` (3.5, 3.6) | 없음 |
| `stageBeat` | 단계 비트의 반응인가(3.4, F21 T-A). 참이면 `affectionStage`는 하나여야 함 | `false` |
| `shift` | 감정 이동 한마디의 이동 종류: `capPositive`(+5→0) · `neutralToNegative`(0→−5) · `negativeToNeutral`(−5→0) | 없음 |
| `pairedText` | 감정 이동 한마디 뒤에 붙을 반응 대사(선택). 주면 둘을 이어서 길이를 본다 | 없음 |
| `emotion` | 그 줄이 드러내는 감정 꼬리표(3.3): 7개(+추가 후보 2) 중 하나 또는 `null` | `null` |
| `month` | 그 줄이 나오는 사건의 달 `YYYY-MM`. 말투 수준 판정용(3.7) | 필수 |
| `relation` | 말하는 히로인과 플레이어의 관계: `peer`(동기) · `senior`(선배) · `ta`(조교) | 배역 표에서 |
| `speechTier` | 그 변형이 쓰일 말투 수준(3.7): `polite` · `casual`. 변형 검사 때 검사기가 채운다 | 없음 |
| `affectionStage` | 그 줄이 보일 수 있는 호감 단계 **목록**(0/20/40/60/80 중). 같은 문장은 그 사건에서 닿을 수 있는 단계 전부, 단계 비트 반응과 단계에 붙는 한마디는 단계 하나(3.4, 3.5) | 필수 |
| `voiced` | 성우 음성이 붙을 줄인가(9.3) | `false` |
| `lineID` | 결과에 그대로 돌려줌 | 없음 |

`addressee: object`(사물에게 말 걸기)와 `group`(안내방송 흉내)은 `register: play`일 때 해요체·하십시오체를 허용한다. 장난 흉내를 허용할지는 유형 말투 문서가 정한다.

### 3.2 공통 프로필 `voice.global`

모든 히로인이 상속한다. 히로인 프로필이 같은 키를 다시 적으면 그 값이 이긴다. 단 `forbidden` 목록은 합친다(공통 금지는 풀 수 없다).

| 코드 | 내용 |
|---|---|
| `FORBID_PROFANITY` | 욕설·비하어 |
| `FORBID_SEXUAL` | 노골적 성적 표현 (Steam 등급 기준과 함께 정한다) |
| `FORBID_SLANG` | 인터넷 줄임말·신조어(ㄹㅇ, ㅇㅈ, 킹받, 레전드 등). 캐릭터가 쓰도록 허용하려면 히로인 프로필에서 명시 |
| `FORBID_META` | 게임 시스템 말: 호감도, 선택지, 세이브, 엔딩, 플레이어, MBTI, AI, 언어 모델 |
| `FORBID_REAL_PERSON` | 실존 인물·실제 아이돌 이름 |

### 3.3 감정 꼬리표 (F15, F16)

반응 대사 한 줄마다 그 줄이 드러내는 감정 꼬리표가 하나 붙거나(7개 중 하나) 안 붙는다. 말투 검사는 그 줄의 꼬리표에 맞는 덮어쓰기로 한다. F16에 따라 **꼬리표는 대사를 가르지 않는다.** 히로인에게 이미 걸려 있는 감정은 같은 줄의 문장을 바꾸지 않고 표정과 한마디(3.5)로만 보인다. 그래서 반응 줄의 `ctx.emotion`은 히로인의 현재 상태가 아니라 **그 줄 자체의 꼬리표**다. 감정 ID는 mbti-criteria의 [04 감정 목록](`claude/mbti-trait-criteria-7e168f` `63a120e`:`docs/research/mbti/04-emotions-and-traps.md` 1.4절)을 그대로 쓴다.

| ID | 감정 | 말투 덮어쓰기 기본 방향(유형 말투 문서가 값을 정한다) |
|---|---|---|
| `null` | 꼬리표 없음 | 기본값 |
| `sulk` | 삐짐 | 장난 흉내 금지, 느낌표 금지, 짧은 끝맺음·「-는데」 받기 |
| `jealousy` | 질투 | 장난 흉내 금지, 다른 히로인 토큰을 부르는 호칭 규칙 확인 |
| `hurt` | 서운함 | 장난 흉내 금지, 느낌표 금지 |
| `disappointment` | 실망 | 장난 흉내 금지, 문장 수 줄임 |
| `wariness` | 경계 | 친밀 표현 금지(3.4 `intimacy.maxLevel` 0), 거리 두는 호칭 |
| `flutter` | 설렘 | 말줄임 상한 완화 |
| `moved` | 감동 | 느낌표·말줄임 상한 완화 |
| `flustered` | 당황 (**추가 후보**, 점수 이동 없음) | 말줄임·끊긴 문장 허용, 자기 말 고치기(「아, 아니」) |
| `anger` | 화남 (**추가 후보**, 점수 이동 없음) | 장난 흉내·애교 금지, 느낌표 1까지, 짧고 단정한 끝맺음 |

**추가 후보 2개(2026-11-25 Founder 「apply」).** 감정끼리 뜻이 겹치지 않게 「무엇이 일으키나 · 누구를 향하나 · 플레이어의 반응을 바라나」 세 가지가 모두 같으면 같은 감정으로 본다. 이 기준으로 기존 7개와 겹치지 않는 둘만 더한다.

| 감정 | 일으키는 것 | 향하는 곳 | 반응을 바라나 | 가까운 감정과의 차이 |
|---|---|---|---|---|
| `flustered` 당황 | 예상 못 한 일(칭찬, 들킴, 돌발) | 자기 자신(평정이 깨짐) | 아니오 | 설렘은 플레이어를 향한 기대, 당황은 자기가 흔들림 |
| `anger` 화남 | 플레이어가 선을 넘음(무례, 강요) | 플레이어 | 예(맞선다) | 삐짐은 「알아줘, 달래 줘」, 실망은 기대 미달, 서운함은 선호가 거듭 무시됨, 화남은 「그건 아니야」 |

둘 다 **점수 이동이 없는 표정·말투 전용 꼬리표**다. 그래서 04 점수 규칙과 80점 예산은 그대로이고, 감정 이동 한마디(3.6)도 없다. 넣지 않은 것: 행복(설렘·신남과 구분 안 됨), 부끄러움(당황·설렘으로 흡수), 고마움(감동으로 흡수). 신남(활동 자체가 즐거움)과 걱정(플레이어의 안부)은 구분은 되지만 보류한다. 감정 목록 정본은 mbti-criteria의 04 문서이므로 커맨더를 통해 반영한다(결정 후보 V19).

위 9개(7 + 추가 후보 2) 밖의 값이 오면 기본 규칙으로 검사하고 `EMOTION_UNKNOWN`을 경고로 단다. 이전 초안의 말투용 키(신남·당황·단호·불안)는 버린다. 그런 결은 유형 말투 문서의 예시 대사로만 적는다.

### 3.4 호감 단계 덮어쓰기 (F16, F21 T-A)

**어디서 문장이 갈리나 (F21 T-A, EV30).** 호감 단계로 대사 문장이 갈리는 것은 **사건마다 단계 비트 하나**뿐이다. 그 비트의 반응은 호감 단계별로 따로 쓴다. 나머지 비트는 **같은 문장 + 말투 수준 변형(F20, 3.8)**이고, 단계는 표정·호칭·말투 온도와 단계 한마디(3.5)로 드러난다.

| 대사 | 문장이 갈리나 | `ctx.affectionStage` |
|---|---|---|
| 단계 비트의 반응 (`ctx.stageBeat = true`) | 호감 단계별로 다름 | 그 문장이 맡은 단계 하나 |
| 그 밖의 반응·첫마디·본문 | 같은 문장(말투 수준 변형만 있음) | 그 사건에서 닿을 수 있는 단계 전부 |
| 한마디(3.5) | 종류마다 따로 씀 | 그 한마디가 붙는 단계 하나 |

호감 단계 설정(`stages`)은 위 두 경우 모두에 쓴다. 단계 비트에서는 그 단계 하나로 검사하고, 같은 문장에서는 닿을 수 있는 모든 단계에서 맞는지 검사한다. 화면에 그릴 때 호칭 토큰을 단계에 맞게 고르는 데도 쓴다.

**프로필에 호감 단계 설정을 둔다(`stages`).** 키는 0/20/40/60/80이고 100은 80을 쓴다(Founder 결정, 표정 단계와 같다). 그 단계에 적은 값만 기본값을 덮어쓴다. 비어 있으면 기본값 그대로다. 대상은 검사할 수 있는 것만:

| 덮어쓰는 것 | 뜻 | 예 |
|---|---|---|
| `reference.addressByRelation.player` | 그 단계에서 플레이어를 부를 수 있는 모양 | 0~40은 「너」, 60부터 `{player|아/야}` 허용 |
| `speechLevel.byAddressee` | 단계에 따라 높임이 바뀌는 유형 | 처음엔 해요체로 거리를 두다 20부터 반말인 유형 |
| `intimacy.maxLevel` | 그 단계에서 쓸 수 있는 친밀 표현의 최대 등급 | 0단계 0, 60단계 2, 80단계 3 |
| `punctuation.*` | 단계가 오를수록 느낌표·물결을 조금 더 쓰는 유형 | 유형 말투 문서가 정함 |

「말투 온도」 가운데 규칙으로 잴 수 있는 부분은 호칭, 높임, 친밀 표현, 문장부호뿐이다. 다정함·장난기 같은 나머지 온도는 유형 말투 문서의 단계별 예시 대사로 적고 사람 검토가 본다.

**친밀 표현 사전(`intimacy.lexicon`).** 등급(1~3)이 붙은 표현 목록이다. 그 단계의 `maxLevel`보다 높은 등급 표현이 나오면 `STAGE_TOO_INTIMATE`(경고). 경계(`wariness`) 꼬리표는 `maxLevel`을 0으로 내린다.

**덮어쓰기 순서.** 한 겹씩 위로 쌓고, 나중 것이 이긴다.

```
voice.global → type.<MBTI> → (배역 덮어쓰기, V10) → stages[단계] → emotions[꼬리표]
```

감정이 단계보다 위인 이유: 꼬리표는 그 줄 하나의 상태라 더 구체적이다. 예를 들어 80단계라도 삐짐 줄에는 느낌표를 쓰지 않는다. `forbidden` 목록만은 덮어쓰지 않고 합친다.

**같은 문장은 닿을 수 있는 모든 단계에서 맞아야 한다.** 단계 비트 밖의 대사는 여러 단계의 플레이어에게 보이므로 `ctx.affectionStage`는 목록을 받는다(그 사건에서 닿을 수 있는 단계 전부. 계산은 event-system 사다리 문턱과 등장 하한에서 온다). 검사기는 목록의 단계마다 따로 검사하고, 가장 나쁜 판정을 결과로 낸다. 문제마다 어느 단계에서 났는지(`stage`)를 붙인다. 예: 0~80 모두에 보이는 줄에 `{player|아/야}`를 쓰면 0~40에서 `REF_STAGE_MISMATCH`로 실패한다. 단계 비트가 아닌 곳에서 단계에 따라 부르는 말을 바꾸고 싶으면 `{addr:player}` 토큰을 쓴다.

**호칭 토큰(결정 후보 V16).** 같은 문장에서 단계에 맞는 호칭을 쓰려면 `{addr:player}` 토큰을 둔다. 화면에 그릴 때 그 히로인의 현재 단계 프로필 `addressByRelation.player` 첫 값으로 바뀐다. 문장 첫머리 부르는 말 자리에만 쓴다(빈 값이면 쉼표까지 함께 지운다). 이 토큰은 runtime-contract 렌더러가 프로필을 읽어야 해서 결정이 필요하다.

### 3.5 한마디 (F16, F21 용어)

반응에 붙는 짧은 대사를 **한마디**(`aside`)라고 부른다(용어 사전. 「한마디」·「꼬리」는 쓰지 않는다). 언제 붙고 몇 개인지는 event-system이 정한다. 종류와 말투 쪽 기본값:

| 종류 `ctx.asideKind` | 쓰는 단위 | `affectionStage` | `emotion` | 문장 수 | 문장 글자수 경고 / 실패 |
|---|---|---|---|---|---|
| 감정 한마디 `emotion` | 히로인 × 감정 × 호감 단계(EV30) | 단계 하나 | 그 감정(필수) | 1 | 25 / 35 |
| 기억 한마디 `memory` | 히로인 × 기억 | 닿을 수 있는 단계 전부 | 없음 또는 지정 | 1 | 25 / 35 |
| 단계 한마디 `stage` | 히로인 × 호감 단계 | 단계 하나 | 없음 | 1 | 25 / 35 |
| 감정 이동 한마디 `emotionShift` | 히로인 × 감정 × 이동 종류(3.6) | 닿을 수 있는 단계 전부 | 그 감정(필수) | 1 | 20 / 30 |

- 단계 하나에 붙는 한마디는 단계별 친밀 표현(`intimacy`)이 가장 잘 드러나는 자리다.
- 모든 한마디는 말투 수준 변형(3.8)을 따른다.
- 유형 말투 문서가 길이 기본값을 바꿀 수 있다.

### 3.6 감정 이동 한마디 (F19 / EV34)

감정의 점수 이동(04 문서 1.2) 때문에 결과가 바뀐 반응 앞에 붙는 짧은 한 줄이다. 예: 서운함이 걸려 있어 원래 +5인 선택이 0이 됐을 때 반응 대사 앞에 한마디. 히로인 × 감정 × 이동 종류마다 한 줄이고, **그 히로인의 모든 사건·선택에서 다시 쓰인다.** 그래서 말투는 그 감정의 결을 분명히 내되, 장면 내용에 묶이면 안 된다.

**어느 조합이 있나.** 04 문서 1.4절 기준으로 감정마다 이동 종류는 하나다. 유형별로 바뀌는 것은 지속뿐이다.

| 감정 | 이동 | 방향 |
|---|---|---|
| `sulk` 삐짐 | `capPositive` (+5→0) | 내림 |
| `hurt` 서운함 | `capPositive` (+5→0) | 내림 |
| `disappointment` 실망 | `capPositive` (+5→0) | 내림 |
| `jealousy` 질투 | `neutralToNegative` (0→−5) | 내림 |
| `flutter` 설렘 | `negativeToNeutral` (−5→0) | 올림 |
| `moved` 감동 | `negativeToNeutral` (−5→0) | 올림 |
| `wariness` 경계 | `none` | 한마디 없음 |

그래서 히로인마다 6줄이다(16명이면 96줄). 이동 종류가 04 문서와 다른 조합이 들어오면 `CTX_SHIFT_MISMATCH`(fail).

**말투 결.** `ctx.lineKind = "aside"`, `asideKind = "emotionShift"`, `emotion`과 `shift`를 반드시 준다. 그 감정의 덮어쓰기(3.3)를 쓰고, 위에 아래 기본값을 더 얹는다(유형 말투 문서가 바꿀 수 있다).

| 항목 | 내림(삐짐·서운함·실망·질투) | 올림(설렘·감동) |
|---|---|---|
| 문장 수 | 1 (2부터 실패) | 1 (2부터 실패) |
| 문장 글자수 | 20자 경고 · 30자 실패 | 20자 경고 · 30자 실패 |
| 느낌표 | 금지 | 1까지 |
| 말줄임 `…` | 1까지 | 1까지 |
| 물음표 | 1까지(반문 한마디 허용) | 1까지 |
| 장난 흉내 | 금지 | 허용(유형이 허용할 때) |
| 친밀 표현 | 그 단계 상한 그대로(3.4) | 그 단계 상한 그대로 |
| 끝맺음 | 명사 끝맺음·짧은 반말 권장. 해라체 명령·「-냐」는 공통 금지 그대로 | 같음 |

**다시 쓰이는 줄이라서 생기는 규칙.**

- 다른 인물 토큰(`{cast:…}`, `{name}`)을 쓰지 않는다. 질투 한마디도 상대 이름을 부르지 않는다(누구 때문인지는 반응 대사가 말한다). 어기면 `SHIFT_NAMES_OTHER`(fail).
- `{player}`, `{addr:player}`, `{self}`는 쓸 수 있다.
- 장소·물건·사건 고유어는 기계로 잡기 어렵다. 사람 검토 항목으로 둔다(유형 말투 문서 예시에서 그 모양을 보인다).
- 그 감정이 걸릴 수 있는 모든 단계에서 보이므로 `affectionStage`는 보통 0~80 전부다(3.4의 목록 검사 그대로).
- 점수나 결과를 말하지 않는다(「이번엔 못 올려 줘」 같은 말). 공통 `FORBID_META`에 더해 `SHIFT_SCORE_TALK`(fail) 사전을 둔다: 점수, 올려 줄, 깎, 감점, 가산.

**반응 대사와 이어서 보기.** 한마디와 반응 대사는 화면에서 연달아 나온다. `pairedText`를 주면 둘을 이어 붙여 줄 길이를 보고, 반응 대사의 줄 경고값 + 30자를 넘으면 `SHIFT_PAIR_TOO_LONG`(warn). 한마디와 반응 대사의 결이 어긋나는지(예: 서운함 한마디 뒤 신난 반응)는 반응 대사의 감정 꼬리표와 비교해, 내림 한마디 뒤 반응 꼬리표가 `flutter`·`moved`면 `SHIFT_PAIR_TONE`(warn).

**단계가 오르는 순간 (F19 / EV36).** 그 선택의 반응 대사(앞에 붙은 감정 이동 한마디 포함)는 **직전 단계**의 말투·호칭·표정으로 나오고, 다음 대사부터 새 단계다. 말투 쪽 영향:

- 반응 대사의 `affectionStage` 목록은 선택 **전** 단계로 계산한다. 「이 선택으로 60이 되는」 반응은 40 단계로 검사된다.
- `{addr:player}`도 렌더러가 선택 전 단계로 고른다(runtime-contract에 전달).
- 단계가 오른 것을 말로 드러내는 일은 반응 대사가 아니라 다음 대사나 한마디(3.5)가 맡는다.

### 3.7 말투 수준: 해요체 → 반말 (F20, F22)

호감 단계(0/20/40/60/80)만으로는 「연장자라도 처음엔 반말을 안 하다가 몇 달 지나 가까워지면 반말」을 나타낼 수 없다. 그래서 호감 단계와 별도로 **말투 수준** 두 칸을 둔다. F22(Founder: 「확실하게 분류될 수 있는 부분만 처리」)에 따라 **어미로 기계가 가를 수 있는 두 수준만** 둔다.

| 말투 수준 | 히로인 → 플레이어 | 모양 |
|---|---|---|
| `polite` | 해요체 | 예의 바르고 거리가 있다 |
| `casual` | 반말 | 편하게 말을 놓았다 |

애교는 수준이 아니다. 호감 80 이상이면 반말 대사 안에 넣을 수 있는 **선택 꾸밈**이다(3.9).

**기본 전환 조건.** 지금 정해진 문서에서 뽑았다(Founder 「지금 문서 기준으로 결정」).

- 근거 1: ENFP 유형 문서 7.6 — 20 「예의 바른 말투」, 40 「편해진 호칭」, 80 「친근한 호칭·좋아하는 티」.
- 근거 2: 등장 하한(F18) — 5월 20, 7월 40, 10월 75. 입학(2월 말)부터 5달째가 7월이다.
- 근거 3: 기획서 15쪽 — 80 특별 이벤트는 10월 중간고사 뒤.

| 관계 | `polite` → `casual` | 애교 꾸밈 허용(3.9) |
|---|---|---|
| 선배 | 호감 40 이상 **그리고** 2024-07 이후 | 호감 80 이상, 반말 대사에서 |
| 동기 | 호감 20 이상(첫 사건이 끝난 뒤) | 호감 80 이상, 반말 대사에서 |
| 조교 | 호감 60 이상 그리고 2024-07 이후, 수업 장면 밖 | 호감 80 이상, 반말 대사, 수업 장면 밖 |

- 유형 말투 문서가 값을 바꿀 수 있다(예: 빨리 말을 놓는 유형은 동기 0부터 `casual`, 조심스러운 유형은 선배 60부터). 프로필 키: `speechTiers.rules[relation]`.
- **첫 만남 전은 해요체(F39, Founder 2026-11-26).** 그 히로인의 관계 플래그 `introduced`를 켜는 사건이 끝날 때까지는 위 표와 상관없이 `polite`만 닿는다. 그 뒤부터 위 표. 프로필 키 `speechTiers.firstMeeting`, ctx `beforeFirstMeeting`.
- 말투 수준은 **내려가지 않는다**(한 번 말을 놓으면 다시 존댓말로 돌아가지 않음). 화남·실망 같은 꼬리표는 같은 수준 안에서 결만 바꾼다.
- **연장자 쪽도 같다.** 선배 히로인도 처음엔 해요체, 가까워지면 반말이다. 플레이어 쪽 높임은 [player.md](player.md) 3.3.
- 기존 `speechLevel.byAddressee.player`는 말투 수준이 정한다. 히로인끼리·어른·처음 보는 사람에게는 그대로 `byAddressee`.

### 3.8 말투 수준 변형: 이야기는 한 갈래, 말투만 갈래 (F20, F22)

단계 비트 밖의 대사는 같은 문장이다(F16, F21 T-A). 하지만 같은 대사가 `polite`와 `casual` 수준 모두에서 보이면 한 문장으로는 맞출 수 없다(선배에게 처음부터 「야」). 호칭 토큰으로도 어미는 못 바꾼다. 그래서 **이야기·선택지·점수·핵심 내용은 한 갈래로 두고, 말투만 수준별 변형을 둔다.**

```
비트 하나, 선택지 3개, 점수 하나 (그대로)
  └ 반응 대사 1줄 = 변형 최대 2개
       polite: 영화 보러 같이 갈래요?
       casual: 영화 보러 같이 갈래?      (호감 80 이상이면 「갈랭?」 같은 꾸밈을 넣을 수 있음, 3.9)
```

- 변형은 **그 사건에서 닿을 수 있는 말투 수준에만** 둔다. 사건의 달과 닿을 수 있는 호감 단계에서 기계로 계산한다. 동기 히로인처럼 처음부터 `casual`인 경우와, 선배라도 반말 조건을 넘은 뒤의 사건은 변형 1개다.
- 에이전트가 변형을 한 번에 같이 쓴다. 게임은 그 히로인의 현재 말투 수준으로 변형을 고른다. 이야기 분기가 아니라 세이브 구조에 영향이 없다(문장 지문만 바뀜, 변경 관리 R5).
- 대상 대사 종류: 반응, 첫마디, 본문 속 히로인 대사, 모든 한마디. 단계 비트 반응도 단계별 문장마다 변형을 둔다. 감정 이동 한마디는 히로인 × 감정 × 이동 × 말투 수준이 된다(최대 6 × 2 = 12줄).
- 대사 양 어림: 완성판 약 2,850칸(F18)에 최대 2배, 약 5,700줄. 실제로는 닿는 수준만 만들므로 그보다 적다. 점수·구조·사다리는 그대로다.

검사(`check_variants`):

| 코드 | 심각도 | 조건 |
|---|---|---|
| `VARIANT_MISSING` | fail | 닿을 수 있는 말투 수준의 변형이 없음 |
| `VARIANT_EXTRA` | warn | 닿을 수 없는 수준의 변형이 있음 |
| `VARIANT_TIER_LEVEL` | fail | 변형의 높임이 그 수준과 다름. `polite`는 모든 종결 문장이 해요체(명사 끝맺음·감탄사는 중립), `casual`은 해요체·하십시오체 문장이 하나도 없음 |
| `VARIANT_CONTENT_DRIFT` | fail / warn | 두 변형의 핵심 내용이 다름. 마지막 어절(어미)을 뺀 나머지 어절에서 조사를 떼고 비교해 겹침이 70% 미만이면 경고, 50% 미만이면 실패(형태소 분석기가 들어오면 명사·동사 어간 비교로 바꾼다) |
| `VARIANT_IDENTICAL` | warn | 두 변형이 글자까지 같음(나누지 않아도 됨) |

각 변형은 그 말투 수준으로 `check_line`도 따로 거친다.

### 3.9 애교 꾸밈 (F22)

F22: 애교는 말투 수준이 아니라 **호감 80 이상에서 반말 대사 안에 넣을 수 있는 선택 꾸밈**이다. 넣을지 말지는 작가·에이전트가 고른다. 검사기는 넣으라고 요구하지 않고, **넣으면 안 되는 자리만** 본다. 아래 예는 Founder가 든 예시이고, 검사기는 **목록에 있는 모양만** 꾸밈으로 센다(어미 모양을 추측해 잡지 않는다).

| 종류 `cuteKind` | 목록 예 |
|---|---|
| `resp` 응답어 변형 | 웅, 엉, 아닝, 응응 |
| `ng` ㅇ 받침 붙이기 | 갈랭, 했엉, 좋앙, 몰랑 |
| `stretch` 늘이기 | 아니이, 좋아아, 몰라아 |
| `emoticon` 한글 이모티콘 | ㅠㅠ, ㅜㅜ, ㅎㅎ |

목록은 공통 프로필에 두고 유형 말투 문서가 더하거나 뺀다.

**금지 자리 (모두 `CUTE_FORBIDDEN`, fail):**

| 자리 | 이유 |
|---|---|
| 해요체 대사(`polite` 변형) | 꾸밈은 반말 대사 안에서만 |
| 그 대사가 보일 수 있는 호감 단계에 80 미만이 있음 | 80 이상에서만 허용 |
| 꼬리표가 `anger`·`wariness`·`disappointment` | 그 감정과 맞지 않음 |
| 수업 장면의 조교 대사 | 3.7 표 |
| 유형 말투 문서가 막은 유형(허용 목록이 비어 있음) | 유형 결 |
| 음성이 붙는 말(`spoken`)의 `emoticon` | 음성 모델이 「ㅠㅠ」를 읽을 수 없다. 문자 화면(`channel: message`)에서만 |
| 한 줄에 꾸밈 2개 이상 | 「아주 살짝」 |

비율 상한·어울리는 꼬리표 같은 판단은 검사하지 않는다(F22). 지나친 애교(헤헤, 꺄, 뿌잉, 「-용/-당」 끝맺음)는 따로 `FORBID_AEGYO`로 막는다.

유형별로 꾸밈을 쓰나 안 쓰나는 유형 말투 문서가 정한다. 유형 문서 10절에 어미·이모티콘 조사 자료는 없으므로 「초안」이다. 지금 읽은 유형의 출발값:

| 유형 | 출발값 | 유형 문서 근거(10절) |
|---|---|---|
| ESFP | 씀(네 종류 모두) | 잘 웃고 잘 운다, 의사 표현이 가까운 키워드 |
| ENFP | 씀(네 종류 모두) | 감정을 숨기지 못한다, 리액션이 좋다 |
| ISFJ | `resp`만 | 부드럽고 정중한 말, 마음을 말로 잘 못 함 |
| INTJ | 안 씀 | 짧고 근거 있게, 빈말·돌려 말하기 싫어함 |
| ISTP | `resp`만 | 직설, 리액션은 먼 키워드, 가까운 사람에겐 허물없음 |

나머지 11유형은 각 유형 말투 문서를 쓸 때 정한다.

---

## 4. 검증 규칙

### 4.1 한 줄 검사 순서

```
0. 입력 확인     NFC, 빈 줄, roleMBTI 일치, ctx 값 확인
0b. 토큰 해석    {cast:…}·{player} 문법·조사 검사 후 대역 명사로 바꿈(9.1)
1. 인용 가리기   「…」『…』 안을 높임·자기지칭 판정에서 뺀다
2. 문장 분리
3. 종결어미 추출  문장마다 endingID (2.2)
4. 높임 판정     endingID → level, ctx(addressee, register, emotion)의 허용 단계와 비교
5. 문장부호·이모티콘 계수  ! ? … ~ 연속부호 ASCII말줄임 이모지 한글이모티콘(ㅋㅋ ㅎㅎ ㅠㅠ ^^)
6. 길이           문장 글자수, 줄 글자수, 문장 수
7. 호칭·자기지칭  금지 호칭, 겸양 자기지칭
8. 금지 표현      global + 히로인 forbidden 정규식, 문어체 표지, 영문 섞임
9. 판정           fail이 하나라도 있으면 fail, 아니면 warn이 있으면 warn, 없으면 pass
```

단계와 감정 꼬리표가 있으면 3.4의 순서로 덮어쓴 프로필로 4~8을 돈다. `affectionStage` 목록의 단계마다 한 번씩 돌고 가장 나쁜 판정을 낸다.

### 4.2 판정 기준

| 판정 | 뜻 | `ingest.py`에서 |
|---|---|---|
| `pass` | 규칙 위반 없음. **그 히로인다운 말이라는 보증은 아니다**(7절) | 대기 테이블 → 사람 검토 |
| `warn` | 프로필이 드물게만 허용하는 모양. 사람이 볼 이유가 있다 | 대기 테이블 + 경고 표시 → 사람 검토 |
| `fail` | 프로필이 막은 모양 | 대기 테이블에 `rejected`로 기록, 콘텐츠로 못 올림. 재생성 대상 |

### 4.3 사유 코드

| 코드 | 심각도 | 조건 |
|---|---|---|
| `TEXT_EMPTY` | fail | 빈 대사 |
| `TEXT_NOT_NFC` | fail | 정규화 안 된 한글 |
| `CTX_PROFILE_MISMATCH` | fail | ctx.roleMBTI ≠ 프로필 mbti |
| `TOKEN_MALFORMED` | fail | `{` `}` 토큰 문법 오류 |
| `TOKEN_UNKNOWN_CAST` | fail | cast_catalog에 없는 배역 ID |
| `TOKEN_JOSA_LITERAL` | fail | 토큰 바로 뒤에 받침에 따라 바뀌는 조사를 글자로 붙임(9.1) |
| `NAME_LITERAL` | warn | 토큰 대신 현재 표시 이름을 글자로 씀 |
| `REF_RELATION_MISMATCH` | fail | 관계에 맞지 않는 호칭(예: 동기를 「선배」로) |
| `VOICE_PLAYER_TOKEN` | warn | 음성이 붙을 대사에 `{player}`(플레이어가 정한 이름) |
| `EMOTION_UNKNOWN` | warn | 7개 감정 꼬리표 밖의 값 |
| `CTX_SHIFT_MISMATCH` | fail | 감정 이동 한마디의 감정·이동 조합이 04 문서와 다름, 또는 `shift` 없음 |
| `CTX_STAGE_BEAT` | fail | `stageBeat`인데 `affectionStage`가 하나가 아님 |
| `SHIFT_NAMES_OTHER` | fail | 감정 이동 한마디에 다른 인물 토큰 |
| `SHIFT_SCORE_TALK` | fail | 감정 이동 한마디가 점수·결과를 말함 |
| `SHIFT_PAIR_TOO_LONG` | warn | 한마디 + 반응 대사가 너무 김 |
| `SHIFT_PAIR_TONE` | warn | 내림 한마디 뒤 반응 꼬리표가 설렘·감동 |
| `CTX_STAGE_INVALID` | fail | `affectionStage`가 없거나 0/20/40/60/80 밖 |
| `STAGE_TOO_INTIMATE` | warn | 그 단계 `intimacy.maxLevel`보다 높은 친밀 표현 |
| `REF_STAGE_MISMATCH` | fail | 그 단계에서 허용하지 않는 호칭 |
| `CTX_TIER_INVALID` | fail | `month`·`relation`이 없어 말투 수준를 정할 수 없음 |
| `CUTE_FORBIDDEN` | fail | 애교 꾸밈이 금지 자리에 있음(3.9 표) |
| `VARIANT_*` | | 3.8 표 |
| `HON_LEVEL_MISMATCH` | fail | 상대·상황에 허용되지 않은 높임 수준 (`register: normal`) |
| `HON_PLAY_UNTAGGED` | warn | 레거시 대사(register 없음)에 장난 흉내로 보이는 높임 문장 |
| `HON_PLAY_FORBIDDEN_EMOTION` | fail | 장난 흉내를 막은 감정 꼬리표(삐짐·질투·서운함·실망 등)에서 장난 흉내 |
| `HON_MIXED` | warn | 한 줄 안에서 반말과 존댓말이 섞임(`register: normal`) |
| `END_FORBIDDEN` | fail | 금지 어미(해라 명령, -냐, 하오체, 하게체) |
| `PUNCT_EXCL_OVER` | warn / fail | 느낌표가 perLineWarn / perLineFail 초과 |
| `PUNCT_QUESTION_OVER` | warn / fail | 물음표 초과 |
| `PUNCT_ELLIPSIS_OVER` | warn / fail | 말줄임 묶음 초과 |
| `PUNCT_ASCII_ELLIPSIS` | fail | `...` 사용 (`…`만 허용) |
| `PUNCT_TILDE` | fail | 물결 초과 |
| `PUNCT_MULTI` | fail | `!!` `?!` `??` |
| `EMOTICON_NOT_ALLOWED` | fail | 채널 허용치를 넘는 이모지·한글 이모티콘 |
| `LEN_SENTENCE_LONG` | warn / fail | 문장 글자수 |
| `LEN_LINE_LONG` | warn / fail | 줄 글자수 |
| `LEN_TOO_MANY_SENTENCES` | warn / fail | 한 반응의 문장 수 |
| `REF_SELF_MISMATCH` | fail | 겸양 자기지칭(저·제) — play 제외 |
| `REF_ADDRESS_FORBIDDEN` | fail | 금지 호칭(오빠, 당신 등) |
| `STYLE_WRITTEN` | warn | 문어체 표지(따라서, 그러므로, -하였다, -이며, 수립) |
| `STYLE_LATIN` | warn | 로마자 두 글자 이상(OT 같은 약어 때문에 경고만) |
| `FORBID_*` | fail(기본) | 3.2 공통 + 히로인 금지 표현 |

### 4.4 배치 검사

한 줄 검사로는 「이 히로인답지 않게 같은 어미만 반복」을 못 잡는다. 에이전트 실행 하나의 결과 묶음(문장 30개 이상)에 대해 추가로 본다. 모두 **경고**다.

| 코드 | 조건 |
|---|---|
| `BATCH_END_DRIFT` | 어떤 endingID 비율이 `reference × driftFactor + 0.10`을 넘음 |
| `BATCH_END_RARE` | 기준 비율 1% 미만 어미들의 합이 10%를 넘음 |
| `BATCH_EXCL_RATE` | 느낌표가 있는 줄 비율이 `batchLineShareMax` 초과 |
| `BATCH_PLAY_RATE` | 장난 흉내 줄 비율이 `playRegister.batchShareMax` 초과 |
| `BATCH_REPEAT_OPENING` | 같은 첫 어절로 시작하는 줄이 30% 초과 |

### 4.5 형태소 분석기

**지금은 규칙 기반으로 충분하다.** 기존 새얀 대사(검사 대상)에서 무작위 50문장을 뽑아 어미 분류를 손으로 대조해 50개 모두 맞았다(어미 종류는 맞고, 「-더라고」를 연결어미 끝맺음으로 묶는 정도의 거친 분류는 있다).

분석기가 필요해지는 때: 어미 앞 용언의 활용을 봐야 하는 규칙(예: 「-시-」 주체 높임 검사), 명사 끝맺음과 「-아/-어」 오분류가 실제 문제로 쌓일 때. 후보(설치는 Founder 승인 뒤):

| 후보 | 장점 | 걸리는 점 |
|---|---|---|
| **Kiwi (`kiwipiepy`)** — 1순위 | pip 휠 하나, 외부 사전·Java 없음, 구어·오타에 강함, 빠름 | 라이선스 LGPL 계열(설치 전 확인). 제작용 도구에만 쓰고 게임 배포물에는 넣지 않는다 |
| MeCab-ko + mecab-ko-dic | 정확도 검증 사례 많음 | C 빌드와 사전 설치 필요, Mac 설치 번거로움 |
| KoNLPy Okt | 사용법 쉬움 | Java 필요, 어미 분해가 거칠다 |

분석기를 넣어도 2.2의 `endingID` 사전과 결과 JSON은 그대로 둔다. 분석기는 3단계(종결어미 추출)의 구현만 바꾼다.

---

## 5. 16유형 말투 경향표 (출발값)

**임시표다.** 02 기준표의 「대화」 항목과 주기능 설명(우리 말로 다시 쓴 것)에서 뽑은 경향이며 전부 「초안」이다. 유형 문서 16개(`docs/research/mbti/types/`)가 나오면 각 유형 말투 문서가 이 표를 대체한다.

| 유형 | 문장 길이 | 느낌표 | 물음표 | 어미 경향 | 피할 것 |
|---|---|---|---|---|---|
| ENFP | 보통, 이야기로 길어짐 | 유형 문서 대기 | 보통 | -네·-자·-다 감탄, 비유 | 애교 과장, 논쟁조 |
| INFP | 보통 | 낮음 | 낮음 | 은유, -는데·-ㄹ까 망설임 | 명령, 단정적 비판 |
| ENFJ | 보통~김 | 보통 | 보통(상대 확인) | -지?·-자, 돌려 말하기 | 냉정한 단답 |
| INFJ | 보통 | 낮음 | 낮음 | 신중한 -는 것 같아, -거든 | 과시, 직설 공격 |
| ENTP | 짧은 문장을 연달아 | 보통 | 높음(「만약에」) | -잖아·-지?, 반문 | 감정 호소만 하는 말 |
| INTP | 짧음, 결론 먼저 | 매우 낮음 | 보통(정확히 묻기) | -어, 단정 대신 조건 | 과장된 감정 표현 |
| ENTJ | 짧고 분명 | 낮음 | 낮음 | -자·-해, 결론 | 돌려 말하기, 잡담 |
| INTJ | 짧음, 정확한 용어 | 매우 낮음 | 낮음 | -어·-지, 건조한 풍자 | 빈 인사, 과잉 배려 |
| ISTJ | 짧음, 사실 위주 | 매우 낮음 | 낮음 | -어·-네, 겪은 일 | 근거 없는 단정 |
| ISFJ | 보통, 정중 | 낮음 | 보통(안부) | 해요체 쪽으로 기울 수 있음, -ㄹ게 | 차가운 지적 |
| ESTJ | 짧고 직설 | 보통 | 낮음 | -자·-야, 할 일 정리 | 애매한 말 |
| ESFJ | 보통~김, 수다 | 높음 | 보통 | -지?·-네, 격려 | 무관심한 단답 |
| ISTP | 매우 짧음 | 매우 낮음 | 낮음 | -어, 단답, 명사 끝맺음 | 긴 감정 설명 |
| ISFP | 보통, 구체 묘사 | 낮음 | 낮음 | -네·-어, 감각 묘사 | 훈계 |
| ESTP | 짧음, 가벼운 직설 | 높음 | 보통 | -자·-다 감탄, 농담 | 장황한 설명 |
| ESFP | 보통, 경험담 | 높음 | 보통 | -다 감탄·-자 | 지루한 설명조 |

느낌표 「높음」도 줄당 1~2개, 물결·이모티콘은 히로인별 프로필에서 따로 허용해야 쓸 수 있다(기본 0).

---

## 6. `ingest.py`와의 계약

검사기는 db-schema 세션의 `ingest.py`가 import해서 부른다. 승인 뒤 구현할 모양을 지금 고정한다.

### 6.1 위치와 의존

- 모듈: `tools/voice/voice_check.py`(제안, 결정 후보 V3). 공통 프로필: `voice/profiles/voice.global.json`.
- 표준 라이브러리만. 네트워크·파일 쓰기·무작위 없음. 같은 입력 + 같은 프로필 해시 + 같은 검사기 버전 → 같은 결과.
- 게임(Ren'Py) 실행에는 들어가지 않는다. 제작용 도구다.

### 6.2 함수

```python
CHECKER_VERSION = "0.1.0"

def load_profile(path: str | os.PathLike, *, profiles_dir: str | None = None) -> VoiceProfile:
    """JSON을 읽어 스키마를 검사하고 extends를 풀어 합친다.
    VoiceProfile.sha256 = 합치기 전 원본 파일들의 해시를 이어 붙인 값의 sha256.
    스키마 오류면 VoiceProfileError를 던진다."""

def check_line(text: str, profile: VoiceProfile, ctx: dict,
               *, cast_catalog: dict | None = None) -> dict:
    """한 줄 검사. 예외를 던지지 않고 결과 dict(6.3)를 돌려준다.
    ctx 키는 3.1. 알 수 없는 ctx 값은 CTX_* 코드로 결과에 담는다.
    text는 토큰 형태({cast:…}, {player}) 그대로 받는다(9.1).
    cast_catalog = {castID: {"name": 현재 표시 이름, "relation": 말하는 배역과의 관계}}.
    없으면 토큰 ID 존재 확인(TOKEN_UNKNOWN_CAST)을 건너뛴다."""

def check_variants(variants: dict[str, str], profile: VoiceProfile, ctx: dict,
                   *, cast_catalog: dict | None = None) -> dict:
    """말투 변형 묶음 검사(3.8). variants = {"polite": ..., "casual": ...}.
    닿을 수 있는 말투 수준를 ctx(month, relation, affectionStage)로 계산하고,
    변형마다 check_line을 그 단계로 돌린 뒤 VARIANT_* 검사를 더한다."""

def profile_fingerprint(profile: VoiceProfile) -> dict:
    """R1 오래됨 판정용 판·해시 묶음(9.2)."""

def check_batch(results: list[dict], profile: VoiceProfile) -> dict:
    """check_line 결과 묶음의 배치 검사(4.4). 줄 결과는 바꾸지 않는다."""
```

CLI(사람과 CI용): `python3 tools/voice/voice_check.py --profile voice/profiles/type.ENFP.voice.json --input lines.jsonl --out results.jsonl`. 입력 한 줄 = `{"text": ..., "ctx": {...}}`. 종료 코드: 0 = fail 없음, 1 = fail 있음, 2 = 사용법·프로필 오류.

### 6.3 결과 JSON `miyeonsi.voice_check_result.v1`

```json
{
  "schema": "miyeonsi.voice_check_result.v1",
  "lineID": "ev.m03.b2.saeyan.opt1",
  "speakerID": "saeyan",
  "roleMBTI": "ENFP",
  "profileID": "voice.type.ENFP",
  "profileVersion": "0.1.0",
  "profileSHA256": "…",
  "checkerVersion": "0.1.0",
  "ctx": {"addressee": "player", "channel": "spoken", "register": "normal", "emotion": null, "affectionStage": [0, 20, 40, 60, 80]},
  "verdict": "fail",
  "verdictByStage": {"0": "fail", "20": "fail", "40": "fail", "60": "fail", "80": "fail"},
  "issues": [
    {"code": "HON_LEVEL_MISMATCH", "severity": "fail", "sentenceIndex": 0, "stage": 0,
     "evidence": "싶어요", "expected": ["banmal"], "found": "haeyo"}
  ],
  "sentences": [
    {"index": 0, "text": "오늘은 밖에서 좀 움직이고 싶어요.", "endingID": "haeyo.yo", "level": "haeyo", "chars": 19, "terminal": "."}
  ],
  "metrics": {"chars": 37, "sentences": 2, "exclaim": 0, "question": 0, "ellipsis": 0, "tilde": 0, "emoticon": 0}
}
```

배치 결과: `{"schema": "miyeonsi.voice_batch_result.v1", "profileID", "profileSHA256", "checkerVersion", "lineCount", "sentenceCount", "verdict": "pass|warn", "issues": [...], "endingShare": {...}}`.

### 6.4 `ingest.py`가 저장할 것

대기 테이블 한 행에 `voice_verdict`, `voice_issues`(JSON), `voice_profile_id`, `voice_profile_sha256`, `voice_checker_version`. 캐시 키는 `(text sha256, ctx, profileSHA256, checkerVersion)`. 프로필이 바뀌면 같은 대사도 다시 검사한다(재생성은 하지 않는다). 테이블 모양은 db-schema 세션이 정한다.

---

## 7. 한계

- **규칙 통과 ≠ 그 히로인다움.** 높임·어미·문장부호·길이가 맞는 다른 성격의 말(예: ISTP식 단답 「응. 됐어.」)은 ENFP 프로필을 통과할 수 있다. 이 차이는 배치 분포 검사(4.4)가 일부 잡고, 나머지는 사람 검토가 맡는다. LLM 판정을 붙일지는 나중 결정이다.
- 「-아/-어」와 명사 끝맺음은 마지막 음절 모양으로 가른다. 「거·나·너·하나」 같은 예외 단어 목록이 필요하다.
- 상대·상황(ctx)이 틀리게 들어오면 판정도 틀린다. ctx는 장면 패킷이 정한다.
- 기존 대사에는 `register`가 없어 장난 흉내 줄은 경고로 나온다. 의도된 동작이다.

---

## 8. 결정 후보 (Founder)

| ID | 질문 | 제안 |
|---|---|---|
| V1 | 이 스키마·검증 규칙·판정 기준으로 검사기를 구현해도 되나 | 승인 시 `tools/voice/voice_check.py` + 테스트 + `scripts/local_verify.sh` 연결을 한 PR로 |
| V2 | (F14로 확정) 말투 근거 = MBTI 유형 문서(조사 근거 > 성격 특징·기획서 배경으로 쓴 초안) | — |
| V3 | 프로필과 검사기 위치 | `voice/profiles/type.<MBTI>.voice.json`, `tools/voice/`. DB에는 프로필 ID·해시만 |
| V4 | 히로인과 플레이어의 관계(선배·동기·조교, 기획서 3쪽)별 높임 | 동기: 서로 반말. 선배: 히로인 반말, 플레이어 해요체+「선배」. 조교: 서로 해요체. 히로인마다 관계 배정 필요(기존 새얀 대사는 서로 반말) |
| V5 | 문자(메신저) 화면이 생기면 이모티콘·물결 허용 | 말(spoken)은 0. 문자는 히로인별로 0~2개, 허용 목록 지정 |
| V6 | (Founder 결정 2026-11-25) 히로인이 플레이어 이름을 부르나 | **가끔 부른다. 빈도는 유형 특성에 따르고, 주로 그 히로인의 개인 사건에서.** 프로필 `reference.playerName`에 유형별 허용 사건 종류·사건당 최대 횟수를 둔다(유형 말투 문서 6절) |
| V7 | (F15·F16으로 확정) 감정 꼬리표 = 04 문서의 7개 + 없음. 대사를 가르지 않는다 | — |
| V8 | 형태소 분석기 | 지금은 넣지 않음. 필요해지면 Kiwi부터 검토 |
| V9 | 경고(warn) 줄의 처리 | 사람 검토 큐로. 자동 탈락은 fail만 |
| V10 | 같은 MBTI 히로인이 둘 이상이면 말투를 어떻게 가르나 | 지금은 겹침 없음. 생기면 유형 프로필 위에 배역별 덮어쓰기 파일을 허용 |
| V11 | [유형 말투 문서 틀](types/TEMPLATE.md)의 목차 | 그대로. ENFP 유형 문서를 받으면 ENFP 초안부터 쓰고, 기존 새얀 대사의 어긋난 줄 목록을 낸다 |
| V12 | 이름 토큰의 조사 표기 `{cast:ID\|이/가}` (9.1) | 그대로. 렌더러는 runtime-contract가 만든다 |
| V13 | 음성 낡음 판정에 쓸 「말한 문장」 정규화 범위 (9.3) | 「 」 괄호와 공백만 정규화, 나머지 문장부호 변경도 낡음으로 |
| V14 | 플레이어 이름이 들어간 대사에 음성을 붙이나 | 붙이지 않음. 음성을 프롬프트·음성 모델로 만들면(Founder 2026-11-25, 나중) 실행 중 생성으로 이름을 읽을 수도 있으나, 실행 중 외부 호출이 생기므로 그때 다시 정한다 |
| V15 | 말투 프로필에 호감 단계 설정(`stages`)과 친밀 표현 사전을 두나 (3.4) | 둔다. 같은 문장의 호칭·말투 온도 검사, 단계 비트 반응·한마디 검사용. 단계별 문장은 사건마다 단계 비트 하나에서만(F21 T-A) |
| V16 | 단계에 따라 바뀌는 호칭 토큰 `{addr:player}` (3.4) | 둔다. F16에서 대사를 단계로 나누지 않으므로 호칭을 단계에 맞출 유일한 방법이다. 렌더러가 현재 단계 프로필에서 고른다 |
| V17 | 한마디 길이 기본값 (3.5) | 문장 1개, 25자 경고·35자 실패 |
| V18 | 감정 이동 한마디 기본값 (3.6) | 문장 1개, 20자 경고·30자 실패, 내림은 느낌표·장난 흉내 금지, 다른 인물 이름·점수 말 금지 |
| V19 | (Founder 「apply」) 감정 꼬리표 추가: 당황 `flustered`, 화남 `anger` — 점수 이동 없는 표정·말투 전용 (3.3) | 04 문서 정본 반영은 커맨더 경유 |
| V20 | (F20, F22로 확정) 말투 변형: 이야기 한 갈래 + 해요체·반말 변형 최대 2개 (3.7, 3.8) | — |
| V21 | (Founder 「문서 기준으로 결정」, F22로 수정) 말투 수준 기본 전환 조건 (3.7 표) | 선배: 40 + 7월 / 동기: 20 / 조교: 60 + 7월. 호감 80 이상이면 반말 대사에 애교 꾸밈 허용 |
| V22 | (F22로 확정) 애교는 말투 수준이 아니라 호감 80 이상 반말 대사의 선택 꾸밈 (3.9) | 목록에 있는 모양만 세고, 금지 자리만 검사. 한 줄 1개, ㅠㅠ류는 문자 화면만 |

---

## 9. 변경 관리 연결 (2026-11-25 Founder 승인 권장안)

근거: 커맨더 [변경 관리 권장안](../../plans/2026-11-25-change-management.md)(커맨더 체크아웃) 3절 「voice-rules 세션」. 원칙: 이름·그림·문장·규칙을 따로 버전하고, 바뀌면 무엇을 다시 할지 기계가 알려 준다.

### 9.1 이름 토큰과 호칭

대사 속 인물 이름은 글자가 아니라 토큰이다(C2, 형식은 db-schema·runtime-contract가 확정). 검사기는 토큰 형태의 원문을 받는다.

| 토큰 | 뜻 |
|---|---|
| `{cast:cast.01}` | 그 배역의 현재 표시 이름 |
| `{cast:cast.01\|이/가}` | 이름 + 받침에 맞는 조사. 앞이 받침 있을 때 / 없을 때 |
| `{player}` | 플레이어가 정한 이름(기획서 「OOO」) |
| `{player\|아/야}` | 플레이어 이름 + 부르는 조사 |

**조사를 토큰 안에 넣는 이유.** 「새얀이」, 「새얀아」, 「새얀이야」처럼 이름 뒤 조사는 받침에 따라 바뀐다. 이름이 받침 없는 이름으로 바뀌면 글자로 붙인 조사는 틀린 한국어가 된다(「루아이」). 그래서 받침에 따라 바뀌는 조사는 토큰 안에 쌍으로 적는다. 대상: 이/가, 은/는, 을/를, 과/와, 아/야, 이랑/랑, 으로/로, 이야/야, 이에요/예요, 이다/다, 이나/나, 이라도/라도. 받침과 상관없는 조사(의, 도, 만, 한테, 에게, 께서)는 글자로 붙여도 된다.

검사기 동작:

1. 토큰 문법을 확인한다(`TOKEN_MALFORMED`). 배역 ID가 catalog에 있는지 본다(`TOKEN_UNKNOWN_CAST`).
2. 토큰 바로 뒤에 위 목록의 조사가 글자로 붙어 있으면 `TOKEN_JOSA_LITERAL`.
3. cast_catalog의 현재 이름이 토큰 없이 글자로 나오면 `NAME_LITERAL` 경고(이전 대사 변환 누락을 잡는다).
4. 토큰을 **대역 명사**로 바꾼 뒤 2~8단계를 돈다. 대역 명사는 받침 있는 「이름」 하나로 통일한다. 조사 쌍이 붙은 토큰은 쌍의 앞쪽(받침 있음)을 붙인다. 그래서 이름이 바뀌어도 어미·높임 판정 결과가 같다.
5. 길이 검사는 이름 자리를 **4글자**로 센다(이름 최대 길이 가정, 프로필 `length.nameChars`로 바꿀 수 있음). 실제 이름 길이에 따라 판정이 흔들리지 않게 한다.

**호칭은 이름이 아니라 관계로 적는다.** 프로필의 `reference`는 이름 글자를 쓰지 않고 관계별 모양을 적는다.

```jsonc
"reference": {
  "addressByRelation": {                 // 그 상대를 부를 때 허용하는 모양
    "peer":   ["{name}", "{name|아/야}"],
    "senior": ["{name} 선배", "선배"],
    "ta":     ["조교님", "{name} 조교님"],
    "player": ["너", "{player}", "{player|아/야}"]
  },
  "selfName": ["{self}", "{self|이야/야}"]  // 자기 이름을 말할 때
}
```

`{name}`은 ctx.addressee가 가리키는 배역의 토큰, `{self}`는 말하는 배역의 토큰이다. 동기를 「선배」로 부르는 식으로 관계와 어긋나면 `REF_RELATION_MISMATCH`. 관계(선배·동기·조교)는 V4 결정과 배역 표에서 온다. 이렇게 하면 표시 이름이나 앉힌 멤버를 바꿔도 프로필은 그대로 돈다.

### 9.2 R1(오래된 칸 찾기)에 넘기는 판·해시 계약

`profile_fingerprint(profile)`이 돌려주는 값:

```json
{
  "schema": "miyeonsi.voice_fingerprint.v1",
  "profileID": "voice.type.ENFP",
  "mbti": "ENFP",
  "version": "0.2.0",
  "profileSHA256": "…",
  "checkSHA256": "…",
  "voiceDocPath": "docs/design/voice/types/ENFP.voice.md",
  "voiceDocSHA256": "…",
  "checkerVersion": "0.1.0"
}
```

| 값 | 계산 | 무엇이 바뀌면 달라지나 |
|---|---|---|
| `profileSHA256` | `extends`를 풀어 합친 프로필 전체의 정규 JSON(키 정렬, UTF-8, 공백 없음, NFC)의 sha256 | 프로필의 어떤 값이든 |
| `checkSHA256` | 같은 방식, 단 검사기가 읽는 키만(`speechLevel`, `endings`, `punctuation`, `emoticon`, `length`, `reference`, `interjections`, `stages`, `speechTiers`, `cute`, `intimacy`, `emotions`, `forbidden`). `habits`, `sources`, `status`, `basis`, `version`은 뺀다 | 판정에 영향을 주는 값만 |
| `voiceDocSHA256` | 말투 문서 파일 바이트의 sha256 | 사람이 읽는 말투 문서(에이전트 입력에 들어감) |
| `version` | 사람이 올리는 판. 말투 문서 맨 위에 판과 바뀐 이유를 적는다 | 기록용. R1은 판단에 해시만 쓴다 |

승인된 칸 한 행에 저장할 것(db-schema 대기·승인 테이블):

- 만들 때(생성 입력): `voice_profile_id`, `voice_profile_sha256`, `voice_doc_sha256`
- 검사할 때: `voice_check_sha256`, `voice_checker_version`, `voice_verdict`

R1이 현재 지문과 비교해 내는 오래됨 사유:

| 사유 코드 | 조건 | 할 일 |
|---|---|---|
| `VOICE_DOC_CHANGED` | `voice_doc_sha256` 또는 `voice_profile_sha256`이 다름 | 생성 입력이 바뀜 → 그 칸을 다시 뽑을지 사람이 고른다(다시 뽑기 후보) |
| `VOICE_RULES_CHANGED` | `voice_check_sha256` 또는 `voice_checker_version`이 다름 | **다시 검사만** 한다. 새 판정이 fail이면 그 칸을 「말투 어긋남」으로 올린다. pass·warn이면 지문만 갱신 |
| `VOICE_MBTI_CHANGED` | 배역의 roleMBTI가 바뀌어 다른 프로필을 가리킴 | 그 배역의 칸 전부 다시 뽑기 후보(변경 영향표의 구조 변경과 같이 간다) |
| `VOICE_NAME_CHANGED` | — | 사유 아님. 이름은 토큰이라 말투 칸은 오래되지 않는다(음성은 9.3) |

다시 검사는 결정적이고 싸므로 R1은 `VOICE_RULES_CHANGED` 칸을 자동으로 재검사해도 된다. 다시 뽑기는 사람이 고른다(변경 영향표의 「다시 돌릴지는 사람이 고른다」).

### 9.3 음성 파일과 「음성 낡음」

성우 음성(기획서 12쪽: 플레이어 외 인물은 더빙)이 생기면 음성 파일 하나는 대사 한 줄의 **그때 말한 문장**에 묶인다. 자산 등록표(C1, db-schema)의 음성 행에 둘 칸을 정한다.

| 칸 | 뜻 |
|---|---|
| `asset_id` | 음성 자산 ID (C1) |
| `line_id` | 대사 줄 안정 ID |
| `speaker_cast_id` | 말한 배역 |
| `recorded_source_sha256` | 녹음할 때 대사 원문(토큰 형태)의 sha256 |
| `recorded_spoken_sha256` | 녹음할 때 **화면에 나온 문장**(토큰을 그때 이름으로 푼 것)의 정규화 sha256 |
| `recorded_name_map` | 녹음할 때 쓰인 배역 이름 `{castID: 이름}` |
| `generator` | 만든 방식. 사람 성우면 `{performer, session, take}`, 음성 모델·영상 프롬프트면 `{provider, voiceID, model, promptSHA256, settings}` (2026-11-25 Founder: 프롬프트 처리 예정, 지금은 고려만) |
| `recorded_at` | 만든 시각(권리·출처는 C1 공통 칸) |
| `voice_status` | `current` · `stale_text` · `stale_name` · `stale_generator` · `retired` (도구가 계산, 손으로 쓰지 않음) |

「말한 문장」 정규화: NFC → 앞뒤 공백 제거 → 연속 공백 하나로 → 「 」『 』 괄호 제거(화면용 표시). 그 밖의 문장부호는 남긴다. 말줄임이나 물음표가 바뀌면 읽는 법이 바뀔 수 있어서다(결정 후보 V13).

판정(내보내기 검사 C6 또는 R1에서):

| 상태 | 조건 |
|---|---|
| `current` | 현재 원문 해시 = `recorded_source_sha256`이고 현재 말한 문장 해시 = `recorded_spoken_sha256` |
| `stale_text` | 원문 해시가 다름 → 대사가 고쳐짐. 재녹음 필요 |
| `stale_name` | 원문 해시는 같고 말한 문장 해시만 다름 → 대사 속 배역 이름이 바뀜. 재녹음 또는 이름 부분 편집 |
| `stale_generator` | 문장은 같은데 음성 모델·목소리·프롬프트가 바뀜 → 다시 만들지 사람이 고른다 |
| `retired` | 대사 줄이 묘비(C4)가 됨 |

`{player}` 토큰이 든 줄은 플레이어마다 이름이 달라 녹음할 수 없다. 검사기는 음성 대상 줄(`ctx.voiced = true`)에 `{player}`가 있으면 `VOICE_PLAYER_TOKEN` 경고를 낸다(V14).

말투 검사와 음성 판정은 서로 독립이다. 말투 프로필이 바뀌어도 음성은 낡지 않는다. 음성은 문장이 바뀔 때만 낡는다.


---

## 11½. 관계 원본 (2026-11-28)

배역마다 플레이어와의 관계와 말투 수준 시간표(첫 만남 사건, 달마다 기본 판)는 [`db/voice/relations.json`](../../../db/voice/relations.json) 한 곳에 둔다. 패킷(`sceneContext.relation`, `speechTiers` 첫째 = 기본 판), 말투 검사 문맥(`relation`, `beforeFirstMeeting`), 장면·짧은 결말 보고, 계산기 `ranges`, 원고 검토 관문, 협업 사이트가 `db/tools/voice/relations.py`로 읽는다. 호감 문턱 숫자는 이 문서 3절의 프로필 `speechTiers.rules`(전역 관계 규칙 + 유형·배역 덮어쓰기)에 그대로 있다. `python3 -m db.tools.voice relations --check`가 시드 `cast.relation`, 시드 첫 만남, 프로필 달 조건, 원고 `registers`가 관계 원본과 같은지 본다. 새 배역은 관계 원본에 먼저 한 줄을 더한다(없으면 패킷 P022).

## 12. 구현 (제작 3단계, 2026-11-26)

voice-checker 세션(Claude Opus, 규칙은 F11대로 이 세션이 정함). Python도 이 세션이 썼다.

| 무엇 | 어디 |
|---|---|
| 검사기 | `db/tools/voice/` — `korean.py`(문장 분리·어미 표), `profile.py`(상속·덮어쓰기·해시), `check.py`(한 줄·변형·배치), `scene_report.py`(장면 채우기 보고), `__main__.py`(CLI) |
| 프로필 | `db/voice/profiles/` — `voice.global.json`, `type.ENFP|INFP|ISTP.voice.json`, `player.voice.json` |
| 유형 말투 문서 | [types/ENFP.voice.md](types/ENFP.voice.md) · [INFP](types/INFP.voice.md) · [ISTP](types/ISTP.voice.md) |
| 검사 결과 | [reports/scene-fill-draft.md](reports/scene-fill-draft.md)(표) · `.json`(요약) · `.lines.jsonl`(줄마다 결과) |
| ingest 연결 | `db/tools/agentq/contracts.py` `default_voice()` → `check_variants_ingest`. `db/agent_registry.json` `voice`에 세 배역 |
| 시험 | `db/tests/test_voice_check.py` |

```bash
python3 -m db.tools.voice check --profile db/voice/profiles/type.ENFP.voice.json --input lines.jsonl
python3 -m db.tools.voice scene-report          # 보고 다시 쓰기
python3 -m db.tools.voice scene-report --check  # 최신인지 확인(종료 1이면 다시 써야 함)
```

### 12.1 설계와 다른 점 (결정 후보로 올림)

| 설계 | 구현 | 이유 |
|---|---|---|
| 위치 `tools/voice/`, `voice/profiles/` (V3) | `db/tools/voice/`, `db/voice/profiles/` | 다른 제작 도구(`yeardb`·`agentq`·`eventsys`) 옆. 등록부 경로가 저장소 상대 경로 |
| 토큰 조사 쌍 `{cast:ID\|이/가}` (V12) | 조사 하나 `{cast:ID\|이}` | 변경 관리 C2 구현(`yeardb/tokens.py`)이 조사 하나를 받아 받침으로 고른다. 대사 원고도 그 모양 |
| 문턱 「4개 경고」와 「초과」가 섞임 | 모든 문턱은 「넘으면」(`> 값`) | 한 가지 규칙. 「4개 경고」는 `warn: 3` |
| `profileSHA256` 두 정의(6.2 / 9.2) | 9.2: 상속을 푼 프로필 정규 JSON의 sha256 | R1 계약 쪽을 따름 |
| 어미 표 | `interj.polite`(「네.」「예.」 = 해요체) 추가, `frag.quote`(「 」로 끝남) | 「네.」를 중립으로 두면 반말 수준 줄의 존댓말 대답을 놓친다 |
| 코드 표 | `CHOICE_END_MARK`(warn, 선택지가 `?`·`.`로 안 끝남), `CHOICE_LENGTH_SKEW`(player.md) 추가 | player.md 3.1 규칙을 검사로 옮김 |
| 레거시 줄(`register` 없음) | 하십시오체 문장만 `HON_PLAY_UNTAGGED` 경고, 해요체는 그대로 `HON_LEVEL_MISMATCH` | 해요체까지 경고로 내리면 실제 어긋남을 숨긴다 |
| ingest 검사기 없으면 C001 | `MIYEONSI_VOICE_VALIDATOR`가 없으면 저장소 검사기 | 「형식 → 말투 → 점수」를 기본으로. `--voice-stub`과 환경 변수는 그대로 |
| 하게체 「-게, -나?」 | `-하게나·-하시게·-는가·-던가`만 | 「-ㄹ게」, 「-나?」(해체 혼잣말)와 겹쳐 오판이 많다 |

### 12.2 첫 만남 규칙 (F39)

Founder 답(검토 질문 1, 2026-11-26): 「첫 만남까지는 해요체」. 규칙 데이터로 넣었다.

- 프로필: `voice.global` `speechTiers.firstMeeting = {"tier": "polite", "until": "introduced"}`. 모든 유형이 상속한다(ENFP의 「동기 0부터 반말」 F35도 첫 만남 뒤부터).
- 검사기: ctx `beforeFirstMeeting`이 참이면 `tier_for`는 호감 단계·관계와 상관없이 해요체. 그래서 그 줄에는 반말 변형이 없어도 `VARIANT_MISSING`이 나지 않는다.
- 첫 만남 사건 찾기(`scene_report.first_meetings`): ① 시드 효과 중 그 배역의 관계 플래그 `introduced`를 켜는 사건(달력 순 첫 번째). ② 그런 효과가 없으면 그 배역이 `active`로 처음 묶인 사건(데이터 빈칸으로 보고). 장면 채우기 사건의 한 장면이면 그 설계 사건 전체(마무리까지)를 첫 만남으로 본다(`sourceIDs`의 `scenes.json#…`).
- 지금 데이터: 새얀·루아는 3/8 `p3.saeyan.meet`가 `introduced`를 켠다. 나츠는 `introduced` 효과가 시드에 없어 첫 등장 사건 3월 개강총회 날(마무리 `p3.common.m03.end`까지)로 본다.

### 12.3 Founder 검토 2~5번 (F35, F40)

| 질문 | 답 | 넣은 곳 |
|---|---|---|
| 새얀 동기 반말 0부터 | 허용(F35) | ENFP `speechTiers.rules.peer.casual.minStage = 0` (첫 만남 뒤, F39) |
| 나츠 「ㅇㅋ」 | 문자·단체방 화면에서만 허용 | 장면 데이터 `scenes.json` `dialogueChannel`(`spoken`·`message`, 검사 S001) → ctx `channel`. ISTP 프로필 `forbiddenExceptions = [{code: FORBID_SLANG, channels: [message], pattern: ㅇㅋ\|ㅇㅇ\|ㄱㄱ}]`. 말에서는 계속 실패 |
| 새얀 느낌표 줄 비율 | 상한 40% → 50% | ENFP `punctuation.exclaim.batchLineShareMax` |
| 세 유형 수치 | 그대로 채택 | 세 프로필 0.2.0 `status: approved`. `basis`의 draft는 근거 출처(조사 자료 없음) 표시로 남음 |

`forbiddenExceptions`는 그 화면(ctx `channel`)에서 그 코드의 **그 모양만** 푼다. 공통 금지 목록 자체는 그대로 합쳐진다(3.2).

### 12.4 루아 = 선배 (F41)

시드 `cast.relation`: `cast.01` peer(새얀, F35), `cast.04` senior(루아, F41), `cast.08` 비움(나츠, 미정 → 보고는 동기로 봄). agentq 묶음(`packet.relation`)과 말투 보고가 이 칸을 읽는다. `year.json`에는 아직 나가지 않는다: 런타임 말투 수준 규칙은 관계가 아니라 `casts[].speechTiers`(세이브 구조 칸)를 읽는데, 그것도 아직 내보내지 않는다(판 5 내보내기 단계). 그래서 이번 변경은 세이브·게임에 영향이 없다. 세이브 계약상 `casts[].relation`은 문장 칸(TEXT)이라 나중에 내보내도 구조 지문은 바뀌지 않는다.

### 12.5 루아 5월부터 반말 (F42 수정) · 배역 덮어쓰기 층 · 단계 근거와 콘텐츠 할 일 (F43)

Founder: 루아(선배)는 2024-05부터 반말 가능. 배역 덮어쓰기 층(V10, 3.4의 순서 「공통 → 유형 → **배역** → 단계 → 감정」)으로 넣되 **달만** 옮긴다: `db/voice/profiles/cast.cast.04.voice.json`(`voice.cast.cast.04` 0.2.0, `extends: voice.type.INFP`)에 `speechTiers.rules.senior.casual.minMonth = 2024-05`만 적고, 호감 조건은 선배 기본(40)을 상속한다. 검사를 통과시키려고 히로인별 숫자를 두지 않는다(F43). 다른 INFP 선배에는 적용되지 않는다. 프로필 파일 이름: `voice.type.X` → `type.X.voice.json`, `voice.cast.C` → `cast.C.voice.json`. 보고와 agentq 등록부(`cast.04`)가 배역 프로필이 있으면 그것을 쓴다.

**단계 근거(F43).** 보고는 줄마다 닿는 호감 단계를 계산기 단계 범위(`db.tools.eventsys.ranges.rows()`, 실행 안에서 계산. git 밖 `build/` 파일은 읽지 않아 새 사본에서도 따로 할 일이 없다)에서 얻는다(formulas 5.2½, 키 = 설계 사건 · 장면 · 배역, `build/eventsys/stage_ranges.jsonl`과 같은 줄). 범위 줄이 없는 장면(마무리)만 달별 표를 쓰고 결과에 `stageSource: 어림`을 단다. 보고 JSON에 범위 입력 해시(`stageRangesInputHash`)를 적어, 범위 입력이 바뀌면 `--check`가 낡은 보고로 잡는다.

**콘텐츠 할 일(F43).** `VARIANT_MISSING`·`VARIANT_EXTRA`는 말투 수준 판이 아직 안 쓰였다는 뜻이라 도구 실패가 아니다. 보고는 이를 `contentTodo`로 따로 모으고 「콘텐츠 할 일: 판 필요」 표(줄 ID, 필요한 판, 단계, 단계 근거)에 싣는다. 말투 판정(`verdict`)은 나머지 사유 코드로만 정한다(원래 판정은 `checkerVerdict`). `scene-report --check`는 보고가 낡았거나 진짜 말투 실패가 있을 때만 실패한다. 검사기 함수(`check_variants`)의 심각도는 그대로다(ingest에서는 판이 빠진 에이전트 출력을 계속 막는다).

### 12.6 하지 않은 것

- `REF_RELATION_MISMATCH`(동기를 「선배」로 등): 배역 관계(`cast.relation`)가 비어 있어 검사하지 않는다. V4 결정 뒤.
- `FORBID_SEXUAL`·`FORBID_REAL_PERSON`: 목록이 없다(Steam 등급·실존 인물 목록 결정 뒤).
- 플레이어 이름 사건당 횟수(`playerName.maxPerEvent`), 「어디부터」 같은 자리 판단: 값만 두고 검사 안 함.
- 서술·나인기 말투: 프로필이 없다(보고서에서 세기만).
