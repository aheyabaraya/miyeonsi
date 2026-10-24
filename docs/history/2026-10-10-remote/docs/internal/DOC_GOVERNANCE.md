# Internal Docs Governance

Status: canonical
Scope: `docs/internal/**`
Last reviewed: 2026-09-15

AHEYA 내부 문서 규칙을 이 게임에 맞게 옮긴 것이다. AHEYA 도메인 이름
(Trust, Core Rail 등)은 쓰지 않는다.

## Purpose

다시 정하지 않아도 되게 고정한다.

1. 어느 파일이 정본인지
2. 살아 있는지, 이미 대체됐는지
3. 전략·실행·런타임 파생 중 어디인지
4. 이름만 보고 찾을 수 있는지

## Core Rule

페르소나 이름으로 폴더를 나누지 않는다.
활성 문서를 도메인 하위 폴더에 넣지 않는다.
파일명 앞 번호로 도메인을 표시한다.

## Flat Layout

활성 문서는 `docs/internal/` 바로 아래.

- `10-design-*` — 기획, GDD, 잠금, 빈칸
- `20-flow-*` — 플레이 흐름, UX, 이벤트 절차
- `30-narrative-*` — 스토리, 캐릭터 시트, 대사 범위
- `40-art-*` — 비주얼, 공간, UI 아트
- `50-audio-*` — BGM, 엠비언스, 보이스
- `60-runtime-*` — 코드/데이터를 거울처럼 적는 문서
- `70-research-*` — 조사, 참고, 비교
- `90-ops-*` — 빌드, 배포, 스토어 운영

허브는 번호 없음:

- `README.md`
- `DOC_GOVERNANCE.md`
- `PROJECT_INDEX.md`

폐기 문서는 `docs/internal/archive/95-archive-*`.

## Required Axes

각 파일에 네 축을 단다.

### Domain

`design` `flow` `narrative` `art` `audio` `runtime` `research` `ops` `governance` `archive`

### Type

`plan` `playbook` `spec` `reference` `decision-log` `risk-report` `index` `runtime-derived` `archive-note`

### Status

`canonical` `supporting` `runtime-derived` `archive` 중 하나.

원본 PDF는 여기 두지 않는다. 원본은 `docs/sources/**`다.

### Audience

`internal` `external-candidate` `runtime`

## Canonicality

주제 가족당 활성 정본은 하나다.
같은 종류·같은 주제면 파일 맨 위 날짜가 더 새것이 후보가 된다.
종류가 다르면 날짜만으로 하나로 합치지 않는다.

기획(왜, 무엇)과 실행(어떻게, 어떤 산출)을 한 파일에 넣지 않는다.

런타임 파생 문서는 코드 경로를 명시하고, 코드가 이긴다.

## Naming

- 소문자 kebab-case
- 저자·페르소나 이름보다 주제
- 활성 파일명에 `final`, `base`를 넣지 않는다
- 번호는 찾기용이지 권위가 아니다

## Review

- 새 내부 마크다운은 `PROJECT_INDEX.md`에 넣는다.
- `supporting`이면 어느 정본 가족인지 바로 적는다.
- `runtime-derived`면 코드 경로를 적는다.
- 폐기면 `archive/95-archive-*`로 옮긴다.
