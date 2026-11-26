# Unity 협업 편집기: 그림·기획·소리가 같은 데이터를 나눠 고치기 (설계, 1단계)

Status: proposed (설계와 가능성 확인만. 엔진 설치·코드·데이터 변경 없음)
Domain: design · Type: spec · Audience: internal
작성: 2026-11-26, unity-collab 세션 (브랜치 `claude/unity-collab-6d1b32`)
결정 기록: [ADR-0002 (proposed)](../../adr/0002-unity-collab-editor.md)

Founder 질문: 「그림·기획(대사)·소리 담당이 Unity로 동시에 일하게 할 수 있나? Unity로 다 연결되나?」

## 0. 짧은 답

**편집·검사·정지 미리보기는 Unity 하나로 연결할 수 있다. 게임 속 실제 모습과 플레이 확인은 Ren'Py가 해야 한다.** Unity는 게임이 아니라 「같은 데이터를 고치는 편집기」로 쓴다. 게임은 계속 Ren'Py다(ADR-0001).

| 파트 | Unity에서 되는 것 | 안 되는 것 · Ren'Py가 필요한 것 |
|---|---|---|
| 그림 | 장면마다 배경 고르기, 새 배경 넣기(게임 사본·등록표·권리 칸까지), 히로인 기본 초상을 새 판으로 바꾸기, 배경+초상+이름표+대사 상자 정지 합성 보기 | 실제 글자 그리기·선택 상자 크기·전환 효과는 Ren'Py 스크린숏으로만 정확. **장면마다 표정·자세를 바꾸는 것은 지금 게임이 못 한다**(런타임 일이 먼저). 어느 멤버 그림이 그 히로인인지는 배역 결정(Founder) |
| 기획(대사) | 장면 도입·본문·질문·선택지 글·반응·마무리 대사 고치기, 상황·분위기 글 고치기, 고친 뒤 형식 → 말투 → 점수 규칙 검사, 줄마다 닿는 호감 범위·말투 수준 보기 | 선택지 수(3개), 점수, 등장, 흐름은 못 바꾼다(사건 설계·계산기 PR 몫). 긴 줄이 상자에서 넘치는지, 실제 흐름은 Ren'Py |
| 소리 | 장면마다 배경 음악·환경음, 대사 줄마다 효과음을 붙이고 Unity 안에서 들어 보기, 장면 순서대로 이어 듣기 | **지금 게임은 장면별 소리를 전혀 틀지 않는다.** 6절의 재생 계약을 Ren'Py에 먼저 구현해야 게임에서 들린다. 클릭 속도에 따른 실제 타이밍은 Ren'Py |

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
| `collab writing apply --event <사건 ID> --scene <장면 ID> --file <장면 대사 JSON>` | 장면 하나의 대사를 통째로 바꿈, 새 줄에 열쇠 | — |
| `collab sound set-scene` · `add-cue` · `add-audio` | `audio.json`·소리 등록표·게임 사본 | — |
| `collab check --part art\|writing\|sound` | 그 파트에 맞는 검사만 + **파트 범위 밖 파일이 바뀌었으면 실패** | `eventsys scenes`, `voice scene-report`, `eventsys ranges --check`, `yeardb.py check` |
| `collab sync` | 만들어지는 파일 다시 만들기 | `eventsys seed-scenes` → `yeardb.py export` → `yeardb.py check` → `save_compat.py check` |
| `collab preview --scene <장면 ID>` | 정지 합성 그림(5절) | `mock/make_mock.py`의 합성 방식 |
| `collab shot --scene <장면 ID>` | Ren'Py 스크린숏 한 장(5절) | Ren'Py SDK |

검사 결과는 Unity 창에 사유 코드와 함께 그대로 보인다(Unity가 다시 판정하지 않음). 실패면 파일은 고쳐진 채 남고 `sync`는 하지 않는다 — 고쳐서 다시 검사한다.

## 5. 파트별 미리보기

| 단계 | 무엇 | 누가 쓰나 | 정확도 |
|---|---|---|---|
| ① Unity 창 안 즉시 보기 | 1600×900 판에 배경 + 등장 초상(목업 배치: 540×720, 위 240, 가운데 320·800·1280) + 이름표 색 + 대사 상자 + 정보 띠. 그림 파일은 저장소에서 바로 읽는다(Unity 자산으로 가져오지 않음) | 셋 다. 고치는 즉시 | 대략. 글꼴·줄바꿈은 Ren'Py와 다를 수 있다 |
| ② 정지 합성 그림 | `collab preview`가 Pillow로 [목업](../scene-fill/mock/m03-b5.jpg)과 같은 방식으로 한 장(게임 사본 초상을 써서 git 밖 원본 없이도 됨) | 그림·기획, PR에 붙일 그림 | 목업 수준(Founder가 본 기준 그림과 같은 합성) |
| ③ Ren'Py 스크린숏 | `collab shot`이 장면 하나로 바로 가는 캡처 실행 → 한 장 찍고 닫음. 한 번에 한 프로세스, 시간 제한 | PR 확인, 줄 넘침·선택 상자 | 게임과 같음 |
| ④ 소리 이어 듣기 | Unity 창이 장면 순서대로 음악·환경음·효과음 신호를 줄 넘김 버튼에 맞춰 튼다 | 소리 | 실제 게임 타이밍은 Ren'Py(6절 구현 뒤) |

③은 지금 없다. 장면 채우기 때 쓴 캡처 스크립트는 임시였고 지웠다(README 10.6). 2단계에서 장면 하나만 여는 캡처 진입점을 정식으로 만든다. 장면 채우기 때 Ren'Py가 화면을 못 그리고 멈춘 일이 있었다(README 10.9·10.10) — 시간 제한과 프로세스 닫기를 필수로 둔다.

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
- **만들어지는 파일:** 권장은 **각 PR이 `collab sync` 결과까지 담는다**(PR마다 게임에서 바로 확인 가능, Founder 원칙 「반영 안 하면 무용지물」). 앞 PR이 병합돼 시드·`year.json`이 부딪히면, 「main 따라잡기」가 main을 합치고 부딪힌 파일이 **만들어지는 파일뿐이면** `sync`를 다시 돌려 해결한다. 원고 파일(3.1의 파트 파일)이 부딪히면 멈추고 사람이 고른다. 다른 방법은 「검토할 것」 3번.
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
- 담당자 컴퓨터에 필요한 것: Unity 에디터(같은 판), Python 3(+ 미리보기용 Pillow), GitHub Desktop. Ren'Py 스크린숏(5절 ③)은 Ren'Py SDK가 있는 컴퓨터에서만.

## 10. 단계

| 단계 | 무엇 | 누가 | 필요한 Founder 결정 |
|---|---|---|---|
| 1 (이 PR) | 설계와 설치 확인 | Claude | 이 설계 검토 |
| 2a | `db/tools/collab` 명령·시험, 3.1의 파일 나누기(`art.json`, 등록표 항목 파일, 줄 열쇠), S012, 소리 칸·내보내기·Ren'Py 재생 계약 구현 | Codex Sol(구현), 시험 Codex Luna | 「검토할 것」 2·3·5 |
| 2b | Unity 설치, `tools/unity-editor/` 에디터 창(명령을 부르는 얇은 화면), 캡처 진입점(`collab shot`) | Codex Sol | 「검토할 것」 1(설치) |
| 3 | 담당자 맞이: 저장소 권한, 안내서, 시험 PR 하나씩 | 커맨더 + 담당자 | 저장소 권한 주기, 4 |

2a는 Unity 없이도 쓸모가 있다(명령줄로 같은 일을 할 수 있다). 2b가 늦어지거나 C(브라우저)를 고르더라도 2a는 그대로 쓴다.

## 11. 아직 하지 않은 것 · 모르는 것

- 엔진·패키지 설치, Unity 프로젝트 파일, 명령 코드, 데이터 모양 변경: 하지 않음(1단계).
- Unity 판·라이선스·설치 용량: 바깥 확인 안 함.
- 담당자 컴퓨터(맥/윈도)·Unity 경험: 모름. 윈도라면 Python 설치 안내가 더 필요하다.
- 장면마다 표정·자세를 바꾸는 것(그림 `portraits` 칸)은 지금 런타임이 못 한다(장면 채우기 단순화 4번·H8). 이 설계는 칸 자리만 두고, 런타임 일은 따로 정한다.
- Ren'Py 실행·검사: 이 PR은 게임·데이터를 바꾸지 않아 돌리지 않았다.

## 문서

- [ADR-0002 (proposed)](../../adr/0002-unity-collab-editor.md) · [ADR-0001](../../adr/0001-renpy-pc-demo.md)
- [장면 채우기 README](../scene-fill/README.md) · [세이브 계약](../runtime-save-contract/README.md) · [말투 설계](../voice/README.md)
- [위키: 파일 하나 파트 하나](../../wiki/rules/part-ownership.md)
- [설계도 장](../../design-book/parts/unity-collab.md)
