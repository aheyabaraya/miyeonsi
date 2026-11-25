# CAP-01–10 구현과 저장 계약

| 계약 | 구현 |
|---|---|
| CAP-01 | 세이브 schema 5(2026-11-25). 콘텐츠 라벨 content annual.pilot.1, rules annual.qa-comparison.1, cast phase3.provisional.1, build miyeonsi-annual-0.5.0-private은 기록만 하고 비교하지 않는다. 생산 활성화와 정식 완료를 컴파일 시 차단 |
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

## 저장 호환 방침 (2026-11-25, Founder 승인 RC1~RC7)

이전 방침 「카탈로그 전체 fingerprint로 격리, 옮기지 않음」을 대체한다. 정본 설계는 [런타임·세이브 계약](../../../docs/design/runtime-save-contract/README.md)이다.

- 세이브는 구조 지문(`structureFingerprint`)만 비교한다. 필드 분류의 정본은 `game/save_contract.py` `FIELD_CLASSES`다. 문장·이름·멤버·그림·연출·버전 라벨만 바뀐 빌드는 세이브와 책장 회상을 그대로 연다.
- 배역 정체는 `{배역 ID: 배역 MBTI}`다. 멤버(그림 출처) 교체는 세이브와 무관하다.
- schema 4 세이브: 현재 콘텐츠(새얀 연간 `94eae3ec…`, 루아 슬라이스 `28f2920f…`)로 만든 것만 변환한다. 그 밖의 schema 3·4·루아 옛 schema는 원본을 보존하고 거절한다.
- 구조 변경: 추가형은 자동으로 옮기고, 이미 있는 ID의 효과·조건 변경은 앞으로의 선택에만 적용한다. 이름 바꿈·삭제는 `game/data/save_migrations.json` `migrations`에 검토된 대응표가 있어야 한다. 점수·문턱 규칙이 바뀌면 받은 점수는 그대로 두고 앞으로만 새 규칙을 쓰되, 검토된 항목이 있어야 옮긴다(RC3). 이미 일어난 사건은 지우지 않는다.
- 사건 안 커서가 사라지면 그 사건에서 아직 선택하지 않았을 때만 사건 첫 줄로 되감는다(RC2). 그 밖에 불러오기가 실패하면 묻지 않고 같은 회차의 가장 최근 정상 세이브를 열고 이유를 알린다(RC27, `script.rpy` `fail_over`). 원본 슬롯은 쓰지 않는다. 옮기기 전 원본은 칸마다 하나인 숨은 사본 `_backup-<칸>`에 덮어쓰고, 그 칸에 새로 저장하면 지운다(RC26).
- 이력 상한(설계 20절, RC24·RC25·RC29): 처리 기록 최근 64개 + 그 앞 이력 해시 `receiptBase`, 대화 기록 최근 200줄, 고른 선택지 ID `choicesMade`는 끝까지. 창 밖 오래된 명령은 거절. 옛 세이브는 불러올 때 같이 줄인다. Ren'Py 되감기 기록 40개.
- 루아 3날짜 슬라이스는 개발용(RC28): 코드 이름 `dev_`, 화면 문구 「개발용」. 세이브에 저장되는 `lua`·`auto-lua-complete`는 호환 때문에 유지. 타이틀 「이야기 선택」은 개발자 모드에서만 보인다(RC30).
- 불러오기의 진행 정본은 세이브 JSON의 `year_state_preflight`다. Ren’Py가 바뀐 스크립트 때문에 옛 체크포인트로 조용히 되돌아가도 RunState는 저장 순간 값으로 열린다. 불러온 뒤에는 언제나 `year_resume`에서 루프를 다시 시작한다. 효과는 다시 주지 않는다.
- 세이브 판 6(2026-11-25, RC9·RC10): 사건 발생 기록마다 추적 히로인의 시작 호감·점수 합·끝 호감·결론(`track`)을 둔다. 판 5 이하 세이브는 끝난 사건을 빈 기록으로, 진행 중 사건은 이미 고른 선택으로 점수 합을 되살린다. 되살릴 수 없을 때만 `partial`.
- 같은 판 6 안에서 발생 기록에 등장 순위 `rank`와 마지막 반응 `reaction`(선택지, 말한 사람, 선택 직전 호감)을 둔다(EV35·EV36). 없는 세이브는 「반응 문맥 없음」으로 읽는다.
- 말투 단계는 관계 플래그 `tier.casual`·`tier.close`(런타임만 씀, 끄지 않음). 대화 기록 줄의 `tier`, 반응 기록의 `tiersBefore`는 선택 칸이다. 세이브 판은 6 그대로.
- 콘텐츠 형식 판 5로 넘어갈 때 사건·노드·선택·플래그 ID와 규칙 값이 같으면 자동 이전으로 옮긴다(같은 결과 시험이 관문).
- 책장 프로필 판 3. 판 2 기록은 읽을 때 올린다. 회상은 대화 기록의 ID 경로만 맞춰 보고 현재 문장을 보인다(RC6).
- 출시 관문: `scripts/save_compat.py check`. 출시한 구조(`releasedStructures`)마다 지금 구조로 가는 길이 있어야 한다. 구조가 바뀐 빌드를 출시할 때는 `save_compat.py snapshot --release <빌드>`로 그 구조의 ID 목록을 남긴다.
- 옛 세이브 시험: `tests/save-fixtures/<빌드>/`의 실제 엔진 세이브를 고치지 않고 보관한다. `tests/phase9/test_save_contract.py`(매번)와 `tests/phase9/native_old_saves.rpy`(SDK 실기, 문장 변이 빌드 포함)가 확인한다.

## D07 작업 각색

세번째단서 clue.current_comparison은 현재 개입 관찰과 기존 두 자료의 대조를 뜻합니다. 나인기의 기억과 현재 관찰을 구분해 기록합니다. 팔찌를 초자연 열쇠로 만들지 않으며 과거 자료를 가진 것만으로 새얀이 유령을 안다고 처리하지 않습니다. 12월repair 설명 완료 onComplete만 naingi_explained를 세웁니다. 이 의미는 내부 검토한 각색이며 원본 정식 canon 승인으로 표시하지 않습니다.
