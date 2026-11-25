# 위키 입구

Status: 뼈대 · 2026-11-25

설계 PR이 모두 병합된 뒤 페이지를 채운다([진행 방식](../process/DESIGN_REVIEW_PROCESS.md)). 그 전까지 용어는 [용어 사전 초안](../plans/2026-11-25-term-dictionary-draft.md), 정본은 [정본 지도 초안](../plans/2026-11-25-canon-map-draft.md), 그림은 [설계도](../design-book/index.html)를 본다.

## 구조

| 폴더 | 내용 | 양식 |
|---|---|---|
| `terms/` | 용어 한 장씩 | [WIKI_PAGE](../templates/WIKI_PAGE.md) |
| `rules/` | 규칙 한 장씩(점수, 감정, 결론, 열림, 사다리, 점검·이탈, 등장, 함정) | 같음 |
| `data/` | 표 한 장씩(정본 시드·스키마로 연결) | 같음 |
| `decisions.md` | F·EV·J·RC 결정 목록과 링크 | — |
| `canon-map.md` | 정본 지도 | — |

## 페이지 목록

- [시드](data/seed.md) — 게임 콘텐츠의 정본, 표별 JSONL
- [반응 초안 대기열](data/agent-queue.md) — 에이전트 반응을 검사·승인하는 곳
- [자산](data/assets.md) — 그림·음성 파일의 판·출처·권리
