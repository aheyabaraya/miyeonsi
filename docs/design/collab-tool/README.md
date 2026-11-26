# 협업 도구(웹): 그림·기획·소리가 같은 데이터를 고치고 그대로 게임이 된다

Status: implementing (백엔드·저장 길·게임 웹 빌드 코드 반영, 화면 파일은 별도 작업, 배포·실사용 검증 대기)
Domain: design · Type: spec · Audience: internal
작성: 2026-11-26 (Unity 설계를 웹 도구로 다시 씀, 브랜치 `impl/unity-collab-2a`)
결정 기록: [ADR-0003 (proposed)](../../adr/0003-web-collab-tool.md) · [ADR-0002 (rejected)](../../adr/0002-unity-collab-editor.md)

Founder 결정(2026-11-26): **Unity는 쓰지 않는다.** 협업 도구는 웹 페이지다. ComfyUI·Unity 그래프처럼 모든 것이 한 화면에 노드로 보이고, 노드를 누르면 고친다. Vercel에 올리고 공개, **로그인·권한 체계 없음.** 그림·기획·작가·소리 담당이 각자 컴퓨터의 브라우저로 쓴다. 목적은 Unity 설계와 같다: **고친 것이 같은 검사를 지나 게임이 된다.**

이 문서 3~7절이 사이트 데이터(`collab.site.v1`), 변경 묶음(`collab.changeset.v1`), 저장 길(`/api/propose`), 말투 규칙 끄기의 저장소 안 정본이다.

## 0. 짧은 답

- 사이트는 시드 쪽 원본(`db/seed`, `docs/design/scene-fill`, `db/voice`)에서 만든 `data/site.json`을 그린다. 1년(달 → 날 → 사건 → 장면 → 선택 → 선택지 → 엔딩)이 한 그래프에 보인다.
- 고친 것은 브라우저 안에 **변경 묶음**으로 모인다. 대사는 고칠 때마다 브라우저 안 Python(Pyodide)으로 저장소와 같은 말투 검사기가 돈다.
- 「저장」은 `/api/propose`가 GitHub에 가지 `collab/<파트>/<ID>`와 PR을 만든다. 저장소 작업 흐름이 `python3 -m db.tools.collab apply-changeset`으로 검사·반영하고 결과를 PR 댓글로 남긴다. 반영되면 `year.json`까지 바뀐 커밋이 같은 PR에 올라간다 → Founder가 병합하면 main의 게임이 바뀐다.
- 서버 열쇠가 없으면 「변경 묶음 내려받기」(zip)를 관리자가 `apply-changeset --dir`로 적용한다.
- 게임 미리보기는 Ren'Py 웹 빌드(`game/index.html?scene=m03.b5&aff=cast.01:20&mem=mem.m03_walk:cast.01`)가 진짜 진행 엔진으로 그 장면을 연다.

| 파트 | 웹에서 되는 것 | 안 되는 것 |
|---|---|---|
| 기획·작가 | 장면 줄 고치기·끼우기·지우기·화자 바꾸기, 줄별 말투 규칙 끄기(작가 예외), 상황·분위기·자리 역할·시각·날씨·때·자리 이름 | 선택지 수·열쇠·점수·등장·흐름(사건 설계·계산기 몫), 계절(달에 묶임) |
| 그림 | 장면 배경 고르기, 새 배경 올리기(1600×900 JPEG), 장면 영상(배경 반복·한 번 컷인), 히로인 초상 새 판(816×1088 PNG) | 장면마다 표정·자세(런타임이 아직 못 함) |
| 소리 | 장면 배경 음악(유지·멈춤·곡)·환경음·음량, 새 소리 올리기(ogg) | 줄별 효과음 신호(줄 열쇠가 없음, 다음 단계) |

## 1. 구성

```mermaid
flowchart LR
  subgraph SRC["저장소 원본 (시드 쪽)"]
    S1["db/seed/*.jsonl"]
    S2["docs/design/scene-fill<br/>scenes · lines · art · audio · backgrounds"]
    S3["db/voice<br/>프로필 · rule_labels.json"]
  end
  SRC -->|"collab site --out [--game]"| SITE["배포 폴더<br/>data/site.json · assets/ · py/ · 화면 파일 · game/"]
  SITE --> WEB["Vercel 사이트<br/>그래프 · 편집 · Pyodide 말투 검사"]
  WEB -->|"변경 묶음 + 올린 파일"| API["/api/propose<br/>GitHub 가지 + PR"]
  WEB -. 열쇠 없음 .-> ZIP["변경 묶음 zip 내려받기"]
  API --> GH["collab/파트/ID<br/>collab/inbox/ID/"]
  GH -->|"collab-inbox 작업 흐름"| AP["collab apply-changeset<br/>검사 → 반영 → sync"]
  ZIP -->|"관리자"| AP
  AP --> GAME["game/data/year.json<br/>annual-bundle.json"]
  AP --> PR["PR 댓글: 결과 · 미리보기 주소"]
  PR --> M["Founder 병합 → main"]
```

| 자리 | 파일 | 맡는 것 |
|---|---|---|
| 화면 | `tools/collab-web/{index.html,app.js,graph.js,editors.js,voice.js,styles.css}`, `dev/` | 화면 작업(별도 가지). 빌드 단계·npm 없음, 외부 스크립트는 `cdn.jsdelivr.net` 정확한 판(Pyodide `v0.28.3`)만 |
| 저장 함수 | `tools/collab-web/api/propose.js` | Vercel Node(20 이상) 함수, npm 의존 없음 |
| 배포 설정 | `tools/collab-web/vercel.json` | 함수 시간·메모리, `data/site.json`·`game/index.html` no-cache |
| 사이트 만들기 | `db/tools/collab/site.py` (`collab site`) | 시드 쪽 원본만 읽는다. `game/data`는 열지 않는다 |
| 반영 | `db/tools/collab/__main__.py` (`collab apply-changeset`) | 모든 쓰기와 규칙은 여기 한 곳 |
| 작업 흐름 | `.github/workflows/collab-inbox.yml` | 받은 묶음 반영·댓글·(열쇠가 있으면) 미리보기 배포 |

**규칙과 쓰기는 Python 명령 한 곳에만 있다.** 화면과 저장 함수는 모양만 미리 거른다(같은 연산 이름·칸·권리 상태). 받아들일지는 `apply-changeset`이 정한다.

## 2. 파일 하나는 한 파트가 쓴다 (Unity 설계에서 유지)

| 파트 | 쓰는 파일 | 칸 |
|---|---|---|
| 기획·작가 | `docs/design/scene-fill/lines/<사건 ID>.json` | 줄 글·화자·줄 추가·삭제, 줄별 `voiceOff` |
| 기획(장면) | `docs/design/scene-fill/scenes.json`의 글 칸 | `situationKo`·`moodKo`·`slotRoles.@자리`(등장한 자리만)·`clock`(HH:MM)·`weather`·`timeOfDay`·`location.spot` |
| 그림 | `docs/design/scene-fill/art.json`, `backgrounds.json`, `game/images/backgrounds/*.jpg`, `game/images/portraits/*.png`, `game/video/*` | 장면 → `background`, `video {path, mode, sha256, bytes, rights}` |
| 소리 | `docs/design/scene-fill/audio.json`, `game/audio/*.ogg` | 장면 → `bgm`(`keep`·`null`=멈춤·곡)·`ambience`·`volume` |
| 만들어짐 | `db/seed/*.jsonl`(장면 사건 행, 자산 행), `game/data/year.json`·actor JSON·`narrative/annual-bundle.json`, 말투 보고, 범위 CSV | `collab sync`가 다시 만든다. 손으로 쓰지 않는다 |

변경 묶음의 `part`가 `writing`·`art`·`planning`·`sound`이면 그 파트 연산만 넣을 수 있다. 여러 파트를 한 번에 보내면 `mixed`다.

## 3. 사이트 데이터 `data/site.json` (`collab.site.v1`)

`python3 -m db.tools.collab site --out build/collab-site [--game]`

| 칸 | 내용 |
|---|---|
| `builtFrom` | 커밋 sha, 만든 시각 |
| `repo` | `owner`·`name`·`base`(환경 `GITHUB_REPO`·`GITHUB_BASE`, 기본 `aheyabaraya/miyeonsi`·`main`) |
| `speakers`, `casts` | 화자(이름·이름표 색·배역), 배역(이름·MBTI·초상 경로·말투 프로필 파일) |
| `graph.nodes` | `month`(`month.2024-03`)·`day`(달력 `entry_id`)·`event`(시드 사건 ID, 장면 채우기 사건은 설계 사건 ID)·`scene`(장면 ID)·`choice`·`option`(시드 ID)·`ending`. ID는 시드·장면 ID 그대로(안정) |
| `graph.edges` | `contains`(부모 → 자식), `next`(날 → 다음 날, 같은 날 사건 순서), `flow`(장면 → 다음 장면, 선택지 → 다음 장면), `opens`(날 → 그날 열리는 활동, 마지막 날 → 엔딩) |
| `scenes.<장면 ID>` | 날짜·시각·날씨·장소·등장, `planning`(고칠 수 있는 기획 칸), `art`(배경·영상), `audio`, `rows`(원고의 모든 고칠 수 있는 문자열을 JSON pointer로, `lineArray`·`voiceOff` 포함), `stageRanges`(계산기 단계 범위), `voiceCtx` |
| `voiceCtx.<배역>` | `profile`·`relation`·`month`·`channel`·`beforeFirstMeeting`·`roleMBTI`·`mbti`·`register`(원고 `registers`의 말투 수준, 말투 보고와 같이 `check_variants({register: text})`)·`stages`·`stageSource`. `player`도 있다 |
| `backgrounds`, `audioAssets` | 등록된 배경·소리(경로는 `assets/…`) |
| `voiceRules`, `voiceRuleFamilies` | `db/voice/rule_labels.json`(코드·한국어 이름·묶음·끌 수 있는지) |
| `allowed` | 권리 상태(`unknown`·`private_only`), 출처 종류, 날씨·때 열거값 |
| `gamePreview` | `--game`이면 `game/index.html`, 아니면 null |

- 범위는 커밋된 `docs/design/event-system/data/stage_ranges_prototype.csv`에서 읽는다(`ranges.rows()`는 `game/data/year.json`을 읽으므로 쓰지 않는다. 같은 줄이고 `sync`가 최신으로 유지한다).
- `assets/`는 게임 사본을 같은 상대 경로로 복사한다(`assets/images/backgrounds/bg.x.jpg`). `py/`는 `db/tools/voice/*.py`와 `db/voice/profiles/*.json`을 평평하게 담고 `py/manifest.json`(`files`)으로 목록을 준다. 화면은 `.py`를 `db/tools/voice/`, `.json`을 `db/voice/profiles/`로 Pyodide에 놓는다.
- 화면 파일이 아직 없으면 `data/`·`assets/`·`py/`만 만들고 알린다. `api/`는 복사하지 않는다(배포 때 작업 흐름이 붙인다). 출력 폴더는 표시 파일 `.collab-site`가 있는 이전 출력만 덮어쓴다.

## 4. 변경 묶음 `collab.changeset.v1`

```json
{"schema": "collab.changeset.v1", "id": "20261126T120000-abc123", "part": "writing",
 "author": "입력한 이름(계정 없음)", "note": "메모",
 "ops": [{"op": "line.set", "scene": "m03.b5", "path": "/lines/3/text", "value": "…"}]}
```

**연산은 배열 순서 그대로 적용한다.** 각 경로는 앞 연산들이 적용된 상태를 가리킨다(JSON Patch와 같다. `/lines/2`에 끼우면 뒤 연산의 줄 번호가 하나씩 밀린다). 같은 장면의 연속된 줄 연산만 한 패치로 묶어 순서대로 적용하고 한 번 검사한다(화자를 바꾸고 글을 바꾸는 중간 상태를 따로 검사하지 않음).

| 연산 | 칸 | 반영 |
|---|---|---|
| `line.set` | `scene`, `path`(문자열 칸), `value` | 원고 글·화자 |
| `line.insert` / `line.delete` | `scene`, `path`(대사 줄 배열 위치), `speaker`·`text` | 줄 끼우기·지우기 |
| `line.voiceOff` | `scene`, `path`(줄), `codes`(빈 목록 = 지움) | 그 줄의 말투 규칙 끄기 |
| `scene.set` | `scene`, `field`, `value` | 2절 기획 칸. 열거값·`HH:MM`·등장한 자리만 |
| `art.background` | `scene`, `id` | 등록된 배경 고르기 |
| `art.uploadBackground` | `scene`, `id`(`bg.…`), `labelKo`, `file`, `rights` | 게임 사본 `game/images/backgrounds/<id>.jpg`, 등록표 항목(`source: "collab upload"`, sha256·크기·`gameCopy`·권리), 시드 `scene`·`asset`·`asset_revision`, **그 장면에 바로 적용**(따로 `art.background`가 없어도 됨) |
| `art.video` | `scene`, `file`, `mode`(`background`·`cutin`), `rights` | `game/video/<장면>.<확장자>`, `art.json` `video`. 지우기는 `file: null`, `rights: null` |
| `art.portrait` | `castID`, `file`, `rights` | 현재 멤버 초상 게임 사본의 새 판(시드 `asset_revision`, 배우 배치 `base_revision`). 배우 캔버스(816×1088)와 크기가 같아야 함 |
| `sound.scene` | `scene`, `bgm`(`keep`·`stop`·소리 ID), `ambience`(`none`·소리 ID), `volume`(0~1) | `audio.json`. 화면은 세 칸을 늘 보낸다 |
| `sound.upload` | `id`(`asset.audio.…`), `kind`(`bgm`·`ambience`·`sfx`), `labelKo`, `file`, `rights` | `game/audio/<이름>.ogg`, 시드 `asset`·`asset_revision`(이름·종류는 `generator_json`) |

- 올린 파일은 묶음 옆 `uploads/<이름>`(화면: `uploads/<bgID>.jpg`, `uploads/<장면>.video.<webm|mp4>`, `uploads/Mxx-portrait.png`, `uploads/<이름>.ogg`). 배경 JPEG 1600×900(화면이 캔버스에서 덮어 자르기, 품질 0.9, 8MB 이하), 초상 PNG 816×1088 이하(10MB), 영상 `.webm`·`.mp4` 40MB 이하, 소리 `.ogg` 15MB 이하. 명령은 확장자·파일 머리·크기·그림 크기를 확인한다.
- **전부 아니면 전무:** 모든 연산을 먼저 모양만 검사(파일 쓰기 없음) → 순서대로 적용 → 파트별 검사(원고 모양·말투, 그림 영상 해시·권리, 소리 칸, 장면 검사) → `sync`(장면 시드 → 말투 보고 → 범위 → `yeardb export` → `build_annual_module.py` → `yeardb check` → `save_compat check`). 어디서든 실패하면 건드릴 수 있는 트리(장면 데이터, `db/seed`, `game/data`, 배경·초상·소리·영상 폴더, 말투 보고, 범위 CSV)를 전부 이전 바이트로 되돌리고 JSON 실패(`ok:false`, `codes`, `messages`, `timingsMs`)를 낸다.
- 실행 예: `python3 -m db.tools.collab apply-changeset --dir collab/inbox/<ID>`

## 5. 저장 길 `/api/propose`

| 항목 | 내용 |
|---|---|
| 요청 | `POST` JSON `{"changeset": {...}, "files": {"uploads/<이름>": "<base64>"}}`, 합계 45MB 이하 |
| 응답 | `{"ok": true, "branch", "prUrl", "commit"}` 또는 `{"ok": false, "code": "NO_TOKEN|TOO_LARGE|BAD_CHANGESET|GITHUB", "message"}`(그 밖에 `METHOD`·`ORIGIN`) |
| 환경 | `GITHUB_TOKEN`(세분화 토큰: 이 저장소 contents + pull requests, Founder가 Vercel에만 설정), `GITHUB_REPO`, `GITHUB_BASE` |
| GitHub | base에서 가지 `collab/<part>/<id>` → blob → tree → commit 한 번(`collab/inbox/<id>/changeset.json`, `uploads/*`) → PR 「협업 도구: <part> · <author> · <id>」(한국어 본문: 보낸 사람, 메모, 연산 요약), `collab` 라벨이 있으면 붙임 |
| 거절 | 토큰 없음 503 `NO_TOKEN`, 같은 출처가 아님 403, 연산·칸·경로·크기·권리(`cleared_for_release`) 400·413 |

**크기 주의:** Vercel 함수는 요청 본문을 약 4.5MB까지만 받는다(플랫폼 한도, 함수 코드 전에 413). 계약의 45MB는 지금 배포에서 닿지 않는다. 큰 영상·소리는 「변경 묶음 내려받기」로 보내야 한다(검토할 것 2).

**작업 흐름** `collab-inbox.yml`(`collab/**` 푸시): 받은 묶음마다 `apply-changeset` → 성공이면 inbox 폴더를 지우고 「협업 도구 반영: <ID>」로 커밋·푸시(`github-actions[bot]`), 실패면 파일은 되돌려지고 inbox는 남는다 → 결과를 PR 댓글로. `VERCEL_TOKEN`(+ `VERCEL_ORG_ID`·`VERCEL_PROJECT_ID`) 비밀이 있을 때만 Linux용 Ren'Py 8.5.3 SDK·웹 추가 기능을 sha256 확인 후 받아 `collab site --out site --game`, `vercel pull/build/deploy --prebuilt`로 미리보기를 올리고 주소를 댓글로 남긴다. 이 작업 흐름은 main에 들어간 뒤부터 돈다.

공개·무로그인이라 누구나 PR을 만들 수 있다. 막는 것: 저장 함수는 `collab/inbox/<id>/` 밖을 쓰지 않는다(작업 흐름·코드 파일 불가), 반영 명령은 JSON과 미디어만 읽고 저장소의 생성기만 돌린다, 게임은 대사의 `{`를 글자로 바꿔 그린다(텍스트 태그 불가), 병합은 Founder만. 남는 위험(스팸 PR, 저장소 용량)은 검토할 것 3.

## 6. 말투 규칙 끄기 (작가 예외)

Founder: 작가는 「난 너가 너무 죠아 ~~! ♡」처럼 쓰고 공통 규칙을 끌 수 있다.

- 원고 `{speaker, text}` 줄에만 `voiceOff: ["코드", …]`(선택 칸). 다른 칸에 두면 `LINE_SHAPE`, 끌 수 없는 코드면 `VOICE_OFF`.
- 검사기(`check_line`·`check_variants`, `off_codes` 또는 ctx `voiceOff`): 그 코드의 지적은 `severity: "author_exception"`(원래 심각도는 `offSeverity`)으로 남고 판정에 들어가지 않는다.
- 끌 수 없는 코드: 깨진 글·문맥(`TEXT_*`, `TOKEN_MALFORMED`·`TOKEN_UNKNOWN_CAST`·`TOKEN_JOSA_LITERAL`, `CTX_*`, `EMOTION_UNKNOWN`)과 콘텐츠 할 일(`VARIANT_MISSING`·`VARIANT_EXTRA`). 묶음 검사(`BATCH_*`)는 줄 단위가 아니다.
- `voice scene-report`: 원고 파일의 `voiceOff`를 (장면, 화자, 문장)으로 시드 줄에 맞춰 넘기고, 「작가 예외」를 판정 수 표의 열과 따로 된 표로 보인다(`authorExceptions`). `--check`는 실제 실패만 센다.
- 화면: 고칠 때마다(잠깐 멈춘 뒤) Pyodide로 검사, 지적마다 코드·한국어 이름과 「이 줄에서 끄기」 스위치. 「공통 규칙 보기」는 묶음별로 보이기·숨기기만(저장 안 함).
- 이름표: `db/voice/rule_labels.json`(묶음: 문장부호, 높임·말투, 길이, 귀여운 말, 이모티콘, 금지어, 호칭, 토큰, 문체, 변형, 기타). 검사기 코드가 늘면 이 파일과 시험이 같이 바뀐다.

## 7. 게임 미리보기와 장면 영상

| 항목 | 내용 |
|---|---|
| 웹 빌드 | `collab site --game`이 `MIYEONSI_COLLAB_BUILD=1`로 `renpy.sh <SDK>/launcher web_build <프로젝트> --destination <out>/game`. `RENPY_SDK`(기본 이 Mac의 8.5.3 arm SDK, 웹 추가 기능은 `<SDK>/web`). 로그는 `build/collab/web-build.log` |
| 미리보기 파일 | `game/dev_scene_preview.rpy`는 일반 빌드에서 빠지고 이 빌드에만 들어간다(`options.rpy`) |
| 켜지는 조건 | (개발자 모드 + `MIYEONSI_PREVIEW_SCENE`) 또는 (웹 + 이 파일 + 주소에 `scene`). `aff=cast.01:40,cast.04:20`(화면 기본값은 단계 범위 `min`), `mem=mem.m03_walk:cast.04`. 값이 없거나 모르는 장면이면 보통 게임 |
| 상태 | QA 시작 프로필에서 그 장면 사건의 진입 직전 상태를 합성(`catalog`만 사용, `year_raw` 안 씀). 저장·불러오기·읽은 줄·해금 없음. 웹에서 닫으면 타이틀 |
| 장면 영상 | `art.json` `video` → `event.extra_json.video` → `year.json` `events[].video`. `background`: 그 장면 동안 배경 그림 대신 반복 영상(`Movie(loop=True)`). `cutin`: 사건 시작에 한 번 `renpy.movie_cutscene`(`last_cutin_event`가 저장돼 불러오기 뒤 다시 틀지 않음). 세이브 계약 `events[].video` = 문장 지문(T), 구조 지문 변화 없음 |

## 8. 자산 권리 칸 (유지)

`rights` = `creator`, `sourceKind`(`generated`·`commissioned`·`procedural`·`member_reference`·`third_party`), `licenseTerms`, `licenseProof`, `attribution`, `rightsStatus`. 시드 `asset_revision`에는 `creator`·`source_kind`·`license_terms`·`rights_status`, `licenseProof`·`attribution`·묶음 ID·보낸 사람은 `generator_json.collab`.

- **도구는 `unknown`·`private_only`만 받는다.** `cleared_for_release`는 저장 함수와 명령 모두 거절한다. 공개 허가는 Founder가 결정 기록과 함께 바꾼다.
- 출시 채널 내보내기는 권리 미확인 자산을 막는다(A003). 초상 새 판은 `private_only`·`unknown`이므로 출시 내보내기 전에 권리 결정이 필요하다.

## 9. 잰 것 (이 Mac, 2026-11-26, Python 3.15)

| 무엇 | 결과 |
|---|---|
| `apply-changeset` 11개 연산(줄·작가 예외·장면 칸·배경 올리기·영상·초상·소리 올리기·장면 소리) | 성공, 전체 약 2.1~2.3초(검사 0.3~0.4초, sync 1.7~1.9초). 확인 뒤 되돌림 |
| 세 번째 연산이 실패하는 묶음 | `SCENE_FIELD`, 원고·`scenes.json` 바이트 그대로 |
| `collab site` (게임 없이) | 0.1초, 장면 30, 노드 201, 선 303, 자산 30, 약 15MB |
| `collab site --game` | 약 8초(웹 빌드), 사이트 약 118MB 중 `game/` 99MB. 미리보기 파일이 웹 패키지에 들어감을 확인 |

### 9.1 배포와 브라우저 확인 (2026-11-26, Claude)

| 무엇 | 결과 |
|---|---|
| 배포 | Vercel 프로젝트 `miyeonsi-collab`(공개, 로그인 없음), 주소 **https://miyeonsi-collab.vercel.app**. 판 5(#39) 병합 뒤 이 가지에서 만든 사이트(파일 147개, 약 119MB) |
| 바깥에서 열기 | `/`·`data/site.json`·`game/index.html`·배경 그림 200. 저장 함수는 열쇠가 없어 `NO_TOKEN`(설계대로, 「변경 묶음 내려받기」로 안내) |
| 그래프 | 실제 데이터로 1년 전체가 한 화면, 미니맵, 노드 찾기(`m03.b5`) → 오른쪽 창 대사·그림·기획·소리·미리보기 |
| 작가 예외 | 3월 b5 새얀 줄을 「난 너가 너무 죠아 ~~! ♡」로 바꾸면 브라우저 말투 검사(저장소 검사기 그대로, Pyodide 0.28.3)가 `PUNCT_TILDE`·`EMOTICON_NOT_ALLOWED` 실패. 두 규칙을 「이 줄에서 끄기」 하면 작가 예외, 변경 2개(`line.set`, `line.voiceOff`) |
| 반영 | 같은 변경 묶음을 저장소 사본에서 `apply-changeset` → 성공 4.3초(검사 0.7초, sync 3.4초). 말투 보고 「작가 예외」 표에 그 줄과 끈 규칙이 나옴 |
| 진짜 게임 | 그 사본으로 웹 게임을 만들어 `game/index.html?scene=m03.b5` → 정문 노을 장면이 바로 열리고 고친 줄이 새얀 이름표로 나옴 |
| 고친 결함 | 장면 미리보기의 합성 시작 상태에 명령 토큰이 없어 첫 진행이 「Token mismatch」로 막힘 → 토큰을 다시 계산하고 `validate_state`. 30장면 모두 시작·끝까지 진행 확인(판 5 카탈로그) |

**다시 배포하는 법:** 저장소 루트에서 `python3 -m db.tools.collab site --out <폴더> --game`이 `"ok": true`일 때만 그 폴더에서 `vercel deploy --prod`. 실패한 출력 폴더를 올리면 사이트가 빈다(2026-11-26 약 2분, 바로 되돌림).

## 검토할 것 (Founder)

1. ADR-0003 채택 여부.
2. 큰 파일 올리기: Vercel 함수 본문 4.5MB 한도. 지금은 zip 경로. 직접 올리는 길(저장소 객체 또는 GitHub 업로드)을 만들지.
3. 공개·무로그인 저장의 남용(스팸 PR·저장소 용량): 묶음 크기·하루 개수 제한, 라벨·자동 닫기 규칙을 둘지.
4. 비밀 설정: 저장 토큰 `GITHUB_TOKEN`(Vercel), 미리보기 배포 `VERCEL_TOKEN`·`VERCEL_ORG_ID`·`VERCEL_PROJECT_ID`(GitHub).

## 문서

- [ADR-0003 (proposed)](../../adr/0003-web-collab-tool.md) · [ADR-0002 (rejected)](../../adr/0002-unity-collab-editor.md) · [ADR-0001](../../adr/0001-renpy-pc-demo.md)
- [장면 채우기 README](../scene-fill/README.md) · [세이브 계약](../runtime-save-contract/README.md) · [말투 설계](../voice/README.md)
- [위키: 파일 하나 파트 하나](../../wiki/rules/part-ownership.md) · [설계도 장](../../design-book/parts/collab-tool.md)
