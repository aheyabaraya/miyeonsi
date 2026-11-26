# Unity 협업

## 한눈에

**Unity에서 고쳐 저장하면, 검사를 통과하는 즉시 게임 엔진이 읽는 `game/data/year.json`이 다시 만들어지고 진짜 게임(Ren'Py)이 그 장면을 바로 연다.** 검사에 실패하면 게임 파일은 바뀌지 않는다. Unity는 게임이 아니라 같은 데이터를 고치는 편집기다(제안 ADR-0002). Founder 보충(2026-11-26): 「Unity로 대사를 고치면 바로 게임에 반영되는 협업 구조가 목적. 게임 실행 엔진과 연결돼야 한다.」 고치는 일과 규칙은 저장소의 Python 명령(`db.tools.collab`, 2단계에서 만듦) 한 곳에 두고, Unity 창은 그 명령을 부르는 버튼과 미리보기다. 파일 하나는 한 파트만 쓴다.

기준: `impl/unity-collab-2a`의 2a·2b 코드. Python 명령, Unity 프로젝트, Ren'Py 개발용 미리보기, `art.json`·`audio.json`을 반영했다. Unity·Ren'Py 실제 실행 검증은 아직 하지 않았다. 아래 도표의 항목별 배경 등록 파일, 줄 열쇠, 줄별 효과음, S012는 다음 단계 제안이다.

```mermaid
flowchart LR
  subgraph UNITY["Unity 에디터 (tools/unity-editor, 게임 빌드 밖)"]
    WA["장면 그림 창"]
    WW["대사 창"]
    WS["소리 창"]
    WC["검사·반영 판"]
  end
  WA --> CMD
  WW --> CMD
  WS --> CMD
  WC --> CMD
  CMD["python3 -m db.tools.collab<br/>쓰기 · 파트 범위 · 검사"] --> SRC["원고 · 등록표<br/>art.json · lines · audio.json"]
  SRC --> CHK["형식 → 말투 → 점수 규칙<br/>scenes · ranges --check"]
  CHK --> SYNC["seed-scenes → export<br/>yeardb check · save_compat"]
  SYNC --> YJ["game/data/year.json<br/>게임 엔진 입력"]
  YJ --> GAME["Ren'Py 장면 미리보기 모드<br/>진짜 엔진으로 그 장면을 연다"]
  GAME -. 다시 고침 .-> UNITY
```

## 저장하면 게임에 들어간다

게임은 시작할 때 `game/data/year.json`을 한 번 읽어 진행 엔진을 만든다(`script.rpy` init). 연결점은 이 파일 하나다.

```mermaid
flowchart LR
  E["Unity 대사 창<br/>저장"] --> AP["collab writing apply"]
  AP --> CK{"검사<br/>형식 → 말투 → 점수 규칙 → 장면"}
  CK -- 실패 --> ER["Unity에 사유 코드<br/>게임 파일 그대로"]
  CK -- 통과 --> SY["collab sync (자동)<br/>seed-scenes → yeardb export"]
  SY --> YJ["game/data/year.json"]
  YJ --> GC["yeardb check · save_compat check"]
  GC --> PV["장면 미리보기 모드<br/>p2_core 그대로 · 저장·해금 없음"]
  PV --> SC["그 장면이 열림<br/>열려 있었으면 다시 읽고 처음부터"]
  SC -. 다시 고침 .-> E
```

| | 내용 |
|---|---|
| 장면 미리보기 모드 (새, 개발용) | 지금 있는 개발용 「서사 모듈 검토」(`module_review.rpy`)와 같은 방식: 같은 진행 엔진, 저장·엔딩 해금 없음. Unity가 고른 장면 ID로 바로 연다 |
| 미리보기에서 고르는 것 | 등장 히로인 호감 값(단계별 반응·해요체/반말 변형 확인, 기본값은 계산기 범위의 아래·위 끝), 앞 사건 기억 켜고 끄기 |
| 다른 담당자·main | PR이 `year.json`까지 담아서 병합되는 순간 main의 게임이 바뀐다. 다른 담당자는 「main 받기」 |
| 출시 빌드 | 미리보기 모드는 `config.developer`일 때만, 출시 빌드 분류에서 뺀다. 플레이어 세이브에 쓰지 않는다 |
| 모르는 것 (2a에서 잼) | 저장 → 화면까지 걸리는 시간. 열린 게임이 다시 읽기로 `year.json`을 새로 읽는지(안 되면 닫고 그 장면으로 다시 띄움) |

| 파트 | Unity에서 되는 것 | 안 되는 것 · Ren'Py가 필요 |
|---|---|---|
| 그림 | 장면마다 배경 고르기, 새 배경 넣기(게임 사본·등록표·권리), 히로인 기본 초상을 새 판으로 → 저장하면 게임 장면에 | 실제 모습은 바로 열리는 게임 장면에서. 장면마다 표정·자세 바꾸기는 지금 런타임이 못 함. 배역의 그림 주인은 Founder 결정 |
| 기획 | 대사·질문·선택지 글·반응·마무리, 상황·분위기 글 → 저장하면 검사 뒤 게임 장면에. 호감 값을 골라 변형 확인 | 선택지 수·점수·등장·흐름은 사건 설계·계산기 PR |
| 소리 | 장면 음악·환경음, 줄마다 효과음, Unity 안에서 이어 듣기 → 저장하면 게임 장면에 | 지금 게임은 장면별 소리를 안 튼다. Ren'Py 재생 계약 구현이 먼저(2a) |

## 파일 하나, 파트 하나

```mermaid
flowchart LR
  subgraph ART["그림"]
    A1["art.json (새)<br/>장면 → 배경 · (제안) 초상 변형"]
    A2["backgrounds/배경ID.json<br/>항목마다 파일 · 빛 꼬리표"]
    A3["game/images/<br/>backgrounds · portraits"]
  end
  subgraph WR["기획"]
    W1["lines/사건ID.json<br/>줄 열쇠 key (새)"]
    W2["scenes.json 글 칸<br/>상황 · 분위기 · 자리 역할 · 시각 · 날씨"]
  end
  subgraph SD["소리"]
    S1["audio.json (새)<br/>bgm · ambience · cues"]
    S2["audio-registry/소리ID.json (새)"]
    S3["game/audio/*.ogg"]
  end
  subgraph RO["읽기만"]
    R1["present · choiceAxis · 선택지 수<br/>score-table · 계산기 데이터"]
  end
  subgraph GEN["명령이 다시 만듦"]
    G1["시드 장면 사건 행 · 자산 행"]
    G2["year.json · actor JSON"]
    G3["말투 보고 · 범위 CSV"]
  end
  ART --> GEN
  WR --> GEN
  SD --> GEN
  RO --> GEN
```

| 지금 모양 | 바꿀 것 (2단계) | 왜 |
|---|---|---|
| `scenes.json`에 기획 글과 `background`가 함께 | `background` → `art.json` | 두 파트가 한 파일을 쓰지 않게 |
| `backgrounds.json` 한 파일 | 항목마다 파일 | 그림 담당 둘이 동시에 더해도 안 부딪힘 |
| 대사 줄은 배열 순서뿐 | 줄마다 안정 열쇠 `key` | 기획이 줄을 끼워도 효과음 신호가 제 줄에 남음 |
| 날씨·시각과 배경 빛 대조 없음 | 등록표 빛 꼬리표 + 검사 S012(경고) | 기획이 날씨를 바꾸면 그림 할 일로 보임 |

`collab check --part <파트>`는 파트 범위 밖 파일이 바뀌어 있으면 실패한다.

## 미리보기

| | 무엇 | 정확도 |
|---|---|---|
| ⓪ 게임 장면 미리보기 모드 | 저장하면 진짜 게임이 그 장면을 연다 | **게임과 같음 (기준)** |
| ① Unity 창 | 1600×900 판에 배경 + 초상(목업 배치 540×720, 가운데 320·800·1280) + 이름표 색 + 대사 상자. 저장소 그림을 바로 읽음(Unity 자산으로 안 가져옴) | 대략 |
| ② 정지 합성 | `collab preview`: 목업 `make_mock.py`와 같은 합성, 게임 사본 초상 사용 | Founder가 본 목업 수준 |
| ③ Ren'Py 스크린숏 | `collab shot`: 장면 하나로 바로 가서 한 장, 닫기. 한 번에 하나, 시간 제한 | 게임과 같음 |
| ④ 소리 이어 듣기 | 장면 순서대로 줄 넘김에 맞춰 | 실제 타이밍은 Ren'Py |

⓪·③은 아직 없다(장면 채우기 때 임시 캡처 스크립트는 지움). ③도 ⓪의 미리보기 모드로 연다.

## 소리 칸과 재생 계약 (제안)

```mermaid
flowchart LR
  AJ["audio.json<br/>장면 → bgm · ambience · cues(lineKey)"] --> SS["seed-scenes"]
  AR["audio-registry · game/audio/*.ogg"] --> SS
  SS --> EJ["event.extra_json.audio<br/>lineKey → 게임 줄 ID"]
  EJ --> YJ["year.json events[].audio<br/>문장 지문(T)"]
  YJ --> RP["Ren'Py"]
  RP --> CH1["music: 사건 시작, 같은 곡이면 이어짐"]
  RP --> CH2["ambience (새 채널): 장소마다, 없으면 끔"]
  RP --> CH3["sound: 그 줄이 나올 때 한 번"]
```

| 규칙 | 내용 |
|---|---|
| `bgm` | 없음·`"keep"` = 앞 곡 유지, `null` = 서서히 끔, 같은 곡이면 다시 시작 안 함 |
| `ambience` | 없음 = 끔(장소 소리) |
| `cues` | 대사 줄 열쇠 + 효과음, 뜻이 있는 소리는 `captionKo` 글자 안내 |
| 상태 | 소리는 RunState·세이브에 쓰지 않는다. 불러오면 음악·환경음은 다시 계산, 효과음은 안 울림 |
| 세이브 | 문장 지문(T)만. 구조 지문 그대로, 옛 세이브 열림 |
| 소리 칸 없는 사건 | 지금처럼 `quiet-pages` |
| 검사 | 등록된 소리, 사본 해시, 열쇠가 실제 줄, 출시 채널은 권리 미확인 막음 |

## git 진행

```mermaid
flowchart TB
  M["main (Founder만 병합)"] --> B1["art/…"]
  M --> B2["writing/…"]
  M --> B3["sound/…"]
  B1 --> PR["PR마다 collab check + sync 결과<br/>미리보기 그림 · 권리 칸"]
  B2 --> PR
  B3 --> PR
  PR --> F["Founder 하나씩 병합"]
  F --> M
  F -. 뒤처진 PR .-> CU["main 따라잡기<br/>만들어지는 파일만 부딪힘 → sync로 자동<br/>원고 파일이 부딪힘 → 사람"]
```

- GitHub Desktop + Unity 「검사·반영」 판. 담당자마다 비공개 저장소 권한이 필요하다(Founder 결정).
- 원본 그림·소리는 git 밖(F30), 게임 사본만 git. 지금 규모에는 Git LFS 없이 된다고 본다.

## 권리 칸

`creator`, `sourceKind`, `licenseTerms`, `licenseProof`(새), `attribution`(새), `generator`, `references`, `derivedFrom`·`replacedReason`, `rightsStatus`. 시드 `asset_revision`에 이미 있는 열을 쓰고 새 칸은 `generator_json` 안. **Unity 명령은 `unknown`·`private_only`만 쓸 수 있다.** `cleared_for_release`는 Founder.

## Unity 프로젝트 자리

`tools/unity-editor/`(Assets/Editor 창, Packages, ProjectSettings, `.gitignore`로 Library·Temp·UserSettings 제외). Ren'Py 빌드는 `renpy/phase3-year-runtime/`만 묶어서 게임에 들어가지 않는다. 저장소 데이터 폴더에 `.meta` 파일이 생기지 않는다.

## 다른 길과 비용

| | 비용 | 판단 |
|---|---|---|
| A. Unity 편집기(권장) | 명령 + 창 3~4개, 사람마다 Unity 설치 | 질문에 답하고 병합된 검사·세이브를 그대로 씀 |
| B. Unity로 게임 이전 | `p2_core`·세이브 계약·화면 전부 재작성과 재증명, 옛 세이브 호환 끊김 | 이 질문에 불필요. ADR-0001을 뒤집는 별도 결정 |
| C. 브라우저 편집기 | 설치 없음, 미리보기 단순 | A와 같은 명령이라 나중에 바꿀 수 있음 |

## 이번에 바뀐 점

- (Founder 보충 반영) 중심을 「저장하면 게임에 들어간다」 고리로 바꿨다: 저장 → 검사 → `year.json` → 장면 미리보기 모드. 정지 합성은 보조로 내렸다. 담당자 PR은 `year.json`까지 담는 쪽으로 정했다(검토할 것 3). 담당자 컴퓨터에 Ren'Py SDK가 필요하다.

- 새 장. 설계 [unity-collab README](docs/design/unity-collab/README.md), [ADR-0002 (proposed)](docs/adr/0002-unity-collab-editor.md), 위키 [파일 하나 파트 하나](docs/wiki/rules/part-ownership.md).
- 제작 지도에 예정 노드 「Unity 협업 편집기」 하나.
- 코드·시드·`year.json`·세이브·게임 변경 없음. 플레이어에게 보이는 변화 없음.

## 검토할 것

1. **Unity 설치:** 이 Mac에 Unity Hub + 에디터를 설치할까? (남은 디스크 11 GiB. 판·라이선스는 설치 때 공식 문서로 확인) 아니면 2a(명령)만 먼저 하고 Unity는 담당자가 정해진 뒤에?
2. **방향:** A(Unity 편집기)로 갈까, C(브라우저 편집기)로 갈까? 두 길 모두 같은 명령을 쓴다.
3. **만들어지는 파일:** 담당자 PR이 `sync` 결과(시드·`year.json`)까지 담는다(Founder 보충에 맞춰 권장: 병합 = 게임 반영). 원고만 담고 커맨더가 반영 PR을 따로 여는 쪽을 원하면 알려 주세요.
4. **바깥 담당자의 원본 파일:** git 밖 저장소(지금 Founder Mac)로 어떻게 넘길까? (손으로 넘김 / 별도 비공개 저장소 / Git LFS)
5. **파일 나누기:** `background`를 `art.json`으로, 등록표를 항목 파일로, 대사 줄 열쇠 — 2단계에서 바꿔도 될까?
6. **소리 기준:** 음량 기준(라우드니스)과 형식(ogg) — 소리 담당이 정해지면 같이.
7. **담당자 컴퓨터의 Ren'Py SDK:** 저장하면 게임 장면이 열리려면 담당자마다 Ren'Py SDK 8.5.3이 필요하다. 그렇게 둘까?
8. **담당자 저장소 권한:** 비공개 저장소 접근을 누구에게 언제 줄까? (권한 주기는 이 설계가 하지 않음)

## 결정 (커맨더 번호)

- 제안 ADR-0002: Unity는 편집기, 게임은 Ren'Py, 쓰기·규칙은 `db.tools.collab` 한 곳.
- Unity 저장 = 검사 통과 시 `game/data/year.json` 다시 쓰기 + 개발용 장면 미리보기 모드로 그 장면 열기. 실패면 게임 파일 그대로.
- 파일 하나 = 파트 하나(그림·기획·소리·읽기만·만들어짐 다섯 묶음).
- 소리 칸 `scenefill.audio.v1`과 Ren'Py 재생 계약(소리는 상태 아님, T 지문).
- Unity 명령의 권리 값은 `unknown`·`private_only`만.
- Unity 프로젝트 자리 `tools/unity-editor/`, 저장소 데이터는 가져오지 않고 읽기만.

## 문서

- [Unity 협업 설계](docs/design/unity-collab/README.md)
- [ADR-0002 (proposed)](docs/adr/0002-unity-collab-editor.md) · [ADR-0001](docs/adr/0001-renpy-pc-demo.md)
- [위키: 파일 하나 파트 하나](docs/wiki/rules/part-ownership.md)
- [장면 채우기](docs/design/scene-fill/README.md) · [세이브 계약](docs/design/runtime-save-contract/README.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md) · [요구사항](docs/specs/REQUIREMENTS.md) · [아키텍처](docs/ARCHITECTURE.md)
