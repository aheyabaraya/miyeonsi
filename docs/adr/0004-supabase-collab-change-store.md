# ADR-0004: 공개 협업 사이트는 표시용 데이터와 Supabase 변경함을 쓴다

- 상태: accepted (Founder 요청 2026-11-26; 운영 검증은 별도)
- 작성·결정일: 2026-11-26
- 결정권자: Founder
- 대체: [ADR-0003](0003-web-collab-tool.md)의 공개 Pyodide·GitHub 함수 저장 경로

## 배경

ADR-0003 초안은 규칙 코드와 말투 자료를 공개 사이트에 싣고 `/api/propose`가 GitHub PR을 만드는 구조였다. Founder는 원본 Python 코드·규칙을 공개하지 않고, 비개발자가 장별로 제안한 **변경만** 개발자에게 전달하도록 요청했다. 로그인 없는 Vercel 사이트와 Supabase DB를 지정했다.

## 결정

공개 번들은 `collab.site.v2`의 표시용 장면·자산, 정적 화면, anon 설정만 담는다. 빌드 가드가 금지 파일·키를 검사한다. 브라우저의 「보내기」는 Storage와 Supabase 변경 행에 한 배치를 쓴다. Supabase는 운송함이고 게임 정본이 아니다. 개발자는 로컬 `collab pull`에서 서비스 키로 배치를 가져와 기존 `apply-changeset` 검사에 통과시킨다. 성공 뒤에만 전달 상태를 바꾼다. 작가 예외는 공개 브라우저에서 규칙을 고르지 않고 요청으로 보내며 로컬 검사에서 적용 코드를 정한다. v1 GitHub 함수와 작업 흐름, Pyodide와 웹 게임 미리보기 배포는 제거한다.

## 결과와 호환

기존 `collab.changeset.v1` 적용 계약과 시드·게임 저장 구조는 유지한다. 새 `line.voiceException`은 운송 단계에서 `line.voiceOff`로 변환한다. v1 사이트 데이터는 v2 화면에서 읽지 않는다. 공개 사이트는 게임 진행 엔진이 아니라 정적 화면이다. 파일 권리 `unknown`·`private_only`만 허용한다.

## 검증과 남은 일

로컬 빌드·가드·문법 검사와 단일 변환 스모크를 수행했다. Supabase 마이그레이션·RLS·Storage와 Vercel 공개 경로, 실제 브라우저 송신·개발자 가져오기는 운영 연결 뒤 검증한다. 정본은 [협업 사이트 설계](../design/collab-tool/README.md), [기능명세](../specs/FUNCTIONAL_SPEC.md), [변경함 위키](../wiki/data/collab-change-store.md)다.
