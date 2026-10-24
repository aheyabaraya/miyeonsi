# 성향 설정 기반 서사 그래프: 중간 검토와 구현 계약

기준: 2026-10-18, private development. 이번 작업의 목표는 **같은 사건의 연결 구조를 재사용하면서 인물의 설정과 집필 문장을 교체할 수 있게 하는 것**이다. MBTI는 이 작품의 집필용 설정 이름이다. 실제 사람의 행동을 과학적으로 결정하거나 예측한다는 뜻이 아니다.

## 1. 어디까지 구현했나

- 기존 14개 날짜·51사건·97선택지의 새얀 한 개 연간 개발 루트 유지.
- 기존 구조는 `lines → choice → response → after → complete`를 노드로 컴파일했다. 날짜/사건/조건/효과/진행 상태는 이미 분리돼 있었다.
- 새 구조는 사건 안에서 명시적인 `dialogue / choice / branch / complete` 노드와 연결선을 정의한다. 여러 번의 선택, 조건별 우회, 재합류, 앞선 선택을 기억하는 후속 분기가 가능하다.
- **본편의 실제 선택 활동 `p3.saeyan.a01` 한 개를 새 템플릿 방식으로 이행했다.** 원래 ENFP 설정에서는 원문·선택 ID·효과·날짜·비용·복귀가 같다. 나머지 50사건은 기존 컴파일 방식이다. 모두 이행했다고 표현하지 않는다.
- 별도 개발 검토 메뉴는 같은 초대 템플릿을 ENFP/INFP 두 설정으로 실행한다. INFP 새얀은 명시적인 가상 설정 비교이며 원본 MBTI 변경이 아니다. 루아 설정 예시는 집필용으로만 있고, 루아 연간 루트가 합쳐졌다는 뜻이 아니다.
- 13명 전체 스토리, 16개 MBTI의 모든 조합을 집필·검수한 상태는 아니다. 프로필 값만 바꿔 엔진과 연결 구조를 재사용할 수 있어도, 인물 고유 문장·사건·자산은 별도 집필과 검수가 필요하다.

## 2. 역할별 소유권

| 영역 | 정본/담당 | 할 수 있는 일 | 하지 않는 일 |
|---|---|---|---|
| 날짜·사건 배치 | `year.json`의 calendar/availability | 기간, 선행 사건, 활동 비용 | 화면 배치, 인물 말투 |
| 원래 연간 집필 | 형제 `phase3-saeyan-year` 원고와 `compile_year.py` | 원문·조건·효과의 출처 보존 | 새 승인 정책 추정 |
| 공통 그래프 템플릿 | bundle.templates | 노드 ID, 선택, 분기, 재합류 | 날짜/호감 임의 수정 |
| 성향 프로필 | `annual-config.json` profiles | 집필용 접근/공개 방식 기본값 | 캐릭터 신원, 심리 진단 |
| 인물 설정 | config.characters | canonicalMemberID, profileID, 매개변수/문장 override | 다른 캐릭터 상태 공유 |
| 사건 연결 | event.graphBinding | templateID/configID/gameCastID, 안정 ID 매핑 | 인물 이름으로 상태 찾기 |
| 설정 해석 | `narrative_config.py` | 허용 값·우선순위 검증 | 파일 IO, 난수, 실행 코드 |
| 그래프 컴파일 | `narrative_graph.py` | 기존 reducer용 노드 생성, 연결 검증 | RunState 변경 |
| 로딩 | `narrative_loader.py` | JSON 입력을 검증된 catalog로 구성 | Ren'Py 화면이나 저장 API 호출 |
| 규칙/진행 상태 | `p2_core.py` | 조건 평가, 효과, 명령 원자성, 달력/저장 검증 | 인물 대사 생성 |
| 화면/입력/저장 UI | `script.rpy`, `module_review.rpy`, screens | 노드 표시, 캡처된 명령 전달 | 규칙 재구현 |

`canonicalMemberID`는 원본 멤버, `gameCastID`는 현재 게임 배역/관계 상태, `characterConfigID`는 집필 설정이다. MBTI가 같아도 이 ID들은 독립적이다. 같은 멤버를 임시 중복 배치할 때에도 각 배역의 관계 상태를 따로 둔다.

## 3. 연결 예시: 점수만 다른 분기가 아님

개발 검토 템플릿 `shared.invitation.v1`:

```text
open → invite(choice)
  try_now → approach(branch)
              shared_action → active
              fallback      → reflect
  wait_first → pause
active / reflect / pause → join → callback(branch)
  choiceMade(try_now) → callback_now
  fallback           → callback_wait
callback_now / callback_wait → close → complete → 검토 메뉴
```

- ENFP 프로필의 접근 기본값은 `shared_action`, INFP 프로필은 `private_reflection`이다. 이 값은 이번 허구의 설계 예시이며 다른 인물은 override할 수 있다.
- `try_now`를 같게 골라도 실행 노드와 문장이 달라진다.
- `join`에서 합류한 뒤에도 선택 이력은 남아 `callback_now`/`callback_wait`로 나뉜다.
- 조건은 읽기 전용이다. branch 노드는 효과 없이 자동 진행한다. 선택에 정의된 허용 효과만 기존 명령 처리기가 한 번 적용한다.
- branch는 숫자가 작은 priority부터 처음 참인 case를 선택하고, 모두 거짓이면 필수 `otherwise`로 간다. 중복 priority는 오류다.

실제 연간 활동 `p3.saeyan.a01`:

```text
달력 agenda → 기간/소개 여부/남은 비용 검사 → 활동 비용 1 확정
entryStyle(branch)
  shared_action → 기존 line.001
  fallback → reflectivePrelude(개발용 비교 문장) → 기존 line.001
기존 대화 → 기존 decision → own_way 또는 reverse 반응 → 기존 after → complete
complete → 완료 기록 → 원래 agenda 또는 night
```

기본 ENFP 실행은 기존 대사·선택·보상 그대로다. `reverse`의 `photo_title` 관계 플래그가 이후 다른 사건의 조건에 연결되며, 단순히 해당 장면의 숫자만 바뀌는 구조가 아니다. 후보/엔딩 판정은 중앙 규칙을 그대로 사용한다.

## 4. 설정 우선순위와 수정 방법

우선순위는 `profile.parameters < character.parameterOverrides`다. 문장은 `template.text < character.voiceOverrides`이며, 존재하지 않는 문장 키는 오타로 거절한다. `@character`는 배역의 speakerID, `@cast`는 gameCastID로 바뀐다. 임의 문자열 치환이나 Python eval은 없다.

예: 같은 ENFP라도 조용히 생각한 뒤 접근하는 인물이라면 캐릭터의 `parameterOverrides.approach`를 `private_reflection`으로 둔다. MBTI 레이블 자체를 바꾸거나 인물 ID를 공유할 필요가 없다.

현재 본편 수정 흐름:
1. `game/data/narrative/annual-config.json`에서 해당 인물의 profile/override를 편집한다.
2. `python scripts/build_annual_module.py`로 `annual-bundle.json`을 다시 만든다.
3. 모듈 검증, 연간 회귀, 실제 엔진 검수를 수행한다.

기존 대사 수정은 원래 집필 정본 → `compile_year.py` → `build_annual_module.py` 순서다. bundle의 원문 복사본만 고치면 다음 생성 때 유실된다. 생성기는 알 수 없는 원문 필드가 들어오면 멈춘다. 로더는 원본 전체의 정규화 JSON 해시가 다르면 실행을 거절하므로 오래된 bundle이 수정된 원문을 덮지 않는다.

새 캐릭터를 정상 연간 플레이에 추가하려면 cast/speaker/actor/member/initial-profile 등록, 사건/루트/달력 연결과 고유 문장·자산이 필요하다. 엔진 reducer 복제는 필요 없지만 MBTI 한 글자만 바꿔 완성된 새 루트가 생기지는 않는다. 현재 연간 변환기는 이행 대상 a01 하나를 명시적으로 처리한다. 다른 사건 이행은 새 binding과 템플릿을 작성하고 해당 원문 계약 검증을 추가한다.

새 사건은 `event.graphBinding`으로 템플릿을 참조한다. 기존 사건 이행은 `nodeIDMap / choiceIDMap`으로 자기 사건의 안정 ID를 보존한다. 다른 사건의 ID, 중복 매핑, 존재하지 않는 로컬 키, 노드 종류 변경은 거절한다. 한 번 공개한 ID를 다른 의미에 재사용하지 않는다.

## 5. 검증과 경계

컴파일 시: 설정 형식/허용 값, 신원과 배역 일치, 대사 키, 조건/효과 종류와 대상, 노드/선택 ID 충돌, 끊어진 연결, 시작점, 도달 불가 노드, 사이클, 선택 fallback, 분기 priority를 검사한다.

구조적으로 연결된 것과 실제 조건을 만족하며 도달하는 것은 다르다. 실행 증거는 별도로 두 설정 × 두 선택 경로와 실제 연간 활동으로 검증한다. 현재 명시적 사건 그래프는 DAG만 허용한다. 반복 활동/루프를 도입하려면 별도 방문/발생 ID와 종료 정책을 먼저 설계해야 한다.

새 명시적 그래프를 **엔딩 사건에 바로 연결하는 것은 현재 거절한다.** 기존 회상기는 legacy ending lines를 소비하므로, 그래프 엔딩 전용 회상 어댑터와 검증 없이 사용하지 못하게 막았다. 기존 엔딩과 회상은 그대로 동작한다.

활동 가이드는 명시적 그래프의 각 선택 노드에서 가능한 최대 보상을 합산한 보수적 상한을 표시한다. 상호 배타 분기/선행조건을 모두 만족한다고 보장하는 값은 아니다. 실제 진행과 보상은 reducer만 결정한다.

## 6. 저장/되돌리기 정책

- RunState 구조는 기존 schemaVersion 4를 유지한다. moduleVersion=1, template.version=1을 추가한다.
- 전체 해석된 module/config가 기존 `contractFingerprint` 계산에 포함된다. 날짜·규칙·설정·신원 중 하나라도 달라지면 다른 저장 계약이다.
- **이번 본편은 이전 0.5 개발 저장과 fingerprint가 다르므로 자동 이전하지 않는다.** 원본 슬롯을 보존하고 호환 불가를 안내한다. 새 게임으로 시작하거나 이전 빌드로 기존 저장을 사용한다. 이름만 바꾸거나 값을 추측해 재개하지 않는다.
- 과거 빌드의 갤러리 해금은 새 계약에서 읽히지 않을 수 있다. 같은 엔딩을 새 빌드에서 다시 얻으면 기존 레코드는 `archivedRecords`에 원형 보존하고 현재 레코드를 새 회차로 갱신한다. 같은 빌드에서 반복 해금은 기존 최초 기록을 유지한다.
- 같은 최종 빌드의 새 저장은 JSON 검증과 native 저장 검수 대상이다. 개발 검토 메뉴의 샘플은 본편 저장/해금과 분리한다.
- 선택 원자성/토큰/historyDigest를 그대로 사용한다. 동일 명령 재전송은 AlreadyApplied, 같은 토큰의 다른 선택은 거절한다. 되돌리기 후 다른 가지에서 같은 노드와 revision으로 합류해도 이전 가지의 명령은 historyDigest 차이로 거절된다.
- 공개 출시 이전에는 content/rules/cast/build 버전 이행과 명시적 migration을 별도 확정해야 한다. 지금의 private fingerprint 차단을 공개 저장 호환 완료라고 주장하지 않는다.

## 7. 실제 확인한 결과

- `test_modular_graph.py`: 25개 테스트 PASS.
- `test_annual_module.py`: 11개 테스트 PASS. happy/hidden/bad/early_close 전체 경로에서 기존/신규 명령 스트림, 대사, 최종 상태가 fingerprint를 제외하고 동일.
- 기존 `test_year_paths.py`: 70개 종료 경로, 39,007개 확정 명령, 97개 선택 옵션의 합법 suffix 통과. 모든 선택 조합의 완전 탐색이라는 뜻은 아니다.
- 정확한 로그와 재현 명령: `evidence/phase5/`.
- native 엔진/화면/저장/취소 검증은 별도 UI 검수 보고서를 따른다. 이 문서의 Python 테스트로 native 실행 성공을 대신하지 않는다.

정식 MBTI 축, 80점 비교, 새얀 정식 엔딩 정책은 여전히 pending이다. productionActivated=false, officialEndingsComplete=0. 이번 구조 작업은 그 정책 승인이나 Steam 출시를 의미하지 않는다.

## 8. 실제 노드/날짜 연결 데이터

`python scripts/export_narrative_graph.py`로 [runtime-graph.json](runtime-graph.json)을 다시 생성한다. 현재 정상 로더로 해석한 날짜 일정, 경계, 사건 진입·복귀·기간, 노드, 선택/자동 분기 연결, 조건과 효과를 포함한다. 기존 방식으로 작성한 사건도 실행 시 노드가 되므로, 전체 노드 수와 명시적 템플릿 이행 사건 수를 별도로 기록한다. 사건 완료 노드는 임의의 다음 날짜로 직접 점프하지 않고 중앙 달력의 caller에 복귀한다.
