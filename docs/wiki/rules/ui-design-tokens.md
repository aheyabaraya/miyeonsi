# 화면 디자인 토큰

플레이어 화면의 색·판·버튼 모양을 정하는 한 벌의 이름. 모든 화면이 이것만 쓴다.

- 코드 이름: `UI_INK`, `UI_SUB`, `UI_MUTED`, `UI_ACCENT`, `UI_LINE`, `UI_TRACK`, `UI_VEIL`, `UI_DIM`, `UI_PANEL`, `UI_ROW`, `UI_ROW_FOCUS`, `UI_ROW_OFF`, `UI_PLATE`, `UI_PLATE_HOVER`, `UI_BADGE`
- 정본 위치: `renpy/phase3-year-runtime/game/screens.rpy` 맨 위
- 결정: 화면 정리 PR #45 「결정 기록」(번호는 커맨더가 붙임)
- 쓰지 않는 말: 남색 판, p12 디자인

## 설명
장면 채우기(#29) 대화창에서 나온 디자인이다. 흰 반투명 둥근 판에 파란 테두리(`UI_PANEL`), 파란 이름판(`UI_PLATE`: 주요 버튼·메뉴 제목), 검은 정보 띠(`UI_BADGE`: 날짜·알림), 선택지 줄(`UI_ROW`: 목록과 보통 버튼). 글은 진한 남보라(`UI_INK`), 설명은 회청(`UI_SUB`), 숫자·선택됨은 파랑(`UI_ACCENT`).
예: 「하루를 접으며」는 `frame`(흰 판) 안에 `UI_INK` 제목, `UI_ACCENT` 막대, 파란 이름판 「다음 날로」.

## 관련
- [카사노바의 눈](casanova-eye.md)
- [장면 맥락](scene-context.md)
