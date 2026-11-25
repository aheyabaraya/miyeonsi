# 루아 손님 등장: 새얀 사건 두 곳 (2026-11-25)

Status: implemented on branch `claude/ref-cast-b45cc1` (not pushed) · Founder 승인 2026-11-25
Owner: ref-cast 세션. 결정 정본은 [DECISIONS.md](../DECISIONS.md)이며, 이 문서의 결정 후보는 커맨더가 그곳에 옮긴다.

## 1. 무엇을 했나

- 루아(`cast.04`, INFP, M04)가 **연간 배역에 손님 히로인으로** 들어왔다. 루아에게는 연간 루트가 없다. 등장과 호감 기록만 있다.
- 3/8 `p3.saeyan.meet` 「신발이 나온 하늘」: 도서관으로 가던 루아가 같은 길목에 선다(동시 등장 → 한 명 고르기).
- 4/19 `p3.saeyan.overbook` 「두 번 적힌 약속」: 루아가 끼어들고, 새얀이 뒤로 밀어 둔 약속의 상대가 루아였음이 드러난다(끼어들기 + 겹친 약속).
- 새얀의 점수·플래그·선택 ID·선택 수(각 3개)는 그대로다.

## 2. 근거

| 항목 | 근거 | 기획서 원문 / 확장 |
|---|---|---|
| 누구를 | 새얀(ENFP)과 루아(INFP)는 E/I 하나만 다르다. 14쪽 궁합표에서 NF·NT 플레이어 8유형이 둘 다 30~40으로 시작한다 | 14쪽 표(원문). 「경쟁자」 해석은 분석 |
| 첫 만남 점수 | 15쪽 예시: 호수 = E +5 / I −5, 도서관 = I +5 / E −5 | 원문은 권유받은 히로인 한 명. **같이 있는 히로인에게도 적용하는 것은 확장**(Founder 승인) |
| 겹친 약속 점수 | 02 기준표 INFP·ENFP 모두 P(스스로 정하게 둠 +, 위에서 정함 −) | **확장**(mbti-criteria 03 극 태그 규칙의 선적용) |
| 등장 방식 | 레퍼런스: 오등분 다섯 개의 추억·아마가미·Being a DIK(한 명 고르기), 토토노·Echoes of Yesterday(끼어들기), WHITE ALBUM 2(겹친 약속) | 원자료 `/Users/yuminseog/loom_hq/.work/miyeonsi-references/` (git 밖). 대사·고유 설정은 가져오지 않았다 |
| 루아 말투 | INFP 유형 기준(02 기준표: 소수와 깊게, 은유로 감정, 가치가 걸리면 단호)만 근거. 멤버 프로필은 쓰지 않음(F14) | 초안. voice-rules 말투 검사 전 |

## 3. 점수표

| 사건 | 선택(그대로) | 새얀(그대로) | 루아(추가) |
|---|---|---|---|
| 3/8 meet | 도서관에서 같이 책 읽자 | −5 | +5 |
| | 호수까지 한 바퀴 걷자 | +5 | −5 |
| | 다음에 보자 | 0 | 0 |
| 4/19 overbook | 물건만 빌려 주고 빠진다 | 0 | 0 |
| | 두 칸만, 조정은 새얀에게 | +5 | +5 |
| | 내가 다 다시 정한다 | −5 | −5 |

루아 시작 호감은 14쪽 표 열 INFP 그대로다(ENFJ·ENTJ 플레이어 40, 그 밖의 NF·NT 30, S 8유형 0). 오늘 추가분은 최대 +10 / 최소 −10이다.

## 4. 바뀐 계약

| 영역 | 이전 | 이후 |
|---|---|---|
| 교차 배역 규칙 (`p2_core.py`) | 히로인 사건은 그 히로인 호감만 바꿀 수 있음 | 사건 소유 히로인 + **무대에 선(activeCastIDs) 히로인**만 바꿀 수 있음. 무대에 없는 배역은 계속 거부 |
| 연간 배역 | `cast.01` | `cast.01`(루트), `cast.04`(루트 없음) |
| 10월 후보 | 루트가 있는 배역 | 그대로. 루아는 80 이상이어도 후보에 나오지 않음 |
| contentVersion (라벨) | `annual.pilot.1` | `annual.pilot.2` |
| castMappingVersion (라벨) | `phase3.provisional.1` | `phase3.provisional.2` |
| 새얀 구조 지문 | `bd270f7d…` | `22f92ba4…` (이전 기록 한 줄) |
| schemaVersion / rulesetVersion / buildID | 4 / `annual.qa-comparison.1` / `miyeonsi-annual-0.5.0-private` | 변경 없음 |
| 원고 정본 | 잠긴 초안 + 오버레이(`compile_year.py`) | `db/seed/`(판 12) → `yeardb.py export`. `compile_year.py`는 `local_verify.sh`·`build_pc.sh`에서 빠짐(파일은 출처로 남김) |
| 시드 행(판 12) | — | `cast` cast.04, `cast_member_assignment` cast.04→M04, `cast_asset` 4행(기존 루아 프레임), `actor_layout` actor.lua→cast.04, `speaker` lua, `event_line` 15줄, `effect` 7행, `event_cast_binding` 4행 |

## 5. 이전 세이브 처리 방침 (game-save-migration, 런타임·세이브 계약 4.3)

main에 들어온 PR 6 계약에서는 세이브를 **구조 지문**으로만 비교하고, 출시한 구조마다 지금 구조로 가는 길이 있어야 빌드 검사가 통과한다. 그래서 처음 적었던 「미지원 안내, 변환 없음」을 바꿨다(2026-11-25, main 병합 때).

- **방침: 옮김(히로인 추가).** `game/data/save_migrations.json`에 한 줄: `from` 0.6.1 새얀 구조 `bd270f7d…` → `to` 새 구조 `22f92ba4…`, `kind: mapped`, `castChanges: {"cast.04": {"policy": "add"}}`, `rulesPolicy: none`, Founder 승인 근거.
- 옮길 때 루아 관계 칸은 그 세이브의 시작 프로필(`approved.mbti.<플레이어>` 또는 QA 프로필) 값으로 채운다. 새얀 호감·기억·커서·기록은 바꾸지 않는다. 원본은 숨은 칸 `_migrated-…`에 남는다(계약 4.1).
- 3/8 이후에 만든 세이브는 루아 없이 첫 만남을 이미 지났다. 그 선택의 루아 점수는 주지 않는다(플레이어가 본 적 없는 장면 점수를 지어내지 않음). 4/19 전 세이브는 4/19 사건에서 루아를 만난다.
- 루아 개발 슬라이스(`75b1555d…` → `532e491b…`)는 추가만 있어 자동으로 옮겨진다.

| 저장 시점(0.6.1) | 처리 |
|---|---|
| 프롤로그~3/8 전 | 옮김. 루아 = 시작 프로필 값. 3/8에 루아가 등장한다 |
| 3/8~4/19 사이 | 옮김. 루아 = 시작 프로필 값(첫 만남 점수 없음). 4/19에 루아가 끼어든다 |
| 4/19 이후 | 옮김. 루아 = 시작 프로필 값. 두 장면은 지나갔다 |
| 이번 판에서 새로 만든 세이브 | 그대로 열림 |

- 시험: `scripts/save_compat.py check`(출시 관문), `tests/phase9/test_save_contract.py`(옛 세이브 고정 자료 10개가 「옮김」으로 열리고 커서·판이 같음, `test_released_saeyan_save_gains_lua_at_initial_value`). 고정 자료의 기대값을 `converted` → `migrated`로 바꿨다(구조가 바뀐 판에서는 변환 뒤 옮김이 맞다).

## 6. 검증 기록

`renpy/phase3-year-runtime/` 기준, 2026-11-25 이 Mac(macOS 15.5 arm64, Python 3.14.8, Ren'Py SDK 8.5.3 arm).

- `bash scripts/local_verify.sh`: `yeardb.py check` 바이트 일치, phase3/7/8 테스트 전부 OK.
- `tests/phase7/test_lua_slice.py`: OK(루아 개발 슬라이스가 cast.04 중복 없이 빌드됨).
- `renpy.sh . lint --error-code`: exit 0.
- 실제 엔진 실행(`tests/phase3/native/run_native.py`, 격리 복사본, dummy 비디오): 결과는 이 문서 아래 7절에 적는다.
- 이번 변경 전부터 실패하던 것(기준 커밋 `1e0714f`에서도 실패, 이번 범위 밖): `tests/phase5/test_modular_graph.py::test_legacy_compiled_catalog_golden`, `tests/phase4/test_situational.py::test_reducer_and_story_unchanged`(고정 해시 비교).

## 7. 실제 실행 결과

Ren'Py SDK 8.5.3 러너, 프로젝트 격리 복사본(scratch), `--savedir` 격리, 실제 비디오 드라이버. 설치 앱을 런처에서 클릭한 것이 아니다.

- 기존 `test year_play`(새얀 첫 만남 호수 → 저장 → 타이틀 → 이어하기): **PASSED**. 호감 30→35, 이어하기 뒤 같은 커서·같은 호감, 토스트 없음.
- 이번 루아 확인용 테스트(`testsuite ref_cast_lua`, scratch 파일, 저장소에 넣지 않음): 시작 화면에서 ENTJ 기본값으로 시작해 **새얀 30, 루아 40, castMappingVersion phase3.provisional.2**까지 확인했다. 그 뒤(첫 만남 루아 등장·도서관 선택 점수·겹친 약속 끼어들기·저장/이어하기)는 **확인하지 못했다.** 테스트 클릭 타이밍 문제로 여러 번 다시 띄웠고, Founder 지시(2026-11-25, 커맨더 경유)로 실행을 멈췄다. 새 실행은 Founder 허락 뒤에만 한다.
- 실행 전 확인된 것(파이썬 리듀서 기준, 엔진 화면 아님): `local_verify.sh` 전체 통과, 두 사건의 선택별 새얀·루아 점수와 루아 `introduced` 플래그는 `year.json` 출력과 경로 테스트로 확인.

## 7-1. 이름 토큰 (C2)

시드 판 5(db-schema `5ccf5a0`) 위로 옮기면서 루아 15줄의 이름을 모두 조사 토큰으로 썼고, main(`de8be73`, 판 12) 병합 때 같은 내용을 판 12 행으로 다시 넣었다. 출력 문장은 리베이스 전과 같다(`year.json` 비교 결과 차이는 아래 한 줄뿐).

- `{cast:cast.01|이}`·`{cast:cast.01|이랑}`(새얀이·새얀이랑), `{cast:cast.04|는}`·`{cast:cast.04|가}`(루아는·루아가), 부를 때 `{cast:cast.01}`(「새얀,」).
- `p3.saeyan.meet.line.lua.002`: 원래 「루아다!」였으나 조사 목록에 서술격 「다」가 없어 부름 `{cast:cast.04|야}!`(루아야!)로 바꿨다.

## 7-2. 그림

이번 변경은 새 이미지를 들이지 않았다. 루아 그림은 저장소에 이미 있던 `game/images/lua/*`와 `data/lua_actor.json`을 그대로 쓴다. PR #29 최종 16장으로 바꾸는 일은 Founder 선택(배경 투명 처리, 깜박임·입 프레임, 저장소 포함·크기) 뒤에 하며, 출처·해시·권리 기록은 db-schema의 자산 등록(C1)으로 한다.

## 8. 남은 결정 (커맨더 → DECISIONS.md 후보)

1. 콘텐츠 정본을 `db/seed/`로 옮기고 `compile_year.py`를 은퇴시킨 것(이번 첫 시드 집필에서 실행). 2026-10-10 「DB 없음」 결정을 대체하는 기록이 필요하다.
2. 「같이 있는 히로인에게도 같은 점수 규칙 적용」(확장) — 마스터 플랜 3절 식과 같다.
3. 손님 히로인(루트 없는 배역)은 10월 후보에 나오지 않는다. 기획서 14쪽은 80 이상 히로인이 여럿이면 한 명을 고르게 한다. 루아 루트가 생기면 다시 정한다.
4. 사건 하나 안에서 등장·퇴장을 줄 단위로 표시하려면 `event_line`에 줄별 무대 배역 열이 필요하다(지금은 사건 전체에 두 사람이 서 있다. 호수 선택 뒤 루아가 떠나는 장면에서도 그림은 남는다). 스키마는 db-schema 세션 소관이다.
