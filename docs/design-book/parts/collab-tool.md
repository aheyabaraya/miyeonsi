# 협업 사이트

## 한눈에

머리의 노드 그래프로 1년(달 → 날짜 → 사건 → 장면 → 선택지)을 한눈에 보고 노드를 눌러 그 장면을 열거나, 로그인 없이 장(시범 사건 4개)을 고르고 장면마다 대사·그림·장면·소리를 고쳐 **제안**하는 단순한 웹 시제품이다(Founder 2026-11-26). 공개 화면은 정적 장면 미리보기(배경·초상·대사 상자)만 보여 주고, **코드·규칙·게임 빌드는 내보내지 않는다.** 고친 것은 Supabase 변경함에 **변경으로만** 쌓이고, 개발자가 `collab pull`로 가져와 로컬 검사를 지나야 원고·시드·게임 자료가 된다. 게임 정본은 시드로 남는다.

기준: 브랜치 `claude/collab-supabase`, main `0b7f638`. **상태: 운영 중** — 공개 주소 https://miyeonsi-collab.vercel.app (v2, `deploy.sh`로 배포), Supabase 프로젝트 `iitnyafglfkvfmvreoxq`(서울, 무료, 다른 계정 「ab luna」). 공개 사이트 → 변경함 → `collab pull` → 게임 자료 왕복을 3월 b5 한 줄로 확인했다.

```mermaid
flowchart LR
  subgraph PUB["공개 (Vercel, 로그인 없음)"]
    W["장별 웹 편집<br/>정적 장면 미리보기"]
  end
  subgraph SB["Supabase 변경함"]
    C["collab_changes<br/>한 줄 = 한 변경"]
    U["collab_uploads + Storage<br/>그림·영상·소리"]
  end
  subgraph DEV["개발자 로컬 (코드·규칙은 여기만)"]
    P["collab pull<br/>서비스 키는 .env.local"]
    A["apply-changeset<br/>형식 → 말투 → 점수 규칙 → 장면 → sync"]
    G["원고 · 시드 · story.json · text.ko.json"]
  end
  W -->|"익명: 넣기·읽기만"| C
  W -->|"익명: 올리기만"| U
  C --> P
  U --> P
  P --> A --> G
  A -->|"성공한 묶음만"| D["delivered 표시"]
  D --> C
```

## 노드 그래프 (2026-12-01 복원)

v1에 있던 「한눈에 보는 그래프」(ADR-0003)가 v2에서 빠졌던 것을 되살렸다. 그래프는 보기와 찾기만 하고, 고치는 일은 아래 편집기가 한다.

```mermaid
flowchart LR
  subgraph BUILD["collab site (로컬)"]
    G["site_data() 내부 graph<br/>노드 data에 효과·호감·자리·목적"]
    M["node_map()<br/>제목·종류·부모·연결만"]
    GU["collab guard<br/>nodeMap 허용 키·종류"]
  end
  subgraph PAGE["공개 사이트"]
    V["graph.js 노드 그래프<br/>달 열 · 접기 · 끌기·확대 · 미니맵 · 찾기"]
    E["장면 편집기<br/>대사·그림·장면·소리"]
  end
  G --> M -->|"site.json nodeMap"| GU --> V
  V -->|"노드 누름 → choose(장, 장면)"| E
  E -->|"보내기 (그대로)"| S[("Supabase 변경함")]
```

| 노드 | 그래프에 보이는 것 | 누르면 |
|---|---|---|
| 달 | 「2024년 3월」 · 날 수 · 사건 수 | 무엇인지 알림 (두 번 누르면 접기) |
| 날짜 | 「3월 29일 (금)」 · 사건 N개 | 같음 |
| 사건 (장면 원고 있음) | 제목 · 장면·대사 수 · 변경됨 | 그 장의 첫 장면 |
| 사건 (원고 없음)·엔딩 | 제목 · 필수/활동/엔딩 | 「장면 원고가 아직 없음」 |
| 장면 | 자리 · 시각·장소 · 배경 썸네일 · 대사 줄 수 · 변경됨 | 그 장면 |
| 선택 · 선택지 | 질문 · 선택지 문구와 키 | 그 장면, 선택지는 그 줄 |

공개되지 않는 것: 선택지 효과(호감 수치)·끌림·유리한 자리·선택 묶음, 사건 목적, 날마다 활동 횟수. 증거: [처음 화면](../../design/collab-tool/evidence/graph-restore/graph-home.jpg) · [찾기](../../design/collab-tool/evidence/graph-restore/graph-search.jpg) · [누르면 편집기](../../design/collab-tool/evidence/graph-restore/graph-click-opens-editor.jpg).

## 장 지도

```mermaid
flowchart TB
  CH3["3월 개강총회 날<br/>8장면"] --- CH5["5월 축제<br/>7장면"] --- CH7["7월 계절학기 종강 날<br/>7장면"] --- CH10["10월 시험 전<br/>8장면"]
  CH3 --> S3["도입 → 비트 1~6 → 마무리"]
  CH5 --> S5["도입 → 비트 1~5 → 마무리"]
  CH7 --> S7["도입 → 비트 1~5 → 마무리"]
  CH10 --> S10["도입 → 비트 1~6 → 마무리"]
```

| 장 | 장면 | 대사 줄 (편집 행) | 질문 · 선택지 문구 | 고칠 수 있는 것 | 상태 |
|---|---|---|---|---|---|
| 3월 개강총회 날 | 8 | 83 (125) | 6 · 27 | 대사·화자·줄 넣기/빼기·작가 예외 요청, 배경 고르기/올리기·영상·초상, 상황·분위기·시각·날씨·때·자리, 음악·환경음 | 운영 중 · 대사 왕복 확인(b5) |
| 5월 축제 | 7 | 66 (98) | 5 · 18 | 같음 | 운영 중 |
| 7월 계절학기 종강 날 | 7 | 69 (101) | 5 · 18 | 같음 | 운영 중 |
| 10월 시험 전 | 8 | 78 (114) | 6 · 21 | 같음 | 운영 중 |

장의 지원이 바뀌면 같은 PR에서 이 표와 그 장 블록을 고친다([정본](docs/design/collab-tool/README.md)).

## 3월 개강총회 날

도입(2층 전공 강의실 앞 복도) → 비트 1~6 → 마무리, 8장면. 비트 6은 같이 걸은 사람에 따라 대사가 갈리는 장면(`linesByFocus`·`textByFocus`)이라 편집 행이 많다. 원고는 시범 초안이고 말투 검사는 개발자 쪽에서 한다.

## 5월 축제

도입(학생회관 앞 과 부스 천막) → 비트 1~5 → 마무리, 7장면. 비트 2는 기억 비트(`memoryLines`). 같은 편집 범위.

## 7월 계절학기 종강 날

도입(계절학기 마지막 수업) → 비트 1~5 → 마무리, 7장면. 같은 편집 범위.

## 10월 시험 전

도입(도서관 스터디룸) → 비트 1~6 → 마무리, 8장면. 비트 5는 문자·단체방 장면(`dialogueChannel = message`). 같은 편집 범위.

## 개발자 가져오기

```mermaid
flowchart LR
  N["status = new 행<br/>(+ 올린 파일)"] --> B["묶음(batch)마다<br/>collab.changeset.v1"]
  B --> F["올린 원본 → git 밖 저장소<br/>등록표 · 게임 사본 (권리 unknown·private_only)"]
  B --> X["작가 예외 요청 → 그 줄에서<br/>지금 실패하는 끌 수 있는 규칙 = voiceOff"]
  F --> AP["apply-changeset (전부 아니면 없음)"]
  X --> AP
  AP -- 성공 --> OK["delivered + 가지·PR (선택)"]
  AP -- 실패 --> KEEP["new로 둠 · --reject-failed면 rejected"]
```

`python3 -m db.tools.collab pull [--since …] [--chapter …] [--batch …] [--dry-run] [--no-apply] [--branch] [--pr] [--reject-failed]`. 서비스 키는 환경 변수나 저장소 루트 `.env.local`(git 무시)에서만 읽고, 오류에 나오면 `***`로 가린다. `--dry-run`·`--no-apply`는 Supabase 상태를 바꾸지 않는다.

## 공개 범위 (노출 검사)

`collab site`는 끝에서 `collab guard`를 돌린다. 금지: `.py .pyc .rpy .rpyc .rpa .rpyb .map .jsonl .sql .zip .wasm .sh .env`, 이름에 `seed`·`rule`·`profile`·`voice`·`.env`, `py/`·`game/`·`api/`·`dev/` 아래 파일, `site.json`의 허용 밖 키(노드 그래프 `nodeMap`은 노드 `id·kind·title·sub·parent·chapter·scene`, 선 `from·to·kind·label`과 정해진 종류만), 서비스 역할 JWT, 심볼릭 링크.

| 공개되는 것 (2026-11-26 guard 결과) | 수 | 크기 |
|---|---|---|
| 화면 `index.html`·`app.js`·`styles.css`·`config.js`(Supabase 주소·익명 키만) | 4 | 약 25KB |
| 표시 자료 `data/site.json`(`collab.site.v2`: 장·장면·편집 행·화자·초상·배경·소리 목록) | 1 | 약 165KB |
| 배경 그림(권리 「release clearance not yet confirmed」) | 26 | 약 10MB |
| 초상 | 3 | 약 3.7MB |
| 음악 `quiet-pages.ogg` | 1 | 약 0.1MB |
| 표시 파일 `.collab-site` | 1 | — |
| **합계** | **36** | **약 14.5MB** |

공개되지 않는 것: Python·Ren'Py 스크립트와 웹 게임, 시드, 말투 규칙·프로필, 호감 범위·점수·선택 축, 서비스 키.

## Supabase 한도

| 무엇 | 한도 |
|---|---|
| 익명 권한 | 넣기·읽기만. 고치기·지우기 없음(RLS). 넣을 때 `status = new`만 |
| 한 변경 | 새 값 8KB, 작성자 1~40자, 메모 500자, 연산 이름·경로 모양 검사 |
| 하루 | 변경 2,000줄, 올리기 200개(UTC 하루) |
| 한 묶음 | 변경 300줄 |
| 올리기 | 그림 4MB, 영상 40MB, 소리 15MB, 형식 jpeg·png·webp·webm·mp4·ogg, 권리 `unknown`·`private_only`만 |
| 경로 | `uploads/<날짜>/<uuid>.<확장자>`만 |

## 이번에 바뀐 점

- 2026-11-30 [협업 사이트의 카드와 칸](docs/design-book/parts/frame-site.md)(생성 틀 PR 7): 장마다 사건 카드·선택 비트마다 선택지 카드를 대사 목록 아래에, 검토 항목에 칸·변형 키(「관계: 편한 친구 · 실제 0」)·`relationRead`·「대본 바뀜」. 새 변경 종류 `card.set`·`card.decision`(마이그레이션 `20261130000000_card_ops.sql`), `collab pull --accept-cards`. 배포 전.
- 2026-12-01 노드 그래프 복원(Founder): 머리에 「한눈에 보기 · 노드 그래프」. `site.json`에 `nodeMap`(제목·연결만), 화면 파일 `graph.js`·`graph.css`가 더해짐(화면 파일 6개). 그래프는 보기 전용이고 변경함 경로는 그대로. 배포 전(Founder 승인 필요).

- 2026-11-28 [원고 검토 관문](docs/design-book/parts/review-gate.md): 머리에 「원고 검토 (n)」 화면. 생성 대사 후보를 지금 원고 줄·선택지·규칙 점수와 감정·관계·말투·자동 검토 옆에 보고 통과/거절/고쳐서 통과 → 새 변경 종류 `review.decision`(마이그레이션 `20261128000000_review_decision.sql`). `collab pull`은 결정을 보여 주기만 하고 `--accept-reviews`일 때 승격. 원고에 올라간 생성 줄은 잠김(`PROMOTED_LINE`). `site.json`에 `review` 칸(이 화면에서만 규칙 점수가 보임). 배포 전.

- v1(1년 그래프·Pyodide 말투 검사·GitHub 저장 함수·웹 게임)을 **장별 정적 시제품 + Supabase 변경함 + 개발자 pull**로 바꿨다. `tools/collab-web/` → `tools/collab-site/`, `collab-inbox.yml` 삭제.
- 작가는 말투 규칙을 직접 보지 않고 「일부러 말투 규칙을 벗어난 줄 (작가 예외 요청)」만 표시한다. 어떤 규칙을 끌지는 개발자 쪽 검사가 정한다.
- 공개 주소에서 코드(`py/`·`game/`)를 먼저 뺐다(새 Founder 지시 직후, v1 화면 그대로).

## 검토할 것

1. ~~Supabase 프로젝트~~ → 만듦(ref `iitnyafglfkvfmvreoxq`, 다른 계정 「ab luna」, 무료). 그림·영상·소리 올리기의 실제 왕복은 아직 확인하지 않았다.
2. 공개 배경 26장과 초상은 출시 권리 미확인이다. 공개 사이트에 그대로 둘지.
3. 익명 넣기 남용: 하루 2,000줄 한도로 충분한지.

## 문서

- [협업 사이트 정본](docs/design/collab-tool/README.md)
- [변경함 위키](docs/wiki/data/collab-change-store.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md) · [요구사항](docs/specs/REQUIREMENTS.md) · [아키텍처](docs/ARCHITECTURE.md)
- [DB 아키텍처](docs/DB_ARCHITECTURE.md) · [설계 검토](docs/process/DESIGN_REVIEW_PROCESS.md)
- 코드: [사이트 만들기](db/tools/collab/site.py), [노출 검사](db/tools/collab/site_guard.py), [가져오기](db/tools/collab/pull.py), [마이그레이션](tools/collab-site/supabase/migrations/20261126000000_collab_changes.sql)
