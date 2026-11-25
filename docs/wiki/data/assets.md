# 자산

그림·음성·UI 파일과 그 판, 출처, 권리를 적은 표.

- 코드 이름: `asset`, `asset_revision`, `cast_asset`, `actor_layout`
- 정본 위치: [db/schema.sql](../../../db/schema.sql), 초상 입력 [db/imports](../../../db/imports)
- 결정: C1, H1, H4~H8
- 쓰지 않는 말: 리소스

## 설명
그림의 주인은 멤버다. 배역에 다른 멤버를 앉히면 그림이 따라 바뀐다. 파일을 바꾸면 새 판(revision)이 생기고 sha256과 권리 상태가 함께 남는다. 출시 채널 내보내기는 권리 미확인 자산을 막는다. 표정 그림이 없으면 「단계+감정 → 단계 → 기본」 순서로 대신하고 경고한다. 예: 초상 16장은 `highlight_storage`에 있고, 게임에 연결하는 일은 ref-cast가 한다.

## 관련
- [시드](seed.md)
- [변경 관리 설계](../../../db/CHANGE_MGMT_DESIGN.md)
