# 등록 명령 · 사전 점검 · 협업 장 규칙 실행 기록 (2026-11-28)

Status: 실행 기록. 브랜치 `claude/register-verify`(작업 폴더 브랜치 `worktree-agent-af4775c5f283cd0ad`). 설계도 장: [register-verify](../design-book/parts/register-verify.md).

## 한 줄 요약

새 히로인·새 히로인 사건 등록, 병합 전 점검, 협업 변경함 장 규칙을 사람 손에서 도구로 옮겼다. 증명으로 12명 중 시온(`cast.13`, INTJ)의 첫 만남 사건 껍데기 `ev.2024-04.m13.meet`(4/12 도서관, 장면·줄 없음)를 드라이런으로 보이고, 사전 점검이 복사본에서 통과해 별도 커밋으로 더했다. 모델 실행·원격 쓰기·`.env` 열기는 하지 않았다.

## 기준선: main에서 이미 깨져 있던 것 (이 도구가 찾았다)

| 단계 | 결과 | 원인 | 고침 |
|---|---|---|---|
| 런타임 시험 phase5 `test_annual_module` | `FAILED (errors=9)` | 옛 연간 모듈 묶음의 원본 지문이 `year.json`과 어긋남(#60 뒤). phase7은 #61이 다시 박았지만 phase5는 빠졌다 | 같은 방식으로 현재 `year.json` 지문으로 다시 박음 |
| db 시험 `test_change_migrate`(2)·`test_f20_migrations`(1) | 실패 3 | 시드 판·이전 단계 수를 14·013으로 박았는데 #52가 014를 더했다 | 이전 폴더에서 센다(`change_fixture.FORMAT`) |

## 단계별 기록

| # | 단계 | 명령 | 종료 코드 | 결과 |
|---|---|---|---|---|
| 1 | 기준선 점검 | 사전 점검 단계를 하나씩 | 20단계 0, phase5 1 | 위 표 |
| 2 | 껍데기 사건 드라이런(점검 없이) | `register event --heroine cast.13 --template heroine_short --date 2024-04-12 --dry-run --no-verify` | 0 | 바뀐 파일 10, 시드·게임 변경 없음 |
| 3 | 드라이런 + 점검 1회 | 같음 `--dry-run` | 1 | `voice relations --check`: `KeyError: 'decisions'`. 관계 원본 첫 만남에 `decisions`가 없었다 → 등록 명령이 `relationDecisions`를 옮겨 쓰도록 고침 |
| 4 | 껍데기 상태 사본에서 db 시험 비교 | 사본에서 `unittest discover db/tests` (처음 사본과 비교) | | 새로 드러난 것 4: ① `linereview.event_packets`가 장면 없는 표 행에서 `StopIteration`(원고 관문·생성 파이프라인 시험 다수가 오류) → 건너뜀 ② `test_rule_adapter_equals_seed_effects`가 시드에 없는 사건의 규칙 칸을 비교 → 시드에 있는 선택지만 ③④ 사건 수를 표 행 수로 센 시험 2개(`test_collab`, `test_eventsys_scenes`) → 장면 초안이 있는 사건(`drafted_entries`)으로 센다 |
| 5 | 등록한 배역 = 만든 배역인지 | `test_registering_cast_14_again_reproduces_her_seed_rows` | 0 | `cast.14`의 시드 행을 지우고 `register heroine`으로 다시 등록하면 같은 행. 이 비교로 `relgen.seed_casts`가 화자 `name_color`를 멤버 색으로 다시 쓰고 있음을 찾았다(#61이 고친 것을 되돌린다) → 비움 |
| 6 | 최종 드라이런 | `register event … --dry-run --allow-fail "review verify (read-only)"` | 0 | 21단계 20 PASS + 1 HOLD |
| 7 | 실제 등록 | 같은 명령에서 `--dry-run`을 뺌 | 0 | `WRITTEN: 10 file(s)` (커밋 `76f7a6e`) |
| 8 | 실제 저장소 사전 점검 | `scripts/premerge.sh` | 1 | 20 PASS, 1 FAIL(`review verify`, 아래), 42초, 증거 파일 1개 되돌림 |
| 9 | db 시험 전체 | `python3 -m unittest discover -s db/tests -p 'test_*.py'` | 0 | `Ran 439 tests, OK (skipped=4)`(건너뛴 4는 기준선과 같음: 낡은 녹음 3, 검사기 설치 1) |
| 10 | phase3 걷기 시험 | `tests/phase3/test_year_paths.py` | 0 | 통과(걷기 JSON 요약). 증거 파일은 되돌림 |

### #63 병합 뒤 다시 돌린 것 (같은 날)

| 단계 | 명령 | 종료 코드 | 결과 |
|---|---|---|---|
| 병합 | `git merge origin/main`(#63, `37f8cac`) | 충돌 7파일 | 문서 5개는 양쪽을 모두 두었다(#63 절 뒤에 이 PR 절). 제작 지도는 #63 지도에 노드 3개를 다시 얹었다(`chapters`는 겹침을 피해 y 1050). 모델 맥락 색인은 #63 것에서 다시 만들었다 |
| 다시 만들기 | `regen.STEPS`의 (점검, 쓰기) 쌍을 실제 저장소에 | 0 | 모델 맥락 묶음만 다시 썼다. 점수 표·호감 범위·말투 보고·페르소나는 이미 현재. 색인 차이는 관계 원본 해시와 묶음 해시뿐 |
| 사전 점검 | `scripts/premerge.sh` | 0 | 21 PASS, 0 FAIL, 0 HOLD, 60초 (`review verify` PASS) |
| db 시험 전체 | `python3 -m unittest discover -s db/tests -p 'test_*.py'` | 0 | 498개 OK, 건너뜀 5 |

건너뜀 5 중 4는 기준선과 같다. **1개는 이 PR의 증명 사건 때문이다**: `test_new_heroine_cycle.test_heroine_reactions_replay_through_ingest`가 main에서는 통과하는데(같은 시험을 `origin/main` 사본에서 따로 돌려 확인) 이 브랜치에서는 `recording is stale for the current inputs`로 건너뛴다. 등록이 `relations.json`을 바꾸고 #63부터 그 해시가 생성 패킷에 들어가기 때문이다. 점검 표는 모두 PASS이지만 통과하던 재생 시험 하나가 줄었다. 다시 녹음하려면 모델 실행이 든다.

### `review verify` 실패 (이 변경과 무관, #63 병합 전)

공유 검토 대기열 `/Users/yuminseog/loom_hq/.work/miyeonsi-agent/agent.db`가 17:10에 다른 세션 작업으로 바뀐 뒤 `MISMATCH not_approved 1`이 난다. 시드·`review.py`·`gate.py`·승격된 원고 줄은 main과 같고(더한 것은 줄 없는 껍데기 파일 하나), 등록 전 같은 점검이 대기열이 바뀌기 전의 점검(21 PASS)에서는 통과했고 대기열이 바뀐 뒤에는 등록 전 저장소에서도 실패했다. 대기열은 읽기 전용으로 복사해서 연다(공유 대기열에 쓰지 않는다). 그 세션의 PR이 병합되기 전에는 이 한 단계가 FAIL로 남을 수 있다.

## 드라이런 diff 요약 (`ev.2024-04.m13.meet`)

| 파일 | 바뀜 |
|---|---|
| `docs/design/scene-fill/event-table.json` | 행 `ev.2024-04.m13.meet`(`p3.m13.meet`, 접두사 `m13`, `heroine_short`, 달력 새 날 `p3.cal.2024-04-12`) |
| `db/tools/eventsys/fixtures/heroine.events.json` | 템플릿(결정 비트 `m13.b1` J/P, `m13.b2` T/F, 장소 도서관) |
| `docs/design/scene-fill/lines/ev.2024-04.m13.meet.json` | 줄 껍데기(`scenes: []`, register `cast.13 = polite`) |
| `db/voice/relations.json` | `cast.13` 첫 만남 `event`·`date`·`decisions` |
| `db/agent_registry.json`, `db/personas/type.INTJ.persona.md` | 말투·페르소나 등록 행, INTJ 요약 182줄 |
| `docs/design/scene-fill/lines/score-table.json` | 새 사건의 비트 점수 표(INTJ: J +5/P −5, T +5/F −5) |
| `docs/design/model-context/index.json` | 관계 원본 해시와 묶음 해시 |
| `docs/design/voice/reports/scene-fill-draft.json·md` | 시온 칸과 INTJ 말투 프로필 |

시드·게임 자료·세이브 구조는 바뀌지 않는다(구조 지문 같음, 인벤토리·승인 줄 필요 없음). 다음 칸 `scene-gen`의 패킷은 이 껍데기에서 만들어진다(히로인 맥락: 페르소나·관계·첫 만남 사건)는 것을 모델 실행 없이 확인했다.

## 한계 (솔직하게)

1. **`register heroine`은 실제로 쓰지 않았다.** 16명의 멤버가 모두 있어서다. 시험(`cast.14` 다시 등록)과 합성 입력 거절 시험만 있다. 17번째 멤버의 이름·초상 그림은 밖의 입력이다.
2. **저장 호환 초안은 합성 시험으로만 확인**: 껍데기 사건은 구조를 바꾸지 않아 초안이 필요 없었다. 배역을 더하는 길은 `test_a_heroine_registration_drafts_the_inventory_and_an_unapproved_step`가 본다(`cast.14`를 지우고 다시 등록 → 인벤토리 + `mapped` 이전 줄 + 표식 → `save_compat check` 실패 → 사람이 표식을 바꾸면 통과). ID가 빠지거나 바뀌면 거절(`test_a_removed_or_renamed_id_is_not_additive`). 실제 저장소에서 쓴 적은 없다.
3. **원격은 건드리지 않았다.** 마이그레이션 `20261128020000`은 적용 전이고 `collab chapters check --remote`는 가짜 클라이언트로만 시험했다. 실제 원격에 대한 읽기도 하지 않았다(`.env`를 열지 않는다).
4. **본문·선택지·마무리 글은 여전히 자동이 아니다**(Claude 초안). 이 PR은 앞쪽(등록)과 점검만 자동으로 했다.
5. **사전 점검 시간**: 약 45초. db 시험 전체(약 3분)는 점검에 넣지 않았다. 기준선에서 그 시험이 main에서 3개 실패하고 있었으므로 점검에 넣을지는 Founder가 정한다.
6. **복사본에서 migrate 시험 일부는 실패한다**(그림 폴더를 연결로 두면 `read_runtime`이 연결 경로를 거절): 그래서 사전 점검은 `migrate --check`(통과)만 복사본에서 돌리고 migrate 시험 묶음은 점검에 넣지 않았다.
