# Phase7: 전체 사건 모듈 이행과 확정 규칙

2026-10-18. 별도 Phase7 작업본이며 승인된 Phase6 원본/가져오기 ZIP은 변경하지 않았다.

2026-11-22 덧붙임. 이 문서의 연간 모듈 설명은 유지한다. 타이틀이 그 모듈을 여는 화면은 열린 PR #6 head `000d25f`에만 있고 `main`에는 없다. 그 비교와 그림은 [기능 상태](../../../../docs/specs/FUNCTIONAL_SPEC.md)와 [구현 흐름](../../../../docs/ARCHITECTURE.md#impl-flow-2026-11-22)이다.

## 현재 범위

- 새얀 연간 본편: **14날짜, 51사건 전체가 명시적 그래프 템플릿에 연결**된다. 기존 988대사, 97선택 옵션, 121조건부 대사/콜백의 ID·문장·조건을 보존했다.
- 추가 이행: 새얀 활동11, 나인기 활동7, 공통 필수12, 조사3, 관계 필수13, 엔딩4 = 나머지50사건. 이미 이행한 a01 포함 총51.
- 정규화는 기존 집필을 새 실행 구조로 옮기는 작업이다. 51사건의 MBTI별 새 대사를 모두 썼다는 뜻은 아니다. 원본 캐릭터의 문장을 다른 인물에게 덮어쓰지 않았다.
- 루아는 별도 3날짜·4사건·4결정/8옵션 개발 슬라이스다. 동일 엔진/공통 초대 템플릿을 재사용하지만 원문은 루아에 맞게 별도로 집필했다. 루아 연간 루트 완성은 아니다. [루아 상세](LUA_SLICE.md).
- 기존 상황별 UI와 모션은 별도 검수 영역이다. Python 검사 결과를 실제 화면/입력/native 저장 통과로 대신하지 않는다.

## 소스·그래프·실행·화면의 분리

| 역할 | 파일 | 책임 |
|---|---|---|
| 원본 집필/날짜/선택/효과 | `game/data/year.json` 및 형제 원고 | 기존 출처와 의미 보존, 덮어쓰지 않는 입력 |
| 정규화 | `game/narrative_normalize.py` | 검증된 legacy node를 명시적 template와 stable ID map으로 변환 |
| 캐릭터 설정 | `annual-config.json`, `lua-slice.json` | profile, identity, event binding, 집필 문장 override |
| 승인 규칙 | `approved-rules.json`, `narrative_rules.py` | 실제 표 조회, 정상 초기값, 80 경계, B 엔딩 정책 |
| 생성 | `scripts/build_annual_module.py` | 소스/설정을 자기완결 실행 bundle로 생성 |
| 그래프 검증/컴파일 | `narrative_graph.py`, `narrative_flow.py` | 조건/효과/연결/ID·기간·선행 사건 검사 |
| 실행 상태/명령 | `p2_core.py` | 원자적 선택, 달력, 효과, 발생/완료, 저장 상태 |
| 회상 | `narrative_replay.py` | 당시 실제 기록 경로만 읽기, 보상/조건 재실행 금지 |
| 슬라이스 범위 | `narrative_slice.py` | 허용 사건/날짜, 종결, 본편 진행 유출 차단 |
| 엔진/화면 | script/route adapters/screens | catalog 선택, 명령 전달, 저장 UI, 표시 |

공통 사건은 `gameCastID=null, characterConfigID=null`로 연결할 수 있다. 공통 사건에 새얀 성격을 억지로 부여하지 않는다. `selectedGameCastID` 표현 바인딩은 기존 중앙 루트 선택을 따른다. 인물 소유 사건은 canonicalMemberID와 gameCastID 일치를 검사한다.

## 모듈 재사용의 정확한 의미

`dialogue / choice / branch / complete`와 typed condition/effect 계약을 모든 사건이 공유한다. 사건의 구체적인 길이·선택 개수·표현은 원문에 따라 달라져도 실행 엔진은 복제하지 않는다. 이번에는 서로 다른 원문을 보존하기 위해 사건별 명시적 template를 생성했다. 이것을 51개의 서로 다른 엔진으로 보거나, 모든 사건이 동일 스토리라는 뜻으로 해석하지 않는다.

날짜 일정은 사건을 호출하고 `complete`는 원래 caller에 복귀한다. 선택 효과/비용/커서/처리 이력은 한 명령에서 함께 확정한다. 사건 노드는 다음 날짜나 다른 루트로 임의 점프할 수 없다. 이벤트 간 연결은 일정, 선행 사건, 관계 플래그, `choiceMade` 등의 검증된 참조다.

`profile.parameters < character.parameterOverrides`, `template.text < character.voiceOverrides` 순서를 유지한다. 특정 사건만 말투를 바꾸려면 같은 canonicalMemberID/profile을 가진 별도 **사건용 config ID**를 만들고 해당 `eventCharacters[eventID]`만 연결한다. 이 config ID는 새 캐릭터나 새 관계 상태가 아니다. 하나의 config에 모든 사건의 서로 다른 textKey를 무분별하게 넣지 않는다. 누락/오타 키는 거절된다.

새 캐릭터 추가에는 cast/member/speaker/actor/초기 프로필/사건 바인딩, 고유 문장과 자산 검수가 필요하다. MBTI 한 값 변경은 구현 재사용을 돕지만 완성된 콘텐츠를 생성하지 않는다.

## 확정된 세 규칙

사용자 확인 메시지 `Sentinel_31b10954fb1481918b01c46dc8650972`로 다음만 확정했다.

1. 궁합표 행 = 플레이어, 열 = 상대 캐릭터.
2. 10월 진입 = 호감도 **80 이상**. 79 불가, 80/81 가능.
3. happy = 호감100+정체 공개. hidden = 호감100+나인기 유대100+정체 미공개. 나머지 bad.

원본 16×16=256셀은 보존된 표 이미지를 읽어 복원했고 픽셀 중앙값/수동 전사 비교 불일치0이다. ENTJ→ISFJ/ESFJ/ISTJ/ESTJ는10, 역방향은20인 비대칭8셀을 유지한다. 근거 파일 SHA256: `a94541aec4df5d09e8f1b2712502a8dc5c31fffe9411a85c1bace1a8ef3da279`.

정상 새 게임은 `approved.mbti.<플레이어유형>`과 `gte`를 사용한다. 기존 `qa.initial.0/30/40`, `gt`는 명시적인 개발 비교 입력으로만 남긴다. 새 게임 UI의 기본값과 실제 reducer 기본값이 모두 정상 승인 규칙을 사용한다.

세 규칙 승인은 모든 원고/인물/자산권리/공개배포/Steam 출시 승인이 아니다. `productionActivated=false`, `officialEndingsComplete=0`은 별도 콘텐츠·출시 검수 상태로 유지한다. 원본의 모순은 역사적 출처에 남기며 수정해서 없애지 않는다.

## 엔딩 그래프와 읽기 전용 회상

이전에는 명시적 그래프 엔딩을 막았지만 이제 전용 회상 어댑터를 추가했다. 제한 문구만 지운 것이 아니다.

- 저장된 종료 snapshot의 해당 사건 transcript에서 실제 방문 대사와 선택을 읽는다.
- 현 catalog 소유 ID/문장과 일치하고, DAG에서 완전한 경로를 이루는지 검사한다.
- 선택 이후 바뀐 **최종 플래그로 이전 분기를 다시 계산하지 않는다**. 당시의 기록이 기준이다.
- 미기록 선택은 첫 옵션으로 추측하지 않고 거절한다. 다른 계약/배역/엔딩 snapshot도 거절한다.
- 회상은 효과, 사건 완료, 갤러리 해금, 현재 회차를 바꾸지 않는다. 반환 자료는 복사본이다.
- 갤러리가 조건을 재평가해 당시 문장을 숨기지 않도록 이미 선택된 회상 줄에서는 condition을 제거한다.

## 슬라이스 경계

`developmentSlice`는 허용 calendarEntryIDs/eventIDs/terminalEventID/gameCastID를 명시한다. 현재 Lua의 내부 연간 scaffold는 일정 검증을 재사용하기 위한 구현 자료이고, Lua 완성 콘텐츠로 세지 않는다.

reducer가 일정 prefix와 필수 사건 순서, 활동 예산0, 연간 후보/엔딩 경계 부재를 검증한다. 허용 밖 사건은 available 판정에서 거절한다. 저장 상태의 외부 날짜/사건/루트/경계/occurrence를 거절한다. 마지막 사건 완료 시 `slice_complete`로 확정하고 이후 어떤 진행 명령도 거절한다. 화면을 닫는 것만으로 경계를 구현하지 않는다. 저장/복원/되돌리기 역시 같은 catalog 검증을 거친다.

## 저장 호환

Phase7의 전체 module/승인 규칙/배역/슬라이스가 contractFingerprint에 포함된다. Phase6 저장은 원본을 보존하면서 호환 불가로 안내한다. 자동 재배치·초기화·슬롯 삭제를 하지 않는다. schemaVersion4 자체가 같다고 다른 fingerprint를 호환으로 취급하지 않는다.

오래된 갤러리 해금은 다시 획득하면 과거 record를 archivedRecords에 보존하고 새 호환 record를 현재 replay로 올린다. 같은 계약의 반복 해금은 최초 기록을 유지한다. 정식 출시 저장 migration은 별도 설계 대상이다.

## 검증 자료와 남은 범위

- `tests/phase7/test_all_event_modules.py`: 전체 구조/원문/조건 보존,4종 연간 종결 동등성, 회상 무변경,256초기화,비대칭,79/80/81,8엔딩 진리표,과거 저장 거절.
- `run_all_event_witnesses.py`: 현재 정상 all51 loader에서 기존70경로·97선택 suffix 재검증.
- `test_approved_player_paths.py`: QA초기값이 아닌 실제16개 승인 플레이어 프로필에서 새 게임부터 연간 happy까지.
- `test_lua_slice.py`: 모든16선택 조합과 체크포인트/선택 기억/독립 관계/종결.
- 정적 연결과 조건부 도달성은 다르다. 모든 연간 선택 조합의 완전 탐색을 주장하지 않는다.
- native 결과와 스크린샷은 native 담당 보고서 기준. Windows/macOS 실기기, 모든13명 연간 집필, 음성/추가 자산, Steam 출시 검수는 이번 범위에 포함해 완료했다고 주장하지 않는다.

실제 날짜·사건·노드·조건·효과 연결: [runtime-graph.json](runtime-graph.json). 재생성은 `python scripts/export_narrative_graph.py`.
