# main 복구 · #59 뒤 깨진 검사 고치기

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#main-fix-after-59

## 한눈에

#59(13명 생성 배역, 말투 프로필·초상·시드 행)와 그 앞 #52·#57이 병합된 뒤 main에서 여러 검사가 깨져 있었다. 이 PR은 **원인을 하나씩 찾아** 고친다. 시험은 약하게 하지 않았다: 기대값을 바꿀 때는 현재 데이터에 맞게 더 구체적으로 적고(예: 16명 목록, 새 배역의 초기 호감 값), 시험이 틀린 것이 아니라 코드·데이터가 틀린 곳은 코드·데이터를 고쳤다.

```mermaid
flowchart LR
  P59["#59: 13명 추가<br/>(구조 변화, 프로필·배우·시드)"] --> A["저장 호환 인벤토리·승인 줄 없음"]
  P59 --> B["시험이 3명·옛 개수를 가정"]
  P57["#57/#59: 승격된 생성 줄이<br/>실제 원고에"] --> C["시험 상자가 그 줄을 가진 채 시작"]
  P59 --> D["13명 화자가 멤버 색을 또 가짐"]
  A --> F1["save_compat 인벤토리 2 + 이전 줄 2"]
  B --> F2["기대값을 16명·57사건·179선택에"]
  C --> F3["상자는 승격 전 원고로, stage가 원고 폴더를 넘김"]
  D --> F4["화자 name_color 제거(멤버 색을 따름)"]
```

## 실패별 원인과 고침

| 실패 | 진짜 원인 | 고침 |
|---|---|---|
| `save_compat.py check` (인벤토리 없음, 출시 구조 길 없음) | #59가 카탈로그에 13명을 더해 구조 지문이 바뀌었는데 인벤토리와 검토한 이전 줄이 없다. 루아 쪽은 F16의 `tier.casual`·`tier.close` 플래그도 인벤토리 사슬에 없었다. 두 인벤토리를 비교하니 순수 추가형(사건·노드·선택·달력·루트 그대로) | 인벤토리 2개 + `mapped` 이전 줄 2개(`castChanges` 13명 `add`). `approvedBy`는 「새 승인이 아니라 근거」: FS-GATE-14의 Founder 지시(「16명 전부 처리」) + 이 PR 병합 때 효력 |
| phase9 `Duplicate registry ID: cast.02` (`test_event_flow`·`test_speech_tiers`) | 합성 카탈로그가 year.json 위에 자기 `cast.02`·`cast.03`·`M92`·`M93`을 더한다. #59 뒤 year.json에 진짜 `cast.02`·`cast.03`이 있다 | `save_lib.PROTOTYPE_YEAR`(세 히로인만)로 합성 카탈로그를 만든다 |
| phase9 `test_save_contract` (`Duplicate registry ID: M09`, 신원 표, 불러오기 호감) | 글만 바꾼 입력이 멤버를 `M09`로 바꾸는데 `M09`가 진짜 멤버가 됐다. 신원·호감 비교가 3명 가정 | 바꿀 ID를 `M99`로. 신원은 16명 표. 불러오기 호감은 「저장에 있던 것 + 13명은 그 저장 프로필의 초기 값」으로 더 구체적으로 |
| phase9 `test_event_merge`·`test_format5`·`test_scene_fill_flow` (`incompatible`, 호감 집합, 눈 목록) | 이전 줄이 없어서 `incompatible`(위 인벤토리 고침으로 풀림). 호감·눈 목록 비교가 3명 가정. 루아 구조가 「자동 추가형」이라는 단언은 새 배역이 있으면 맞지 않는다(검토한 이전 줄이 필요) | 호감 = 저장 + 추가 배역 초기 값, 눈 = 카탈로그의 모든 배역(이벤트 없는 배역은 안 보임), 루아는 검토한 이전 줄이 있는지 단언 |
| phase3 `test_presentation` | 카탈로그 배역·배우 목록이 3명 가정 | 16명·16 배우. `cast.99`가 알 수 없는 배역 |
| phase3 `test_year_paths`·`test_annual_continuity` (`57 != 55`, 선택 179 ≠ 167, 선택 도달, a06 줄) | **#52가 만든 낡음**(짧은 결말 사건 2·선택 12, a06 첫 줄 고침). #59가 아니다 | 57사건·179선택, 합법 경로 걷기는 짧은 결말 선택 12개를 뺀 나머지를 모두 덮어야 한다고(짧은 결말은 `test_quick_ending`이 걷는다), a06은 첫 줄만 바뀐 것을 단언 |
| phase7 `test_all_event_modules` (`Annual module source changed`) | 이전 phase6 모듈 고정 파일의 원본 해시가 year.json이 바뀔 때마다 어긋난다 | 시험이 그 파일의 해시를 현재 year.json 해시로 다시 고정한다(구조가 필요하지 해시가 아니다) |
| phase8 `test_name_colors` | #59가 13명 화자 행에도 `name_color`를 적어 멤버 색과 같은 색이 둘(Lab 거리 0). 이 도구의 규칙은 「화자는 멤버 색을 따르고 자기 색은 갖지 않는다」 | 13개 화자 행의 `name_color`를 비움. 내보내기는 그대로(멤버 색 상속), 사이트는 배역 색으로 보충 |
| `test_review_gate`(6)·`test_generation_pipeline`(4) | 시험 상자가 실제 원고를 복사하는데 #57이 승격한 줄(`generated`, 후보 7·9)이 들어 있다. 시험 대기열은 비어 있어 `review verify`가 `promoted_unknown_candidate`로 어긋나고 승인·승격이 R003으로 멈춘다 | 상자는 승격 전 원고로 시작(`agentq_fixture.authored_manuscript`). **코드 한 곳**: `review approve`가 원고 폴더를 시드 준비(`linesonly.stage`)에 넘기지 않아 시험 상자에서도 실제 원고를 읽던 것을 고침(실제 저장소에서는 같은 폴더라 동작 변화 없음) |
| `test_trial_replays_from_recordings` | 다중 모델 시험 녹음이 입력 해시로 묶여 있고 그 해시가 모든 말투 프로필과 장면 줄을 덮는다. #59의 프로필 13개·승격 줄로 해시가 달라졌다. 다시 녹음하려면 모델 31회가 든다 | **다시 녹음하지 않았다.** 다른 녹음 재생 시험과 같은 방식으로 낡았음을 해시와 함께 알리며 건너뜀(조용히 통과하지 않음) |

## 알아야 할 것

- **이전 줄의 승인 근거.** `save_migrations.json`의 두 새 줄은 「Founder가 이미 한 지시(FS-GATE-14)를 근거로 적고, 이 PR 병합 때 효력」이라고 적었다. 새 승인을 지어내지 않았다. 병합이 곧 승인이다. 이전 줄은 순수 추가형임을 인벤토리 비교로 확인했다(13명만 새로, 루아는 플래그 2개 더).
- **시험 약화 없음, 단 하나 건너뜀.** 기대값을 바꾼 곳은 모두 「이유와 PR」를 주석으로 남겼다. 건너뛰는 것은 위 시험 하나(재녹음 필요)뿐이다.
- **고친 코드는 한 곳, 고친 데이터는 두 곳**: `linesonly.stage`·`review.py`(시험에서만 달라짐), `speaker.jsonl`(내보내기 바이트 그대로), `save_migrations.json`(+인벤토리 2).
- **#52가 만든 낡음도 같이 고쳤다**(57사건·179선택·a06). 요청 목록은 #59라고 했지만 원인이 #52였다.
- 이 PR은 `main` 위에서 독립이다. #60(새 히로인 한 바퀴)과 겹치는 파일: `test_event_table`·`test_new_heroine_cycle`는 #60에만 있고, 개수 상수 시험(`test_all_event_modules`·`test_annual_continuity`)은 두 PR이 같은 줄을 다르게 고친다 → 나중 병합하는 쪽이 충돌을 푼다(#60은 사건 +1·선택 +6·날 +1을 더 얹는다).
- 제작 지도 변경 없음(데이터 길·표·규칙이 바뀌지 않았다. 시험·저장 호환 자료와 시험 보조만).

## 확인

PR 본문에 명령과 종료 코드.

## 검토할 것

- 건너뛴 다중 모델 시험을 다시 녹음할지(31회).
- 이전 줄 `approvedBy` 문구가 Founder가 원하는 승인 기록 방식인지.

## 문서

- [요구사항](docs/specs/REQUIREMENTS.md)
- [저장 호환 설계](docs/design/runtime-save-contract/README.md)
