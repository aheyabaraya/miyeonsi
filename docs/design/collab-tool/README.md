# 장별 협업 사이트 v2

Status: 로컬 구현 · 공개 배포와 Supabase 실제 연결 검증 전
Domain: design · Type: spec · Audience: internal
작성: 2026-11-26 · Founder 요청: 로그인 없는 Vercel 사이트, Supabase 변경함, 원본 코드 비노출
결정: [ADR-0004](../../adr/0004-supabase-collab-change-store.md) · [ADR-0003](../../adr/0003-web-collab-tool.md)은 대체된 v1 제안

## 한눈에

`python3 -m db.tools.collab site --out <dir>`는 네 시범 사건의 화면 표시 자료만 `collab.site.v2`로 만든다. 공개 폴더에는 정적 HTML·JS·CSS, 배경·초상·소리의 게임 사본, 표시용 `data/site.json`, 공개 anon 설정 `config.js`만 있다. 말투 검사 코드·프로필·규칙표·시드·게임 웹 빌드는 넣지 않는다. 빌드 끝에 `collab guard`가 파일명, 확장자, 자료 키, 서비스 역할 JWT를 검사한다. 배포 스크립트도 빌드와 가드를 먼저 수행한다.

사이트는 장 → 장면 → 대사 줄 순서로 고른다. 1600×900 정적 미리보기는 화면 크기에 맞춰 축소한다. 오른쪽에서 대사·그림·장면·소리를 고친다. 브라우저는 변경 연산을 로컬에 보관하고, 「보내기」 한 번에 UUID 배치 하나를 Supabase에 쓴다. 올린 파일은 Storage에 먼저, 권리 메타데이터는 `collab_uploads`에, 연산은 `collab_changes`에 들어간다. 실패하면 변경은 남고 zip을 내려받을 수 있다. 로그인은 없으므로 작성자 이름은 자유 입력이며 신원 확인을 뜻하지 않는다.

## 데이터와 권위

`collab.site.v2`는 `chapters`, `speakers`, `casts`, `backgrounds`, `audio`, `allowed`, `commit`만 가진다. 장면에는 제목·날짜·시각·날씨·장소·등장·배경·영상·소리·편집 행·기획 칸만 남긴다. 선택지 문구와 반응은 JSON 포인터 행으로 보인다. 선택지의 점수·축·효과, 말투 문맥·규칙, 배역 프로필은 공개하지 않는다. 정본은 여전히 `docs/design/scene-fill/**`와 시드이며 Supabase는 운송용 받은함이다.

`collab_changes.new_value`에는 `collab.changeset.v1`의 연산 한 개를 넣는다. `line.voiceException`은 공개 화면의 작가 예외 요청 전용이며 `pull`에서 현재 로컬 검사기로 그 줄의 실패 중 끌 수 있는 코드만 골라 `line.voiceOff`로 바꾼다. 켜지지 않은 요청은 빈 코드 목록으로 바꾸며 적용 결과에 바뀐 코드를 보고한다. 말투 검사는 공개 브라우저에서 실행하지 않는다. `apply-changeset`은 변경 전체를 검사·적용·동기화하고 실패하면 되돌린다.

## 전송과 가져오기

Supabase 마이그레이션은 `tools/collab-site/supabase/migrations/`에 있다. anon은 새 행과 새 파일을 넣고 보낸 행을 읽는다. 행 상태 변경과 삭제 권한은 없다. 장별 최근 행에는 `new`, `delivered`, `rejected` 상태가 보인다. DB 하루 한도는 변경 2000건·업로드 200건, 배치당 변경 300건이다. 이미지 4MB, 영상 40MB, 소리 15MB 제한이다. 권리 상태는 `unknown` 또는 `private_only`만 받는다.

개발자는 자신의 컴퓨터에서 `python3 -m db.tools.collab pull [--since ISO] [--chapter 사건ID] [--batch UUID]`를 실행한다. 서비스 키는 환경 또는 루트 `.env.local`에서 읽되 로그와 오류에 값이 남지 않는다. `--dry-run`은 받은 행을 `build/collab/pull/<batch>/changeset.json`으로 바꾸고 적용·상태 변경을 하지 않는다. `--no-apply`는 파일도 내려받지만 적용·상태 변경을 하지 않는다. 일반 실행은 원본 파일을 `COLLAB_STORAGE_ROOT`(기본 `/Users/yuminseog/loom_hq/storage/miyeonsi`) 아래 종류별 `collab/`에 보관하고, 변경 묶음에 로컬 사본을 놓아 기존 apply 경로를 쓴다. 성공한 배치만 `delivered`로 바꾼다. 실패는 `new`로 두며 `--reject-failed`를 주면 사유와 함께 `rejected`로 바꾼다. `--branch`는 로컬 가지와 커밋, `--pr`은 개발자의 인증으로 push·PR을 만든다. 이번 작업에서는 실행하지 않는다.

`tools/collab-site/deploy.sh`는 새 임시 폴더로 빌드·가드한 뒤 Vercel에 올리고 공개 URL의 허용 경로 200, 옛 코드·게임·API 경로 404를 확인한다. 배포 뒤 실패하면 rollback 한다. 배포와 원격 DB 설정은 이번 로컬 작업의 실행 범위 밖이다. v1의 `/api/propose`, `collab-inbox.yml`, Pyodide, Ren'Py 웹 게임 배포는 제거했다.

## 장별 문서 유지

한 장의 지원 범위나 장면 수가 바뀌면 같은 PR에서 [설계도의 그 장 블록](../../design-book/parts/collab-tool.md)을 고친다. 장면/대사/선택지 수는 생성한 v2 데이터에서 다시 센다. 원본의 작성 상태와 공개 기능의 구현 상태를 따로 적는다.

## 검증 경계

로컬 `site`와 `guard`가 통과해도 Vercel 공개 경로, Supabase RLS·Storage 권한, 실제 브라우저 송신·개발자 가져오기 성공을 증명하지는 않는다. 운영 연결 전 익명 삽입·조회와 실패 후 재시도, 파일 권리, 외부 저장 경로를 별도로 확인한다.
