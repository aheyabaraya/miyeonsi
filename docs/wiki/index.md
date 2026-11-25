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

- [말투 수준](terms/speech-level.md) — 해요체·반말 두 칸과 전환 (PR 4)
- [한마디](terms/aside.md) — 감정·기억·단계·감정 이동 한마디 (PR 4)
- [말투 검사](rules/voice-check.md) — 말투 프로필과 검사 순서 (PR 4)
- [구조 지문](terms/structure-fingerprint.md) — 세이브가 비교하는 유일한 값 (PR 6)
- [문장 지문](terms/text-fingerprint.md) — 보이는 글의 해시, 비교하지 않음 (PR 6)
- [세이브 이전](rules/save-migration.md) — 구조가 바뀐 빌드에서 옛 세이브 열기 (PR 6)
- [명령 확정](rules/command-commit.md) — 한 선택 한 묶음 (PR 6)
- [사건별 기록](rules/event-record.md) — 시작·점수 합·끝·결론 (PR 6)
- [말투 수준 기록](rules/speech-level-state.md) — 해요체 → 반말 → 애교, 내려가지 않음 (PR 6)
- [판 5 콘텐츠 형식](data/content-format-5.md) — 구조 파일 + 글 표 (PR 6)
