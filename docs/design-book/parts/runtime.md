# 런타임·세이브

## 한눈에

패치로 대사·이름·그림이 바뀌어도 세이브는 그대로 열린다. 게임 처리기가 한 선택을 한 묶음으로 확정하면서 사건 흐름(등장·결론·이탈·점검)과 말투 수준까지 계산한다. 판 5 콘텐츠(구조 파일 + 글 표)도 읽을 수 있다(전환은 제작 DB 내보내기 뒤). 승인된 결정: RC1~RC23(Founder 2026-11-25).

```mermaid
flowchart LR
  CONT["콘텐츠 파일<br/>지금: year.json + 묶음<br/>판 5: story.json + text.ko.json"] --> COMP["읽기 · 검사 · 지문"]
  COMP --> CAT[("카탈로그<br/>구조 지문 · 문장 지문")]
  UI["화면"] -->|"명령(선택지 ID)"| EXE["처리기<br/>한 선택 = 한 묶음"]
  CAT --> EXE
  EXE --> RS[("회차 상태")]
  RS --> SAVE["세이브<br/>+ JSON 사본"]
  SAVE --> PREP["불러오기 준비<br/>변환 · 이전 · 검증"]
  PREP --> UI
  RS --> PRES["표시<br/>이름 토큰 · 말투 · 표정 값"] --> UI
```

## 한 선택 처리 순서

모두 사본 위에서 계산하고, 하나라도 어긋나면 전체를 거절한다. 같은 명령을 다시 보내면 보상이 두 번 들어가지 않는다.

```mermaid
sequenceDiagram
  participant UI as 화면
  participant EX as 처리기
  participant C as 사본 상태
  UI->>EX: 명령 (선택지 ID + 명령 토큰)
  EX->>EX: 같은 토큰이면 AlreadyApplied
  EX->>C: 지금 상태를 복사
  EX->>C: 효과 적용 (조건은 선택 직전 상태로 판단)
  EX->>C: 말로 반응할 히로인 최대 2명 + 직전 호감·말투 기록
  EX->>C: 대화 기록 · 다음 자리
  opt 사건이 끝나는 명령
    EX->>C: 결론 → 이탈·점검 → 완료 효과 → 사건별 기록 마감
    EX->>C: 이별 사건 → 10월 경계 또는 모두 떠나면 조기 종료
  end
  EX->>C: 말투 수준 오름 (내려가지 않음)
  EX->>EX: 전체 검사 통과해야 확정
  EX-->>UI: 새 상태
```

## 세이브 지문(구조·문장)

콘텐츠의 모든 칸은 구조(S)·표시(T)·설명(D) 중 하나로 분류된다(`FIELD_CLASSES`). 세이브는 구조 지문만 비교한다. 분류 안 된 새 칸이 생기면 게임 컴파일이 실패한다.

```mermaid
flowchart LR
  CONTENT[콘텐츠 칸 전부] --> CLS{필드 분류}
  CLS -->|S 구조: ID·연결·조건·효과·규칙·배역 MBTI| SF[구조 지문<br/>세이브가 비교]
  CLS -->|T 표시: 대사·이름·그림·순서| TF[문장 지문<br/>적기만 함]
  CLS -->|D 설명: 집필 메모·라벨| NONE[지문에 없음]
  SAVE[(세이브 JSON 사본)] --> PREP{불러오기 준비}
  SF --> PREP
  PREP -->|구조 지문 같음| OK[그대로 연다]
  PREP -->|옛 ID가 모두 남음| AUTO[자동으로 옮김]
  PREP -->|검토된 대응표 있음| MAP[대응표로 옮김]
  PREP -->|자리가 사라짐| GONE{그 사건에서<br/>이미 골랐나}
  GONE -->|아니오| REW[사건 첫 줄부터]
  GONE -->|예| SAFE[같은 회차 안전 지점 세이브 권유]
  PREP -->|길 없음| KEEP[원본 보존 · 이유 안내]
  AUTO --> BAK[원본은 숨은 칸에 복사]
  MAP --> BAK
  OK --> RES[진행 루프 다시 시작<br/>효과 재실행 없음]
  BAK --> RES
  REW --> RES
```

| 바뀐 것 | 세이브 |
|---|---|
| 대사·이름·그림·멤버·버전 숫자 | 그대로 연다 |
| 대사 줄·비트·선택지·사건 추가 | 자동으로 옮긴다 |
| 이름 바꿈·지움 | 검토된 대응표가 있어야 옮긴다 |
| 점수·문턱 규칙 | 검토된 항목이 있어야 옮긴다(받은 점수는 그대로, 앞으로만 새 규칙) |
| 출시한 구조에서 지금 구조로 가는 길이 없음 | 빌드 검사 실패(출시 관문) |

구현 중 발견: Ren'Py는 바뀐 스크립트에서 옛 체크포인트로 조용히 되돌아간다. 그래서 세이브 안 JSON 사본을 불러오기 기준으로 삼는다.

## 사건 흐름 상태

히로인 한 명이 사건과 점검을 지나며 바뀌는 상태. 결론은 그 사건에서 받은 점수 합(호감이 0·100에 막혀도 셈)이다.

```mermaid
flowchart TD
  NOT[미등장] -->|사건 도입에서 뽑힘<br/>순위 · 최대 5명| PRE[등장]
  PRE --> CON{사건 끝 결론<br/>받은 점수 합}
  CON -->|+5 이상| GOOD[좋음 · 흔들림 풀림]
  CON -->|그 사이| SAME[보통]
  CON -->|−5 이하| BAD{직전 결론도 나쁨?}
  BAD -->|아니오| WAV[흔들림 표시]
  BAD -->|예| DROP[이탈 → 이별 사건]
  PRE -->|20을 찍은 뒤 0| DROP
  GOOD --> CHK{5월·7월 점검}
  SAME --> CHK
  WAV --> CHK
  CHK -->|문턱 미만| CUT[탈락]
  CHK -->|7월 60 이상| CTD[유력]
  CHK --> BND{10월 경계<br/>호감 80 이상 · 이탈·탈락 아님}
  CTD --> BND
  BND -->|고백 후보 중 선택| ROUTE[루트]
  BND -->|다른 히로인이 루트| FRIEND[친구로 남음<br/>루트 뒤 등장 최대 3명]
  DROP --> ALL{모두 이탈·탈락?}
  CUT --> ALL
  ALL -->|예| EARLY[공통 조기 종료]
```

사건마다 히로인별로 시작 호감·점수 합·끝 호감·결론이 세이브에 남는다(사건별 기록).

## 말투 수준·말할 사람·표정

| 규칙 | 내용 | 결정 |
|---|---|---|
| 말투 수준 | 해요체 → 반말 → 애교. 한 번 오르면 내려가지 않아서 회차 상태에 기록한다. 선배 40 + 7월, 동기 20(만난 뒤), 조교 60 + 7월, 애교 80 | F20, RC16 |
| 말투 변형 | 대사 변형은 해요체·반말 두 가지. 애교 수준에서는 반말 문장을 보인다(애교 꾸밈은 반말 문장 안에) | F22 |
| 수업 장면 | 조교는 수업 장면에서 언제나 해요체 | RC17 |
| 대화 기록 | 그때 본 말투, 고친 문장 | RC6·RC18 |
| 말할 사람 | 한 선택에 말로 반응하는 히로인 최대 2명: 받은 점수 크기 순, 같으면 등장 순위, 모두 0이어도 2명, 반응 대사 없는 히로인은 자리를 차지하지 않음 | EV35, RC13~RC15 |
| 표정 | 단계가 오르면 반응 대사 동안 직전 단계, 다음 대사부터 새 단계. 100은 80 얼굴. 지금은 값만 계산하고 그림은 그림 파이프라인 뒤 | EV36 |
| 결론 표기 | 좋음·보통·나쁨(「실망」은 감정 이름으로만) | F21 T-G |
| 이름 토큰 | `{cast:cast.01\|은}`, `{player\|을}`. 문법은 제작 DB와 같다 | C2, 용어 사전 |

## 판 5 읽기

게임 데이터를 구조 파일과 글 표 두 개로 나눈다. 만드는 곳은 제작 DB 내보내기 하나다. 지금 게임은 옛 형식을 읽고, 「같은 결과 시험」을 통과하면 바꾼다.

```mermaid
flowchart LR
  SEED[(시드 · 정본)] --> EXP[제작 DB 내보내기<br/>PR 5]
  EXP --> STORY[story.json<br/>구조만 · 대사 없음<br/>사건 = 펼친 노드 그래프]
  EXP --> TEXT[text.ko.json<br/>열쇠 → 기준 문장<br/>+ 해요체·반말 변형]
  EXP -.개발판만.-> NOTES[story.notes.json<br/>집필 메모 · 게임은 안 읽음]
  STORY --> LOADER[content_loader<br/>빠진 열쇠·안 쓴 열쇠 검사]
  TEXT --> LOADER
  LOADER --> CAT[(카탈로그)]
  OLD[지금 형식<br/>year.json + 묶음] --> CAT4[(지금 카탈로그)]
  CAT --> GATE{같은 결과 시험<br/>노드·ID·규칙·플레이 경로}
  CAT4 --> GATE
  GATE -->|같음| SWITCH[게임이 판 5를 읽게 전환<br/>세이브는 자동으로 옮김]
```

## 이번에 바뀐 점

- 첫 판. 세이브 지문(R5), 이전(C9), 옛 세이브 시험(C10), 조건 붙은 효과(M2), 이름 토큰(C2), 사건 흐름(F16), 말할 사람·표정(EV35·EV36), 말투 수준(F20·F22), 판 5 읽기.
- 꾸러미 정리 때 맞춤: 이름 토큰 구분자 `|`(제작 DB 문법과 하나), 말투 변형 두 수준(F22).

## 검토할 것

- 새로 정할 질문 없음(RC1~RC23 승인됨).
- 확인만: 게임은 아직 옛 형식 파일을 읽는다. 판 5 전환은 PR 5 내보내기와 같은 결과 시험 뒤.
- 확인만: 표정은 값만 계산한다. 그림은 그림 파이프라인 뒤.
- 커맨더 몫: `docs/DECISIONS.md`의 2026-10 「지문이 다르면 거절, 옮기지 않음」을 대체하는 결정 기록.

## 문서

- [설계 정본: 런타임·세이브 계약](docs/design/runtime-save-contract/README.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md)
- [요구사항](docs/specs/REQUIREMENTS.md)
- [아키텍처](docs/ARCHITECTURE.md)
- [저장 방침](renpy/phase3-year-runtime/docs/CAPABILITIES_AND_SAVES.md)
- [위키: 구조 지문](docs/wiki/terms/structure-fingerprint.md)
- [위키: 세이브 이전](docs/wiki/rules/save-migration.md)
- [위키: 명령 확정](docs/wiki/rules/command-commit.md)
- [위키: 사건별 기록](docs/wiki/rules/event-record.md)
- [위키: 말투 수준 기록](docs/wiki/rules/speech-level-state.md)
- [위키: 판 5 콘텐츠 형식](docs/wiki/data/content-format-5.md)
- [필드 분류 코드](renpy/phase3-year-runtime/game/save_contract.py)
