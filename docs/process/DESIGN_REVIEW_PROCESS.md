# 설계 검토와 PR 진행 방식

Status: current · 2026-11-25 (Founder 지시)
Owner: 커맨더 세션

Founder 지시 요지: 구현할 것을 다 한 뒤 테스트 전에 설계와 구현을 검토한다. PR을 하나씩 열고, 그래프 단위로 시각화한 설계도로 Founder가 이해하고 검토한 뒤 main에 하나씩 병합한다. 설계서는 양식으로 고정하고, 설계를 바꿀 때 설계서·위키·설계도를 같이 바꾼다. 설계가 모두 병합된 뒤 순차적으로 제작한다(에이전트 말투 실행 포함). 된 것부터 진행한다.

## 1. PR 하나에 들어가는 것 (설계 PR 꾸러미)

PR 하나는 「한 파트」다. 꾸러미가 다 있어야 PR을 연다.

| 구성 | 위치 | 양식 |
|---|---|---|
| 바뀐 설계·코드 | 각 파트 폴더 | — |
| 기능명세 | `docs/specs/FUNCTIONAL_SPEC.md`의 그 파트 절 | [templates/FUNCTIONAL_SPEC_SECTION.md](../templates/FUNCTIONAL_SPEC_SECTION.md) |
| 요구사항 | `docs/specs/REQUIREMENTS.md`의 그 파트 행 | [templates/REQUIREMENTS_ROWS.md](../templates/REQUIREMENTS_ROWS.md) |
| 아키텍처 | `docs/ARCHITECTURE.md`의 그 파트 절 | [templates/ARCHITECTURE_SECTION.md](../templates/ARCHITECTURE_SECTION.md) |
| DB 아키텍처 (DB를 건드리면) | `docs/DB_ARCHITECTURE.md`의 그 파트 절 | [templates/DB_ARCHITECTURE_SECTION.md](../templates/DB_ARCHITECTURE_SECTION.md) |
| 결정 기록 | 마스터 플랜 F표 + 필요하면 `docs/adr/` | [adr/0000-template.md](../adr/0000-template.md) |
| 위키 페이지 | `docs/wiki/` (용어·규칙·표 한 장씩) | [templates/WIKI_PAGE.md](../templates/WIKI_PAGE.md) |
| **설계도 (시각화)** | `docs/design-book/index.html`에 **그 파트 절을 하나 쌓는다** | [templates/DESIGN_BOOK_SECTION.md](../templates/DESIGN_BOOK_SECTION.md) |
| PR 본문 | GitHub | [templates/PR_BODY.md](../templates/PR_BODY.md) |

설계도는 한 파일에 계속 쌓는다. 앞 PR의 절은 지우지 않고, 바뀌면 그 절을 고치고 「바뀐 점」을 남긴다.

## 2. 진행 순서

1. 파트 세션이 꾸러미를 만든다. 사용자 용어는 [용어 사전](../plans/2026-11-25-term-dictionary-draft.md) 2절을 쓴다.
2. 커맨더가 순서가 된 파트에 「PR 열기」를 알린다. 파트 세션이 main 최신 위로 리베이스하고 PR을 연다.
3. Founder가 설계도 절을 보고 검토한다. 고칠 점은 그 파트 세션이 같은 PR에서 고친다.
4. Founder가 병합을 지시하면 병합한다. 다음 파트는 새 main 위로 리베이스한다.
5. 설계 PR이 모두 병합되면 제작(사건 대사 생성, 에이전트 말투 실행, 그림 연결, 실제 플레이 확인)을 순서대로 한다.

PR을 여는 것은 Founder 지시(2026-11-25)에 따른다. 병합은 PR마다 Founder 지시가 있어야 한다.

## 3. PR 순서 (커맨더 지정)

넓은 범위부터, 다른 PR이 기대는 것부터 연다.

| 순서 | PR | 브랜치 | 내용 | 기대는 것 | 상태 (2026-11-25) |
|---|---|---|---|---|---|
| 1 | 설계 기반 | `design/pr1-foundation` (커맨더) | 용어집·용어 사전, 마스터 플랜(F1~F23), 정본 지도, 변경 관리, 프로토타입 규모, 이 진행 방식, 설계서 양식, 설계도 첫 절(전체 지도) | — | 준비됨 |
| 2 | 성격 연구 | `claude/mbti-trait-criteria-7e168f` | 판단 틀, 유형 문서 16개, 감정(04), 함정 44행, 상황 태그 목록 | 1 | 내용 완료, 꾸러미 필요 |
| 3 | 사건 시스템 설계 | `claude/event-system-design-b31e13` | 사건 틀·비트·결론·사다리·점검·이탈·등장·함정·단계 맞춤, 계산식, CSV 대장 | 1, 2 | Founder 답 대기(EV10·16·38·39·25~27·14) |
| 4 | 말투 설계 | `claude/voice-rules-da9141` | 말투 프로필, 한국어 검사 규칙, 말투 수준, 한마디 | 1, 2 | 설계 완료, 검사기 코드는 제작 단계 |
| 5 | 제작 DB | `claude/db-schema-design-43edee` | 스키마, 시드 판 5, 변경 관리, ingest, F16·F20·F23 표 | 1~4 | F16 구현 진행 중, F23·F20 구현 남음 |
| 6 | 런타임·세이브 | `claude/runtime-contract-ee66ec` | 세이브 지문 분리, 사건 흐름, 말할 사람·표정 시점, 말투 수준, 판 5 읽기 | 1, 3, 5 | 구현 완료, 꾸러미 필요 |
| 7 | 카사노바의 눈 | `claude/casanova-eye-564f3d` | 호감·MBTI 표시 | 6 (같은 화면 파일) | 구현 완료, 꾸러미 필요 |
| 8 | 루아 등장 | `claude/ref-cast-b45cc1` | 새얀 사건 2곳 루아 등장 | 5 | 구현 완료, 꾸러미 필요 |

설계 병합 뒤 제작 순서: 계산기 → 말투 검사기 → 판 5 내보내기·게임 연결 → 그림(초상) 연결 → 프로토타입 사건 4개 대사 생성(에이전트) → 실제 플레이 확인.

## 4. 바꿀 때 지킬 것

- 설계를 바꾸면 같은 PR에서 설계서 양식 네 가지, 위키 페이지, 설계도 절을 함께 바꾼다. 설계도와 문서가 어긋나면 PR을 열지 않는다.
- 정본은 [정본 지도](../plans/2026-11-25-canon-map-draft.md)대로 한 곳만 고친다.
- 결정은 마스터 플랜 F표에 먼저 적는다.
