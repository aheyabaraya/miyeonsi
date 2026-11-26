# 화면 정리 · 하나의 디자인

## 한눈에
Founder 지시(2026-11-26): 「예전 남색 디자인들을 다 빼시고, 개발용 문구도 다 걷어내야합니다.」 플레이어가 보는 화면을 모두 장면 채우기(#29)의 새 디자인 하나로 맞췄다. 개발용 문구는 지우거나 플레이어 말로 바꾸고, 개발 화면은 지우지 않고 `config.developer` 뒤에 둔다. 동작(입력·초점·되돌리기·저장·카사노바의 눈·선택 ID와 명령 길)은 바꾸지 않았다. 화면만 바꿨다.

새 디자인(참고: `docs/design/scene-fill/mock/m03-b5.jpg`, `game-m03-b5.jpg`, `game-choice-34.jpg`):
- 흰 반투명 둥근 판 + 파란 테두리 (대화창과 같은 그림 `scene-dialogue-box.png`)
- 파란 이름판 (주요 버튼, 메뉴 제목. 인물 상세는 히로인 이름 색 `speakers.*.nameColor`)
- 검은 정보 띠 (오른쪽 위 날짜, 알림)
- 선택지 줄 (목록 줄과 보통 버튼)

```mermaid
flowchart LR
  T["UI 토큰<br/>screens.rpy init -2<br/>UI_INK · UI_SUB · UI_ACCENT · UI_LINE<br/>UI_PANEL · UI_ROW · UI_PLATE · UI_BADGE"] --> S["기본 스타일<br/>default · button · primary_button<br/>frame · bar · slider · scrollbar"]
  S --> P["플레이어 화면 전부"]
  T --> D["개발 화면<br/>(같은 토큰, config.developer 뒤)"]
  OLD["옛 남색 판<br/>#242635 · #101e30 · #293b51"] -. 지움 .-> X(( ))
```

## 화면 지도
플레이어가 지나는 화면과 개발 화면. 굵은 선은 플레이어 흐름, 점선은 `config.developer`일 때만 열린다.

```mermaid
flowchart TD
  TITLE["타이틀<br/>main_menu"] --> SETUP["시작 설정<br/>player_setup"]
  TITLE --> LOAD["저장된 이야기<br/>load"]
  TITLE --> PREF["설정<br/>preferences"]
  TITLE --> CRED["크레딧<br/>about"]
  SETUP --> CAL["달력 카드<br/>calendar_card"]
  CAL --> STORY["이야기<br/>say · route_choice · 정보 띠"]
  STORY --> AGENDA["활동 고르기<br/>agenda"]
  AGENDA --> STORY
  STORY --> NIGHT["하루를 접으며<br/>night_summary"]
  NIGHT --> CAL
  NIGHT --> JOURNAL["수첩<br/>journal"]
  CAL --> CAND["함께할 사람 선택<br/>route_candidates"]
  CAND --> DETAIL["인물 상세<br/>candidate_details"]
  CAND --> STORY
  STORY --> END["결말<br/>ending_result"]
  STORY --> PAUSE["메뉴<br/>pause_menu"]
  PAUSE --> SAVE["기록 저장<br/>save"]
  PAUSE --> LOAD
  PAUSE --> JOURNAL
  PAUSE --> HIST["대화 기록<br/>history"]
  PAUSE --> PREF
  PAUSE --> HELP["읽기 도움말<br/>reading_help"]
  PREF --> PREV["읽기 미리보기<br/>reading_preview"]
  CONF["확인 창 · 오류 창 · 알림<br/>confirm · operation_error · fatal_load_error · notify"]
  TITLE -.-> DEV["개발 도구<br/>developer_access"]
  DEV -.-> MOD["서사 모듈 검토<br/>module_review"]
  DEV -.-> GAL["개발 QA 책장<br/>gallery"]
  DEV -.-> SHELL["자리표시 껍데기<br/>shell_*"]
  TITLE -.-> ROUTE["이야기 선택 · 루아 슬라이스<br/>narrative_route_selector"]
  AGENDA -.-> GUIDE["다음 단계 안내<br/>development_guidance"]
```

## 화면 목록 (전·후 그림)
그림은 기본 글자 크기(34), `config.developer = False`, Ren'Py 8.5.3에서 찍었다. 전: 병합 기준 `df2e682`. 후: 이 PR.

| 화면 | 바꾼 것 | 전 | 후 |
|---|---|---|---|
| 타이틀 | 크림색 판·남색 버튼 → 흰 판·파란 이름판 버튼. 「CHAPTER 01」 뺌 | [전](docs/design/ui-cleanup/before/01-title.jpg) | [후](docs/design/ui-cleanup/after/01-title.jpg) |
| 시작 설정 | 남색 판 → 흰 판. 「개발 검수 옵션」 단추를 개발 빌드에만 | [전](docs/design/ui-cleanup/before/02-player-setup.jpg) | [후](docs/design/ui-cleanup/after/02-player-setup.jpg) |
| 달력 카드 | 남색 판 → 흰 판. 「새얀 · 연간 초안」, 자리표시 제목, 달력 규칙 설명 뺌 | [전](docs/design/ui-cleanup/before/03-calendar-card.jpg) | [후](docs/design/ui-cleanup/after/03-calendar-card.jpg) |
| 활동 고르기 | 먹색 띠 → 흰 판 안의 선택지 줄. 「현재 가능한 다음 단계」 개발 빌드에만 | [전](docs/design/ui-cleanup/before/04-agenda.jpg) | [후](docs/design/ui-cleanup/after/04-agenda.jpg) |
| 선택지 | 바꾸지 않음(#29 그대로, 비교용) | [전](docs/design/ui-cleanup/before/05-choice.jpg) | [후](docs/design/ui-cleanup/after/05-choice.jpg) |
| 하루를 접으며 | 남색 판 → 흰 판, 날짜는 검은 정보 띠 | [전](docs/design/ui-cleanup/before/06-night-summary.jpg) | [후](docs/design/ui-cleanup/after/06-night-summary.jpg) |
| 수첩 | 남색 판 → 흰 판. 안내 규칙·회차 설명·단서 ID 뺌, 달력은 「3월 8일 금요일」 | [전](docs/design/ui-cleanup/before/07-journal.jpg) | [후](docs/design/ui-cleanup/after/07-journal.jpg) |
| 대화 기록 | 남색 줄 → 흰 판(내 선택은 파란 줄), 말한 사람 이름은 이름 색 | [전](docs/design/ui-cleanup/before/08-history.jpg) | [후](docs/design/ui-cleanup/after/08-history.jpg) |
| 기록 저장 | 남색 → 흰 판. 「앱 0.6.1-private-development」, 「기기 시각」 뺌 | [전](docs/design/ui-cleanup/before/09-save.jpg) | [후](docs/design/ui-cleanup/after/09-save.jpg) |
| 기록 불러오기 | 같음. 자동 탭의 「개발용 · 루아 슬라이스」 칸은 개발 빌드에만 | [전](docs/design/ui-cleanup/before/10-load.jpg) | [후](docs/design/ui-cleanup/after/10-load.jpg) |
| 설정 | 흰 판 두 장. 「네이티브 되돌리기」 → 「이전 문장으로 되돌리기」 | [전](docs/design/ui-cleanup/before/11-preferences.jpg) | [후](docs/design/ui-cleanup/after/11-preferences.jpg) |
| 메뉴 | 흰 판 안에 단추 | [전](docs/design/ui-cleanup/before/12-pause-menu.jpg) | [후](docs/design/ui-cleanup/after/12-pause-menu.jpg) |
| 크레딧 | 「범위 · 제작」(QA 선택, cast.01/M01, 비공개 개발 후보) → 크레딧만 | [전](docs/design/ui-cleanup/before/13-credits.jpg) | [후](docs/design/ui-cleanup/after/13-credits.jpg) |
| 함께할 사람 선택 | 남색 → 흰 판. 「이번 회차의 비교값… 승인된 정식 기준」 → 「호감 80 이상인 사람과…」 | [전](docs/design/ui-cleanup/before/14-route-candidates.jpg) | [후](docs/design/ui-cleanup/after/14-route-candidates.jpg) |
| 인물 상세 | 남색 → 흰 판, 이름은 히로인 색 이름판. 「배역 cast.01 · 원본 M01」, 「final portrait (loom PR #29), static」 뺌 | [전](docs/design/ui-cleanup/before/15-character-detail.jpg) | [후](docs/design/ui-cleanup/after/15-character-detail.jpg) |
| 확인 창 | 남색 → 흰 판 | [전](docs/design/ui-cleanup/before/16-confirm.jpg) | [후](docs/design/ui-cleanup/after/16-confirm.jpg) |
| 읽기 도움말 | 남색 → 흰 판 | [전](docs/design/ui-cleanup/before/17-reading-help.jpg) | [후](docs/design/ui-cleanup/after/17-reading-help.jpg) |
| 오류 창 | 남색 → 흰 판. 예외 원문은 개발 빌드에만. `[` 가 든 오류 글로 창이 죽던 문제 고침 | [전](docs/design/ui-cleanup/before/18-error.jpg) | [후](docs/design/ui-cleanup/after/18-error.jpg) |
| 알림 | 남색 → 검은 정보 띠 | [전](docs/design/ui-cleanup/before/19-notify.jpg) | [후](docs/design/ui-cleanup/after/19-notify.jpg) |
| 결말 | 남색 → 흰 판. 「행복 계열 초안」 → 「행복한 결말」 | [전](docs/design/ui-cleanup/before/20-ending.jpg) | [후](docs/design/ui-cleanup/after/20-ending.jpg) |

그림을 찍지 않은 화면: 읽기 미리보기, 기록을 열 수 없을 때 창(`fatal_load_error`), 높은 대비 모드, 글자 크기 38. 개발 화면(모듈 검토·장면 미리보기·루아 슬라이스·QA 책장·껍데기)도 찍지 않았다. 토큰만 바꿔 같은 흰 판이 된다.

## 걷어낸 개발 문구
| 어디 | 전 | 후 |
|---|---|---|
| 앱 이름 (`config.name`) | 두근두근 새내기 · Phase8 개발 후보 | 두근두근 새내기 |
| 인물 상세 | 배역 cast.01 · 원본 M01 | 뺌 |
| 인물 상세 | final portrait (loom PR #29), static | 뺌 (`actor_status`는 화면에서 안 부름) |
| 인물 상세 | 인물 확인 화면입니다. 돌아가도 호감, 날짜, 후보 자격이나 선택은 바뀌지 않습니다. | 돌아가도 호감이나 선택은 바뀌지 않아요. |
| 시작 설정 | 개발 검수 옵션 열기 / 개발 검수용 대체값… | 개발 빌드에만 |
| 달력 카드·저장 칸 | 새얀 · 연간 초안 | 새얀 · 한 해의 이야기 |
| 달력 카드 | 달력은 주요 날짜를 따라갑니다. 생략 구간의… | 뺌 |
| 달력 카드·수첩 | 2024-03-08 · 연간 개발 검증 (콘텐츠 자리표시 15개) | 화면에서 숨김: 카드는 날짜, 수첩은 「3월 8일 금요일」 |
| 활동 고르기·수첩 | 현재 가능한 다음 단계 (「확정 규칙… 개발 검증용」, 「호감 상한」) | 개발 빌드에만 |
| 수첩 | 이번 회차: 호감 80 이상. 기본 설정에서는 MBTI 표로… | 뺌 |
| 수첩 | 수첩은 지금 회차의… 대화창에는 그 숫자를 붙이지 않습니다. | 뺌 |
| 수첩 | 기억의 조각 · clue.ledger | 기억의 조각 1 |
| 함께할 사람 선택 | 호감 80 이상은 이번 회차의 비교값입니다. 승인된 정식 기준은… | 호감 80 이상인 사람과 함께할 약속을 나눌 수 있어요. |
| 결말 | 새얀 · 행복 계열 초안 | 새얀 · 행복한 결말 |
| 기록 저장·불러오기 | 앱 0.6.1-private-development · … 신뢰하는 출처의 기록만 열어 주세요. | 직접 남긴 기록, 하루가 끝날 때의 자동 기록, 빠른 기록을 고를 수 있어요. |
| 기록 불러오기 (자동) | 개발용 · 루아 슬라이스 완료 · 자동 | 개발 빌드에만 |
| 기록 칸 | 저장 2026-11-27 00:05 · 기기 시각 | 저장 2026-11-27 00:05 |
| 크레딧 | 범위 · 제작 (QA 선택, cast.01 / M01, 비공개 개발 후보, Steam…) | 기획 원안·인물과 배경·음악·엔진과 글꼴 |
| 설정 | 네이티브 되돌리기 / 선택 수치 미리보기 | 이전 문장으로 되돌리기 / 선택 결과 미리보기 |
| 오류 창 | 사람 문장 + 예외 원문 (`OSError: …`) | 사람 문장만. 원문은 개발 빌드에만 |
| 대화 기록·수첩 부제 | 표시만으로 진행이나 보상이 바뀌지 않습니다 / 배역별 관계와 공통 기록을… | 다시 읽어도 진행은 바뀌지 않아요 / 만난 사람들과의 관계, 한 해의 일정, 모은 단서를… |

남긴 값: 카사노바의 눈이 연 호감 숫자·막대·호감 단계·MBTI, 나인기 유대, 단서 수, 선택 뒤 알림(「새얀 호감 +5」)은 게임 규칙의 표시라 새 디자인으로 그대로 둔다.

## 세이브 영향
없다. 저장 필드, `default`, 라벨, `config.version`, `config.save_directory`를 바꾸지 않았다. 바뀐 것은 화면과 스타일, 화면 안의 글뿐이다. 콘텐츠 지문(구조·글)은 콘텐츠 파일에서 나오므로 그대로다.

## 이번에 바뀐 점
- 2026-11-27: 처음 만듦. `screens.rpy` 맨 위 UI 토큰 하나로 모든 플레이어 화면을 다시 칠함. 개발 문구 정리. 오류 창 글자 치환 오류 고침.

## 검토할 것
1. 결말 이름 「행복한 결말 · 숨겨진 결말 · 엇갈린 결말 · 이른 작별」은 화면 쪽 임시 이름이다. 기획서에 결말 이름이 없다. 정식 이름을 콘텐츠에서 정할까?
2. 달력 제목 15개가 콘텐츠에 「<날짜> · 연간 개발 검증」 자리표시로 남아 있다. 화면은 숨기지만, 실제 제목(예: 「입학식」)을 시드에 넣는 일을 콘텐츠 할 일로 둘까?
3. 「선택 결과 미리보기」(선택지에 호감 변화 숫자를 붙임)를 플레이어 설정에 계속 둘까, 개발 빌드에만 둘까?
4. 크레딧 문구(「프로젝트에서 승인한 방향의 AI 생성 원화」 등)를 출시 전 확정할 사람.

## 결정 기록 (번호는 커맨더가 붙임)
- 하나의 디자인: 플레이어 화면은 장면 채우기(#29) 디자인 하나만 쓴다. 색·모서리·테두리·글꼴은 `screens.rpy`의 UI 토큰에서만 정한다. 남색 판은 쓰지 않는다.
- 개발 정보 감추기: 개발 정보(배역·원본 ID, 그림 상태, 검수 옵션, 안내 규칙, 앱 버전, 오류 원문, 루아 슬라이스 기록 칸)는 `config.developer`일 때만 보인다. 개발 화면은 지우지 않는다.
- 자리표시 숨김: 콘텐츠에 자리표시 글이 남아 있으면 화면이 숨긴다(달력 제목 → 날짜). 실제 글은 콘텐츠에서 채운다.
- 결말 이름: 결말 이름은 화면에서 「<히로인> · <결말 종류>」로 보인다(검토할 것 1).

## 문서
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md) — 「화면 정리 · 하나의 디자인」
- [요구사항](docs/specs/REQUIREMENTS.md) — 「화면 정리 · 하나의 디자인」
- [아키텍처](docs/ARCHITECTURE.md) — 「화면 디자인 구조 · 화면 정리」
- [위키: 화면 디자인 토큰](docs/wiki/rules/ui-design-tokens.md)
- [전·후 그림](docs/design/ui-cleanup/README.md)
- 코드: `renpy/phase3-year-runtime/game/screens.rpy`(토큰·화면), `situational.rpy`·`reading_ux.rpy`·`route_catalogs.rpy`·`shell_screens.rpy`·`module_review.rpy`(토큰으로 바꿈), `options.rpy`(앱 이름)
