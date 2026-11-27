# 협업 변경함

사이트에서 보낸 변경을 개발자가 가져갈 때까지 두는 Supabase 운송함. 게임 내용의 정본은 아니다.

- 코드 이름: `public.collab_changes`, `public.collab_uploads`, Storage `collab-uploads`
- 정본 위치: [마이그레이션](../../../tools/collab-site/supabase/migrations/20261126000000_collab_changes.sql), [협업 사이트 설계](../../design/collab-tool/README.md)
- 결정: Founder 2026-11-26 공개·무로그인 사이트와 변경만 전달

## 설명

한 번 「보내기」가 한 `batch_id`다. 변경 행은 연산·장·장면·작성자·메모를 담고 새 상태에서 시작한다. 파일은 Storage 객체와 권리 메타데이터 행으로 함께 기록한다. 익명 브라우저는 새 행 삽입과 보낸 행 조회만 가능하다. 개발자 `collab pull`이 로컬 정본에 검사를 거쳐 반영한 뒤 서비스 역할로 상태를 `delivered`로 바꾼다. 실패하면 새 상태를 유지하거나 명시적 `--reject-failed`로 거절한다. 작성자 이름은 인증된 신원이 아니다. 사이트가 변경함에 보내려면 공개 `config.js`에 Supabase 주소와 anon 키가 있어야 하므로, 둘 중 하나라도 비면 배포용 빌드는 `SITE_CONFIG_EMPTY`로 멈춘다.

## 관련

- [파일 하나 파트 하나](../rules/part-ownership.md)
- [협업 사이트 설계도](../../design-book/parts/collab-tool.md)
