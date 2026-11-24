# 변경 관리 설계 (db-schema 몫)

작성 2026-11-25 · 상태 **설계안, Founder 선택 4건 반영 (C1·C2·C3 표 모양 확인)** · 근거 [변경 관리 권장안](../docs/plans/2026-11-25-change-management.md) 3절 db-schema, [유지보수성 검토](../docs/plans/2026-11-25-maintainability-review.md) M3

구현 명세 뼈대는 [CHANGE_MGMT_SPEC.md](CHANGE_MGMT_SPEC.md)다. 진행 순서는 ingest와 같다: 뼈대(이 세션) → 구체화(Codex Sol medium) → 검토 → 구현(Grok 4.6 xhigh) → 검토.

## 1 Founder 결정 (2026-11-25 이 세션)

| ID | 결정 |
|---|---|
| H1 | 이름과 그림은 **멤버**가 가진다. 배역에 다른 멤버를 앉히면 이름·그림이 자동으로 바뀐다. 게임에서만 다른 이름을 쓸 때는 배역 덮어쓰기 칸을 쓴다 |
| H2 | 대사 속 이름 뒤 조사는 **조사 토큰**으로 처리한다. `{cast:cast.01\|은}`은 이름의 받침에 따라 은/는을 고른다 |
| H3 | 토큰은 본명, 짧은 이름, 애칭에 쓴다. 대사·선택지·사건 제목·목적·콜백 문구 모두 바꾼다 |
| H4 | 권리 미확인 자산은 **출시 빌드에서만** 막는다. 개발·시험 빌드는 그대로 쓴다 |
| H5 | 히로인 그림을 loom PR #29 최종 16장으로 바꾼다(커맨더 전달, Founder 결정). 게임 `member_id`는 identity 코드 M01–M16이고, 행마다 `identity_ref`(identity.Mxx)와 `idol_member_ref`(M01–M13, M14–M16은 비움)를 적는다. N01–N03은 묘비로 남기고 M14–M16을 대체로 적는다. **표 모양은 Founder가 고르지 않았고 권장안으로 진행했다.** Founder는 이 질문에 「이름은 그대로, M14–16은 코드 말고 이름을 지어 달라」고 답했다. H1은 그대로다 |
| H6 | 이름: cast.01–13은 `content.json` 이름 그대로. cast.14 **미루**(INTP), cast.15 **단아**(ESTJ), cast.16 **모아**(ESFJ)는 Founder가 후보 중에서 골랐다 |
| H7 | 16장의 권리 상태는 **출시 가능**(`cleared_for_release`). 생성 입력에 제3자 스타일 샘플이 들어간 사실은 출처 칸에 그대로 남긴다 |
| H8 | 초상은 흰 배경, 표정 하나다. 전용 그림이 생길 때까지 호감 단계 표정 0/20/40/60/80은 이 초상으로 대신하고 내보내기 검사가 경고한다. 깜박임·입 프레임과 투명 배경은 별도 제작이다 |

## 2 확인한 사실 (2026-11-25, 시드 기준)

- 「새얀」이 들어간 대사 162줄(전체 1,010줄), 선택지 문구 31개, 사건 제목·목적 8개. 커맨더 문서의 89줄보다 많다.
- 이름 뒤 조사: 은 82, 이 64, 에게 10, 의 8, 과 3, 이야 2, 을 1 등.
- 이름이 따로 적힌 곳: `casts[].name`, `speakers.saeyan.name`, `saeyan_actor.json` `displayNameKo`.
- 그림 경로는 actor JSON `frames`에 직접 있다. 권리·출처는 `docs/SAEYAN_ASSET_PROVENANCE.json`, 배경은 `MVP_BACKGROUND_PROVENANCE.json`, 음악은 `AUDIO_PROVENANCE.json`에 흩어져 있다. 새얀 그림은 `publicReleaseCleared: false`다.

## 3 표 모양 (Founder에게 보인 그림)

- **C3 배역 ↔ 멤버:** `cast_member_assignment(cast_id, seq, member_id, status 제안/승인/은퇴, reason, decided_on)`. 현재 멤버는 승인된 행 중 seq가 가장 큰 것이다. `cast.member_id` 열은 이 표로 옮긴다. 세이브는 배역 ID만 본다(runtime-contract R5).
- **C2 이름:** `member_name(member_id, kind 본명/짧은이름/애칭, locale, text)`, `cast_name_override(cast_id, kind, locale, text)`. 이름 = 배역 덮어쓰기 → 없으면 현재 멤버의 이름. `speakers` 이름과 actor JSON `displayNameKo`는 내보낼 때 여기서 만든다.
- **C1 자산:** `asset(asset_id, kind, current_revision, contains_text)`, `asset_revision(asset_id, revision, path, sha256, bytes, width, height, source_kind, source_ref, creator, generator_json, license_terms, rights_status, derived_from, replaced_reason, created_at)`, `cast_asset(cast_id, use, affection_stage, emotion_id, asset_id)`, `actor_layout(cast_id, base_asset_id, base_revision, canvas·display·anchor, patches_json, animation_json)`. actor JSON은 이 표에서 생성한다. `scene.image_path`와 `expression_stage.image_key`는 `asset_id`로 바꾼다.
  - 그림은 멤버가 가진다(H1). `cast_asset`은 「이 배역이 지금 쓰는 그림」을 현재 멤버의 자산에서 고른다. 멤버 자산 표 `member_asset`을 두고 `cast_asset`은 그 안에서만 고르게 할지는 명세 구체화에서 정한다.

## 4 미처 고려 못 한 것 (이번에 넣음)

| 항목 | 처리 |
|---|---|
| 조사 (H2) | 토큰 문법에 조사 쌍(은/는, 이/가, 을/를, 과/와, 아/야, 이야/야, 이랑/랑, 으로/로)을 넣는다. ㄹ 받침 + 으로는 로 |
| 「새얀이」의 애칭 접미사 | 주격 「이」와 구분이 안 된다. 받침 없는 이름이면 결과가 갈린다. 변환 도구가 「이」로 끝나는 경우를 사람 확인 목록으로 뽑는다 |
| 그림 교체 뒤 얼굴 패치 좌표 | `actor_layout.base_revision`이 현재 그림 판과 다르면 내보내기 경고 |
| 글자가 박힌 그림 | `asset.contains_text`. 이름이 바뀌면 영향 목록에 나온다 |
| 음성 | 자산 종류 `voice`. 문장 해시와 묶어 낡음을 표시하는 것은 voice-rules 몫 |
| 출시 권리 (H4) | 출시 채널 내보내기에서 `rights_status != 'cleared_for_release'`인 사용 중 자산이 있으면 실패 |
| 세이브 썸네일 | 옛 얼굴이 남은 세이브 썸네일은 바꿀 수 없다. 알려진 한계로 둔다 |
| 시드 판 번호 | `catalog_meta.schema_version`은 지금 게임 세이브 판(4)이다. 시드 판은 따로 `seed_meta`로 둔다(M3) |

## 5 나머지 항목 (설계 요지)

- **R1 오래된 칸:** 승인된 반응 중 지금 페르소나·말투·프롬프트·모델과 해시가 다른 칸을 보여 주고, 그 칸만 새 패킷으로 만든다.
- **R2 되돌리기:** 직전에 대체된 승인을 되살리고, provenance 행만 되돌린다. 기록을 덧붙인다.
- **R4 점수는 시드에 쓰지 않음:** 템플릿 사건이 생기면, 반응 승인은 대사만 시드에 쓰고 점수는 내보낼 때 규칙으로 계산한다. 기존 51사건(템플릿 아님)은 지금처럼 효과 행을 쓴다. 템플릿 구조는 event-system M1 결과를 받아 맞춘다.
- **M3 시드 판·마이그레이션:** `seed_meta.seed_format_version`과 schema.sql 머리의 판이 다르면 build 실패. `db/migrations/NNN_이름.py`가 시드 → 시드로 옮긴다.
- **C4 묘비:** `retired_id(id, id_kind, retired_on, reason, replaced_by)`. 살아 있는 표가 묘비 ID를 쓰면 build 실패. 엔딩 사건 ID는 묘비 금지(대체만).
- **C5 영향 명령:** `yeardb.py impact <ID>`. FK 그래프, 토큰, provenance, 대기열 후보를 따라가 영향 행을 찾고 문장/자산/구조/규칙으로 분류한다. 「구조」에 무엇이 드는지는 runtime-contract의 구조 지문 목록을 기준으로 한다(받기 전에는 자리만).
- **C6 내보내기 검사:** 쓰이지 않는 자산, 없는 파일, 해시 불일치, 풀리지 않은 토큰, 빈 표정 단계(경고), 패치 기준 판 불일치(경고), 출시 권리. 도달 불가 비트는 비트 표가 생긴 뒤.
- **C7 도구 판 고정:** build가 Python·SQLite 판을 확인한다. 허용 판은 `db/README.md`와 코드에 같은 값으로 둔다.

## 6 토큰 전환 단계

1. **1단계 (이번):** 시드에 토큰을 넣고, `year.json`과 actor JSON으로 내보낼 때 이름으로 풀어 쓴다. 지금 파일과 바이트가 같아야 한다. 이것이 162줄 변환의 정답 검사다.
2. **2단계 (runtime-contract 뒤):** 내보내기가 토큰을 그대로 두고 게임이 화면에서 바꾼다. 전환 스위치 하나로 바꾼다.

## 6-1 초상 16장 가져오기 입력

[imports/identity-portraits-2026-11-25.json](imports/identity-portraits-2026-11-25.json)에 담았다. 확인한 것은 다음과 같다.
- 출처는 loom PR #29의 `identity-portraits.json`이다. blob `74fe192`, 브랜치 커밋 `2ae40f3`, 파일 sha256까지 적었다.
- 로컬 파일 16장(`/Users/yuminseog/loom_hq/storage/highlight/identity/final/…`)의 sha256, 바이트, 픽셀 크기(1086×1448)가 목록과 모두 일치했다.
- MBTI는 `content.json` 배역과 모두 같았다.

마이그레이션 004가 이 파일을 `asset`, `asset_revision`, `cast_asset`, `member`, `member_name`, `retired_id`에 넣는다. 그림 설명(`look`)은 자산 메모일 뿐이고 성격 근거로 쓰지 않는다(F14). 게임 화면의 그림 교체(프로토타입 3명)는 ref-cast가 맡는다.

## 7 열린 것

- runtime-contract의 구조 지문 목록(C5 분류 기준).
- event-system M1(choice를 비트 단위로)의 스키마 반영. 유지보수성 검토 M1·M5는 Founder 확인 전이다.
- `member_asset`을 둘지(3절).
- 「새얀이」 확인 목록은 사람이 본다.
