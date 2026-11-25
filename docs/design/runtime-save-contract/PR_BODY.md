## 무엇

PR 6 · 런타임·세이브. 패치로 대사·이름·그림이 바뀌어도 플레이어 세이브가 그대로 열리게 세이브 지문을 구조/문장으로 나누고, 옛 세이브를 옮기는 길과 출시 관문을 만들었다. 게임 처리기가 사건 흐름(등장·결론·이탈·점검·이별 사건), 말할 사람 최대 2명과 표정 값, 말투 수준(해요체 → 반말 → 애교)을 한 선택 한 묶음 안에서 계산한다. 콘텐츠 형식 판 5(구조 파일 + 글 표)를 읽을 수 있다(전환은 제작 DB 내보내기 뒤).

## 설계도

설계도: 커맨더가 링크 추가. 이 PR의 장은 `docs/design-book/parts/runtime.md`(범위 `runtime`): 한눈에 / 한 선택 처리 순서 / 세이브 지문(구조·문장) / 사건 흐름 상태 / 말투 수준·말할 사람·표정 / 판 5 읽기 / 검토할 것.

대표 그래프 1 · 한 선택 처리 순서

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

대표 그래프 2 · 세이브 지문과 불러오기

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
```

## 바뀐 것

- **설계·코드** (`renpy/phase3-year-runtime/`)
  - 새 파일: `game/save_contract.py`(필드 분류 S/T/D, 지문, 불러오기 준비, 이전, 출시 관문), `game/name_tokens.py`(이름 토큰, 제작 DB와 같은 문법), `game/content_loader.py`(판 5 읽기), `scripts/save_compat.py`, `game/data/save_migrations.json`, `game/data/save_structures/`
  - 고친 파일: `game/p2_core.py`(세이브 판 6, 조건 붙은 효과·도입 효과, 등장·사건별 기록·결론·이탈·점검·이별·모두 떠남, 말할 사람·표정 값, 말투 수준, 판 5 그래프), `game/narrative_replay.py`, `game/narrative_graph.py`, `game/p2_presentation.py`, `game/shell_frame.py`, `game/script.rpy`, `game/route_catalogs.rpy`, `game/screens.rpy`
  - 시험: `tests/phase9/`(세이브 계약 33, 사건 흐름 29, 말투 10, 판 5 12, 실기 시험 파일), `tests/save-fixtures/app-0.6.1-main-ddde144/`(이전 빌드가 만든 실제 세이브 10개, `.gitignore` 예외)
  - `scripts/local_verify.sh`에 [3b] 세이브 계약 단계 추가. 옛 시험 중 「지문이 다르면 거절」을 기대하던 곳은 새 계약에 맞게 고침
- **설계서:** 기능명세 「런타임·세이브 · PR 6」(FS-RT-01~13), 요구사항 FR-RT-01~04·NFR-RT-01~09, 아키텍처 「런타임·세이브 구조」, 저장 방침 `docs/CAPABILITIES_AND_SAVES.md`, 설계 정본 `docs/design/runtime-save-contract/README.md`(1~19절)
- **설계도 장:** `docs/design-book/parts/runtime.md`(`index.html`은 건드리지 않음)
- **위키:** 구조 지문, 문장 지문, 세이브 이전, 명령 확정, 사건별 기록, 말투 수준 기록, 판 5 콘텐츠 형식
- **결정 기록:** RC1~RC23(Founder 승인 2026-11-25, 설계 정본 각 절). `docs/DECISIONS.md`는 고치지 않았다(아래 「검토할 것」)
- `year.json`·`annual-bundle.json`은 바꾸지 않았다

## 확인 (2026-11-25, macOS arm64, Python 3.14, Ren'Py 8.5.3)

| 검사 | 결과 |
|---|---|
| `scripts/local_verify.sh --lint`(기존 Python 시험 + 세이브 호환 검사 + 세이브 계약·사건 흐름·말투·판 5 시험 + Ren'Py lint) | 통과. 마지막 전체 실행은 판 5 읽기 커밋 시점 |
| 꾸러미 정리 때 정렬(토큰 구분자 `\|`, 말투 변형 두 수준) 뒤 Python 시험 | 33·29·10·12건 통과. lint·실기는 다시 돌리지 않음 |
| Ren'Py 실기: 이전 빌드 세이브 10개를 이 빌드에서 불러오기, 같은 세이브를 문장만 바꾼 빌드에서 불러오기, 손상·미래·배역 불일치 세이브 보존, 새 세이브 저장 → 다시 시작 → 불러오기 | 통과(세이브 판 6 뒤에 옛 세이브·새 세이브 왕복 다시 통과) |
| 판 5 같은 결과 시험(시험 안 변환기): 노드 1,100여 개, ID 목록, 규칙 해시, 1년 플레이 경로, 옛 세이브 자동 이전, 책장 회상 | 통과 |
| 설계도 그래프 렌더링 | 같은 그래프를 앞 판 설계도 절에서 mermaid 10.9.1로 확인(장 파일로 옮긴 뒤에는 다시 열어 보지 않음) |
| 안 한 것 | Windows 실기, 패키지 빌드, 사람 플레이, 판 5 실제 내보내기 파일로 하는 시험(파일이 아직 없음), 표정 그림 그리기(그림 없음) |

알려진 실패(main에서도 같음): `tests/shell/test_shell_frame.py` 2건, `tests/phase5/test_modular_graph.py` 골든 해시 1건. 시험이 다시 쓰는 `evidence/` 파일 세 개는 main에서도 낡은 값이라 커밋하지 않았다.

## 검토할 것

- 새로 정할 질문 없음(RC1~RC23 승인).
- 커맨더 몫: `docs/DECISIONS.md`의 2026-10 「카탈로그 전체 지문으로 격리, 옛 세이브는 옮기지 않음」을 RC1~RC5로 대체하는 결정 기록.
- 확인만: 게임은 아직 판 4 파일을 읽는다(판 5 전환은 PR 5 내보내기 + 같은 결과 시험 뒤). 표정은 값만 계산하고 그림은 그림 파이프라인 뒤.

## 기대는 PR

- PR 1 설계 기반(이 PR의 base `design/pr1-foundation`)
- PR 3 사건 시스템 설계: 사건 흐름 규칙의 뜻과 값
- PR 5 제작 DB: **판 5 내보내기(`story.json` + `text.ko.json`)는 PR 5가 한다.** 이 PR은 읽는 쪽과 같은 결과 시험만 갖고, 게임 전환은 그 내보내기 뒤에 한다

🤖 Generated with [Claude Code](https://claude.com/claude-code)
