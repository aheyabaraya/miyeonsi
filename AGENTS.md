# miyeonsi Agent Instructions

이 저장소만 만진다. AHEYA, IDOL, Company Bus, Loom, axapp, 다른 창작·레거시
레포의 스킬·스키마·용어·코드·연속성을 가져오지 않는다.

상위 HQ `AGENTS.md`의 워크스페이스 격리, 비밀, 출처 읽기, 주장 경계는
그대로 따른다. 이 파일은 그 위에 **이 게임 저장소** 규칙을 둔다.

## 역할

`miyeonsi`는 창작 게임 **두근두근 새내기**의 문서·구현·결정 소유 저장소다.
폴더 이름 `miyeonsi`는 레포 이름이다. 작품 제목은 기획서의
`<두근두근 새내기>`다. `캠퍼스로망`은 같은 기획서 게임명 칸에 함께 적혀
있으며, 제목을 하나로 고정하려면 결정 로그에 남긴다.

## 읽을 순서

1. [README.md](README.md)
2. [docs/CORE.md](docs/CORE.md)
3. [docs/INDEX.md](docs/INDEX.md)
4. 과제에 해당하는 원본과 내부 인덱스

허브 문서(`docs/README.md`, `docs/CORE.md`, `docs/INDEX.md`)나 권위 규칙을
바꾸면 같은 변경에서 허브를 같이 고친다.

## 원본과 요약

- 들어온 기획·설정·프롬프트 원본은 `docs/sources/**`에 모은다.
- 원본 바이트를 고쳐 쓰지 않는다. 개정은 새 날짜 원본을 추가하거나
  `docs/decisions/DECISION_LOG.md`와 후속 스펙으로 남긴다.
- 요약·인덱스는 원본을 찾는 안내일 뿐, 원본을 대체하지 않는다.
- 원본과 작업 노트가 충돌하면 원본을 다시 연다. 추측으로 메우지 않는다.
- 프롬프트 파일을 옮기거나 넘길 때는 원문을 그대로 복사한다.

현재 첫 원본은
[docs/sources/공동기획자_창작게임_기획서_두근두근새내기.pdf](docs/sources/공동기획자_창작게임_기획서_두근두근새내기.pdf)
다. 작업 인덱스:
[docs/internal/10-design-proposal-index.md](docs/internal/10-design-proposal-index.md)

## 권위 순서

1. 현재 코드와 실행 결과 (구현이 생긴 뒤)
2. 이 파일
3. `docs/sources/**` 원본
4. `docs/INDEX.md`가 가리키는 정규 문서
5. 결정 로그, 핸드오프, 내부 인덱스, 파생 추출문

기획서에 없는 히로인 이름·외형·루트, 엔진, 스택, 수치를 조용히 만들지
않는다. 필요한 빈칸은 빈칸으로 적고 결정을 요청한다.

## 작업 방법

1. **Orient** — 목표, 플레이어 흐름, 해당 원본 페이지를 연다.
2. **Bound** — 한 덩어리만 바꾼다. 공개 동작, 내부 도구, 비밀을 섞지 않는다.
3. **Verify** — 좁은 검증을 먼저 하고, 계약·저장·엔딩 분기를 건드리면 넓힌다.
4. **Explain** — 동작이나 계약이 바뀌면 같은 작업에서 문서를 맞춘다.
5. **Preserve** — 남는 결정은 결정 로그에, 이어갈 상태는 핸드오프에 적는다.

중요한 주장은 로컬에서 본 것, 이번 작업에서 바깥을 확인한 것, 증거로 추론한
것, 아직 모름으로 나눈다. 혁신적·프리미엄 같은 칭찬 단어는 수락 조건으로
쓰지 않는다.

## 파일 소유

| 종류 | 위치 | 하지 말 것 |
|---|---|---|
| 원본 기획·첨부 | `docs/sources/**` | 원본 덮어쓰기, 타사 참고 이미지를 에셋으로 승격 |
| 문서 허브 | `docs/README.md`, `docs/CORE.md`, `docs/INDEX.md` | 허브 없이 문서 흩뿌리기 |
| 내부 작업 문서 | `docs/internal/**` | 페르소나 폴더, 원본 대체 요약 |
| 결정 | `docs/decisions/DECISION_LOG.md` | HQ나 다른 레포에 게임 결정을 옮기기 |
| 핸드오프 | `docs/handoff/**` | 핸드오프로 새 창작 잠금 만들기 |
| 구현 | 이후 엔진이 정해진 경로 | 형제 레포 코드 복사 |

`docs/internal/**`은 이 저장소 안 참고다. 공개 페이지나 스토어 카피로
올리지 않는다. 올리려면 명시 요청이 필요하다.

## 구현이 시작되면

우선순위: `Security > Maintainability > Consistency > Observability > Testability > DX > Performance/Cost > Scalability > Release Safety > Meaning Integrity`

- 게임 상태의 정본은 서버 또는 로컬 세이브 권위 한곳이다. UI는 표시만 한다.
- 호감도·유대감·엔딩·타임라인 전이는 한 경계에서, 한 방향으로 처리한다.
- 저장·로드·선택지 재시도는 멱등으로 둔다.
- 비밀, 실제 키, 실계정, 실결제 설정을 커밋하거나 로그에 남기지 않는다.
- `.env` 실파일은 고치지 않는다. `*.example`만 고친다.

## 문서 거버넌스

분류·이름·아카이브 규칙은
[docs/internal/DOC_GOVERNANCE.md](docs/internal/DOC_GOVERNANCE.md)를 따른다.
내부 마크다운을 추가하면
[docs/internal/PROJECT_INDEX.md](docs/internal/PROJECT_INDEX.md)에 한 줄을 넣는다.

## 커밋

제목만 봐도 무엇이 생겼는지 알게 쓴다. `update` 같은 제목은 쓰지 않는다.
큰 커밋에는 본문으로 무엇을 바꿨는지, 플레이어에게 보이는지, 남은 빈칸을 적는다.
