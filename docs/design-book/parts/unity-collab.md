# Unity 협업

## 한눈에

**편집·검사·정지 미리보기는 Unity 하나로 연결된다. 게임 속 실제 모습과 플레이 확인은 Ren'Py가 한다.** Unity는 게임이 아니라 같은 데이터를 고치는 편집기다(제안 ADR-0002). 고치는 일과 규칙은 저장소의 Python 명령(`db.tools.collab`, 2단계에서 만듦) 한 곳에 두고, Unity 창은 그 명령을 부르는 버튼과 미리보기다. 파일 하나는 한 파트만 쓴다.

기준: 브랜치 `claude/unity-collab-6d1b32`, main `50397e6`(#35·#36 병합 뒤). 이 PR은 설계와 설치 확인만 한다. **이 Mac에는 Unity Hub·에디터가 없다**(읽기만 확인, 남은 디스크 11 GiB). 설치하지 않았다.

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
  SYNC --> GAME["Ren'Py 게임"]
  GAME -. 스크린숏 한 장 .-> WC
```

| 파트 | Unity에서 되는 것 | 안 되는 것 · Ren'Py가 필요 |
|---|---|---|
| 그림 | 장면마다 배경 고르기, 새 배경 넣기(게임 사본·등록표·권리), 히로인 기본 초상을 새 판으로, 정지 합성 보기 | 실제 글자·선택 상자는 Ren'Py 스크린숏. 장면마다 표정·자세 바꾸기는 지금 런타임이 못 함. 배역의 그림 주인은 Founder 결정 |
| 기획 | 대사·질문·선택지 글·반응·마무리, 상황·분위기 글, 형식 → 말투 → 점수 규칙 검사, 줄마다 호감 범위·말투 수준 보기 | 선택지 수·점수·등장·흐름은 사건 설계·계산기 PR. 줄 넘침·흐름은 Ren'Py |
| 소리 | 장면 음악·환경음, 줄마다 효과음, Unity 안에서 이어 듣기 | 지금 게임은 장면별 소리를 안 튼다. Ren'Py 재생 계약 구현이 먼저 |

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
| ① Unity 창 | 1600×900 판에 배경 + 초상(목업 배치 540×720, 가운데 320·800·1280) + 이름표 색 + 대사 상자. 저장소 그림을 바로 읽음(Unity 자산으로 안 가져옴) | 대략 |
| ② 정지 합성 | `collab preview`: 목업 `make_mock.py`와 같은 합성, 게임 사본 초상 사용 | Founder가 본 목업 수준 |
| ③ Ren'Py 스크린숏 | `collab shot`: 장면 하나로 바로 가서 한 장, 닫기. 한 번에 하나, 시간 제한 | 게임과 같음 |
| ④ 소리 이어 듣기 | 장면 순서대로 줄 넘김에 맞춰 | 실제 타이밍은 Ren'Py |

③의 캡처 진입점은 아직 없다(장면 채우기 때 임시 스크립트는 지움).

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

- 새 장. 설계 [unity-collab README](docs/design/unity-collab/README.md), [ADR-0002 (proposed)](docs/adr/0002-unity-collab-editor.md), 위키 [파일 하나 파트 하나](docs/wiki/rules/part-ownership.md).
- 제작 지도에 예정 노드 「Unity 협업 편집기」 하나.
- 코드·시드·`year.json`·세이브·게임 변경 없음. 플레이어에게 보이는 변화 없음.

## 검토할 것

1. **Unity 설치:** 이 Mac에 Unity Hub + 에디터를 설치할까? (남은 디스크 11 GiB. 판·라이선스는 설치 때 공식 문서로 확인) 아니면 2a(명령)만 먼저 하고 Unity는 담당자가 정해진 뒤에?
2. **방향:** A(Unity 편집기)로 갈까, C(브라우저 편집기)로 갈까? 두 길 모두 같은 명령을 쓴다.
3. **만들어지는 파일:** 담당자 PR이 `sync` 결과(시드·`year.json`)까지 담을까(권장), 원고만 담고 커맨더가 병합 뒤 반영 PR을 따로 열까?
4. **바깥 담당자의 원본 파일:** git 밖 저장소(지금 Founder Mac)로 어떻게 넘길까? (손으로 넘김 / 별도 비공개 저장소 / Git LFS)
5. **파일 나누기:** `background`를 `art.json`으로, 등록표를 항목 파일로, 대사 줄 열쇠 — 2단계에서 바꿔도 될까?
6. **소리 기준:** 음량 기준(라우드니스)과 형식(ogg) — 소리 담당이 정해지면 같이.
7. **담당자 저장소 권한:** 비공개 저장소 접근을 누구에게 언제 줄까? (권한 주기는 이 설계가 하지 않음)

## 결정 (커맨더 번호)

- 제안 ADR-0002: Unity는 편집기, 게임은 Ren'Py, 쓰기·규칙은 `db.tools.collab` 한 곳.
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
