# 성격 연구

## 한눈에

> **극이란:** MBTI는 네 축(E/I, S/N, T/F, J/P)으로 이뤄지고, 각 축은 서로 반대인 두 글자를 가진다. 그 한쪽 글자 하나가 **극**이다(E, I, S, N, T, F, J, P 모두 8개). 선택지 하나가 호소하는 극 하나를 **극 태그**라 한다. 히로인 MBTI에 그 글자가 있으면 "맞음"(+5), 반대 글자가 있으면 "반대"(−5)다. 예: "여럿이 축제에 가자"는 E 극 태그. ENFP 히로인에게는 맞음, INFP 히로인에게는 반대.

히로인의 성격은 배역 MBTI의 유형 문서 하나에서 나온다(F14). 유형 문서는 "이 선택에 이 유형이 어떤 감정으로 반응하나"와 "이 유형에게만 예상 밖인 함정 값"을 정한다. 그 표가 그대로 에이전트 입력과 검사 기준이 된다. 게임 코드·`year.json`·세이브는 바꾸지 않는 설계 PR이다.

```mermaid
flowchart LR
  W[웹 조사 원자료<br/>나무위키 17개 문서<br/>git 밖 보관] --> C[02 유형 기준표<br/>4축·인지기능·교차 주의]
  C --> T[유형 문서 16개<br/>판 version]
  T --> R1[유형 반응표<br/>type_reaction_tags.json]
  T --> R2[함정 표<br/>type_traps.json]
  ST[상황 태그 등록부<br/>상황 태그 21 · 하는 일 63] --> R2
  R1 --> AG[히로인 에이전트<br/>제작 때만]
  R2 --> RULE[점수 규칙]
  R1 --> CHK[검사기<br/>꼬리표 ↔ 점수]
  T -.판이 바뀌면.-> OLD[승인된 반응을<br/>오래됨으로 표시]
```

## 판단 틀

기획서 15쪽의 E/I 예시(호수 산책 +5 / 도서관 −5 / "잘 가" 0)를 4축 전체로 넓혔다. 선택지 하나에 극 태그 하나. 히로인 MBTI에 그 글자가 있으면 +5, 반대 글자면 −5, 유지 선택은 0이다. 극의 뜻은 Big Five 하위 특성으로 정의하고, 인지기능은 반응의 결을 고르는 메모로만 쓴다.

| 틀 | 쓰는 곳 | 점수에 쓰나 |
|---|---|---|
| MBTI 4축 극 태그 | 선택지 태그 | 예 (03 규칙) |
| Big Five 하위 특성 | 극의 뜻 정의, 작가 판단 | 아니오 |
| 인지기능 (주·부·3차·열등) | 반응의 결 | 아니오 |
| 사회인격학 (유형 관계) | 장면 아이디어 (원자료 스스로 검증 안 됨이라 적음) | 아니오 |

MBTI는 배역의 성격 설정값으로만 쓴다. 과학적 진단처럼 표현하지 않는다(01 문서 4절).

## 유형 문서

16개 문서가 같은 절 구성(0~11)을 따른다. 근거는 웹 조사의 줄 번호이고 원문은 옮기지 않는다. 7절 규칙 대응표에서 기계 표를 만든다.

```mermaid
flowchart TB
  D[유형 문서 MBTI.md] --> S2[2 성격: 4축·인지기능·Big Five]
  D --> S3[3 연애: 다가가기·애정 표현·질투·갈등·화해]
  D --> S4[4 극적 장면: 고백·거절·위기·스트레스]
  D --> S6[6 교차 주의: 글자와 반대로 반응하는 상황]
  D --> S7[7 규칙 대응표]
  S7 --> A[7.1~7.3 반응 종류별 꼬리표] --> RT[type_reaction_tags.json]
  S7 --> B[7.5 함정 표] --> TT[type_traps.json]
  D --> S9[9 기획서 배경 속 예시 장면]
  D --> S10[10 조사된 말투 정보<br/>없으면 조사 자료 없음]
```

| 문서 | 판 | 함정 |
|---|---|---|
| ENFP (견본) | 10 | 2 |
| ENFJ · ESTJ · INFP · INTP · ISFP · ISTJ · ISTP | 각 문서 머리말 | 2 |
| ENTJ · ENTP · ESFJ · ESTP · INTJ · ISFJ | 각 문서 머리말 | 1 |
| INFJ · ESFP | 각 문서 머리말 | 0 (원자료 근거 없음) |

## 감정

감정은 오래 남는 상태가 아니라 반응 한 줄의 꼬리표다(F15·F16). 꼬리표가 붙으면 같은 사건 안에서 켜지고, 그 히로인의 뒤 선택 점수를 한 칸 옮긴다(E1). 대사는 바뀌지 않고 표정과 한마디만 바뀐다. 사건이 끝나면 결론으로만 이어진다.

```mermaid
flowchart TB
  CH[고른 선택지] --> KIND{반응 종류}
  KIND -->|극 맞음| F1[예: 설렘]
  KIND -->|극 반대| F2[예: 서운함]
  KIND -->|관계 품질 −5| F3[삐짐 또는 화남<br/>점수 규칙은 삐짐]
  KIND -->|관계 품질 +5| F4[예: 감동]
  KIND -->|다른 히로인을 편듦<br/>호감 40 이상| F5[질투]
  F1 & F2 & F3 & F4 & F5 --> OK{허용 점수와 맞나}
  OK -->|맞음| ON[켜진 감정<br/>당황·화남은 표시만]
  ON --> NEXT[같은 사건 안 뒤 선택을 한 칸 옮김<br/>서운함은 다음 1번만]
  ON --> FACE[표정과 한마디]
  NEXT --> END[사건 끝 결론<br/>좋음·보통·나쁨 + 끝 감정]
  END --> OPEN[다음 사건 열림·등장·이탈]
```

| 꼬리표 | 붙는 반응 | 허용 점수 | 켜진 동안 같은 사건 안 뒤 선택 |
|---|---|---|---|
| 삐짐 `sulk` | 관계 품질 −5 (무시·통제·거짓·약속 어김) | −5 | +5 → 0 (사과로 풀림) |
| 질투 `jealousy` | 다른 히로인을 편든 선택을 봄 (호감 40 이상) | 0 | 0 → −5 (따로 챙기면 풀림) |
| 서운함 `hurt` | 바라는 극과 반대인 선택 | −5 | +5 → 0, 다음 1번만 (F17) |
| 실망 `disappointment` | 기대 큰 장면의 유지 선택 | 0 | +5 → 0 |
| 경계심 `wariness` | 시작 호감 0인 플레이어와 첫 비트 | 모두 | 없음 |
| 설렘 `flutter` | 바라는 극에 맞는 선택 | +5 | −5 → 0 |
| 감동 `moved` | 관계 품질 +5, 달래기, 위기에서 택함 | +5 | −5 → 0 |
| 당황 `flustered` | 예상 못 한 칭찬·들킴·돌발 (표시 전용, F20) | 모두 | 없음 |
| 화남 `anger` | 선을 넘은 무례·강요에 맞섬 (표시 전용, F20) | −5 | 점수 규칙은 삐짐과 같음 |

## 함정

함정은 교차 주의 상황의 관계 품질 선택지에서, 그 유형에게 예상과 반대로 나오도록 미리 정한 값이다(F23). 계산으로 극 결과를 뒤집지 않는다.

```mermaid
flowchart LR
  B[함정 비트<br/>상황 태그 하나] --> O1[선택지 1·2·3<br/>관계 품질 + 하는 일 intent]
  O1 --> L{상황 태그 × 하는 일 × 히로인 MBTI<br/>함정 표에 행이 있나}
  L -->|있음| V[미리 정한 값 −5·0·+5]
  L -->|없음| DF[작가 기본값]
  V & DF --> WIN{등장 히로인마다<br/>+5 선택지가 하나 이상인가}
  WIN -->|예| OK[통과]
  WIN -->|아니오| FAIL[내보내기 검사 실패]
```

예 — ENFP, 상황 태그 `after_crowd_peak`(사람 많은 일정을 막 끝낸 직후):

| 선택지 (하는 일) | 작가 기본값 | ENFP 값 | 꼬리표 |
|---|---|---|---|
| 1 무리 속으로 데려간다 `join_crowd` | +5 | −5 | 서운함 |
| 2 조용한 곳에서 곁에 있어 준다 `quiet_company` | 0 | +5 | 감동 |
| 3 수고했다고 하고 각자 쉰다 `part_now` | 0 | 0 | 없음 |

- 함정 전날 밤 나인기가 한 줄로 귀띔하고(기획서 5·6쪽), 한 번 걸리면 카사노바의 눈 수첩에 남는다(T3).
- 상한: 비트당 1, 사건·히로인당 1, 10월 전 히로인당 2, 유형당 상황 태그 0~4개(T2·T6).
- 고정관념(ⓢ) 줄만 근거인 함정 5개는 「근거 약함」으로 표시했다.

## 이번에 바뀐 점

- 처음 장이다.
- 멤버 프로필 기반 페르소나는 F14로 지웠다. 유형 문서만 근거다.
- 감정은 반응 한 줄의 꼬리표(F15·F16), 서운함은 다음 1번(F17), 당황·화남은 표시 전용(F20).
- 함정은 맞바꿈이 아니라 관계 품질 선택지의 미리 정한 값(F23).
- 단계 비트 하나만 호감 단계별 문장, 결론 값은 좋음·보통·나쁨(F21).

## 검토할 것

- 04 1.4 해석: 꼬리표가 붙은 감정이 같은 사건 끝까지 켜져 뒤 선택을 한 칸 옮긴다. event-system 설계와 같은가?
- 고정관념(ⓢ) 근거만 있는 함정 5개(ENFJ 2, ESTJ `rest_day`, ESFJ `group_changes_mind`, ISFP `defining_relationship`)를 「근거 약함」으로 둔 채 쓸까?
- 프로토타입에서 감정 9개를 다 쓸까, 삐짐·질투·설렘부터 쓸까(E2)?
- 유형 문서 7.12의 "결론 → 다음 사건" 연결은 대부분 「추론」이다. 사다리·화해 사건 설계(PR 3)에서 확정한다.

## 문서

- [성격 연구 입구](docs/research/mbti/README.md)
- [01 판단 틀](docs/research/mbti/01-framework.md) · [02 유형 기준표](docs/research/mbti/02-type-criteria.md) · [03 극 태그 규칙](docs/research/mbti/03-reaction-rule-design.md) · [04 감정과 함정](docs/research/mbti/04-emotions-and-traps.md)
- [유형 문서 틀](docs/research/mbti/types/README.md) · [유형 문서 예: ENFP](docs/research/mbti/types/ENFP.md)
- [상황 태그 등록부](docs/research/mbti/registry/situation-tags.md) · [situation_tags.json](docs/research/mbti/registry/situation_tags.json) · [type_traps.json](docs/research/mbti/registry/type_traps.json) · [type_reaction_tags.json](docs/research/mbti/registry/type_reaction_tags.json)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md) · [요구사항](docs/specs/REQUIREMENTS.md) · [아키텍처](docs/ARCHITECTURE.md)
- 위키: [감정 꼬리표](docs/wiki/rules/emotion-tag.md) · [함정](docs/wiki/rules/trap.md) · [유형 문서](docs/wiki/terms/type-document.md) · [상황 태그](docs/wiki/data/situation-tag.md) · [유형 반응표](docs/wiki/data/type-reaction-tag.md)
