# CAP-01–10 구현과 저장 계약

| 계약 | 구현 |
|---|---|
| CAP-01 | schema4, content annual.pilot.1, rules annual.qa-comparison.1, cast phase3.provisional.1, build miyeonsi-annual-0.5.0-private. 생산 활성화와 정식 완료를 컴파일 시 차단 |
| CAP-02 | gameCastID=null 활동도 공통 활동으로 조회. 루트 확정 뒤 유지. 관계 효과는 명시 effectTargets 검증 |
| CAP-03 | 날짜창·선행사건·worldflag·소개·선택루트의 제한된 명시 조건. 카드 조회와 명령 확정 및 사건 진입에 재검사 |
| CAP-04 | routes.milestones와 milestoneOrder. @selected.<slot>은 선택루트의 ID로 해석. 누락·중복·역전·cast/date mismatch 거절 |
| CAP-05 | 날짜별 activityBudget. 마지막0, 시험날2는 mandatory완료/후보확정 뒤. 휴식도1. 과거 날짜별 비용영수증 검사 |
| CAP-06 | Naingi/intruder는 별도 text-only speaker. 선택cast stageBinding은 current_node에서 읽기 전용으로 resolve. 관계효과 target과 분리 |
| CAP-07 | 세번째조사는 current관찰+첫두조사완료+날짜창 필요. identity_revealed는 모든 필수단서+현재관찰이 필요하며 최종선택만 적용 |
| CAP-08 | draft namespace 해피/히든/배드/공통조기종료. B비교 only. 종료 reason은 불변 결과에서 reasonVariantLines를 고름 |
| CAP-09 | named development profiles QA0/30/40 + gt/gte. 표시용 MBTI는 초기값에 사용하지 않음 |
| CAP-10 | 읽기전용 남은연간활동자리·조사마감·현재해금활동만의최대호감상한. 미래필수보상·미방문회상은 예측하지 않음 |

## 저장 경계

선택 직전, 효과/응답 커서 확정 뒤, route gate 직전/후, 최종선택 전, 결말의 상태는 reducer 한 묶음입니다. 관계·world·비용·발생·완료·호출자·processed boundary·결과·receipt와 branch history digest가 동일 revision에 있습니다. 같은 토큰 같은 payload는 AlreadyApplied, 다른 payload는 거절됩니다. 이전 분기의 stale token은 이력 digest가 다르면 거절됩니다. UI 표시·로드·회상·음성 콜백은 효과를 실행하지 않습니다.

새 카탈로그 전체 fingerprint로 규칙·원고·배역·프로필 변경을 격리합니다. 이전 schema3 및 Lua schema는 지원하지 않으며 원본을 수정하거나 마이그레이션하지 않습니다. 새 native 저장 경로와 persistent profile schema2를 사용합니다. 실제 네이티브 저장/재시작/복원·첫입력 검증은 별도 evidence에 기록합니다.

## D07 작업 각색

세번째단서 clue.current_comparison은 현재 개입 관찰과 기존 두 자료의 대조를 뜻합니다. 나인기의 기억과 현재 관찰을 구분해 기록합니다. 팔찌를 초자연 열쇠로 만들지 않으며 과거 자료를 가진 것만으로 새얀이 유령을 안다고 처리하지 않습니다. 12월repair 설명 완료 onComplete만 naingi_explained를 세웁니다. 이 의미는 내부 검토한 각색이며 원본 정식 canon 승인으로 표시하지 않습니다.
