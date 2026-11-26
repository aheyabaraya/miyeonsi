# Unity 협업 편집기: 그림·기획·소리가 같은 데이터를 나눠 고치기 (설계, 1단계)

Status: implementing (2a·2b 코드 반영, Unity·Ren'Py 실제 실행 검증 대기)
Domain: design · Type: spec · Audience: internal
작성: 2026-11-26, unity-collab 세션 (브랜치 `claude/unity-collab-6d1b32`)
결정 기록: [ADR-0002 (proposed)](../../adr/0002-unity-collab-editor.md)

Founder 질문: 「그림·기획(대사)·소리 담당이 Unity로 동시에 일하게 할 수 있나? Unity로 다 연결되나?」

Founder 보충(2026-11-26, PR #37 검토): 「Unity로 대사를 고치면 그게 **바로 게임에 반영**되는 협업 구조가 목적이다. 게임 실행 엔진에 들어가는 것과 연결돼야 한다.」 → 4.1절 「저장하면 게임에 들어간다」가 이 설계의 중심이다.

## 0. 짧은 답

**된다. Unity에서 대사를 고쳐 저장하면, 검사를 통과하는 즉시 게임 엔진이 읽는 파일(`game/data/year.json`)이 다시 만들어지고, 진짜 게임(Ren'Py)이 그 장면을 바로 연다.** Unity는 게임이 아니라 같은 데이터를 고치는 편집기이고, 화면에 보이는 것은 Unity의 흉내가 아니라 실제 게임 엔진이다(4.1절). 게임은 계속 Ren'Py다(ADR-0001).

- 고친 사람의 컴퓨터: 저장 → 몇 초 안에 그 컴퓨터의 게임에 들어감(손으로 명령을 치지 않음).
- 다른 사람과 출시 판: PR이 main에 병합되면 main의 `year.json`이 이미 바뀐 상태다(PR이 반영 결과까지 담음, 7절). 다른 담당자는 「main 받기」 한 번으로 자기 게임에서 본다.
- 검사에 실패하면 게임 파일은 바뀌지 않는다(마지막으로 통과한 판이 그대로 돈다). Unity에 사유가 보인다.

| 파트 | Unity에서 되는 것 | 안 되는 것 · Ren'Py가 필요한 것 |
|---|---|---|
| 그림 | 장면마다 배경 고르기, 새 배경 넣기(게임 사본·등록표·권리 칸까지), 히로인 기본 초상을 새 판으로 바꾸기 → 저장하면 게임 장면에 바로. Unity 창 안 대략 합성 | 실제 모습은 Unity 창이 아니라 바로 열리는 게임 장면에서 본다. **장면마다 표정·자세를 바꾸는 것은 지금 게임이 못 한다**(런타임 일이 먼저). 어느 멤버 그림이 그 히로인인지는 배역 결정(Founder) |
| 기획(대사) | 장면 도입·본문·질문·선택지 글·반응·마무리 대사 고치기, 상황·분위기 글 고치기 → 저장하면 형식 → 말투 → 점수 규칙 검사 뒤 게임 장면에 바로. 호감 값을 골라 단계별·해요체/반말 변형을 게임에서 확인 | 선택지 수(3개), 점수, 등장, 흐름은 못 바꾼다(사건 설계·계산기 PR 몫) |
| 소리 | 장면마다 배경 음악·환경음, 대사 줄마다 효과음을 붙이고 Unity 안에서 들어 보기 → 저장하면 게임 장면에서 | **지금 게임은 장면별 소리를 전혀 틀지 않는다.** 6절의 재생 계약을 Ren'Py에 먼저 구현해야 게임에서 들린다(2a에 포함) |

## 1. 이 Mac의 Unity 설치 상태 (읽기만 확인, 2026-11-26)

| 확인 | 결과 |
|---|---|
| `/Applications/Unity Hub.app`, `/Applications/Unity*` | 없음 |
| `/Applications/Unity/Hub/Editor` (Hub가 에디터를 까는 곳) | 없음 |
| `~/Library/Application Support/UnityHub` | 없음 |
| `unity`, `unityhub` 명령 | 없음 |
| Spotlight(번들 ID `com.unity3d.unityhub`, `com.unity3d.UnityEditor5.x`) | 없음 |
| 기계 | macOS 15.5, arm64(Apple Silicon) |
| 남은 디스크 | **11 GiB** (228 GiB 중) |

**Unity Hub도 에디터도 설치돼 있지 않다.** 설치하지 않았다(설치는 Founder 결정, 「검토할 것」 1번). Hub + 에디터 + 프로젝트 `Library/` 캐시는 보통 수 GB를 쓴다(어림, 이번에 재지 않음). 지금 남은 11 GiB로는 빠듯할 수 있다. Unity 판(LTS 판 이름)과 라이선스 조건은 설치를 정할 때 Unity 공식 문서로 확인한다(이번 작업에서 바깥을 확인하지 않음).

## 2. 방향: 편집기냐, 게임을 옮기냐

| 선택지 | 무엇 | 비용 | 판단 |
|---|---|---|---|
| **A. Unity = 협업 편집기 (권장)** | Unity 에디터 창이 시드 전 원고(`scenes.json`, `lines/*.json`)와 자산 등록표를 읽고 고친다. 고치기·검사·반영은 저장소의 Python 명령(`db.tools.collab`, 새로 만듦)을 부른다. 게임은 Ren'Py 그대로 | Python 명령 하나 + Unity 에디터 창 3~4개. 세이브·`p2_core`·화면 코드 그대로. 소리 재생 계약만 Ren'Py에 새로 | 질문(동시 작업)에 답하면서 이미 병합된 검사·세이브 계약을 그대로 쓴다 |
| B. Unity로 게임을 옮김 | 런타임을 C#으로 다시 씀 | `p2_core`(점수·결론·사건 흐름), 세이브 지문 계약·이전 처리, 화면 전부(대사·선택 상자·카사노바의 눈·설정), 이름표 색·초상 배치, Ren'Py lint·검사 묶음을 모두 새로 만들고 같은 결과인지 다시 증명. 옛 세이브 호환이 끊긴다 | 이 질문에 필요 없음. 하려면 ADR-0001을 뒤집는 별도의 큰 결정 |
| C. Unity 없이 같은 편집기를 브라우저 페이지로 | A와 같은 Python 명령 위에 로컬 웹 화면 | 설치 없음. 소리·그림 미리보기 품질은 Unity보다 단순 | A와 계약이 같아서 나중에 바꿀 수 있다. Unity 설치가 어렵거나 담당자가 Unity를 모르면 이쪽 |

A와 C는 같은 명령(5절)을 부르므로, A를 고르고도 나중에 C를 더하거나 바꿀 수 있다. **규칙과 쓰기는 Python 명령 한 곳에만 있다.** Unity는 화면과 버튼이다. 그래서 Unity 안에 JSON 쓰기·검사 사본이 생기지 않는다.

## 3. 데이터 계약: 파일 종류마다 쓰는 파트 하나

세 파트가 부딪히지 않게, **파일 하나는 한 파트만 쓴다.** 다른 파트의 파일은 Unity에서 읽기만 한다. 만들어지는 파일(시드 행·`year.json`·보고)은 아무도 손으로 쓰지 않고 명령이 다시 만든다.

```mermaid
flowchart LR
  subgraph ART["그림 파트가 쓴다"]
    A1["장면 그림 칸<br/>scene-fill/art.json (새)"]
    A2["배경 등록표<br/>backgrounds/*.json (항목마다 파일)"]
    A3["게임 사본<br/>game/images/backgrounds · portraits"]
  end
  subgraph WR["기획 파트가 쓴다"]
    W1["대사 원고<br/>lines/사건ID.json"]
    W2["장면 글 칸<br/>scenes.json 상황·분위기·자리 역할·시각·날씨"]
  end
  subgraph SD["소리 파트가 쓴다"]
    S1["장면 소리 칸<br/>scene-fill/audio.json (새)"]
    S2["소리 등록표<br/>audio-registry/*.json (새)"]
    S3["게임 사본<br/>game/audio/*.ogg"]
  end
  subgraph LOCK["Unity에서 읽기만"]
    L1["등장 · 선택 축 · 선택지 수 · 점수<br/>scenes.json present·choiceAxis, score-table"]
  end
  subgraph GEN["명령이 다시 만든다 (손으로 안 씀)"]
    G1["db/seed/*.jsonl 장면 사건 행"]
    G2["year.json · actor JSON"]
    G3["말투 보고 · 범위 CSV"]
  end
  ART --> GEN
  WR --> GEN
  SD --> GEN
  LOCK --> GEN
```

### 3.1 파트별 쓰기 범위

| 파트 | 쓰는 파일 (이 밖은 못 씀) | 칸 |
|---|---|---|
| 그림 | `docs/design/scene-fill/art.json`(새), `docs/design/scene-fill/backgrounds/<배경 ID>.json`(지금 `backgrounds.json`을 항목마다 나눔), `renpy/phase3-year-runtime/game/images/backgrounds/*.jpg`, `…/game/images/portraits/*.png` | 장면 ID → `background`(배경 ID), (제안) `portraits`: 등장 배역 → 그림 변형. 등록표: 파일·해시·크기·출처·권리(8절)·**빛 꼬리표**(`season`·`timeOfDay`·`weather`, 새 칸) |
| 기획 | `docs/design/scene-fill/lines/<사건 ID>.json`, `docs/design/scene-fill/scenes.json`의 글 칸 | 대사: 도입·본문·`prompt`·선택지 `text`·`reactions`·마무리. 줄마다 **안정 열쇠 `key`(새)**. 장면: `situationKo`·`moodKo`·`slotRoles`·`clock`·`weather`·`timeOfDay`·`location.spot`·`adaptation`·`sourceNote` |
| 소리 | `docs/design/scene-fill/audio.json`(새), `docs/design/scene-fill/audio-registry/<소리 ID>.json`(새), `renpy/phase3-year-runtime/game/audio/*.ogg` | 6절 |
| (읽기만) | `scenes.json`의 `present`·`choiceAxis`·`kind`·사건 날짜, `lines/score-table.json`, 계산기 데이터 | 바꾸려면 사건 설계·계산기 PR(지금 방식) |
| (만들어짐) | `db/seed/*.jsonl` 중 `seed-scenes`가 맡는 행, 그림·소리 `asset`·`asset_revision`·`scene` 행, `game/data/year.json`·actor JSON, `docs/design/voice/reports/scene-fill-draft.*`, `docs/design/event-system/data/stage_ranges_prototype.csv` | `collab sync`가 다시 만든다(4절) |

**바꿔야 하는 지금 파일 모양 (2단계 구현):**

1. `scenes.json`의 `background` 칸을 `art.json`으로 옮긴다. 지금은 기획 글과 그림 선택이 한 파일이라 두 파트가 같은 파일을 쓴다. 검사 S006·S010과 `seed-scenes`가 `art.json`을 읽게 바꾼다.
2. `backgrounds.json`을 항목마다 파일(`backgrounds/<ID>.json`)로 나눈다. 그림 담당 둘이 동시에 배경을 더해도 같은 파일 끝을 고치지 않는다. 새 소리 등록표는 처음부터 항목마다 파일.
3. 대사 줄에 안정 열쇠 `key`를 더한다(예: `k7f3a`). 지금 줄은 배열 순서뿐이라, 기획이 줄을 끼우면 소리 신호(효과음 위치)가 엉뚱한 줄로 밀린다. 열쇠는 명령이 한 번 붙이고 다시 쓰지 않는다(지운 열쇠 재사용 금지). 게임 줄 ID(`…line.001`)는 지금처럼 순서로 만든다(문장 지문만 바뀜, 세이브 영향 없음).
4. 기획이 날씨·시각을 바꾸면 배경과 어긋날 수 있다. 등록표 빛 꼬리표와 장면 칸을 비교하는 검사(제안 S012 「배경 빛 어긋남」, 경고)를 더해 그림 쪽 할 일로 보이게 한다.

### 3.2 같은 파트 안에서 부딪히지 않기

- 기획: 사건 파일이 넷으로 나뉘어 있다. 한 사람이 한 사건 파일을 맡는다(PR 제목에 사건 ID). 같은 사건을 둘이 고치면 git 충돌이 난다 — 그때만 사람이 고른다.
- 그림·소리: 항목마다 파일이라 새 항목끼리 부딪히지 않는다. `art.json`·`audio.json`은 장면 ID 순서로 한 장면 한 덩어리로 써서(명령이 정렬), 다른 장면을 고친 두 PR은 git이 자동으로 합친다.

## 4. 고친 것이 게임까지 가는 길

### 4.1 저장하면 게임에 들어간다 (중심 고리)

지금 게임은 시작할 때 `game/data/year.json`을 읽어 진행 엔진의 카탈로그를 만든다(`script.rpy` init, `narrative_loader.build_annual_catalog`). Unity 저장은 원고의 원본 장면에 텍스트 패치만 적용하고, 검사를 거쳐 내보내기를 한 번 호출한다. 내보내기 소유 파일은 포맷 5 확장에 따라 늘 수 있으므로 `collab sync`는 `game/data/` 전체를 이전 정상본으로 보관·복원한다.

```mermaid
flowchart LR
  E["Unity 대사 창<br/>저장"] --> AP["collab apply --part writing --patch<br/>원본 장면의 텍스트만 고침"]
  AP --> CK{"검사<br/>형식 → 말투 → 점수 규칙 → 장면"}
  CK -- 실패 --> ER["Unity에 사유 코드<br/>게임 파일은 그대로 (마지막 통과 판)"]
  CK -- 통과 --> SY["collab sync (자동)<br/>seed-scenes → yeardb export"]
  SY --> YJ["game/data/year.json<br/>= 게임 엔진 입력"]
  YJ --> GC["yeardb check · save_compat check"]
  GC --> PV["Ren'Py 장면 미리보기 모드<br/>진짜 진행 엔진 · 저장·해금 없음"]
  PV --> SC["그 장면이 게임 화면에 열림<br/>열려 있었으면 다시 읽고 그 장면 처음부터"]
  SC -. 다시 고침 .-> E
```

| 단계 | 무엇 | 있나 |
|---|---|---|
| 저장 | Unity는 `list`의 `rows`로 모든 문장을 보여 주고, 바뀐 줄만 `apply --part writing --patch`로 보낸다. 그림·소리도 `apply --part …`를 부른다 | 코드 반영, Unity 실행 검증 대기 |
| 검사 | 그 파트 검사. 실패면 원고는 저장되지만 `sync`를 하지 않아 게임 파일이 바뀌지 않는다 | 검사들은 있음(`voice scene-report`, `eventsys scenes`·`ranges --check`) |
| 반영 | `seed-scenes` → `yeardb.py export` 한 번 → `yeardb.py check`·`save_compat.py check`. 실패하면 `game/data/` 전체, `db/seed/`, 말투 보고·범위 CSV를 이전 바이트로 복원한다 | 코드 반영, 포맷 5 확장과 함께 검증 필요 |
| 게임에서 열기 | **장면 미리보기 모드(새, 개발용)**: 지금 있는 개발용 「서사 모듈 검토」(`module_review.rpy`)와 같은 방식이다 — 같은 진행 엔진(`p2_core`)을 쓰고, 저장·엔딩 해금을 만들지 않으며, 끝나면 개발 메뉴로 돌아간다. 다른 점은 사건 하나를 Unity가 고른 장면 ID로 바로 연다는 것 | 2a에서 만듦 |
| 다시 읽기 | 기존 미리보기 프로세스 그룹을 종료하고 새 프로세스로 같은 장면을 연다. 열린 게임 안에서 스크립트를 다시 읽는 경로는 사용하지 않는다 | 코드 반영, 실제 실행 검증 대기 |

**장면 미리보기 모드에서 고를 수 있는 것(개발용 상태, 진짜 세이브 아님):**

- 등장 히로인마다 호감 값(0~100) → 단계 비트(★)의 단계별 반응, 해요체/반말 변형이 게임에서 어떻게 나오는지 바로 본다. 기본값은 계산기 범위(`ranges.rows()`)의 그 장면 아래 끝·위 끝 중 고름.
- 앞 사건 기억(3월에 누구와 걸었나, 5월 공연 옆자리) 켜고 끄기 → 기억 비트(5월 b2 등)의 꺼내기 선택지.
- 선택지를 고르면 반응까지 보고 다음 장면으로 이어 가거나 같은 장면을 다시 연다.

**지키는 것:**

- 미리보기 모드는 `config.developer`일 때만 열리고, 출시 빌드에서는 그 파일을 빼도록 분류한다(`build.classify`). 플레이어 세이브 칸에 쓰지 않는다.
- 미리보기가 보여 주는 것은 Unity가 흉내 낸 화면이 아니라 게임이 실제로 읽는 `year.json`과 같은 엔진이다. 그래서 「Unity에서는 됐는데 게임에서는 다르다」가 생기지 않는다.
- 다른 담당자의 게임: 고친 사람 컴퓨터의 `year.json`만 바뀐다. 함께 보려면 PR → Founder 병합 → 「main 받기」. PR은 반영 결과(`year.json`)까지 담으므로 main에 들어가는 순간 main의 게임이 바뀐다(7절).

**모르는 것(2a에서 실제로 확인):** 저장 → 게임 화면까지 걸리는 시간(`seed-scenes`·`export`·검사 실행 시간, 재지 않음). Ren'Py가 열린 채로 다시 읽을 때 `year.json`을 새로 읽는지(설계상 init이 다시 돌면 읽는다. 실제 확인 전), 안 되면 게임을 닫고 그 장면으로 다시 띄우는 쪽으로 한다.

### 4.2 명령과 검사 순서

```mermaid
flowchart LR
  U["Unity 창<br/>장면 그림 · 대사 · 소리"] -->|"버튼 = 명령"| C["python3 -m db.tools.collab<br/>(새, 쓰기와 규칙은 여기만)"]
  C --> F["원고·등록표 파일<br/>파트 범위 검사"]
  F --> K1["형식 검사<br/>모양 · 자리 토큰 · 등장한 사람만 말함 · 선택지 3"]
  K1 --> K2["말투 검사<br/>voice scene-report"]
  K2 --> K3["점수 규칙<br/>선택지 열쇠 = score-table · 계산기 데이터 그대로"]
  K3 --> K4["장면 검사<br/>eventsys scenes S001~S012"]
  K4 --> K5["범위 최신<br/>eventsys ranges --check"]
  K5 --> SS["seed-scenes<br/>시드 행 다시 만들기"]
  SS --> EX["yeardb export<br/>year.json"]
  EX --> CK["yeardb check · save_compat check<br/>자산 해시 · 권리 · 세이브 지문"]
  CK --> R["Ren'Py 게임"]
  K1 -. 실패 .-> U
  K2 -. 실패 .-> U
  K4 -. 실패 .-> U
```

| 명령 (2단계에서 만듦) | 하는 일 | 지금 있는 것을 부름 |
|---|---|---|
| `collab art set-background --scene <장면 ID> --bg <배경 ID>` | `art.json` 한 칸 | — |
| `collab art add-background --file <원본> --id <배경 ID> …권리 칸` | 원본 해시 기록, 1600×900 게임 사본, 등록표 항목. 원본은 git에 넣지 않음 | `make_scene_assets.py`와 같은 크기·방식 |
| `collab list` | 장면 원본의 모든 편집 가능 문자열을 JSON pointer `rows`로 제공(그룹·화자·화자 경로 포함). 새 중첩 칸도 자동 포함 | `lines/*.json` |
| `collab writing patch --scene <ID> --file <patch.json>` | 원본 장면에 문자열·화자 변경, 대사 줄 배열 추가·삭제만 적용. 경로·중첩 모양·선택지 열쇠 검사 뒤 기록 | `lines/*.json` |
| `collab apply --part writing --scene <ID> --patch <patch.json>` | Unity 저장 호출: 패치 → 검사 → 동기화 → 게임 장면. `--file`의 전체 장면 입력도 중첩 모양이 같아야 함 | `writing patch`, `voice scene-report`, `seed-scenes` |
| `collab sound set-scene` · `add-cue` · `add-audio` | `audio.json`·소리 등록표·게임 사본 | — |
| `collab check --part art\|writing\|sound [--guard]` | 그 파트 검사. `--guard`를 켜면 파트 범위 밖 수정 파일도 실패 | `eventsys scenes`, `voice scene-report` |
| `collab sync` | 생성 파일 재생성. 실패하면 새로 생긴 파일을 지우고 보관한 전체 디렉터리·보고를 복원 | `eventsys seed-scenes` → 말투 보고 → 필요할 때 범위 → `yeardb.py export` 한 번 → 두 검사 |
| `collab preview --scene <장면 ID>` | 정지 합성 그림(5절) | `mock/make_mock.py`의 합성 방식 |
| `collab shot --scene <장면 ID>` | Ren'Py 스크린숏 한 장(5절) | Ren'Py SDK |

검사 결과는 Unity 창에 사유 코드와 함께 그대로 보인다(Unity가 다시 판정하지 않음). 실패면 원고는 고쳐진 채 남고 `sync`는 하지 않는다 — 고쳐서 다시 검사한다. Unity는 저장 중 진행 표시를 띄우며, Python 3.10 이상과 SDK 경로를 에디터 설정에서 지정할 수 있다.

## 5. 파트별 미리보기

**기준은 게임 장면(4.1)이다.** 아래 ①②④는 보조다.

| 단계 | 무엇 | 누가 쓰나 | 정확도 |
|---|---|---|---|
| ⓪ 게임 장면 미리보기 모드 (4.1) | 저장하면 진짜 게임이 그 장면을 연다. 호감 값·기억을 골라 변형을 본다 | 셋 다. 저장할 때마다 | **게임과 같음** |
| ① Unity 창 안 즉시 보기 | 1600×900 판에 배경 + 등장 초상(목업 배치: 540×720, 위 240, 가운데 320·800·1280) + 이름표 색 + 대사 상자 + 정보 띠. 그림 파일은 저장소에서 바로 읽는다(Unity 자산으로 가져오지 않음) | 셋 다. 고치는 즉시 | 대략. 글꼴·줄바꿈은 Ren'Py와 다를 수 있다 |
| ② 정지 합성 그림 | `collab preview`가 Pillow로 [목업](../scene-fill/mock/m03-b5.jpg)과 같은 방식으로 한 장(게임 사본 초상을 써서 git 밖 원본 없이도 됨) | 그림·기획, PR에 붙일 그림 | 목업 수준(Founder가 본 기준 그림과 같은 합성) |
| ③ Ren'Py 스크린숏 | `collab shot`이 ⓪과 같은 장면 미리보기 모드로 열어 한 장 찍고 닫음. 한 번에 한 프로세스, 시간 제한 | PR에 붙일 그림 | 게임과 같음 |
| ④ 소리 이어 듣기 | Unity 창이 장면 순서대로 음악·환경음·효과음 신호를 줄 넘김 버튼에 맞춰 튼다 | 소리 | 실제 게임 타이밍은 Ren'Py(6절 구현 뒤) |

⓪·③은 지금 없다. 장면 채우기 때 쓴 캡처 스크립트는 임시였고 지웠다(장면 채우기 README 10.6). 2a에서 장면 미리보기 모드를 정식으로 만들고 ③도 그것을 쓴다. 장면 채우기 때 Ren'Py가 화면을 못 그리고 멈춘 일이 있었다(README 10.9·10.10) — 시간 제한과 프로세스 닫기를 필수로 둔다.

## 6. 소리 칸과 Ren'Py 재생 계약 (제안)

지금 게임 소리는 첫 화면과 새 게임 시작에 `audio/quiet-pages.ogg`(직접 만든 합성음, `scripts/create_music.py`) 하나가 계속 도는 것뿐이다. 장면별 소리 칸은 어디에도 없다. 시드 `asset.kind`에는 이미 `audio`가 있고(`asset.audio.quiet_pages` 1행), 자산 ID 규칙도 `asset.audio.*`를 받는다.

### 6.1 원고 칸: `docs/design/scene-fill/audio.json` (소리 파트)

```json
{
  "schema": "scenefill.audio.v1",
  "scenes": {
    "m03.b5": {
      "bgm": {"audioID": "audio.bgm.spring_dusk", "fadeInMs": 1500},
      "ambience": {"audioID": "audio.amb.campus_evening", "volume": 0.6},
      "cues": [
        {"lineKey": "k7f3a", "sfx": "audio.sfx.phone_buzz", "captionKo": "(휴대폰 진동)"}
      ]
    },
    "m03.b6": {"bgm": "keep", "ambience": null}
  }
}
```

| 칸 | 값 | 뜻 |
|---|---|---|
| `bgm` | 없음 · `"keep"` · `null` · `{audioID, fadeInMs, fadeOutMs}` | 없음 = `"keep"`: 앞 장면 음악을 그대로 둔다. `null`: 서서히 끈다. 같은 곡이면 다시 시작하지 않는다 |
| `ambience` | 없음 · `null` · `{audioID, volume}` | 장소 소리(바람·사람 소리·비). **없음 = 끈다**(장소가 바뀌면 소리도 바뀌므로) |
| `cues[]` | `lineKey`, `sfx`, `captionKo`(선택) | 그 대사 줄이 나올 때 효과음 한 번. 열쇠는 3.1의 대사 줄 `key`. 뜻이 있는 소리(진동·노크)는 `captionKo`로 글자 안내 |
| 마무리·도입 | 같은 모양 | 장면 ID는 `scenes.json`과 같다 |

소리 등록표(`audio-registry/<소리 ID>.json`): `audioID`, `kind`(bgm·ambience·sfx), `file`, `sha256`, `bytes`, `durationMs`, `loop`(bgm·ambience는 참), `loudness`(측정값 기록, 기준은 검토할 것), 권리 칸(8절). 원본(wav 등)은 git 밖(F30 방식) `/Users/yuminseog/loom_hq/storage/miyeonsi/audio/`, 게임 사본은 `game/audio/<소리 ID>.ogg`.

### 6.2 시드와 내보내기

- `collab sync`의 `seed-scenes`가 장면 소리를 장면 사건의 `event.extra_json.audio`로 옮긴다(지금 `sceneInfo`와 같은 길). 줄 열쇠는 그때 게임 줄 ID로 바꾼다. 소리 파일은 `asset`(`kind = 'audio'`)·`asset_revision` 행으로 등록한다.
- 내보내면 `year.json` `events[].audio`. 표(`event_audio` 등)로 올리는 것은 판 5 내보내기 때 함께 정한다. 이번 제안은 마이그레이션이 필요 없다.
- 내보내기 검사(새 자산 코드): 소리 ID가 등록돼 있음, 게임 사본 해시 일치, `cues[].lineKey`가 실제 줄을 가리킴, 출시 채널은 권리 미확인 소리를 막음(그림의 A003과 같음).

### 6.3 Ren'Py 재생 계약

| 규칙 | 내용 |
|---|---|
| 채널 | `music`(배경 음악, 기존), `ambience`(새로 등록, 반복, 효과음 음량 조절에 묶음), `sound`(효과음, 기존) |
| 언제 | 장면 사건이 시작될 때 `bgm`·`ambience`를 정하고, `cues`는 그 줄이 화면에 나올 때 한 번 |
| 소리는 상태가 아님 | 소리는 RunState·세이브에 쓰지 않는다. 화면이 지금 사건과 줄에서 계산한다. 그래서 점수·흐름·결론에 영향이 없다 |
| 불러오기 | 지금 사건의 `bgm`·`ambience`를 다시 계산해 튼다. 효과음은 다시 울리지 않는다 |
| 되돌리기·대화 기록·회상 | 효과음을 다시 울려도 상태는 바뀌지 않는다(표시는 보상이 아님) |
| 소리 칸 없는 사건 | 지금처럼 `quiet-pages`가 이어진다 |
| 파일 없음 | 내보내기 검사가 먼저 막는다. 그래도 없으면 게임은 멈추지 않고 소리 없이 진행하며 기록만 남긴다 |
| 접근성 | 기존 음악·효과음 음량 설정을 따른다. `captionKo`가 있는 효과음은 글자로도 보인다 |
| 세이브 | `events[].audio`는 문장 지문(T)으로 분류한다(`sceneInfo`와 같음). 구조 지문 변화 없음, 옛 세이브 그대로 열림 |

## 7. 개발자가 아닌 사람의 git 진행

```mermaid
flowchart TB
  M["main (Founder만 병합)"] --> B1["art/2026-12-01-m05-배경"]
  M --> B2["writing/2026-12-01-m07-대사"]
  M --> B3["sound/2026-12-01-m03-음악"]
  B1 --> P1["PR: 그림"]
  B2 --> P2["PR: 기획"]
  B3 --> P3["PR: 소리"]
  P1 --> R["Founder 검토 · 하나씩 병합"]
  P2 --> R
  P3 --> R
  R --> M
  R -. 다음 PR이 뒤처지면 .-> CU["Unity 「main 따라잡기」<br/>만들어지는 파일만 부딪히면 sync로 자동 해결<br/>원고 파일이 부딪히면 멈추고 사람에게"]
```

- **도구:** GitHub Desktop(버튼으로 브랜치·커밋·PR). Unity 창의 「검사·반영」 판이 브랜치 이름, 바뀐 파일, 파트 범위 밖 파일을 보여 준다. 저장소는 비공개라 담당자마다 GitHub 접근 권한이 필요하다 — **권한 주기는 Founder 결정**(이 설계가 주지 않음).
- **브랜치 이름:** `art/…`, `writing/…`, `sound/…` + 날짜 + 짧은 설명. 항상 최신 main에서 만든다.
- **커밋 전:** `collab check --part <파트>`가 통과해야 한다(Unity 버튼). 범위 밖 파일이 바뀌어 있으면 실패하고 어떤 파일인지 보여 준다.
- **PR:** 설계 PR과 같은 [PR 본문 양식](../../templates/PR_BODY.md)을 쓰되, 담당자 PR은 짧은 판(「무엇」, 미리보기 그림 ②, 검사 결과, 권리 칸)을 Unity가 채워 준다. 병합은 Founder만, 하나씩.
- **만들어지는 파일:** **각 PR이 `collab sync` 결과(`year.json`까지)를 담는다**(권장). Founder 목적(「고치면 바로 게임에 반영」)대로, PR이 병합되는 순간 main의 게임이 바뀌고 다른 담당자는 「main 받기」만 하면 된다. 4.1 고리가 저장할 때마다 이미 `sync`를 돌리므로 담당자가 따로 할 일은 없다. 앞 PR이 병합돼 시드·`year.json`이 부딪히면, 「main 따라잡기」가 main을 합치고 부딪힌 파일이 **만들어지는 파일뿐이면** `sync`를 다시 돌려 해결한다. 원고 파일(3.1의 파트 파일)이 부딪히면 멈추고 사람이 고른다. 다른 방법은 「검토할 것」 3번.
- **큰 파일:** 원본 그림·소리는 git 밖(F30). 게임 사본만 git(배경 jpg 약 0.3~0.4 MB, ogg는 곡마다 수 MB 예상). 지금 규모에는 Git LFS가 필요 없다고 본다. 바깥 담당자의 원본을 git 밖 저장소로 넘기는 길은 아직 없다 — 「검토할 것」 4번.

## 8. 자산 권리 칸

그림·소리 등록표 항목과 시드 `asset_revision`(이미 있는 열)에 같은 칸을 둔다.

| 칸 | 값 | 시드 열 |
|---|---|---|
| `creator` | 만든 사람·도구 | `creator` |
| `sourceKind` | `generated` · `commissioned` · `procedural` · `member_reference` · `third_party` | `source_kind` |
| `licenseTerms` | 이용 조건 요약(라이브러리 이름·라이선스 이름) | `license_terms` |
| `licenseProof` | 증빙 위치(계약서·영수증·라이선스 글). 개인 정보가 있으면 git 밖 경로만 | (새, `generator_json` 안) |
| `attribution` | 표기해야 하는 글(없으면 빈칸) | (새, `generator_json` 안) |
| `generator` | 생성 도구·모델·노력·실행 ID(생성일 때) | `generator_json` |
| `references` | 입력으로 쓴 참고 자료 + sha256(제3자 자료면 표시) | `generator_json` |
| `derivedFrom` · `replacedReason` | 바꾼 그림이면 앞 자산과 이유 | `derived_from`, `replaced_reason` |
| `rightsStatus` | `unknown` · `private_only` · `cleared_for_release` · `blocked` | `rights_status` |

- **Unity 명령은 `unknown`·`private_only`만 쓸 수 있다.** `cleared_for_release`는 Founder가 정하고 결정 기록과 함께 바꾼다(명령은 이 값 쓰기를 거절).
- 출시 채널 내보내기는 이미 권리 미확인 자산을 막는다(A003). 소리도 같은 검사에 넣는다.
- 장면 채우기 배경 26장의 권리 상태(「Founder-commissioned generation, release clearance not yet confirmed」, 제3자 참고 그림 입력)는 나눈 등록표로 그대로 옮긴다.

## 9. Unity 프로젝트 자리와 게임 빌드에서 빼기

```
tools/unity-editor/
  Assets/Editor/MiyeonsiCollab/   ← 에디터 창 C# (Editor 폴더라 Unity 플레이어 빌드에 안 들어감)
  Packages/manifest.json          ← 최소 패키지
  ProjectSettings/                ← ProjectVersion.txt(에디터 판 고정)
  README.md                       ← 여는 법, 필요한 것(Python 3, Pillow)
  .gitignore                      ← Library/ Temp/ Obj/ Logs/ UserSettings/ *.csproj *.sln
```

- **저장소 데이터를 Unity 자산으로 가져오지 않는다.** 창이 `../../` 기준 경로로 파일을 바로 읽고 그린다(그림은 바이트로 읽어 텍스처, 소리는 파일 경로로 재생). 그래서 `docs/`·`renpy/`에 Unity `.meta` 파일이 생기지 않고, 그림이 두 벌 생기지 않는다.
- **게임 빌드에서 빠진다.** Ren'Py 빌드는 `renpy/phase3-year-runtime/`만 묶는다(`build_pc.sh`). `tools/`는 그 밖이다. Unity로 게임을 빌드하는 일은 없다.
- 장면 미리보기 모드(4.1)만 게임 폴더 안 개발용 파일이다. `config.developer`일 때만 열리고 출시 빌드 분류에서 뺀다.
- 담당자 컴퓨터에 필요한 것: Unity 에디터(같은 판), Python 3(+ 미리보기용 Pillow), GitHub Desktop, **Ren'Py SDK 8.5.3**(저장하면 게임 장면이 열리려면 필수. 설치가 아니라 압축을 푸는 SDK지만 담당자 컴퓨터마다 둔다).

## 10. 단계

### 구현 상태 (2026-11-26)

| 항목 | 상태 |
|---|---|
| `collab` 목록·파트 쓰기·검사·동기화·실행 명령 | 코드 반영, 실행 검증 대기 |
| `art.json` 분리, 장면 BGM·환경음 칸, 내보내기 | 코드 반영 |
| Ren'Py 개발용 장면 미리보기·일반 사건 소리 재생 | 코드 반영, 실제 화면·오디오 검증 대기 |
| Unity 6.3 에디터 창 4개와 batch self test | 프로젝트 코드 반영, Unity 실행 검증 대기 |
| 중첩 원고 필드 보존, Python 경로 설정, 포맷 5 출력 전체 복원 | 리뷰 1차 수정 코드 반영, 실행 검증 대기 |
| 줄별 소리 신호·줄 열쇠·배경 등록표 항목별 파일·S012 빛 꼬리표 | 이번 단계 밖 |

이 표가 현재 범위다. 앞 절의 줄별 신호·등록표 분할·캡처 명령 설명은 다음 단계 제안이며 이번 구현 기능으로 해석하지 않는다.
장면의 배경을 바꾼 뒤 이전 배경이 등록표에 남아도 저장이 막히지 않게 S006은 등록 ID 참조만 검사한다. 미사용 등록 배경은 추후 다른 장면에 다시 쓸 수 있다.

| 단계 | 무엇 | 누가 | 필요한 Founder 결정 |
|---|---|---|---|
| 1 (이 PR) | 설계와 설치 확인 | Claude | 이 설계 검토 |
| 2a | `db/tools/collab` 명령·시험, **저장 → 검사 → `year.json` → 게임 장면 고리(4.1)와 Ren'Py 장면 미리보기 모드**, 3.1의 파일 나누기(`art.json`, 등록표 항목 파일, 줄 열쇠), S012, 소리 칸·내보내기·Ren'Py 재생 계약 구현 | Codex Sol(구현), 시험 Codex Luna, Ren'Py는 장면 하나만 | 「검토할 것」 2·3·5 |
| 2b | Unity 설치, `tools/unity-editor/` 에디터 창(명령을 부르는 얇은 화면), 캡처 진입점(`collab shot`) | Codex Sol | 「검토할 것」 1(설치) |
| 3 | 담당자 맞이: 저장소 권한, 안내서, 시험 PR 하나씩 | 커맨더 + 담당자 | 저장소 권한 주기, 4 |

2a는 Unity 없이도 쓸모가 있다: 원고 파일을 저장하고 `collab apply`를 부르면 같은 고리로 게임 장면이 열린다. Unity 창(2b)은 그 고리 앞에 붙는 화면이다. 2b가 늦어지거나 C(브라우저)를 고르더라도 2a는 그대로 쓴다.

## 11. 아직 하지 않은 것 · 모르는 것

- 엔진·패키지 설치, Unity 프로젝트 파일, 명령 코드, 데이터 모양 변경: 하지 않음(1단계).
- Unity 판·라이선스·설치 용량: 바깥 확인 안 함.
- 담당자 컴퓨터(맥/윈도)·Unity 경험: 모름. 윈도라면 Python 설치 안내가 더 필요하다.
- 장면마다 표정·자세를 바꾸는 것(그림 `portraits` 칸)은 지금 런타임이 못 한다(장면 채우기 단순화 4번·H8). 이 설계는 칸 자리만 두고, 런타임 일은 따로 정한다.
- Ren'Py 실행·검사: 이 PR은 게임·데이터를 바꾸지 않아 돌리지 않았다.
- 저장 → 게임 장면까지 걸리는 시간, 열린 게임의 다시 읽기가 `year.json`을 새로 읽는지: 2a에서 실제로 잰다(4.1).

## 문서

- [ADR-0002 (proposed)](../../adr/0002-unity-collab-editor.md) · [ADR-0001](../../adr/0001-renpy-pc-demo.md)
- [장면 채우기 README](../scene-fill/README.md) · [세이브 계약](../runtime-save-contract/README.md) · [말투 설계](../voice/README.md)
- [위키: 파일 하나 파트 하나](../../wiki/rules/part-ownership.md)
- [설계도 장](../../design-book/parts/unity-collab.md)
