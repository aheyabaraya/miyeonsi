# 협업 변경함

사이트에서 보낸 변경을 개발자가 가져갈 때까지 두는 Supabase 운송함. 게임 내용의 정본은 아니다.

- 코드 이름: `public.collab_changes`, `public.collab_uploads`, Storage `collab-uploads`
- 정본 위치: [마이그레이션](../../../tools/collab-site/supabase/migrations/20261126000000_collab_changes.sql), [협업 사이트 설계](../../design/collab-tool/README.md)
- 결정: Founder 2026-11-26 공개·무로그인 사이트와 변경만 전달

## 설명

한 번 「보내기」가 한 `batch_id`다. 변경 행은 연산·장·장면·작성자·메모를 담고 새 상태에서 시작한다. 파일은 Storage 객체와 권리 메타데이터 행으로 함께 기록한다. 익명 브라우저는 새 행 삽입과 보낸 행 조회만 가능하다. 개발자 `collab pull`이 로컬 정본에 검사를 거쳐 반영한 뒤 서비스 역할로 상태를 `delivered`로 바꾼다. 실패하면 새 상태를 유지하거나 명시적 `--reject-failed`로 거절한다. 작성자 이름은 인증된 신원이 아니다. 사이트가 변경함에 보내려면 공개 `config.js`에 Supabase 주소와 anon 키가 있어야 하므로, 둘 중 하나라도 비면 배포용 빌드는 `SITE_CONFIG_EMPTY`로 멈춘다.

## 장 규칙은 사건 표에서 나온다 (2026-11-28)

변경함이 받는 장(사건)과 그 장의 장면은 SQL에 적어 두지 않고 사건 표에서 만든 조회표 `public.collab_chapters`가 정한다([마이그레이션](../../../tools/collab-site/supabase/migrations/20261128020000_collab_chapter_lookup.sql)). `collab_changes.chapter`는 그 표를 가리키는 외래 키이고, 장면이 그 장에 속하는지(입구·끝은 장 ID, 비트는 그 장의 비트 접두사)는 같은 표를 읽는 트리거가 본다. 익명 권한은 그대로다: 변경함은 삽입·조회, 조회표는 조회만. 새 사건은 마이그레이션이 아니라 `python3 -m db.tools.collab chapters sync --apply`(커맨더·Founder 몫)로 조회표에 한 행 더한다. `collab chapters check --remote`는 배포된 조회표와 사건 표의 차이(없는 것·남는 것·다른 것)를 읽기만 해서 보고한다.

## 카드 고침과 결정 (2026-11-30, 생성 틀 PR 7)

사이트의 카드 블록에서 보낸 변경은 연산 `card.set`(모델이 쓴 카드 칸 하나, `field_path` = `/cards/<번호>/<칸 포인터>`)과 `card.decision`(승인·거절과 메모, `field_path` = `/cards/<번호>`)이다. 값에는 사이트를 만들 때의 카드 해시가 들어가 낡은 결정을 막는다. 카드 변경은 대사·그림·소리와 다른 묶음으로 보낸다. `collab pull`은 목록만 보이고, `--accept-cards`일 때 카드 대기열에 고친 판과 결정을 넣고 승인 카드를 `card promote` job으로 시드에 쓴다. 변경함의 연산 목록과 모양 검사는 마이그레이션 파일 `20261130000000_card_ops.sql`이 더한다(Founder 승인 뒤 원격 적용). 선택지 카드에서 고칠 수 있는 칸은 플레이어 행동·맞는가·이유·묻는 것·히로인 이유뿐이고, 규칙이 정하는 점수 칸과 감정(F173)은 고치면 거절된다.

## 관련

- [파일 하나 파트 하나](../rules/part-ownership.md)
- [협업 사이트 설계도](../../design-book/parts/collab-tool.md)
- [카드](context-card.md)
