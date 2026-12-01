# 장별 협업 사이트 v2

Status: 로컬 구현 · 공개 배포와 Supabase 실제 연결 검증 전
Domain: design · Type: spec · Audience: internal
작성: 2026-11-26 · Founder 요청: 로그인 없는 Vercel 사이트, Supabase 변경함, 원본 코드 비노출
결정: [ADR-0004](../../adr/0004-supabase-collab-change-store.md) · [ADR-0003](../../adr/0003-web-collab-tool.md)은 대체된 v1 제안

## 한눈에

`python3 -m db.tools.collab site --out <dir>`는 네 시범 사건의 화면 표시 자료만 `collab.site.v2`로 만든다. 공개 폴더에는 정적 HTML·JS·CSS, 배경·초상·소리의 게임 사본, 표시용 `data/site.json`, 공개 anon 설정 `config.js`만 있다. 말투 검사 코드·프로필·규칙표·시드·게임 웹 빌드는 넣지 않는다. 빌드 끝에 `collab guard`가 파일명, 확장자, 자료 키, 서비스 역할 JWT를 검사한다. 배포 스크립트도 빌드와 가드를 먼저 수행한다.

사이트 머리의 **노드 그래프**(2026-12-01 복원, 아래 절)로 1년 전체를 한눈에 보고, 노드를 눌러 그 장면을 연다. 왼쪽 목록으로는 장 → 장면 → 대사 줄 순서로 고른다. 1600×900 정적 미리보기는 화면 크기에 맞춰 축소한다. 오른쪽에서 대사·그림·장면·소리를 고친다. 브라우저는 변경 연산을 로컬에 보관하고, 「보내기」 한 번에 UUID 배치 하나를 Supabase에 쓴다. 올린 파일은 Storage에 먼저, 권리 메타데이터는 `collab_uploads`에, 연산은 `collab_changes`에 들어간다. 실패하면 변경은 남고 zip을 내려받을 수 있다. 로그인은 없으므로 작성자 이름은 자유 입력이며 신원 확인을 뜻하지 않는다.

## 데이터와 권위

`collab.site.v2`는 `chapters`, `speakers`, `casts`, `backgrounds`, `audio`, `allowed`, `commit`, `nodeMap`(노드 그래프, 아래 절), `review`(원고 검토, 아래 절)만 가진다. 장면에는 제목·날짜·시각·날씨·장소·등장·배경·영상·소리·편집 행·기획 칸만 남긴다. 선택지 문구와 반응은 JSON 포인터 행으로 보인다. 선택지의 점수·축·효과, 말투 문맥·규칙, 배역 프로필은 공개하지 않는다. 정본은 여전히 `docs/design/scene-fill/**`와 시드이며 Supabase는 운송용 받은함이다.

`collab_changes.new_value`에는 `collab.changeset.v1`의 연산 한 개를 넣는다. `line.voiceException`은 공개 화면의 작가 예외 요청 전용이며 `pull`에서 현재 로컬 검사기로 그 줄의 실패 중 끌 수 있는 코드만 골라 `line.voiceOff`로 바꾼다. 켜지지 않은 요청은 빈 코드 목록으로 바꾸며 적용 결과에 바뀐 코드를 보고한다. 말투 검사는 공개 브라우저에서 실행하지 않는다. `apply-changeset`은 변경 전체를 검사·적용·동기화하고 실패하면 되돌린다.

## 전송과 가져오기

Supabase 마이그레이션은 `tools/collab-site/supabase/migrations/`에 있다. anon은 새 행과 새 파일을 넣고 보낸 행을 읽는다. 행 상태 변경과 삭제 권한은 없다. 장별 최근 행에는 `new`, `delivered`, `rejected` 상태가 보인다. DB 하루 한도는 변경 2000건·업로드 200건, 배치당 변경 300건이다. 이미지 4MB, 영상 40MB, 소리 15MB 제한이다. 권리 상태는 `unknown` 또는 `private_only`만 받는다.

개발자는 자신의 컴퓨터에서 `python3 -m db.tools.collab pull [--since ISO] [--chapter 사건ID] [--batch UUID]`를 실행한다. 서비스 키는 환경 또는 루트 `.env.local`에서 읽되 로그와 오류에 값이 남지 않는다. `--dry-run`은 받은 행을 `build/collab/pull/<batch>/changeset.json`으로 바꾸고 적용·상태 변경을 하지 않는다. `--no-apply`는 파일도 내려받지만 적용·상태 변경을 하지 않는다. 일반 실행은 원본 파일을 `COLLAB_STORAGE_ROOT`(기본 `/Users/yuminseog/loom_hq/storage/miyeonsi`) 아래 종류별 `collab/`에 보관하고, 변경 묶음에 로컬 사본을 놓아 기존 apply 경로를 쓴다. 성공한 배치만 `delivered`로 바꾼다. 실패는 `new`로 두며 `--reject-failed`를 주면 사유와 함께 `rejected`로 바꾼다. `--branch`는 로컬 가지와 커밋, `--pr`은 개발자의 인증으로 push·PR을 만든다. 이번 작업에서는 실행하지 않는다.

`tools/collab-site/deploy.sh`는 새 임시 폴더로 빌드·가드한 뒤 Vercel에 올리고 공개 URL의 허용 경로 200, 옛 코드·게임·API 경로 404를 확인한다. 공개 Supabase 주소·anon 키(환경 변수 `COLLAB_SUPABASE_URL`·`COLLAB_SUPABASE_ANON_KEY` 또는 저장소 루트 `.env.local`)가 비어 있으면 빌드가 `SITE_CONFIG_EMPTY`로 멈춘다(보내기가 안 되는 사이트를 올린 사고 뒤. 화면만 보는 미리보기·시험은 `--allow-empty-config`). 배포 뒤에는 라이브 `config.js`가 비어 있지 않은 https 주소와 키를 담았는지 `collab config-check`로 확인하고(값은 출력하지 않음) 배포 뒤 어느 확인이든 실패하면 rollback 한다. 배포와 원격 DB 설정은 이번 로컬 작업의 실행 범위 밖이다. v1의 `/api/propose`, `collab-inbox.yml`, Pyodide, Ren'Py 웹 게임 배포는 제거했다.

## 노드 그래프 보기 (2026-12-01)

Founder가 ADR-0003에서 요청한 「한눈에 보는 노드 그래프, 노드를 눌러 고침」은 v1(`tools/collab-web/graph.js`, 커밋 `14e0605`)에 있었으나 v2로 옮길 때 빠졌다. 뺀다는 결정은 없었으므로 Founder 요청(2026-12-01)으로 되살린다. 새 설계가 아니라 v1 기능의 복원이다.

- **자료:** `site_data()`가 만드는 내부 `graph`를 `node_map()`이 `site.json` `nodeMap`으로 줄인다. 노드는 `id`·`kind`(month·day·event·scene·choice·option·ending)·`title`·`sub`·`parent`와, 장면 원고가 있는 사건 아래 노드에만 `chapter`·`scene`(편집기가 여는 곳)을 둔다. 선은 `flow`·`next`·`opens`와 그 이름표(선택지 키, 「활동」·「엔딩」)만. 내부 노드 `data`(선택지 효과·호감 수치·끌림·유리한 자리·선택 묶음·사건 목적·활동 횟수)는 내보내지 않는다. 날짜 노드의 부제는 활동 횟수 대신 「사건 N개」다. 내부 이름 `graph`는 계속 공개 금지 키다.
- **검사:** `collab guard`가 `nodeMap`·`mapNode`·`mapEdge` 허용 키와 노드·선 종류 값을 검사한다. `contains` 선과 허용 밖 키(`data`·`effects` 등)는 실패한다.
- **화면:** `graph.js`(v1 `GraphView`를 옮김)·`graph.css`. 달마다 한 열, 날짜 → 사건 → 장면(옆으로) → 선택 → 선택지. 끌기·휠/두 손가락 확대·미니맵·사건 접기/모두 펼치기·찾기(제목·대사 글, Enter 다음, Shift+Enter 앞)·그래프 숨기기. 처음 화면은 한 해의 첫머리를 읽을 수 있는 크기로, 「전체 보기」가 한 해 전체를 맞춘다. 장면 노드에는 배경 썸네일과 대사 줄 수, 사건 노드에는 장면·대사 수, 보낼 변경이 있는 장면·장에는 「변경됨」이 붙는다.
- **누르기:** 장면 원고가 있는 사건·장면·선택·선택지 노드는 아래 편집기에서 그 장(사건)과 장면을 연다(선택지 노드는 그 문구 줄을 고른다). 장면 원고가 없는 사건·엔딩, 달·날짜 노드는 무엇인지만 알린다. 그래프는 보기 전용이다. 변경은 지금처럼 편집기에서 Supabase로만 간다.
- **v1에서 옮기지 않은 것:** 노드 옆 창(v2 편집기가 대신), 말투 검사 배지(공개 사이트는 말투 검사를 하지 않음).

증거 화면: [처음 화면](evidence/graph-restore/graph-home.jpg), [찾기](evidence/graph-restore/graph-search.jpg), [노드를 눌러 편집기 열기](evidence/graph-restore/graph-click-opens-editor.jpg)(로컬 `--allow-empty-config` 미리보기).

## 원고 검토 화면 (2026-11-28)

`python3 db/tools/agentq.py gate export --out <tmp>/review-queue.json` 뒤 `python3 -m db.tools.collab site --out <dir> --review-queue <tmp>/review-queue.json`(배포 스크립트도 같은 순서). `site.json`의 `review`는 후보마다 장·장면·선택지 문장, 지금 원고 줄과 판, 후보 판마다 문장, 규칙 점수(±5·0)와 감정 이름, 관계·말투, 자동 검토(경로·통과/안 됨·점수·메모·표시), 이미 내린 결정만 담는다. 규칙 표·축·프로필은 넣지 않는다. 결정은 `collab_changes`에 `op = review.decision`, `field_path = /candidates/<id>`, `new_value = {op, scene, candidateID, gateKey, decision, lines?, note?}`로 들어간다(검토 결정만 한 묶음). `collab pull`은 이 묶음을 반영하지 않고 목록과 확인 문구만 내며 행을 `new`로 둔다. `collab pull --accept-reviews`(그리고 `MIYEONSI_SEED_AUTHORITY=db-seed`)일 때만 `agentq gate`가 결정을 기록하고 통과·고쳐서 통과를 원고로 승격한다. `gateKey`가 지금 검토와 다르면 낡은 결정으로 거절한다. 원고에 올라간 생성 줄(`generated`)은 화면에서 잠기고 `apply-changeset`은 `PROMOTED_LINE`으로 거절한다. 설계도: [#review-gate](../../design-book/parts/review-gate.md).

## 카드 블록과 카드 변경 (2026-11-30, 생성 틀 PR 7)

`python3 -m db.tools.collab card-export --out <tmp>/card-queue.json`(agent DB `card_candidate`를 읽기 전용으로, 대기·승인 행) 뒤 `collab site ... --card-queue <tmp>/card-queue.json`(배포 스크립트도 같은 순서). `site.json`의 장에 `eventCard`(물려받는 맥락·목적·감각·진행·히로인 상태와 바람·발화 계획), 선택 비트 장면에 `optionCard`(`leadIn`·선택지마다 플레이어 행동·맞는가·히로인마다 묻는 것·느낌·이유)가 붙는다. 규칙 값·해시·출처·차례 ID·기억 키는 넣지 않고 `guard`가 카드 칸 허용 목록과 값 모양을 본다. 검토 항목에는 칸·변형 키와 그 이름(「관계: 편한 친구 · 실제 0」)·`relationRead`·「대본 바뀜」이 더해진다. 카드 변경은 `collab_changes`에 `op = card.set`(`field_path = /cards/<번호>/<칸 포인터>`, `new_value = {op, scene, cardID, cardHash, path, value}`, 모델이 쓴 칸만)·`card.decision`(`field_path = /cards/<번호>`, `new_value = {op, scene, cardID, cardHash, decision approve·reject, note?}`)으로 들어가고 묶음은 카드 변경만이다. `collab pull`은 목록만 내고 행을 `new`로 둔다. `collab pull --accept-cards`일 때 카드 대기열에 고친 판(카드마다 하나, `revision_of`)과 결정을 넣고 승인 카드는 `card promote` job으로 시드에 쓴다(`MIYEONSI_SEED_AUTHORITY=db-seed`). `cardHash`가 지금 카드와 다르거나 이미 결정된 카드는 낡은 변경으로 거절한다. 카드 글은 원고 파일에 들어가지 않는다. 마이그레이션 `20261130000000_card_ops.sql`은 원격에 적용하지 않았다. 설계도: [#frame-site](../../design-book/parts/frame-site.md).

## 장별 문서 유지

한 장의 지원 범위나 장면 수가 바뀌면 같은 PR에서 [설계도의 그 장 블록](../../design-book/parts/collab-tool.md)을 고친다. 장면/대사/선택지 수는 생성한 v2 데이터에서 다시 센다. 원본의 작성 상태와 공개 기능의 구현 상태를 따로 적는다.

## 검증 경계

로컬 `site`와 `guard`가 통과해도 Vercel 공개 경로, Supabase RLS·Storage 권한, 실제 브라우저 송신·개발자 가져오기 성공을 증명하지는 않는다. 운영 연결 전 익명 삽입·조회와 실패 후 재시도, 파일 권리, 외부 저장 경로를 별도로 확인한다.

## 운영 연결 (2026-11-26)

| 무엇 | 값 |
|---|---|
| 공개 주소 | https://miyeonsi-collab.vercel.app (Vercel 프로젝트 `miyeonsi-collab`, 로그인 없음) |
| Supabase | 프로젝트 `miyeonsi-collab`, ref `iitnyafglfkvfmvreoxq`, 서울(`ap-northeast-2`), 무료 플랜. 기존 계정과 **다른 Supabase 계정**(조직 「ab luna」)에 있다. 그 계정의 다른 두 프로젝트는 멈춤 상태라 무료 한도 안 |
| 비밀 값 | 저장소 루트 `.env.local`(git 무시)에만: `SUPABASE_ACCESS_TOKEN`(Founder가 넣음), `SUPABASE_DB_PASSWORD`(무작위 생성), `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`(CLI에서 바로 파일로). 화면·로그·git에 내지 않는다. 공개 `config.js`에는 주소와 익명 키만 |
| 마이그레이션 | `tools/collab-site`에서 `supabase link --project-ref iitnyafglfkvfmvreoxq` 뒤 `supabase db push`(비밀번호·토큰은 `.env.local`에서 환경 변수로) |
| 배포 | 저장소 루트에서 `bash tools/collab-site/deploy.sh`(사이트 만들기 → `collab guard` → 배포 → 공개 주소 확인, 실패하면 되돌림) |
| 가져오기 | 저장소 루트에서 `python3 -m db.tools.collab pull --dry-run` 뒤 `pull`(필요하면 `--branch`·`--pr`) |

확인한 것(같은 날): 익명 넣기 201, `status`를 `delivered`로 넣기 401, 익명 고치기·지우기는 0행, 장과 장면 달이 다르면 400, 허용 밖 Storage 경로 400. 공개 사이트에서 3월 b5 대사를 「난 너가 너무 죠아 ~~! ♡」로 고치고 작가 예외 요청 → 변경함 2행 → `pull`(저장소 사본) 2.6초: 원고 줄 + `voiceOff`(`EMOTICON_NOT_ALLOWED`·`PUNCT_TILDE`), `text.ko.json`·`year.json`·말투 보고 다시 만듦, 두 행 `delivered`. 공개 사이트 「보낸 변경」에 두 행이 `delivered`로 보임.

