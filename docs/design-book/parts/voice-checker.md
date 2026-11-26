# 말투 검사기

## 한눈에

PR 4에서 설계한 말투 검사기를 제작 도구로 만들었다. 히로인 대사 한 줄이 **그 배역 MBTI의 말투 프로필**(해요체·반말, 어미, 문장부호, 길이, 호칭, 금지 표현, 호감 단계, 애교 꾸밈)에 맞는지 규칙으로 판정해 통과·경고·실패와 사유 코드를 낸다. 게임에는 들어가지 않는다. 프로토타입 세 유형(새얀 ENFP · 루아 INFP · 나츠 ISTP)과 공통·플레이어 프로필을 쓰고, 장면 채우기 초안 대사에 돌렸다. **대사는 고치지 않았다.**

기준: 브랜치 `claude/voice-checker-041541`, main `e2de51a`. 규칙은 이 세션(Claude)이 정했다(F11). 근거: 유형 문서 3개(F14), 말투 README, player.md.

```mermaid
flowchart LR
  subgraph SRC["근거 (F14)"]
    T1["ENFP.md"]
    T2["INFP.md"]
    T3["ISTP.md"]
  end
  T1 --> V1["ENFP 말투 문서<br/>[조사] · [초안]"]
  T2 --> V2["INFP 말투 문서"]
  T3 --> V3["ISTP 말투 문서"]
  V1 --> P["프로필 JSON<br/>db/voice/profiles/"]
  V2 --> P
  V3 --> P
  G["공통 voice.global<br/>+ 플레이어 player"] --> P
  P --> CK["검사기<br/>db/tools/voice"]
  SEED["시드 대사<br/>event_line · choice_option"] --> CK
  CK --> REP["보고<br/>reports/scene-fill-draft"]
  CK --> ING["ingest<br/>형식 → 말투 → 점수"]
```

## 한 줄 검사 순서

```mermaid
flowchart TB
  A["0 입력: NFC · 빈 줄 · MBTI 일치 · ctx"] --> B["0b 이름 토큰<br/>{cast:…|조사} → 대역 명사"]
  B --> C["1 「 」 인용 가리기"]
  C --> D["2 문장 나누기"]
  D --> E["3 종결어미 표<br/>endingID → 높임"]
  E --> S{"호감 단계마다<br/>(닿는 단계 목록)"}
  S --> F["프로필 덮어쓰기<br/>공통 → 유형 → 단계 → 감정"]
  F --> H["4 높임: 말투 수준(해요체/반말)과 비교"]
  H --> I["5 부호 · 이모티콘"]
  I --> J["6 길이"]
  J --> K["7 호칭 · 자기 지칭 · 친밀 표현 · 애교 꾸밈"]
  K --> L["8 금지 표현 · 문어체"]
  L --> V["단계별 판정 → 가장 나쁜 것"]
```

| 판정 | 뜻 | ingest에서 |
|---|---|---|
| 통과 | 규칙 위반 없음(그 히로인다움의 보증은 아님) | 사람 검토 |
| 경고 | 드물게만 허용하는 모양 | 사람 검토 + 표시 |
| 실패 | 프로필이 막은 모양 | 승인 불가, 다시 쓰기 |

## 말투 수준과 변형

첫 만남 사건(그 히로인의 `introduced`를 켜는 사건)이 끝날 때까지는 해요체만(F39). 그 뒤 말투 수준은 관계·달·호감 단계로 정해진다. 같은 줄이 두 수준 모두에서 보이면 해요체·반말 변형이 둘 다 있어야 한다.

```mermaid
flowchart LR
  MEET{"첫 만남 사건이 끝났나<br/>(introduced, F39)"} -->|"아니오"| POL["해요체만<br/>변형 1개"]
  MEET -->|"예"| R["관계 · 달 · 닿는 호감 단계"]
  R --> TIER{"단계마다 말투 수준"}
  TIER -->|"모두 반말"| ONE["변형 1개 (반말)"]
  TIER -->|"해요체와 반말 섞임"| TWO["변형 2개 필요<br/>없으면 VARIANT_MISSING"]
  TWO --> CMP["두 변형: 어미만 다르고<br/>내용은 같아야(CONTENT_DRIFT)"]
```

| 유형 (배역) | 동기 반말 시작 | 느낌표 줄당 경고/실패 | 문장 글자 경고/실패 | 애교 꾸밈 | 근거 |
|---|---|---|---|---|---|
| ENFP (새얀) | 첫 만남 뒤 호감 0부터 (F35) | 2 / 3 | 41 / 56 | 네 종류 | 말을 거는 데 두려움 없음, 리액션 좋음 [조사→초안] |
| INFP (루아) | 호감 20 | 1 / 2 | 46 / 61 | 응답어 · 문자 이모티콘 | 사려 깊게, 돌려 말함 [조사→초안] |
| ISTP (나츠) | 호감 20 | 1 / 2 | 26 / 41 | 응답어 | 말이 적다, 짧게 답한다 [조사]. 문자 화면에서만 「ㅇㅋ·ㅇㅇ·ㄱㄱ」 |

세 유형의 수치는 Founder가 그대로 채택했다(F40). (숫자는 「이만큼부터」. 프로필에는 「넘으면」 문턱으로 적혀 있다: 느낌표 `warn: 1` = 2개부터 경고.)

## 장면 채우기 대사 결과

단계 근거: 계산기 단계 범위(`db.tools.eventsys.ranges.rows()`, 실행 안에서 계산. git 밖 `build/` 파일은 읽지 않아 새 사본에서도 따로 할 일이 없다). 범위 줄이 없는 장면만 달별 표이고 그 결과는 「어림」으로 표시한다(F43). 단계 범위 PR(#33) 뒤 히로인 193줄 모두 계산 범위다([단계 범위 장](docs/design-book/parts/stage-ranges.md)).

가정: 상대는 플레이어. 관계는 시드 `cast.relation`(새얀 동기, 루아 선배 F41, 나츠 비어 있어 동기로 봄). 닿는 단계는 달별 표 3월 0~80 · 5월 20~ · 7월 40~ · 10월 60~(「어림」). 첫 만남: 새얀·루아 3/8 `p3.saeyan.meet`(`introduced` 효과), 나츠 3/29 개강총회 날(시드에 `introduced` 효과가 없어 첫 등장 사건으로 봄). 서술 98줄·나인기 46줄은 프로필이 없어 검사하지 않았다.

| 누구 | 줄 | 통과 | 경고 | 실패 |
|---|---:|---:|---:|---:|
| 새얀 (ENFP) | 91 | 85 | 6 | 0 |
| 루아 (INFP) | 77 | 76 | 1 | 0 |
| 나츠 (ISTP) | 25 | 25 | 0 | 0 |
| 플레이어 대사 | 13 | 13 | 0 | 0 |
| 선택지 글 | 66 | 63 | 3 | 0 |

```mermaid
flowchart LR
  T["콘텐츠 할 일 20줄 (실패 아님, F43)"] --> M["5월 루아: 호감 20 단계용 해요체 판 없음<br/>선배 반말 5월부터 · 호감 40 이상(F42)<br/>단계 근거 「어림」"]
  OK3["3월 루아 18줄 통과<br/>선배라 3월은 해요체(F41)"]
  OK["나츠 3월 8줄 통과<br/>첫 만남 사건 = 해요체만(F39)"]
  OK2["나츠 10월 b5 단체방 「ㅇㅋ」 통과<br/>문자 화면만 허용(F40)"]
  W["경고 판정 10줄"] --> E["새얀 느낌표 2개 5줄"]
  W --> N["새얀 문장 4개 1줄"]
  W --> L["루아 3월 문장 4개 1줄"]
  W --> C["선택지 두 문장 3개"]
```

- 루아는 선배다(F41). 배역 덮어쓰기 `cast.cast.04.voice.json`은 **달만** 옮긴다: 선배 반말 2024-05부터(F42 수정), 호감 조건은 선배 기본 40을 상속한다. 숫자를 검사 통과용으로 따로 두지 않는다(F43).
- **진짜 말투 실패 0.** 5월 루아 반말 20줄은 호감 20 단계에서 해요체 판이 없어 「콘텐츠 할 일: 판 필요」로 따로 센다(F43). 5월 20 단계는 달별 표의 「어림」(등장 하한 20)이라, 계산기 단계 범위 파일이 생기면 할 일이 줄거나 없어질 수 있다.
- 나츠는 3/29가 첫 만남이라 F39로 해요체만 닿아 통과한다. 다만 시드에 나츠의 `introduced` 효과가 없다(게임이 나츠를 「만남」으로 기록하지 않음) — 데이터 빈칸.
- 배치 경고: 루아·나츠 해요체 어미 비율 높음(3월 줄 때문). 새얀 느낌표 줄 46%는 상한을 50%로 올려 통과(F40).
- 기계적으로 고칠 토큰·조사 오류는 0건이라 이 PR에서 고친 줄은 없다.
- 전체 목록: [검사 결과](docs/design/voice/reports/scene-fill-draft.md).

## ingest 연결

```mermaid
flowchart LR
  OUT["에이전트 반응 JSON"] --> FMT["형식 검사 F001~F020"]
  FMT --> VO["말투: check_variants_ingest<br/>(환경 변수 없으면 저장소 검사기)"]
  VO --> SC["점수 규칙"]
  SC --> Q["대기열 candidate<br/>voice_status · voice_findings_json"]
  REG["agent_registry.json voice<br/>cast.01 · 04 · 08 → 프로필"] --> VO
```

환경 변수 `MIYEONSI_VOICE_VALIDATOR`와 `--voice-stub`은 그대로 쓸 수 있다. 페르소나 등록은 아직 비어 있어 실제 에이전트 묶음은 아직 못 만든다(P007).

## 이번에 바뀐 점

- 새로: `db/tools/voice/`(검사기·CLI·보고), `db/voice/profiles/` 5개, 유형 말투 문서 3개, 검사 보고, 시험 `test_voice_check`(25건).
- ingest: 검사기 지정이 없으면 저장소 검사기를 씀. 등록부 `voice`에 세 배역.
- 설계와 다른 점 9가지는 [README 12.1](docs/design/voice/README.md)(위치, 조사 하나 토큰, 「넘으면」 문턱, 「네.」 = 해요체 등).
- 게임 코드·시드·세이브·DB 표: 바뀌지 않음.
- (6차, F42 수정·F43) 배역 덮어쓰기는 달만(`minMonth`), 호감 조건은 상속. 단계 범위 파일 읽기 + 없으면 「어림」. `VARIANT_MISSING`·`VARIANT_EXTRA`는 「콘텐츠 할 일: 판 필요」로 분리, `scene-report --check`는 진짜 말투 실패와 낡은 보고에만 실패. 검사 실행은 Codex `gpt-6-luna` medium(Founder 규칙).
- (5차, F42) 배역 덮어쓰기 층 `cast.cast.04.voice.json`: 루아 선배 반말 5월부터(호감 40 이상 그대로). 실패 줄 수는 20 그대로이나 실패 단계가 5월 전체 → 호감 20 하나로 줄었다.
- (4차, F41) 루아 = 선배: 시드 `cast.relation`(cast.01 peer, cast.04 senior, cast.08 비움). 보고는 시드 관계를 읽는다(비면 동기). `year.json`·세이브 영향 없음.
- (3차, F40) 나츠 문자 화면 줄임말: 장면 데이터 `dialogueChannel`(10월 b5 = `message`) + ISTP 프로필 `forbiddenExceptions`. ENFP 느낌표 줄 비율 상한 40% → 50%. 세 유형 프로필 0.2.0 `approved`. 나츠 실패 1 → 0.
- (2차, F39) 첫 만남까지 해요체: 공통 프로필 `speechTiers.firstMeeting`, ctx `beforeFirstMeeting`, 보고가 시드에서 첫 만남 사건을 찾음. 나츠 실패 9 → 1.

## 검토할 것

1. 루아 5월 20줄의 호감 20 단계용 해요체 판(콘텐츠 할 일). 단계 범위 파일이 나온 뒤 다시 보고, 남으면 대사 단계에서 쓴다.
2~5는 Founder가 모두 허용했다(F35·F40): 새얀 동기 반말 0부터, 나츠 문자 화면 줄임말, 새얀 느낌표 상한 50%, 세 유형 수치 그대로.

## 문서

- [말투 README 12절](docs/design/voice/README.md)
- [ENFP 말투](docs/design/voice/types/ENFP.voice.md) · [INFP 말투](docs/design/voice/types/INFP.voice.md) · [ISTP 말투](docs/design/voice/types/ISTP.voice.md)
- [검사 결과](docs/design/voice/reports/scene-fill-draft.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md) · [요구사항](docs/specs/REQUIREMENTS.md) · [아키텍처](docs/ARCHITECTURE.md)
- [위키: 말투 검사](docs/wiki/rules/voice-check.md)
- [말투 설계 장](docs/design-book/parts/voice.md)
