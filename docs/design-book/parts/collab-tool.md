# 협업 도구 (웹)

## 한눈에

**웹 페이지에서 고친 것이 같은 검사를 지나 게임이 된다.** Founder 결정(2026-11-26): Unity는 쓰지 않는다. 협업 도구는 Vercel에 올린 공개 웹 페이지이고 로그인·권한 체계가 없다. 1년 전체(달·날·사건·장면·선택·선택지·엔딩)가 한 그래프에 보이고, 노드를 누르면 대사·그림·기획·소리를 고친다. 고친 것은 변경 묶음으로 GitHub PR이 되고, 저장소 작업 흐름이 `collab apply-changeset`으로 검사·반영해 `year.json`까지 같은 PR에 올린다. 병합은 Founder만 한다(제안 ADR-0003, ADR-0002는 rejected).

**주소: https://miyeonsi-collab.vercel.app** (공개, 로그인 없음). 기준: 브랜치 `claude/unity-collab-6d1b32`(판 5 #39 병합 뒤). 확인: 바깥에서 열기, 1년 전체 그래프, 3월 b5 대사를 「난 너가 너무 죠아 ~~! ♡」로 바꿔 두 규칙을 작가 예외로 끄기, 같은 변경 묶음 반영 4.3초, 진짜 웹 게임에서 그 장면이 고친 줄로 열림. 저장 열쇠(`GITHUB_TOKEN`)는 아직 없어서 「제안 보내기」는 「변경 묶음 내려받기」로 안내한다.

```mermaid
flowchart LR
  SRC["시드 · scene-fill · db/voice"] -->|"collab site --game"| SITE["data/site.json · assets · py · game/"]
  SITE --> WEB["웹 페이지<br/>그래프 · 편집 · Pyodide 말투 검사"]
  WEB -->|"변경 묶음"| API["/api/propose"]
  WEB -. 열쇠 없음 .-> ZIP["zip 내려받기 → 관리자"]
  API --> BR["collab/파트/ID 가지 + PR<br/>collab/inbox/ID/"]
  BR --> WF["collab-inbox 작업 흐름"]
  ZIP --> AC
  WF --> AC["collab apply-changeset<br/>검사 → 반영 → sync"]
  AC --> YJ["year.json · annual-bundle.json"]
  AC --> CM["PR 댓글 · 미리보기 주소"]
  CM --> F["Founder 병합"]
```

## 고친 것이 게임까지 가는 길

| 단계 | 무엇 |
|---|---|
| 화면 | 노드를 고르면 대사·그림·기획·소리 탭. 대사는 고칠 때마다 저장소와 같은 말투 검사기(Pyodide) |
| 변경 묶음 | `collab.changeset.v1`. 연산은 배열 순서대로, 각 경로는 앞 연산 뒤 상태 기준 |
| 저장 | `/api/propose` → 가지 `collab/<파트>/<ID>`, `collab/inbox/<ID>/` 한 커밋, PR. 열쇠가 없으면 zip |
| 반영 | `apply-changeset`: 모양 검사 → 적용 → 파트 검사 → `sync`(시드 → 말투 보고 → 범위 → export → annual bundle → 두 검사). 실패면 전부 되돌림 |
| 게임 | 웹 빌드 `game/index.html?scene=…&aff=…&mem=…`이 진짜 진행 엔진으로 그 장면을 연다(저장·해금 없음) |

| 파트 | 되는 것 | 안 되는 것 |
|---|---|---|
| 기획·작가 | 줄 고치기·끼우기·지우기·화자, 줄별 말투 규칙 끄기, 상황·분위기·자리 역할·시각·날씨·때·자리 이름 | 선택지 수·점수·등장·흐름 |
| 그림 | 배경 고르기·올리기(1600×900 JPEG), 장면 영상(배경 반복·컷인), 초상 새 판(816×1088 PNG) | 장면마다 표정·자세 |
| 소리 | 장면 음악·환경음·음량, ogg 올리기 | 줄별 효과음 |

## 파일 하나, 파트 하나 (유지)

| 파트 | 쓰는 파일 |
|---|---|
| 기획·작가 | `lines/<사건>.json`(줄별 `voiceOff` 포함), `scenes.json` 글 칸 |
| 그림 | `art.json`(배경·영상), `backgrounds.json`, `game/images/backgrounds`·`portraits`, `game/video` |
| 소리 | `audio.json`, `game/audio` |
| 만들어짐 | 시드 장면·자산 행, `year.json`·actor JSON·annual bundle, 말투 보고, 범위 CSV |

## 작가 예외 (말투 규칙 끄기)

작가는 「난 너가 너무 죠아 ~~! ♡」처럼 쓰고 그 줄에서 공통 규칙을 끌 수 있다. 원고 줄의 `voiceOff`에 든 코드의 지적은 검사기에서 `author_exception`으로 남고 판정에 들어가지 않는다. 말투 보고에 「작가 예외」 열과 표가 따로 보인다. 깨진 글·토큰·문맥 코드와 콘텐츠 할 일은 끌 수 없다. 규칙 이름은 `db/voice/rule_labels.json`.

## 권리 칸

`creator`, `sourceKind`, `licenseTerms`, `licenseProof`, `attribution`, `rightsStatus`. **도구는 `unknown`·`private_only`만 받는다.** `cleared_for_release`는 Founder.

## 잰 것

| 무엇 | 결과 |
|---|---|
| 11개 연산 변경 묶음 반영 | 약 2.1~2.3초 |
| 사이트(게임 없이) | 0.1초, 노드 201·선 303 |
| 사이트 + 게임 웹 빌드 | 약 8초, 118MB(게임 99MB) |

## 이번에 바뀐 점

- Unity 설계를 웹 도구로 바꿨다(장 이름 `unity-collab` → `collab-tool`, 설계 폴더도 같이). ADR-0002는 rejected, ADR-0003(proposed) 새로.
- 코드: `collab site`, `collab apply-changeset`, `/api/propose`, `vercel.json`, `collab-inbox.yml`, 웹 빌드 장면 미리보기, 장면 영상(`events[].video`, T 지문), 줄별 말투 예외. `sync`가 annual bundle도 다시 만든다.
- 플레이어에게 보이는 변화: 장면 영상이 있는 사건만(지금 데이터에는 없음).
- 제작 지도 노드 `unity` → `collabweb`(「협업 도구 (웹)」).

## 검토할 것

1. ADR-0003 채택.
2. 큰 파일: Vercel 함수 본문 약 4.5MB 한도. 지금은 zip 경로. 직접 올리는 길을 만들지.
3. 공개 저장 남용(스팸 PR·용량) 제한을 둘지.
4. 비밀 설정: `GITHUB_TOKEN`(Vercel), `VERCEL_TOKEN`·`VERCEL_ORG_ID`·`VERCEL_PROJECT_ID`(GitHub).

## 결정 (커맨더 번호)

- Founder 2026-11-26: Unity 폐기, 공개·무로그인 웹 협업 도구.
- 제안 ADR-0003: 쓰기·규칙은 `db.tools.collab` 한 곳, 화면·저장 함수는 미리 거르기만.
- 변경 묶음 연산은 배열 순서대로 적용, 전부 아니면 전무.
- 작가 예외 `voiceOff`는 대사 줄에만, 판정 밖·보고에는 보임.
- 권리 값은 `unknown`·`private_only`만.

## 문서

- [협업 도구 설계](docs/design/collab-tool/README.md)
- [ADR-0003 (proposed)](docs/adr/0003-web-collab-tool.md) · [ADR-0002 (rejected)](docs/adr/0002-unity-collab-editor.md) · [ADR-0001](docs/adr/0001-renpy-pc-demo.md)
- [위키: 파일 하나 파트 하나](docs/wiki/rules/part-ownership.md)
- [장면 채우기](docs/design/scene-fill/README.md) · [세이브 계약](docs/design/runtime-save-contract/README.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md) · [요구사항](docs/specs/REQUIREMENTS.md) · [아키텍처](docs/ARCHITECTURE.md)
