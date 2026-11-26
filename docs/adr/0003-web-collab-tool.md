# ADR-0003: 협업 도구는 공개 웹 페이지로, 저장은 GitHub PR로

- 상태: superseded (2026-11-26, [ADR-0004](0004-supabase-collab-change-store.md))
- 작성일: 2026-11-26
- 결정일: (미결정)
- 제안자 / 결정권자: 협업 도구 구현 세션 / Founder
- 결정 근거: Founder 결정 2026-11-26 「Unity 폐기. 웹 페이지(ComfyUI·Unity 그래프처럼 한눈에, 노드를 눌러 고침), Vercel 공개, 로그인·권한 없음. 다른 사람이 자기 컴퓨터에서 쓴다. 고친 것이 같은 검사를 지나 게임이 된다」, 설계 [docs/design/collab-tool/README.md](../design/collab-tool/README.md)
- 대체하는 ADR: [ADR-0002 (rejected)](0002-unity-collab-editor.md)
- 이 ADR을 대체한 ADR: [ADR-0004](0004-supabase-collab-change-store.md)

## 배경과 해결할 문제

그림·기획·작가·소리 담당이 설치 없이 각자 컴퓨터에서 같은 데이터를 고치고, 고친 것이 지금의 검사(원고 모양, 말투, 장면, 범위, 내보내기, 세이브)를 지나 게임에 들어가야 한다. 담당자에게는 저장소 계정이 없다. 게임은 Ren'Py(ADR-0001)이고 콘텐츠 정본은 시드와 장면 원고다.

## 선택지

| 선택지 | 장점 | 비용·위험 | 검토 상태 |
|---|---|---|---|
| Unity 편집기(ADR-0002) | 미리보기 품질 | 사람마다 설치, Founder가 폐기 | rejected |
| 로컬 웹 화면 + 저장소 사본 | 서버 없음 | 담당자마다 저장소·Python·SDK 필요 | 버림: 「설치 없이」에 어긋남 |
| **공개 웹 페이지 + 서버 함수가 PR을 만듦** | 설치 없음, 정본은 저장소 그대로, 병합 전 사람이 봄 | 서버 토큰 관리, 공개 저장 남용 위험, Vercel 본문 크기 한도 | 제안 |
| 공개 웹 페이지 + 서버가 바로 main에 씀 | 빠름 | 검토 없이 게임이 바뀜, 권한 체계 없이 위험 | 버림 |

## 결정

(제안) 협업 도구는 `tools/collab-web/`의 정적 웹 페이지와 저장 함수 `api/propose.js`다. 페이지 데이터는 `python3 -m db.tools.collab site`가 시드 쪽 원본에서 만든다(`collab.site.v1`). 고친 것은 `collab.changeset.v1` 변경 묶음이 되고, 저장 함수가 GitHub에 가지 `collab/<파트>/<ID>`와 PR을 만든다. 저장소 작업 흐름이 `collab apply-changeset`으로 검사·반영해 `year.json`까지 같은 PR에 올리고, 병합은 Founder만 한다. 쓰기와 규칙은 Python 명령 한 곳에만 있다. 권리 값은 `unknown`·`private_only`만 받는다. 작가는 대사 줄마다 말투 규칙을 끌 수 있고(`voiceOff`), 검사기는 그것을 작가 예외로 보인다.

## 결과와 호환성

- 영향: 원고 줄의 선택 칸 `voiceOff`, 말투 검사 결과의 `author_exception` 심각도와 보고의 작가 예외, `art.json` `video`와 `year.json` `events[].video`, 새 명령 `site`·`apply-changeset`, `sync`가 annual bundle도 다시 만듦.
- 세이브: `events[].video`는 문장 지문(T). 구조 지문 변화 없음. 컷인 재생 여부를 담는 `last_cutin_event` 저장 변수가 하나 늘었다(기본값 있음).
- 비용: Vercel 프로젝트, 비밀 설정(`GITHUB_TOKEN`, 선택 `VERCEL_TOKEN`·`VERCEL_ORG_ID`·`VERCEL_PROJECT_ID`), 공개 PR 관리.
- 범위 밖: 계정·권한 체계, 출시 권리 판단, 줄별 효과음, 장면마다 표정·자세.

## 반영할 문서와 검증

- 정본: [협업 도구 설계](../design/collab-tool/README.md), 기능명세 FS-COLW, 요구사항 FR-COLW, 아키텍처 「협업 도구(웹)」 절, 설계도 장, 위키 파일 하나 파트 하나.
- 실제 검증 결과(이 Mac): `apply-changeset` 성공·실패 되돌림 각 한 번, `collab site`·`--game` 한 번씩. 단위 시험은 작성만 했고 검토자가 돌린다. 브라우저·Vercel·GitHub 저장 길은 미실행.
- 다시 검토할 조건: 공개 저장 남용, Vercel 본문 크기 한도(약 4.5MB)로 큰 파일이 막힐 때.
