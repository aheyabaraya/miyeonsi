# 아키텍처 결정 기록

현재는 [DECISIONS.md](../DECISIONS.md)에 사용자 방향과 미정 제안이 있다. 이 폴더에는 아래 목록의 결정만 등록한다. 제안을 승인 없이 accepted ADR로 전환하지 않는다.

## 사용할 때

엔진 선정, 상태 소유, 저장 포맷·호환 정책, 배역 ID 체계, 플랫폼 연동처럼 변경 비용과 장기 영향이 큰 결정을 남긴다. 오탈자, 한 줄 대사 수정, 작은 결함마다 ADR을 만들지는 않는다. 상세 절차와 근거는 [프로젝트 관리 기준](../PROJECT_GOVERNANCE.md)을 따른다.

1. [0000-template.md](0000-template.md)를 복사해 `0001-short-title.md`부터 만든다. `0000`은 양식 번호이며 실제 결정이 아니다.
2. 결정당 한 파일을 쓰고 최초 상태는 실제 상황에 맞게 표시한다. 제안은 승인 없이 accepted로 바꾸지 않는다.
3. 채택되면 현재 설계·규칙 정본에 결과를 반영하고 [DECISIONS.md](../DECISIONS.md)에는 요약과 ADR 링크를 연결한다. 현재 동작은 정본에서, 결정 이유는 ADR에서 확인한다.
4. 뒤집는 결정은 새 번호로 기록한다. 이전 파일을 지우지 않고 superseded 상태와 양방향 링크를 남긴다.

## 등록 목록

| ID | 제목 | 상태 | 결정일 | 대체 관계 |
|---|---|---|---|---|

| ADR-0001 | [Ren’Py PC 데모 선택](0001-renpy-pc-demo.md) | accepted | 2026-10-10 | P02 엔진 미선정 상태 |
| ADR-0002 | [Unity는 협업 편집기로](0002-unity-collab-editor.md) | rejected | 2026-11-26 | ADR-0003이 이어받음 |
| ADR-0003 | [협업 도구는 공개 웹 페이지로](0003-web-collab-tool.md) | superseded | 2026-11-26 | ADR-0004가 저장·공개 범위 대체 |
| ADR-0004 | [Supabase 협업 변경함](0004-supabase-collab-change-store.md) | accepted | 2026-11-26 | 장별 공개 시제품·변경만 운송 |

다음 번호는 `0004`다. 실행·배포 검증은 개발 일지에서 별도로 확인한다.

## 등록된 결정

- [ADR-0001: Ren’Py PC 데모 선택](0001-renpy-pc-demo.md), 2026-10-10, accepted. 실행·배포 검증 상태는 개발 일지에서 별도 확인.
- [ADR-0002: Unity는 게임이 아니라 협업 편집기로 쓴다](0002-unity-collab-editor.md), 2026-11-26 작성, rejected(Founder 2026-11-26: Unity 폐기).
- [ADR-0003: 협업 도구는 공개 웹 페이지로, 저장은 GitHub PR로](0003-web-collab-tool.md), 2026-11-26 작성, ADR-0004가 대체.
- [ADR-0004: 공개 협업 사이트는 표시용 데이터와 Supabase 변경함을 쓴다](0004-supabase-collab-change-store.md), 2026-11-26 Founder 요청.
