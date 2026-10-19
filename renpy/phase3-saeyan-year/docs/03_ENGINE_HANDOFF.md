# 현재 엔진과 계약 차이

이 문서는 변경 요청의 설계안이다. Phase2 소스는 수정하지 않았다. `p2_core.py` SHA256은 source-register에 고정했다. Phase3 계약은 다른 schema를 사용하므로 기존 `compile_catalog`에 전달해 실행된다고 말하지 않는다.

## 그대로 활용할 실제 인터페이스

- 이벤트의 실제 입력 형태: `id`, `type`, `gameCastID`, `effectTargets`, `activeCastIDs`, `scene`, `repeatPolicy`, `lines`, 선택적인 `choice.options[].effects/response`, `after`, `onComplete`.
- 컴파일 형태: `lines → choice → response → after → complete`. 하나의 사건에 결정 하나를 두고, 복잡한 장면은 작은 명시적 사건의 순서로 나눈다. 새로운 범용 DSL/스크립트 eval/임의 상태 경로 대입은 필요하지 않다.
- 실제 조건: `all`, `any`, `not`, `flag`, `affectionAtLeast`, `bondAtLeast`, `clue`, `completedEvent`, `choiceMade`, `routeLocked`. 현재 dialogue의 `condition`과 선택지의 `requires`를 평가한다.
- 실제 효과: 명시 cast를 가진 `affection`/relationship `flag`, 공통 `bond`/world `flag`/`clue`. 선택과 onComplete 효과는 중앙 reducer만 적용한다.
- 실제 경계: `afterEventID`가 complete된 다음 route/ending boundary. 공통 시험 날짜 문자열을 보는 별도 판정기를 추가하지 않는다.
- 조회, 확정, retry, stale payload, rollback, 저장 복원과 회상 snapshot 분리는 Phase2의 검증된 계약을 유지한다. 새 카탈로그에 대한 재검증 없이 PASS를 가져오지 않는다.

## 작은 필수 확장 목록

| ID | 실제 Phase2 한계 | 새로 필요한 것 | 거절·검수 조건 |
|---|---|---|---|
| CAP-01 | 버전·scope·공식완료0·phase2_provisional 등 slice 상수를 강제 | 분리된 Phase3 content/rules/cast/build 버전과 비활성 초안 manifest | 개발자가 true로 바꿨다는 이유로 승인된 규칙으로 표시 금지 |
| CAP-02 | 활동은 introduced cast에만 bound; common 조사/버디 불가 | `gameCastID:null`인 공통 활동과 명시 world prerequisite 허용 | 관계 효과가 있으면 여전히 명시 cast/effectTargets 필수; route lock 뒤도 공통 활동 노출 |
| CAP-03 | 활동 날짜 범위·선행사건 필터 없음 | 명시 `notBefore/notAfter`, prerequisiteEventIDs, world prerequisite를 제한된 validator와 선택시 재검사에 추가 | 조기 current 조사/기한 지난 activity/stale 카드 거절; 미지원 임의 조건식 거절 |
| CAP-04 | `@selected.entry`/`@selected.finale` 두 슬롯만 지원 | route의 작은 명시적 milestone map 또는 ordered mandatory slots: entry, aftermath, repair, future, finale | 누락/중복/다른 cast/일정 역전은 시작 전에 실패. 다섯 경우를 함수로 hardcode한 루트별 엔진은 금지 |
| CAP-05 | 모든 active date에 전역 예산2 | 14일 중 final0, gate당일2는 gate뒤만 허용; 단일 일예산을 공유 | route확인 취소가 슬롯 생성/소비하지 않음; 필수사건두번배치금지 |
| CAP-06 | naingi/intruder 화자와 공통 선택 target 프리젠테이션 없음 | 새 화자 ID는 대사만으로 추가; `selectedGameCastID`를 장면 bound actor로 명시 resolve | 침입자가 말할 때 새얀 본인의 의사로 말하는 UI 금지; portrait 없는 나인기에 다른 인물 fallback 금지 |
| CAP-07 | `identity_revealed`는 모든 catalog clue 보유만 검사 | 기존 조건 검사를 보존하고 내부 검토한 D07 작업 각색의 의미/필수근거를 한 곳에 기록 | investigation complete만으로 identity 생성금지; 현재개입관찰 없는 세번째단서차단 |
| CAP-08 | 결과는 test IDs와 예시 B에 고정 | 작성3결말/공통조기종료를 새 draft namespace에 매핑; 생산활성화는 별도 | 원본48개 완료로 집계금지; A/B 충돌을 임의해결금지 |
| CAP-09 | 짧은카탈로그의 고정초기profile70 | 승인후 MBTI lookup 또는 명시 QA profile 공급 경로 분리 | 승인전 실제16유형을70으로 시작시켜 정식도달성 통과 주장금지 |
| CAP-10 | 연간 deadline/maxPotential UX 없음 | 남은기회와 조사최후일을 읽기전용표시 | 숨겨진손실/무한반복/미방문회상/미래보상 예측금지 |

단서 ID `clue.current_comparison`은 Phase2의 `clue.pendant`를 같은 의미로 재사용하지 않은 새 ID다. 현재 대조라는 사실적 역할을 분명히 하며, 새얀의 구슬 팔찌를 초자연 열쇠로 만들지 않는다. 이 변화는 새 content/rules 버전이며 기존 저장을 마이그레이션 없이 재해석하지 않는다.

## 공통 줄기와 루아의 병행

Phase1 Lua14일 이야기는 자기 초기값·gate순서·26활동·결말을 가진 독립된 완주다. Phase2 Lua는 별개의 짧은 구조 시험이다. 둘을 복사해서 새얀 달력에 넣고 ‘두 연간 루트 완료’라고 부르지 않는다.

병행 가능한 준비는 다음에 한정한다.

1. 새 common calendar는 원본 참조 날짜14개를 공유한다. 각 Lua 기존 사건이 어느 mandatory slot에 대응하는지 별도 crosswalk를 만든다.
2. Phase1에서 Lua 고백 전에 있었던 gate를 새 공통 시험 **완료 뒤**로 옮길 때 필요한 순서/조건만 표시한다. Lua 대사·효과·초기값을 지금 고치지 않는다.
3. 공통 나인기/조사 사건을 하나로 합칠지, 기존 Lua 사건은 역사 branch로 남길지는 후속 콘텐츠 검토 대상이다. 동일 clue key라도 출처와 의미가 다른 자료를 조용히 합치지 않는다.
4. 한 회차에서 cast.01/04 관계 flag·사건·선택·엔딩은 독립이다. 나인기 유대와 공통 관찰만 명시적으로 공유한다. Lua 사건을 보지 않은 새얀 결말이 Lua의 지도/책갈피/엽서를 기억하면 FAIL이다.
5. 파일럿 초기에는 새얀 annual만 작성 계약으로 둔다. Lua adapter/crosswalk는 `runtimeEnabled:false`이며, 실제 복수 연간후보 gate는 각각의 콘텐츠·도달성 gate 뒤에 연다.

## 저장과 회상

새 root의 별도 저장 폴더/버전/프로필을 제안한다. Phase1/Phase2 실제 저장을 수정·이동·승계하지 않는다. 새 대사 IDs가 아직 null인 지금은 저장호환성 검증을 실행할 수 없다. 전체 집필 뒤 노드 집합/조건/해금 snapshot을 고정하고 저장전·선택후·gate직전/직후·최종선택전·결말의 실제 native restart 첫 입력을 검사한다. 조건부 회상은 최초해금 회차의 기록만 읽고 현재 run의 결측값으로 채우지 않는다.

## 이 단계의 금지사항

기존 엔진의 validation을 느슨하게 풀어 초안을 우선 실행시키지 않는다. 초기값70이나 direct fixture affection100을 실제 년간 완주로 세지 않는다. GUI/네이티브/패키지 검증을 문서 검사로 대체하지 않는다. 추가 자산·더빙·외부업로드·Steam·GitHub쓰기·사용자 Mac/Drive 작업은 없다.
