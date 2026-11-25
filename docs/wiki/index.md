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
- [감정 꼬리표](rules/emotion-tag.md) — 반응 한 줄에 붙는 감정 하나 (PR 2)
- [함정](rules/trap.md) — 관계 품질 선택지의 유형별 미리 정한 값 (PR 2)
- [유형 문서](terms/type-document.md) — 성격의 유일한 근거 (PR 2)
- [상황 태그](data/situation-tag.md) — 함정 판정용 상황 표시와 하는 일 (PR 2)
- [유형 반응표](data/type-reaction-tag.md) — 유형 × 반응 종류 → 꼬리표 (PR 2)
