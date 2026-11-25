# 양식: 설계도 장 (docs/design-book/parts/<범위>.md)

설계도(`docs/design-book/index.html`)는 맨 위에 시스템 지도가 있고, 범위를 누르면 그 범위의 설계 장이 아래에 펼쳐진다. 장 안의 문서 링크는 창(모달)으로 열린다.

- **파트 PR은 자기 장 파일 하나만 더하거나 고친다:** `docs/design-book/parts/<범위>.md`. `index.html`은 커맨더만 고친다(지도와 상태 표시). 그래서 PR끼리 충돌하지 않는다.
- 범위 이름(파일 이름): `sources`, `mbti`, `event-system`, `voice`, `db`, `runtime`, `casanova`, `ref-cast`. 가로 보기: `game-flow`, `production`, `scoring`, `decisions`, `terms`, `pr-order`.

## 장 파일 모양

````markdown
# <범위 이름>            ← 화면에는 숨김(제목은 지도에서 온다)

## 한눈에                ← 「##」 하나가 접고 펼치는 블록 하나. 첫 블록은 펼쳐진 채로 시작
한 줄 요약(쉬운 한국어). 그래프 하나.

```mermaid
flowchart LR
  A[노드 이름은 용어 사전의 한국어] --> B
```

## <하위 범위 1>         ← 예: DB라면 「콘텐츠 표」, 「플레이 쪽 표」, 「검사」
그래프 또는 핵심 표.

## 이번에 바뀐 점
앞 판과의 차이.

## 검토할 것
Founder가 정할 질문(없으면 「없음」).

## 문서
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md)   ← 저장소 루트 기준 경로. 누르면 창으로 열린다
- [아키텍처](docs/ARCHITECTURE.md)
````

## 규칙

- 그래프는 ` ```mermaid ` 코드 블록으로 쓴다. 장 하나에 그래프 1~5개.
- 링크는 저장소 루트 기준 경로(`docs/…`, `db/…`, `renpy/…`)로 쓴다. `.md`는 서식으로, 그 밖의 파일(`.sql`, `.json`, `.csv`, `.py`)은 원문으로 창에 열린다.
- 그래프의 값과 정본 문서의 값이 어긋나면 PR을 열지 않는다.
- 로컬 확인: 저장소 루트에서 `python3 -m http.server 8765` 후 `http://localhost:8765/docs/design-book/#<범위>`.
- PR 본문에는 장의 대표 그래프 1~2개를 ` ```mermaid `로 그대로 붙인다(GitHub이 그려 준다). 펼침·창 기능은 설계도 링크(커맨더가 올리는 비공개 페이지)에서 본다.
