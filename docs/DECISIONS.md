# 미연시 개발 결정 기록

버전 0.3 초안 · 2026-10-10 · 규칙 상태 대조 2026-10-20 · F 결정 색인 2026-11-28

현재 규칙 상태의 정본은 이 파일과 [결정 로그](decisions/DECISION_LOG.md)다. `docs/history/2026-10-10-remote/docs/DECISIONS.md`는 2026-10-10 스냅샷이다. 그 파일을 지우거나 현재 상태처럼 고치지 않는다. 루트 `AGENTS.md`가 한동안 스냅샷만 가리킨 이유는 [결정 로그 2026-10-20](decisions/DECISION_LOG.md)에 적었다.

디스크의 `year.json`은 `candidateComparison`이 `gt`이고 `productionRuleApproval`의 세 키가 `pending`이다. 정상 로더 `narrative_loader.build_annual_catalog`가 `annual-bundle.json` 안의 `approvedRules`를 적용한 뒤에 80 `gte`와 `approved-narrow-B`가 된다. 0.6.1 런타임이 이미 도는 값과 min이 승인한 규칙을 구분한다. 승인 참조는 메시지 `Sentinel_31b10954fb1481918b01c46dc8650972`다. 저장소에 적힌 기록일은 2026-10-18이다. 메시지 ID 자체에는 시각이 없고, 이 작업에서 저장소 밖 원문 시각은 다시 열지 못했다. `productionActivated=false`, `officialEndingsComplete=0`은 그대로다. 세 규칙 승인을 공개·Steam·전 배역 콘텐츠·자산 권리 승인으로 읽지 않는다.

## 2026-10-20 규칙 상태

| ID | 상태 | 현재 의미 | 근거 |
|---|---|---|---|
| D01 | 결정됨 · 2026-10-18 | 10월 후보 자격은 호감 **80 이상**(`threshold` 80, `comparison` `gte`). 79는 불가, 80과 81은 가능 | [Phase7 구조](../renpy/phase3-year-runtime/docs/phase7/ARCHITECTURE.ko.md) 확정된 세 규칙 2항, [approved-rules.json](../renpy/phase3-year-runtime/game/data/narrative/approved-rules.json) `candidate` |
| 궁합표 축과 256칸 | 결정됨 · 2026-10-18 | 행은 플레이어 MBTI, 열은 상대 배역 MBTI. 16×16=256칸은 기획서 14쪽 표를 복원한 값이며 픽셀 중앙값/수동 전사 불일치 0. 승인 범위 키는 `mbtiAxis` | 같은 문서 1항과 표 SHA256 `a94541aec4df5d09e8f1b2712502a8dc5c31fffe9411a85c1bace1a8ef3da279`. 셀 하나하나를 새 창작 수치로 다시 승인한 기록은 범위에 없다 |
| D02, D03 | 결정됨 · 2026-10-18 | 엔딩 정책 `approved-narrow-B`. 해피 = 호감 100이고 정체 공개. 히든 = 호감 100이고 나인기 유대 100이고 정체 미공개. 그 외 배드. 우선순위는 해피, 다음 히든, 다음 배드와 같다. 히든은 원문 예시만 허용하는 B안 | 같은 문서 3항, `ending.policy`. 범위 키 `newSaeyanEndingPolicy` |
| D04, D05 | 열림 | 활동일·하루 예산·정확한 시작/종료일과 마지막 날 순서는 사용자 결정이 아니다 | 아래 ADAPT-TIME |
| ADAPT-TIME | 작업용 각색 · min 승인 대기 | 2024-02-23부터 2025-02-14까지 14날짜, 하루 활동 예산 2(종장 2025-02-14는 0). 두 슬롯은 방과후 A/B | [04_REVIEW_GATE.md](../renpy/phase3-saeyan-year/docs/04_REVIEW_GATE.md), [02_CONTENT_BUDGET.md](../renpy/phase3-saeyan-year/docs/02_CONTENT_BUDGET.md), `year.json` `rules.activityBudget` 2 |
| D06 | 열림 | 저장 정책은 미승인. 0.6.1은 화면만 구분한다. 수동 6, 자동 3(`auto-night`, `auto-ending`, `auto-lua-complete`), 빠른 기록 4. 자동 슬롯은 저장 버튼으로 덮어쓰지 않는다. Ren’Py 일반 자동저장 주기는 꺼져 있다 | `game/reading_ux.rpy`, `game/screens.rpy` `file_slots`, `game/options.rpy`의 `autosave_*`. [phase8 CHANGELOG](../renpy/phase3-year-runtime/docs/phase8/CHANGELOG.md)는 저장 네임스페이스를 유지한다고 적는다 |
| D07 | 열림 | 정체 규명이 과거 살해자 인지인지 현재 위협 확인인지는 미승인 | 아래 ADAPT-D07 |
| ADAPT-D07 | 작업용 각색 · min 승인 대기 | `identity_revealed`는 단서 `clue.ledger`, `clue.recording`, `clue.current_comparison`와 플래그 `current_interference_observed`가 있을 때만 세울 수 있다. 조사 완료만으로 정체가 공개되지 않는다. 원고의 뜻은 현재 개입자를 김집착으로 지목할 충분한 근거를 검토하고 결론 내는 각색이다 | `year.json` `rules.identityRequiredClues`, `manifest.productionRuleApproval.mysteryAttributionMeaning` = `internally_reviewed_working_adaptation_not_canon`. [01_STORY_ARC.md](../renpy/phase3-saeyan-year/docs/01_STORY_ARC.md) 4절, [CAPABILITIES_AND_SAVES.md](../renpy/phase3-year-runtime/docs/CAPABILITIES_AND_SAVES.md) CAP-07 |
| D08 | 열림 | 첫 히로인 승인은 없다. 기본 플레이 경로는 새얀 연간이고, 루아는 3날짜·4사건 개발 슬라이스다 | `route_catalogs.rpy` 기본 `active_route_key` `saeyan`. `year.json` 배역은 `cast.01`만 `pilot_provisional` |
| D09 | 열림 | 나인기 유대·기억의 공식 증가 규칙은 미승인 | 아래 ADAPT-BOND. 기억 회복량의 확정 수치는 런타임 규칙 키로 없다 |
| ADAPT-BOND | 작업용 각색 · min 승인 대기 | 유대 시작 0. 허용 변화량은 -10, -5, 0, 5, 10뿐이며 reducer가 그 집합을 검사한다. 집필 가정은 필수 5회×최대 10, 선택 7회×최대 10 | `year.json` `bondDeltas`, `p2_core.py` bond policy 검사, [02_CONTENT_BUDGET.md](../renpy/phase3-saeyan-year/docs/02_CONTENT_BUDGET.md) 수치 가능성. `buddyGrowth` = `internally_reviewed_working_draft` |
| D10 | 열림 | 원본 우클릭으로 선택지를 여는 흐름과 후속 편의 조작의 채택은 미승인. 0.6.1 플레이 기록은 선택지가 화면에 나오는 흐름이다 | [REFERENCE_PLAYLOG.md](../renpy/phase3-year-runtime/docs/phase8/REFERENCE_PLAYLOG.md). 우클릭 전용 유지를 확인한 기록은 없다 |
| cast.14–16 | 열림 | INTP·ESTJ·ESFJ는 `canonicalMemberID` null, 이름 `미배정`, `unassigned_temporary_duplicate` | `content.json`. 연간 `year.json` 카탈로그에는 이 세 배역이 없다 |
| cast.01–13 | 임시 · 확인 대기 | `content.json`은 `mvp_provisional`. 실행 중인 연간 배역 `cast.01`은 `pilot_provisional`이고, 카탈로그 검사는 그 임시 상태를 요구한다 | `content.json`, `year.json`, `p2_core.py` `Annual casting must remain provisional` |
| 제목 | 열림 | 화면 이름은 `두근두근 새내기 · Phase8 개발 후보`. 기획서 게임명 칸의 `캠퍼스로망`과 하나로 정한 기록은 없다 | `options.rpy` `config.name`. [10-design-proposal-index.md](internal/10-design-proposal-index.md) 충돌 1 |
| 나인기 눈 색 | 열림 | 기획서 7쪽 한 칸에 호박빛과 검정색이 같이 있다 | 같은 인덱스 충돌 2 |
| 표현 수위·연령 등급 | 열림 | 스토어 등급을 정한 기록은 없다 | 같은 인덱스 Open gaps |
| 자산 상업 권리 | 열림 | 승인 범위의 `notApproved`에 `assetRights`가 있다. 라이선스 문서는 공개 권리 확인서가 아니다 | `approved-rules.json` `approval.notApproved`, [LICENSES.md](../renpy/phase3-year-runtime/docs/LICENSES.md) |

## 2026-11-25 갱신

아래 행이 위 2026-10-20 표의 같은 항목보다 우선한다. 위 표는 그날 상태로 남긴다.

| ID | 상태 | 현재 의미 | 근거 |
|---|---|---|---|
| D06 세이브 호환 | 결정됨 · 2026-11-25 (Founder, RC1~RC7 추천안 전체 승인) | 옛 규칙 「콘텐츠 지문(`contractFingerprint`)이나 배역→멤버가 한 글자라도 다르면 세이브를 거절하고 옮기지 않는다」(K1·K2)를 대체한다. 문장·이름·그림·버전 숫자만 바뀐 업데이트는 세이브를 그대로 연다. 구조가 바뀌면 옮기고, 못 옮기면 원본을 지키고 알린다(RC1). 사건 도중 자리가 없어지면 RC2, 점수 규칙이 바뀌면 받은 점수 유지(RC3), 저장 폴더 이름은 첫 공개 빌드 전에 한 번만 바꾼다(RC4), 옛 schema 4 세이브는 RC5. 불러오기에 실패하면 같은 회차의 최신 정상 세이브를 열고 이유를 보여 주며 원본은 바꾸지 않는다. 숨은 백업은 세이브 칸마다 1개(덮어씀) | [런타임 세이브 계약](design/runtime-save-contract/README.md) 9절·20절, PR #17(`c600d32`) |
| D06 자동 슬롯 | 이름 정정 · 2026-11-25 | 루아 개발 슬라이스의 코드 이름은 `dev_`로 시작한다(예: `dev_lua_slice_complete`). 세이브에 저장되는 키 `lua`, `auto-lua-complete`는 기존 세이브 호환을 위해 그대로다 | PR #17 |
| cast.14–16 | 결정됨 · 2026-11-25 (Founder) | cast.14 미루(INTP), cast.15 단아(ESTJ), cast.16 모아(ESFJ). 그림은 loom PR #29 최종 초상 M14–M16. 멤버에서는 그림과 이름만 쓴다(마스터 플랜 F14) | [프로토타입 규모](plans/2026-11-25-prototype-scale.md) 7절 |

min에게 올릴 선택지는 [2026-10-20 결정 대기열](plans/2026-10-20-min-decision-queue.md)에 모았다.

`content.json`의 `playable`은 실행 경로와 어긋난다. `cast.01` 새얀은 `false`, `cast.04` 루아는 `true`다. `game/*.rpy`와 `game/*.py`에서 이 파일을 읽는 호출은 없고, `options.rpy`는 `build.classify("game/data/content.json", None)`으로 배포 아카이브에서 뺀다. 새 게임 데이터는 `year.json`과 `annual-bundle.json`(안에 `approvedRules`), 루아 쪽은 `lua-slice.json`과 `approved-rules.json`이다. 이 불일치는 문서로만 남긴다. JSON은 고치지 않았다.

## 2026-11-28 갱신: F16 이후 결정은 마스터 플랜 F표

2026-11-25 뒤의 설계·제작 결정은 이 파일에 한 줄씩 옮기지 않는다. **[마스터 플랜](plans/2026-11-25-event-system-master-plan.md) 1절의 F표가 정본이다**(F1~F159, [진행 방식](process/DESIGN_REVIEW_PROCESS.md) 4절 「결정은 마스터 플랜 F표에 먼저 적는다」). 이 파일에는 D·U 결정과 위 갱신 표가 남는다. F표 행이 이 파일의 같은 항목과 다르면 F표가 이긴다. F1~F15(2026-11-24~25: 기획서 유지, SQLite, 에이전트는 제작 때만, 말투·성격은 MBTI 유형 문서에서만, 축과 꼬리표)도 같은 표에 있다.

상태 말은 F표 맨 오른쪽 칸 그대로 쓴다. 「확인됨」은 Founder가 답했거나 PR 병합으로 확정된 것이다(세션이 제안한 행은 그 PR이 병합되면 확정으로 본다). 「열림」은 Founder 결정을 기다린다. 「할 일」은 결정은 났고 콘텐츠·구현이 남았다. 「대체됨」은 뒤 행이 대신한다(예: F90 → F102·F106).

| 범위 | 주제 | PR |
|---|---|---|
| F16~F23 | 사건 틀 설계(2026-11-25): 대사는 사건 안 한 갈래이고 점수·감정·기억은 사건 끝 결론으로 다음 길을 정한다(F16), 서운함·월별 점검(F17), 등장 하한(F18), 감정 이동 한마디·말로 반응하는 히로인 최대 2명(F19), 말투 수준 변형은 해요체·반말 둘(F20·F22), 용어·모순 정리(F21), 함정은 미리 정한 값(F23) | #16 #18 #19 #20 #23 |
| F24~F52 | 설계도 검토·PR 진행 방식(F24), 루아 등장(F25), 계산기 규칙(F26~F28), 장면 채우기와 배경 그림(F29~F32), 말투 검사기와 말투 전환 설계(F33~F43), 호감 범위 계산(F44~F47), 나츠 만남·세이브 이전 줄·인물 상세(F48~F52) | #16 #25 #27 #29 #31 #33 #35 |
| F53~F69 | 웹 협업 도구(Unity 폐기, 공개 사이트에는 표시 자료만)(F53~F58, F65~F69), 판 5 내보내기·게임이 판 5를 읽음(F59~F64) | #37 #39 #41 |
| F70~F82 | 프로토타입 범위(초상 연결 등 제외, F16 우회 안 함, 나츠는 동기, 화면 하나)(F70~F75), DB 검토 정리(F76·F77), 화면 정리(F79~F82). F78(DB-09·10 미루기)은 열린 PR #46에 있었고 F145로 대체된다 | #43 #44 #45 |
| F83~F107 | 너무 이른 80은 사건 배분으로 막는다(F83), 다중 비트 실행(F84~F92), 80 관문 설계값(F93~F101), 지는 비트 없애기: 규칙 기반 점수 초점·비트 건너뛰기·R11·R12·EV16 안 A(F102~F107) | #47 #48 #50 |
| F108~F133 | 시험 정리(F108), 조기 종료 예외 길(짧은 결말)(F109~F117), 자동 생성 파이프라인(F118~F126), 원고 검토 관문·관계 원본(F127~F133) | #51 #52 #53 #54 |
| F134~F159 | 공유 모델 맥락·확장 생성 틀(설계 PR 0): 관계 표(F134), 사건 카드 → 선택지 카드 → 대사(F135), 히로인 × 사건 생성 단위(F136), 말하는 사람(F137), 감정 이동 고침(F138), 단계 비트 풀기(F139), 변형 키(F140), 관문 같은 맥락(F141), 카드 저장(F142), 협업 사이트(F143), 본문 생성기(F144), DB-09·10 지금 닫기·F78 대체(F145), 효율(F146), 빈칸만(F147), 시험 사건(F148), 감정 이동 켜기·실제 점수 키·선배·조교 고려는 생성(`relationRead`)·시드 카드 표·DB-09·10 방법·Q4·본문 나눔과 히로인 말·점수 선택지는 틀만·키 글 형식(F149~F157, 확인됨 고침 포함), 물려받는 맥락(F158), 비트 안 히로인 말과 히로인 순서(F159) | #67 |

지금 열린 결정은 F113·F114(루트 히로인 새얀이 5/24 점검 등으로 일찍 떠나는 문제와 「첫 달 유예」)와 F132(나츠 반말 기본 판)다. 「할 일」은 F115·F116이다. 설계도 [결정 목록](design-book/parts/decisions.md)에 같은 색인을 그림 없이 요약했다.

## 확정된 사용자 방향

| ID | 방향 | 적용 범위 |
|---|---|---|
| U01 | Steam 출시를 목표로 한다 | 완성판 구조와 배포 검수 |
| U02 | 전체 구조를 먼저 잡고 그 구조에서 데모를 추출한다 | 진행 그래프, 시스템 경계, 데이터와 저장 계약을 구현보다 먼저 검토 |
| U03 | 게임 진행은 노드와 연결로 설계한다 | 전체 진행, 달력, 루트, 개별 사건의 네 층 |
| U04 | MBTI 기반 16개 게임 배역을 유지한다 | 기존 아이돌 멤버 13명과 임시 중복 3자리 |
| U05 | 기존 멤버 원설정과 게임 배역 설정을 분리한다 | 원본 프로필은 참조하고 게임용 상태는 gameCastID로 분리 |
| U06 | 미연시 프로젝트에서만 작업한다 | 멤버 배치를 위한 원본 프로필 읽기는 허용, 원본 프로젝트 수정은 제외 |
| U08 | 확인된 `aheyabaraya/miyeonsi`에 지침·스킬과 실제 초안을 반영한다 | 새 개발 브랜치와 draft PR. 병합·배포는 제외 |
| U09 | 기존 멤버 이미지 자산을 게임 초안에 사용한다 | 원본 저장소는 읽기 전용. 출처·권리 상태와 게임용 각색 구분 |
| U10 | Ren’Py에 맞춘 PC 데모로 개발한다 | 2026-10-10 사용자 승인. 설치·실행·대상 OS 검증은 결과로 별도 기록 |
| U07 | 개발 개념을 구체적인 게임 예시와 함께 설명한다 | 설계 문서와 작업 안내 |

## 원본에서 가져온 규칙

- 약 1년의 대학 생활, 나인기와의 관계 및 미스터리.
- 호감도 0~100, 기본 선택 변화 +5 / -5 / 0.
- 플레이어 MBTI와 상대 배역의 MBTI에 따른 초기 호감.
- 10월 경계에서 한 사람을 선택하고 개별 루트로 진행.
- 호감, 정체 규명, 나인기 유대에 따른 엔딩. 10월 경계와 좁은 히든(D01–D03)은 2026-10-18에 결정됐다. 정체 규명의 뜻, 유대 증가량, 달력은 작업용 각색으로 남는다.

## 검토 중인 제안

| ID | 제안 | 상태와 영향 |
|---|---|---|
| P01 | 데모는 로컬 싱글플레이와 로컬 저장을 기본으로 한다 | 권장안. 별도 운영 서버와 클라우드 DB를 필수로 만들지 않는다 |
| P02 | Ren’Py를 엔진 후보로 우선 검토한다 | U10과 ADR-0001로 선택 상태를 대체. 실제 설치·실행·패키징 검증은 별도 |
| P03 | 최초 검증 콘텐츠는 대표 배역 한 명과 하루다 | 전체 구조 검토 후 추출할 제안. 전체 설계를 이 범위로 축소하지 않는다 |
| P04 | 특별 이벤트 자격은 호감 80 이상이다 | 2026-10-18 D01로 결정. 위 상태 표가 이 행보다 우선한다 |
| P05 | 최종 판정은 해피, 히든, 배드 순으로 확인한다 | 2026-10-18 D02·D03 `approved-narrow-B`로 결정. 히든은 B안만 허용한다 |
| P06 | 하루 주요 활동과 나인기 대화를 제한된 횟수로 구성한다 | 반복 보상과 제작량을 관리하기 위한 제안. 행동 예산 미확정 |

## 아직 정하지 않은 사항

2026-10-20 기준으로 열려 있는 항목이다. 대기열의 선택지와 같다.

- ADAPT-D07, ADAPT-TIME, ADAPT-BOND. D04·D05·D07·D09는 이 각색으로 닫히지 않았다.
- D06 저장 정책, D08 첫 히로인, D10 우클릭·편의 조작.
- cast.14–16 배정, cast.01–13 임시 배치의 확인.
- 제목, 나인기 눈 색, 연령 등급, 자산 상업 권리.
- 첫 배포 운영체제 범위, 데모 저장의 완성판 승계. 엔진은 PC 데모에 Ren’Py를 선택했다.
- Steam Cloud, 업적, 외부 계정, 원격 통계의 채택 여부.
- 완성판에서 임시 중복 세 자리를 유지할지 대체할지.

### 2026-10-10 당시 미정 목록

아래는 그 날짜의 문장이다. 히든 범위와 256칸 축은 2026-10-18 결정으로 옮겼다. 현재 상태는 위 2026-10-20 표를 따른다.

- INTP·ESTJ·ESFJ 임시 배역에 어떤 멤버를 재사용할지.
- 완성판의 임시 중복 유지 또는 대체 여부.
- 첫 데모의 실제 공략 대상과 카메오. 루아·새얀·이린 조합은 제안이다.
- 정확한 시작일, 루트 잠금일, 최종 판정일과 시간대 처리 순서.
- 나인기 유대와 기억의 증가 규칙, 정체 규명이 의미하는 정확한 사건.
- 히든 엔딩의 범위, 원본 MBTI 궁합표 256칸의 검수 완료.
- 첫 배포 운영체제 범위, 저장 슬롯과 데모 저장의 완성판 승계 정책. 엔진은 PC 데모에 Ren’Py를 선택했다.
- Steam Cloud, 업적, 외부 계정, 원격 통계 등 선택 기능의 채택 여부.

## v0.3 패키지 작성 시점의 확인된 실행 이력

Unity 설치와 버전 출력은 성공했으나, 이 클라우드에서 빈 프로젝트 실행은 라이선싱 IPC 및 패키지 관리자 환경 제한으로 실패했다. 이후 사용자는 해당 접근을 중단하고 설계를 진행하도록 요청했다. 이 결과를 모든 Linux 환경에서의 Unity 실행 불가로 일반화하지 않는다.

Godot는 과거 버전·도움말 실행만 확인했고 실제 게임은 검증하지 않았다. Ren’Py는 문서 조사에 따른 후보이며 실제 프로젝트 실행을 검증하지 않았다. 이번 패키지는 설계·작업 지침이며 실행 가능한 게임이나 배포된 서버를 포함하지 않는다.

## 변경 기록 방법

규칙을 바꿀 때는 변경 이유, 영향받는 노드와 데이터, 기존 세이브 영향, 필요한 검증을 함께 남긴다. 문서에서 제안된 값은 사용자가 검토하거나 해당 작업 범위에서 명시적으로 확정하기 전까지 승인된 규칙으로 승격하지 않는다.

예시: 80 이상을 85 이상으로 바꾸는 경우 후보 판정표, 경계 테스트, 규칙 버전과 기존 회차 처리 방침을 함께 갱신한다.

## 현재 구현 결정의 근거

2026-10-10 사용자는 대상 저장소와 멤버 자산 사용을 확인하고 Steam 목표에 맞춘 Ren’Py PC 데모 권고를 승인했다. [ADR-0001](adr/0001-renpy-pc-demo.md)을 따른다. 이 승인이 모든 미정 수치·캐스팅·대본·대상 OS 지원을 확정하는 것은 아니다. 실제 결과는 [개발 일지](../DEVELOPMENT_LOG.md)에 기록한다.
