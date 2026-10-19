# Phase3B 연간 core/compiler 독립 검토

2026-10-11 UTC · 클라우드 Python 모델/컴파일러 범위 · 읽기 전용 제작 소스 검토

## 판정과 경계

**PASS: 아래 동결 core/compiler/catalog에 대한 독립 컴파일 의미 보존 및 reducer 회귀 범위.** 별도 독립 명령 드라이버로 합법 새 회차 7개, 3,924개 확정 명령을 실행했다. 25개 테스트 메서드 및 별도 집계한 51,982개 경로/의미 보존 assertion이 통과했다. unittest 자체 assertion 호출은 51,982에 포함하지 않았다.

이는 네이티브 Ren’Py UI, 실제 파일 저장/종료/재시작/로드/롤백, OS 패키지, 사람의 완주나 재미 수락이 아니다. 모든 연간 조합을 탐색하지 않았다. 초기0/30/40과 `>80`/`>=80`은 이름 붙인 QA 프로필이며 공식 MBTI 축·80 비교·캐스팅·엔딩 A/B 정책은 미승인이다. 엔딩은 좁은 개발용 B 비교로만 검사했다.

## 동결 입력

- 작성 원본 `production-work/phase3-saeyan-year/data/saeyan-year.draft.json`
  - SHA256 `45a66a1c814b087c5f1601c58da076714fe6c7dd76d64677633c21264de9c0ad`
- `production-work/phase3-year-runtime/game/p2_core.py`
  - SHA256 `a83811f4ab4b03aa8f7ccd4fab50b5e141673b1ebd1347337e979d32ca2380ed`
- `scripts/compile_year.py`
  - SHA256 `d429cb76cf0ad2bf3fa207dba07abb82a88a0a2bb985723ee6b7db0f08b5a7ed`
- `game/data/year.json`
  - SHA256 `388e1b253c32d227174221b7564258b6e9ed64d92fbda6ac72de9985f2a903c4`

최종 검사 전후 세 실행 입력의 해시가 같았다. 검토자는 제작 소스나 작성 원본을 편집하지 않았고, 결함은 구현 담당자가 수정했다. Drive·사용자 Mac·GitHub 쓰기·외부 업로드는 사용하지 않았다.

## 의미 보존: 원본 → adapter JSON → 실행 그래프

- 51사건의 작성 필드 **1,379개**를 원본과 정확히 대조했다. 문구·조건·효과·선택 순서·조사 availability를 그대로 보존한다.
- 작성 대사 **988개**의 ID, 본문, 화자, 조건과 다음 노드 edge를 독립적으로 대조했다. 응답/후속/조기 종료 사유별 prefix까지 검사하며, 빠진 대사나 새로 끼운 대사가 없다.
- **97개 선택 옵션**의 ID·순서·문구·효과·조건·응답 사슬이 같다. 전체 분기의 정적 그래프 검수이며 988줄이 한 회차에서 모두 나온다는 뜻은 아니다.
- 다섯 milestone placeholder를 다시 작성 사건 ID로 확장하면 원본 14일 mandatory 일정과 같다.
- 컴파일러를 별도 임시 디렉터리에 복제한 뒤 두 번 실행해 `year.json`이 제작 카탈로그와 바이트 단위로 같음을 확인했다. 제작 소스에 재생성 쓰기를 하지 않았다.
- 새 조건/효과는 한정된 validator/evaluator/reducer에서 처리된다. 임의 실행식, 알려지지 않은 effect/condition, 누락된 관계 target, 잘못된 world/relationship flag scope를 거절한다.

## 별도 드라이버로 실제 실행한 대표 경로

각 경로는 `new_run`에서 시작했고 이후 상태는 `execute` 결과만 사용했다. 작성 예산 문서의 최소 일정을 독립적으로 옮겨 입력 명령으로 사용했다. author의 `paths.py` 드라이버나 내부 테스트 helper를 가져오지 않았다. 매 명령의 관계/유대/단서/flag 변화, 실제 clamp 후 delta, 조건 노출, 날짜별 availability를 별도 oracle과 대조했다.

| QA 초기/비교 | 결과 | gate 호감 | 최종 호감/유대 | 활동 수 | 명령 |
|---|---|---:|---:|---:|---:|
| 0 / >80 | happy | 85 | 100 / 100 | 17 | 716 |
| 0 / >=80 | hidden | 80 | 100 / 100 | 16 | 697 |
| 30 / >80 | bad, 높은 관계·미규명·낮은 유대 | 85 | 100 / 0 | 11 | 624 |
| 30 / >=80 | 후보 없음 조기 종료 | 30 | 30 / 40 | 0 | 288 |
| 40 / >80 | happy | 85 | 100 / 100 | 9 | 611 |
| 40 / >=80 | hidden | 80 | 100 / 100 | 8 | 592 |
| 40 / >=80 | 자격 충족 뒤 명시적 거절 | 80 | 80 / 90 | 7 | 396 |

연간 결말 경로는 작성된 14일을 순서대로 방문했다. 공통 시험 완료 뒤, 10월 활동이나 route entry 전에 gate를 확인했다. final 당일 예산0·활동0을 확인했다. 공통 나인기/조사는 route lock 뒤에도 이용 가능하며, current 조사는 11월 실제 관찰과 선행 조사 완료를 요구한다.

별도로 79/80/81 × 두 비교의 경계와 B의 여덟 ending 조합을 **상태 주입 unit fixture**로 검사했다. 이들을 합법 새 회차 도달성에 포함하지 않았다. 모든24 조합/97선택 전체를 검사한 제작자 별도 suite의 결과는 이 7개 독립 실행과 합산하거나 같은 증거로 부르지 않는다.

## CAP-01–10 검토 범위

| 계약 | 이번 증거 |
|---|---|
| CAP-01 개발 버전·승인 경계 | productionActivated false, 공식 엔딩0, 세 생산 결정 pending, version/fingerprint 불일치 거절 |
| CAP-02 common null cast | 공통 조사/나인기 활동 실제 실행. 관계효과에는 명시 cast+effectTargets를 계속 요구. 명시 target이 있는 synthetic common event도 정상 처리 |
| CAP-03 날짜·선행·stale | 작성 availability oracle과 실제 메뉴가 일치. 조기 current·누락 관찰 prerequisite·stale activity 카드 거절, 입력 상태 무변경 |
| CAP-04 milestone | 다섯 selected 슬롯의 누락·중복·역전·잘못된 종류·직접 중복 배치를 거절 |
| CAP-05 일예산 | 공유 일예산2, annual 최대26, gate 이전10월 슬롯0소비, final 예산0, 중복 event/receipt 거절 |
| CAP-06 화자/binding | Naingi/intruder text-only actor null; possession current_node는 선택된 cast.01만 resolve. 화면 실제 표시/입 모션은 미검증 |
| CAP-07 정체 | 세 단서+current 관찰이 없으면 identity effect 거절. 조사 완료 자체가 정체공개가 되지 않으며 종장에서 별도 선택 |
| CAP-08 엔딩 | draft namespace, 좁은 B, common early 사유2종, 공식완료0 보존 |
| CAP-09 초기값 | 명시0/30/40 및 두 비교 모두 독립 새 회차에서 실행. 같은 runID에서도 여섯 QA token을 분리 |
| CAP-10 안내 | read-only 일정/조사 deadline 2025-01-17, 현재 해금된 미사용 활동만의 낙관 상한, 미래 필수보상 제외, 100 clamp. 네이티브 화면 노출은 미검증 |

## Phase2에서 보호해야 했던 회귀

- 같은 revision·같은 cursor·같은 호감으로 재합류한 두 선택 history의 token이 다르다. 다른 가지 명령은 `StaleDecisionToken`으로 거절된다. 단순히 revision이 다른 사례만으로 통과 처리하지 않았다.
- 같은 token/같은 payload의 즉시/나중 retry는 `AlreadyApplied`, 같은 token/다른 payload는 충돌이다.
- affection 적용 뒤 identity guard에서 실패시 효과·시간·커서·receipt가 원본 상태에 남지 않는다.
- returnPoint mode/index/추가 key, mandatory caller, cursor date/cast, occurrenceID/cost/completion, 과거일 초과예산, receipt history/digest 손상을 거절한다.
- state와 profile의 구/미래 버전, catalog fingerprint 변경, P2 ending ID를 거절한다. 원본 입력은 변경되지 않는다.
- 네 draft ending ID가 별도 profile record를 가진다. 같은 ending의 이후 해금은 첫 snapshot과 첫 early-close reason을 덮어쓰지 않는다. replay 반환값 수정은 run/profile/catalog를 바꾸지 않는다.
- JSON 모델을 실제 새 Python 프로세스로 보내 gate, 최종선택, ending complete의 첫 명령과 retry를 대조했다. **이는 native save restart 증거가 아니다.**
- 100에서 `+5,-5`는95, `-5,+5`는100임을 확인했다. 연간 합계가0이라는 이유로 결과를 같다고 계산하지 않았다. 실제 합법 경로의 매 효과도 순서대로 clamp해 비교했다.

## 발견 → 구현자 수정 → 재검수

1. **AR-01: mandatory 소개 prerequisite 형식 검증 누락.** 공통 prologue의 requiresIntroduction에 문자열 `false`를 넣어도 compile이 통과하고 이후 relationships[None] 접근이 가능했다. non-ending 전체의 exact bool와 명시 cast binding 검사로 수정. 최종 회귀 PASS.
2. **AR-02: ending availability 연결 검증 누락.** happy availability.resolvedEndingID를 존재하지 않는 값으로 바꿔도 compile이 통과하고 결말 진입에서 EventUnavailable이 났다. ending availability의 exact key/mapping 검사로 수정. 최종 회귀 PASS. 구현자는 reasonVariant coverage 및 final budget0 검증도 강화했고 독립 검수에 포함했다.
3. **AR-03: 저장 ending.reason 손상 허용.** 누락/임의 문자열이 validate_state를 통과해 replay에서 KeyError 또는 작성 도입 누락을 일으켰다. ending kind별 허용된 사유 검사로 수정. 최종 회귀 PASS.

최초 로그에는 검토자 테스트의 기대값 오류 두 개도 있었고 수정했다: manifest에는 세 pending 외에 두 internally-reviewed 작업 각색 항목이 있으며, 2월 최초 agenda는 새얀 소개 전이라 호감0이다. 이 둘은 제작 코드 결함으로 집계하지 않았다.

## 재현 및 남은 gate

실행:

`python reconcile_mvp/phase3-runtime-review/audit_annual_core.py`

- machine 결과: `INDEPENDENT_CORE_RESULTS.json`
- 최종 전체 로그: `core-audit-final.log`
- 최초 발견 로그: `core-audit-first.log`
- 검수 코드는 이 검토 디렉터리에만 썼다. 제작 core/compiler/catalog 변경 시 이 gate를 재실행해야 한다.

남은 영역: 실제 Ren’Py UI/조건부 화자/초회 안내 가시성, 실제 native 저장·종료·재시작·로드·첫 입력·rollback·replay, 패키지 integrity, 목표 OS, 독자의 감정/분량/재미 수락, 생산 규칙 결정. 이번 PASS가 이 범위를 대신하지 않는다.

## 별도 제작자 legal-path suite와의 대조

제작자 worker의 최종 `production-work/phase3-year-runtime/evidence/PHASE3_LEGAL_PATHS.json`도 읽고 core/catalog/source 해시가 위 독립 gate와 같음을 확인했다. 해당 보고서는 **70개 fresh-start terminal path, 39,007개 명령, 24개 초기값×비교×결과 grid, 20개 작성 수치 일정, 97개 합법 checkpoint 선택 suffix**의 PASS를 기록한다. 이는 제작자 suite가 실행한 증거이며, 위 독립 7개 경로/3,924명령과 합쳐 독립 검수 수치로 부르지 않는다. 97 suffix는 97개 별도 연간 완주가 아니다. 그 보고서도 전체 연간 조합이나 native 저장을 입증하지 않는다.
