# 항상 확인할 것

기준: 2026-11-28 · 시드 판 19(2026-11-30 생성 틀 PR 1·2·6·9) · F16 사건 런타임(여러 비트 사건) · 짧은 결말(조기 종료 예외 길) · 원고 검토 관문 · 2026-11-30 설계 PR 0(공유 모델 맥락, 「계획」 줄은 아직 구현 전) · 2026-11-30 생성 틀 PR 7(사이트의 카드·카드 op, 배포 전). 이 장은 PR이 대사·점수·표·검사를 바꿀 때마다 같은 PR에서 고친다([진행 방식](../../process/DESIGN_REVIEW_PROCESS.md) 1절).

## 대사 규칙

| 규칙 | 값 | 어디서 막나 | 근거 |
|---|---|---|---|
| 이야기는 한 갈래 | 사건당 대화 한 길. 말투만 바뀐다 | 표 구조(비트당 선택 0~1) | F16, F20 |
| 호감 선택의 선택지 | 정확히 3개 | 검사 F161, 뷰 `v_check_affection_choice_three` (기존 9건 예외) | 기획서 14쪽 |
| 점수 | −5 · 0 · +5 하나. 승인 점수는 언제나 규칙 점수 | 스키마 CHECK, ingest 점수 검사 | 기획서 14쪽, R4 |
| 반응 한 줄의 감정 | 감정 꼬리표 하나(7개 중). 그 점수에서 허용된 꼬리표만 | `emotion.allowed_deltas`, ingest 꼬리표 검사 | F15, F17 |
| 흐름 | 다음 비트 · 사건 끝 · +5면 다음 비트 | `choice_option.flow` CHECK, F164(+5면 다음 비트는 초점 히로인 하나) | F16 |
| 호감 단계별 대사 | 단계 비트(공통 사건마다 하나)만 0·20·40·60·80으로 나눈다 | 반응 칸 키에 단계 포함 | J4 |
| 말투 | 해요체·반말 두 단계뿐. 변형은 말만 바뀌고 점수·꼬리표·흐름은 그대로 | `line_variant` CHECK, L001~L003 | F20, F22 |
| 말투 검사 | 히로인 대사는 배역 MBTI 말투 프로필로 검사한다(멤버 설정·기존 대사는 근거 아님). 실패 줄은 콘텐츠로 못 올린다. 대사·프로필·검사기를 바꾸면 보고를 다시 쓴다. 문턱은 「넘으면」 | `python3 -m db.tools.voice scene-report --check`, ingest 말투 단계(기본 검사기), `test_voice_check` | F14, F11, README 12절 |
| 닿는 말투 수준마다 변형 | 같은 줄이 해요체·반말 수준 둘 다에서 보이면 두 변형이 있어야 한다(관계·달·호감 단계로 계산). 없으면 도구 실패가 아니라 「콘텐츠 할 일: 판 필요」 | `VARIANT_MISSING`(보고는 할 일로 분리, `--check`는 막지 않음) | F20, F22, F43 |
| 단계 근거 | 닿는 호감 단계는 계산기 단계 범위(`ranges.rows()`, 실행 안에서 계산, `build/` 파일에 기대지 않음)에서 얻는다. 범위 줄이 없는 장면만 달별 표로 보고 결과에 「어림」. 검사 통과를 위해 히로인별 숫자를 두지 않는다 | `scene_report.load_stage_ranges`, `stageSource`, `stageRangesInputHash` | F43 |
| 화면별 말투 | 줄임말 같은 예외는 문자·단체방 화면(장면 `dialogueChannel = message`)에서 그 유형이 허용할 때만. 말에서는 실패 | 프로필 `forbiddenExceptions`, 검사 S001 | F40 |
| 말투 수준 값 한 곳 | 게임의 `speechTiers`는 말투 프로필 + 시드 `cast.relation`에서 내보내기가 만든다(`voice/tiers.py`). 검사기 `tier_for`와 같은 값. 히로인별 숫자를 게임 쪽에 따로 두지 않는다. 관계가 비면 동기 기본값 | `test_format5_export` 말투 수준 같음 | F20, F43, 제작 5단계 |
| 첫 만남까지 해요체 | 히로인의 `introduced`를 켜는 사건이 끝날 때까지는 해요체만. 그 뒤 관계 규칙 | 프로필 `speechTiers.firstMeeting`, 보고 `first_meetings` | F39 |
| 이름 | 대사에 이름을 글자로 쓰지 않고 `{cast:cast.01\|은}` 토큰. 홀로 쓴 「야」는 부름, 서술은 「이야」로 쓴다 | T001~T003 | C2 |
| 기억 | 선택지 하나가 읽는 기억 ≤2, 사건이 켜는 기억 ≤3 | F162·F163 | F16 |
| 함정 | 유형 × 상황 태그 × 하는 일의 미리 정한 값(에이전트 의견 아님). 등장 히로인마다 +5 선택지가 하나 이상(이길 길) | F169~F172 | F23 |
| 점수 대상 | 한 사건의 효과 대상은 사건 주인 + 등장한 히로인(`event_cast_binding` active)뿐. 무대에 없는 히로인의 호감은 바꾸지 못한다 | `p2_core.compile_catalog` `Cross-cast authored binding` | PR 8, Founder 승인 2026-11-25 |
| 점수 규칙은 한 곳 | 선택 하나의 점수(극·관계 품질·함정·기억·편들기·달래기·감정 이동·꼬리표)는 `db/tools/eventsys/rules.py`만 계산한다. 규칙 값은 시드에서 읽는다. 사건 끝(결론·이탈·점검)은 런타임 `p2_core`와 같은 결과 | `test_eventsys_rules`, `test_eventsys_parity` | formulas 5절, 계산기 |
| 80점 예산 | 사건·비트·문턱을 바꾸면 `python3 -m db.tools.eventsys budget`을 다시 돌려 R1~R13을 본다. 미정 값은 비관·낙관 두 번. 여러 명이 함께 80은 괜찮고, 동시에 100이면 실패(배드). 점검 탈락도 관계가 끝나는 길 | `budget.py` | formulas 4절, F26, F27 |
| 호감 속도 | 게임에 천장 없음. 점수 초점 규칙(`rules.plan`: 비트 `scoreFocus`·사건 `pacing.mainChances`)과 사다리 층 날짜(계산기 자료 → 점수표 → 시드)로 속도를 정한다. 새얀 활동 해금일은 시드 `event.not_before`(원고 대조 시험은 `paths.RELEASE_F83`만 허용). 바꾸면 `budget`의 R3(시작 0·10에서 창 = 만난 날 + 6개월, 늦어도 9/20 전 80 없음. 20~40은 INFO)·R9(히로인마다 10/25까지 80)·R10(점수 기회 간격: 7일 묶음, 63일 넘는 빈 구간 없음, 간격 3가지 이상, 앞쪽 60% 이하)과 새얀 증인 생성기(`MBTI_BUDGET_calc.py`)를 다시 돌린다. **비트 전체를 막아 속도를 맞추지 않는다. 자리 목록(`capSlots`)을 데이터에 쓰지 않는다**: 누가 +를 받는지는 `rules.plan` 하나, 템플릿은 정책(`scoreFocus`, `pacing.mainChances`)만. R11(보이는 비트마다 누군가 +, 두 배정 × 모든 등장 결과)·R12(보이는 결정 비트 2개 이상, 새얀만 등장하면 1개 이상)가 통과해야 한다 | `budget`, `test_eventsys_budget`, `test_eventsys_window` | F83, F93~F101, F102~F105, Founder 플레이 점검 2026-11-27 |
| 장면 등장 역할 | 장면 `present`의 모든 역할은 화면에 선다: 슬롯 캐스트, 또는 앞 선택으로 풀리는 역할(`@focus` → `activeCastByChoice`). 못 풀면 `yeardb export`·`check` 실패. 일부러 미루면 `pending_rule_exceptions.json` `present_roles_unresolved`에 이유와 함께 | `check_present_roles`, `test_present_roles` | Founder 플레이 점검 2026-11-27 |
| 단계 범위 | 사건·비트·문턱·달력·배역 관계·말투 프로필을 바꾸면 `python3 -m db.tools.eventsys ranges`로 다시 만든다. `ranges --check`가 CSV(와 `build/`의 jsonl)가 최신인지 본다. 말투 검사·대사 생성의 호감 단계는 이 파일에서만(달별 어림표 금지). 관계가 비면 말투 수준은 둘 다 | `ranges --check`, `test_eventsys_ranges` | formulas 5.2½, F43 |
| 장면에 맞는 대사 | 비트마다 시각·계절·날씨·장소·상황이 있고, 대사는 그것과 어긋나지 않는다. 등장하지 않은 자리는 말하지 않는다. 자리 역할은 동작일 뿐 성격 근거가 아니다(성격·말투는 유형 문서만). 기억·결론·점수를 사실처럼 말하지 않는다 | `python3 -m db.tools.eventsys scenes`(S001~S009), 장면 맥락 쓰기 규칙 R1~R6 | F14, F16, F28 |
| 장면은 흐름에서 | 날씨·시간·등장·빈값은 비트 하나씩이 아니라 앞 사건(같은 날 본편, 앞 공통 사건의 기억·결론, 등장 표)에서 정한다. 사건마다 `flowBasis` | 문서 검토 | F28 |
| 게임 화면 = 장면 데이터 | 게임 사건의 `sceneInfo`(날씨·시각·장소)와 배경은 `scenes.json` 장면과 같아야 한다. 배경 게임 사본은 등록표 해시와 같고 `year.json` `scenes`가 그 사본을 가리킨다. 정보 띠·배경을 화면 코드에 글자로 박지 않는다 | `scenes` 검사 S010·S011 | Founder 2026-11-26, F30 |
| 사건 하나 = 도입 → 비트 → 마무리 | 프로토타입 공통 사건은 게임 사건 하나(`p3.common.m03` 등)이고 장면은 그 비트다(비트 ID = 옛 장면 사건 ID, 선택·대사 ID 그대로). 고칠 때는 `lines/*.json`·`scenes.json`을 고치고 `python3 -m db.tools.eventsys seed-scenes`로 시드를 다시 만든다(손으로 시드 행 고치지 않음). 다녀간 달력 날을 지우거나 기존 날짜 앞에 끼우지 않는다(세이브 위치) | `seed-scenes`, `save_compat.py check`, `test_scene_fill_flow` | F16 런타임 2026-11-27 |
| 이름표 색 | 말하는 사람마다 다른 색, 흰 글자 대비 ≥ 3, 쌍 거리 ≥ 18. 색은 시드 `name_color`에만 | `tests/phase8/test_name_colors.py` | Founder 2026-11-26 |
| 함정 수 | 함정 비트는 `trapSlots`에 적은 자리만 센다(비트당 1, 사건·히로인당 1, 10월 전 히로인당 2) | `model.validate`, `simulate`(같은 규칙) | 04 T2, F23 |
| 등장한 사람만 | 공통 사건에 등장하지 않은 히로인(하한 미만·탈락·이탈·짝 규칙)은 대사·점수·결론 줄·그 사람을 고르는 선택지가 나오지 않는다(시드 조건 `present`). 선택마다 조건 없는 선택지가 하나 이상 | `seed-scenes` 보고(가린 효과·줄·선택지 수), `p2_core` 「unconditional fallback」 | prototype.md 4.3, F16 런타임 |
| 점수 표는 계산기에서 | `docs/design/scene-fill/lines/score-table.json`은 손으로 고치지 않는다. 계산기 자료(극·작가 값·함정·점수 초점 정책 `scoreFocus`·`pacing.mainChances`)를 고치고 `python3 -m db.tools.eventsys score-table`, `--check`가 최신인지 본다. 새얀 +5 기회는 한 해 8개: 3월 3 · 5월 1 · 7월 2 · 10월 2(EV16 안 A). 자리 목록을 손으로 적지 않는다 | `score-table --check` | F102, F106 |
| 생성 대사·장면 | 모델이 만든 대사·장면은 대기열(`agent.db`)을 거쳐 사람이 승인한 것만 간다. 공통 사건 대사는 승인 원본 `docs/design/scene-fill/lines/agent-approved.jsonl`(손으로 고치지 않음, agentq만 씀) → `seed-scenes`. 점수는 언제나 규칙 값(lines-only). 패킷은 장면·점수 표·유형 문서 요약·말투 프로필·단계 범위에서만. 생성 대사는 `{cast:…}` 토큰만(F021). 모델 binding은 등록부 그대로(바꾸면 해시가 바뀜). 승인 뒤 `review verify`가 OK여야 한다 | `agentq generate`·ingest F001~F021, `review verify`, `approval_job`(DB-06), `test_generation_pipeline` | Founder 2026-11-27 |
| 조기 종료 예외 길 | 루트 히로인이 모두 이탈·탈락하면 그 자리에서 마친다(10월 경계보다 먼저). 남은 히로인 중 만남 ∧ 이탈·탈락 아님 ∧ 호감 ≥ 80이면 짧은 결말(같으면 엔딩 표 순서), 없으면 공통 조기 종료. 후보는 엔딩 행(kind `quick`)에서만 읽는다(코드에 캐스트 ID 없음). 짧은 결말 원고는 `quick-endings.json`만 고치고 `seed-quick-endings`로 시드를 만든다. 루트가 생긴 히로인의 짧은 결말은 내보내기가 막는다. 이탈·점검·사건 배분을 바꾸면 `budget` R13과 그 INFO(「모두 떠남」 날짜·갈래 수)를 다시 본다 | `budget` R13, `test_eventsys_quick_ending`, `test_quick_ending`, `voice quick-report --check` | Founder 2026-11-27, RC12 |
| 건너뛰는 비트 뒤 대사 | 건너뛸 수 있는 비트(`showWhen`) 뒤의 대사·마무리는 앞 비트를 보았다고 전제하지 않는다. 해금일이 바뀐 활동은 열리는 날~1/17 어느 때나 맞는 계절로 쓴다 | 원고 검토, Ren'Py 걷기 | 프로토타입 마무리 |
| 사건 구조 변경과 세이브 | 사건을 합치거나 나누면 이전 줄을 더한다. 합치기는 `eventMerge`(고르기 전 사건 처음부터, 고른 뒤 안전한 세이브, 지난 판정은 다시 안 함) | `save_compat.py check`, `test_event_merge` | 세이브 계약 21절, RC2 |
| 생성 대사가 원고에 들어가는 길 | 자동 검토(모델 판정 + 말투 fail 아님 + 꼬리표 ok) → 사람 결정(CLI·협업) → `gate promote` job. 자동 fail은 `--over-auto`와 메모 없이 못 올림 | `gate.py` G040~G045 | Founder 2026-11-27 |
| −5 반응은 두 검토 경로 | 규칙 점수 −5인 후보는 Grok 경로와 Claude 경로가 모두 통과해야 자동 통과. 한 경로만 있으면 `needs_second_review`(통과 결정 G036, 승격 G046, `--over-auto` 예외). 상태는 `gate.review_state` 한 곳에서 계산해 list·export·decide·promote·review verify가 같이 읽는다. 빠진 경로는 `gate review --needs-second`(+ `--route`) | `test_review_gate`(TwoRouteReview), `review verify`(`promoted_auto_not_pass`) | F127 |
| 관계와 기본 판 | 배역마다 관계·첫 만남·달마다 기본 판은 `db/voice/relations.json` 한 곳. 패킷 `speechTiers` 첫째 = 기본 판 | `voice relations --check`, P022 | EV38, F35·F39·F41·F42·F43·F72 |
| 관계 이름 (표 구현됨, `relationRead` 생성 PR 4 · 관문이 읽음 PR 5) | 단계 0·20·40·60·80 = 처음 보는 사이 · 얼굴과 이름을 아는 사이 · 편한 친구 · 호감 있는 친구 · 썸. 모든 히로인 같은 5행, 관계 종류별 문장 없음. 첫 만남 전은 점수와 상관없이 「처음 보는 사이」. 관계 이름은 말투 수준을 정하지 않는다. 이름의 정본은 시드 `stage_meaning.relation_ko` 하나(마이그레이션 015, 시드 판 16). `stages.csv` 열은 시드에서 다시 만들고 손으로 고치지 않는다. 선배·조교 고려는 그 히로인의 호출이 `relationRead` 한 줄로 생성(고정 문장 없음), 실행과 함께 저장, 사이트·검토·읽기가 봄 | `relations.spec` 한 곳(`relationStages`·`currentRelation`), `voice relations --check`(빈 행·CSV 어긋남), 시드 CHECK(빈 이름), `test_relation_table`, 말투 보고 회귀, `relationRead` 결정적 검사(PR 4) | F134, F151, EV37 |
| 카드는 점수도 감정도 정하지 않는다 (구현됨, PR 2 검사 · PR 3 카드 단계 · option_card.v2 F173) | 사건 카드·선택지 카드는 `ruleDelta`·`closedByFocus`·`reachableGiven`과 그 선택지가 켜는 감정 `emotion`·`reachableEmotions`(7감정 또는 `none`, `rules.score`의 꼬리표)를 읽기만 하고(계산기 `reach.option_facts`에서 복사) 이유를 설명한다. 편함/부담 방향이 규칙 점수와 어긋나면(comfortable +5 · neutral 0 · burden −5, 초점이 닫은 칸은 neutral) 그 카드는 승인되지 않고 사람이 새 판을 낸다. `fit`이 ok가 아닌 선택지(엉킴)는 이유가 있어야 하고 카드는 보류 `hold`로 승인될 수 있지만 그 선택지의 줄 생성은 멈춘다. 카드 문장은 유형 글자·점수 말을 쓰지 않는다 | 카드 검사 C005·C006·C007·C008·C012(`yeardb/cards.py`, `agentq/cards.py`), 승인 거절 K005, 줄 그래프 `--cards`의 `GraphHold`와 보류 선택지 빼기(`graphnodes.card_gate`), `test_card_stage` | F135 |
| 카드가 있는 곳 (구현됨, PR 2) | 초안 agent DB `card_candidate`, 승인본 **시드 표 `event_card`·`option_card`**(마이그레이션 016, 시드 판 17, 시드가 하나의 정본, 구조 표, 내보내지 않음, `impact` production-only). 쓰기는 `card promote` job 하나(사본 검사 → 백업 → 교체 → 대기열 커밋, 저장소 시드는 권한 스위치). 선택지 카드는 사건 카드 해시에 묶이고, 사건 카드가 바뀌면 옛 선택지 카드는 `stale`·시드에서 빠짐. `extra_json`·원고 lines 파일·`year.json`·카드 파일에 넣지 않는다. 시드 카드 행을 손으로 고치지 않는다 | `yeardb check`(시드 카드 다시 검사·바이트 같음), `migrate --check`, `agentq.py card check [--seed]`, `test_generation_frame_storage`(카드가 차도 내보내기·세이브 지문 같음) | F142, F152 |
| 사이트의 카드 (구현됨, PR 7 · 배포 전) | 협업 사이트는 장마다 사건 카드, 선택 비트마다 선택지 카드를 대사 옆에 보인다(`collab card-export` → `site --card-queue`). 규칙 값(`ruleDelta`·`closedByFocus`·`reachableGiven`)·해시·출처·차례 ID는 사이트에 나오지 않는다. 규칙이 켜는 감정(F173)은 한국어 이름으로만 보이고 고치지 못한다(옛 v1 초안의 느낌도 보이기만). 사람은 모델이 쓴 칸만 고치고(`card.set`) 승인·거절한다(`card.decision`). 카드 변경은 따로 한 묶음, 카드 해시가 바뀌었거나 이미 결정된 카드는 거절(`CARD_STALE`). `pull --accept-cards`만 대기열에 쓰고(고친 카드마다 새 판 하나), 시드는 `card promote` job만. 카드 글은 원고 파일에 들어가지 않는다. 원고의 차례 ID(`turn`)는 고칠 줄로 보이지 않고, 승격된 변형 줄은 잠긴다 | `collab guard`(카드 칸 허용 목록·값 모양), `card_ops.validate_op`·`EDITABLE`·`read_only_reason`, `test_collab_cards` | F143, F152, F173 |
| 물려받는 맥락 (결정적 부분 구현됨, 카드 글 계획) | 사건 카드 `carryIn` = 앞 사건이 끝난 모습 + 히로인별 닿는 지난 결론·끝 감정·꺼낼 수 있는 기억·관계 범위. 결정적 칸은 `agentq cards.deterministic` 하나가 만든다(계산기 `ranges` 입구 행 `carry_in`, 앞 사건 끝 장면, 관계 이름; 첫 만남 사건은 모든 비트 「처음 보는 사이」). 상태·바람은 `carryIn` + 상황에서, 닿는 값 모두에 맞게. 진행은 비트마다 다음 비트에 넘기는 것. 「ENFP라서」 금지는 카드 문장에만, 성격은 성격 블록으로 | 카드 검사 C012(계산기와 다르면 실패)·C008(PR 2), 카드 단계(PR 3) | F158 |
| 비트 안 히로인 말 (발화 계획 PR 3, 히로인 줄·순서 PR 4) | 사건 1회는 서술·선택지 글·발화 계획(요지)만, 히로인의 본문 줄(`beat_line`)·도입·반응·결론은 그 히로인의 호출. 한 사건 안은 `@main` → `@a` → `@b` → 등장 순위로 차례로, 뒤 히로인은 앞 히로인의 줄을 대본으로. 선택지 카드 `leadIn` = 발화 계획 | 그래프 시험(PR 4), 카드 검사 | F155, F159 |
| 생성 단위와 맥락 (생성 구현됨 PR 4, 관문 구현됨 PR 5) | 한 호출 = 히로인 하나 × 사건 전체, 히로인 섞지 않음, 칸마다 저장. 입력은 상황(카드·대본·관계)과 성격(페르소나 요약·말투) 둘, 반응 형태는 계약 칸(지침 문장 아님). 검토·읽기는 생성과 같은 `contextHash`(블록 1~5 + 생성 프롬프트): 관문이 지금 다시 만들어 후보의 `candidate.context_hash`와 비교하고, 다르면 그 히로인 × 사건을 부르지 않는다. 대본 `scriptHash`가 바뀌면(앞 히로인 줄의 고침) 부르되 표시만(대기열 항목 `currentScriptHash`). v10 줄의 검토는 `manuscript_gate.v4`(히로인 × 사건 1회), 읽기는 `editor_reading.v8`(히로인 × 사건 1회, F174; 한 줄 다시 읽기만 후보마다), 다른 줄은 v3·v7 그대로. 줄 맥락 길의 모델 호출은 어느 것도 후보마다 부르지 않는다 | `GATE_HOLD`·`READ_HOLD … CONTEXT_MISMATCH`(`gatectx.groups`), 행의 `context_hash`·`script_hash`, `test_gate_context`, `graph_step` | F135, F136, F141, F159 |
| 한마디 (구현됨 PR 8, 시드 쓰기 계획) | 한 호출 = 한 히로인의 한마디 전부(감정 × 단계 · 기억 · 단계 한마디), 블록 1~3은 줄 맥락과 같은 글, 사건 · 대본 없음. 한마디는 여러 사건에서 다시 나오므로 기억 칸이 아니면 특정 사건의 장소 · 물건 · 지난 일, 다른 인물 이름, 점수를 말하지 않는다(말투 설계 3.5 · 3.6). 한 문장, 25자 경고 · 35자 실패. 후보는 줄 맥락 줄과 같은 말투 검사 · 검토 v4 · 읽기 v8을 지나고 같은 `contextHash`를 쓴다. 시드 한마디 표에는 아직 쓰지 않는다 | `asidegen.validate_reply`(F005~F020), 말투 검사기 `lineKind` aside, `CONTEXT_MISMATCH`, `test_aside` | F144, F155 |
| 변형 키 (agent DB까지 구현됨, 시드·런타임 계획) | 칸 = (단위 종류, 사건, 비트, 자리, 배역) + `축=값\|축=값`(`stage` → `given`), 기본 `''`, 말투 판은 키 밖. 키에는 그 칸이 선언한 축만. agent DB 판 4: `candidate.variant_key`·`slot_id`, `stage`는 키의 거울(CHECK), 승인 하나는 칸(변형 키 포함)마다. 런타임은 모든 축이 맞는 것 중 가장 구체적 → 기본 줄. 변형은 같은 노드 안의 글(T). 축별 칸 수는 `eventsys count`가 낸다 | `agentq/variants.py`(순서·값 거절), agent DB CHECK, 빌드 검사·`FIELD_CLASSES`(PR 6) | F140, F157 |
| 말하는 사람 (계획) | 비트에 선 히로인 모두의 줄을 만들고, 선택지마다 히로인 한 명당 반응 줄 하나. 말로 반응할 2명은 런타임 EV35 | `scene_seed`(PR 6), `p2_core._choose_speakers` | F137, EV35 |
| 감정 이동 (계획) | 지금 게임은 감정 이동을 하지 않는다(계산기만). 켠다(F149): 시드가 `rules.score`로 결과를 내보내고 런타임은 찾기만 한다. 실제 준 점수가 기본과 다른 칸은 `given` 변형 줄 | `test_eventsys_parity`(PR 6) | F138, F149, F150 |
| 비트 안 히로인 말 (계획) | 사건 1회는 서술·선택지 글·발화 계획(요지)만, 히로인의 본문 줄(`beat_line`)·도입·반응·결론은 그 히로인의 호출. 한 사건 안은 `@main` → `@a` → `@b` → 등장 순위로 차례로, 뒤 히로인은 앞 히로인의 줄을 대본으로. 선택지 카드 `leadIn` = 발화 계획 | 그래프 시험(PR 4), 카드 검사 | F155, F159 |
| 생성 단위와 맥락 (계획) | 한 호출 = 히로인 하나 × 사건 전체, 히로인 섞지 않음, 칸마다 저장. 입력은 상황(카드·대본·관계)과 성격(페르소나 요약·말투) 둘, 반응 형태는 계약 칸(지침 문장 아님). 검토·읽기는 생성과 같은 `contextHash`(블록 1~5). 대본 `scriptHash`가 바뀌면 표시만 | `CONTEXT_MISMATCH`(PR 5), `graph_step` | F135, F136, F141, F159 |
| 변형 키 (구현됨: agent DB PR 2, 원고·시드·내보내기·런타임 PR 6) | 칸 = (단위 종류, 사건, 비트, 자리, 배역) + `축=값\|축=값`(`stage` → `given`), 기본 `''`, 말투 판은 키 밖. 키에는 그 칸이 선언한 축만: `stage`는 단계 비트에서만·그 히로인의 첫 만남 사건 제외(F151), `given`은 들고 올 수 있는 감정이 실제로 만드는 값만. 원고 반응 항목 `variants: [{key, text, generated?}]` → 시드 키 줄 `event_line.variant_key`(`stage` 거울 CHECK) → 기본 반응 줄의 `variants`(T)로 접혀 내보냄(노드 ID 그대로) → 런타임 `variant_for`(단계 = 선택 직전 호감, `given` = 실제 준 점수; 모든 축이 맞는 것 중 가장 구체적 → 기본 줄 → 말투 판). 승격된 변형은 자기 `generated`로 잠김. 축별 칸 수는 `eventsys count` | `agentq/variants.py`, `seed-scenes` 거절, `yeardb` F168(단계 20 간격)·F169(기본 줄 있음), 런타임 `compile_catalog`(키·중복), `FIELD_CLASSES` T | F140, F151, F157 |
| 말하는 사람 (구현됨, PR 6) | 선택지마다 히로인 한 명당 반응 줄 하나(세 번째 히로인 거절은 없앰). 반응 줄은 `event_line.reaction_cast_id` → `reactionOf`. 말로 반응할 사람은 `rules.reactionSpeakers`(2, 표 `rule_reaction_speaker`)명: 실제 준 점수 크기 → 등장 순위. **PR 6 전에는 내보낸 게임에 `reactionOf`·`reactionSpeakers`가 없어 EV35가 꺼져 있었다.** 기억 줄은 반응 줄이 아니다(조건 줄 그대로) | `seed-scenes`, 고유 색인 `event_line_reaction`, `p2_core` 「One reaction line per option and heroine」, `_choose_speakers` | F137, EV35 |
| 감정 이동 (구현됨, PR 6) | 계산기와 게임이 같다(F149). 시드가 선택지마다 `extra_json.emotionShift` = 히로인마다 `rules.score` 행(들어온 감정 × 기본 점수 → 실제 준 점수·나가는 감정, 호감에 기대면 `minAffection`), 게임은 찾기만 하고 `track[cid].emotion`·`reaction.given`을 남김(세이브 판 7). `rules` 아래에 두지 않는다(규칙 지문). 실제 준 점수가 기본과 다른 칸은 `given` 변형 줄 | `test_variant_lines.test_table_is_the_rule`(모든 경우 = `rules.score`), `test_generation_frame_game`(시드 표 = 점수표 행), 계산기 R1~R13 그대로 | F138, F149, F150 |

## 데이터 안전

| 확인 | 경계 | 근거 |
|---|---|---|
| 협업 도구 저장은 검사 통과 후에만 게임 콘텐츠 파일(`yeardb.py export` 결과)을 바꾼다 | `collab apply-changeset`: 모양 검사 → 배열 순서대로 적용 → check → sync, 어디서든 실패하면 건드린 트리 전부 이전 바이트로 | 협업 도구 4절 |
| 공개 협업 사이트는 코드·시드·말투 규칙·점수를 담지 않는다 | `collab site` 마지막 `collab guard --dir`; 금지 파일·자료 키·서비스 역할 JWT에서 실패. 노드 그래프 `nodeMap`은 제목·종류·부모·연결만(노드 `data`·효과·활동 횟수는 허용 밖 키로 실패) | 협업 사이트 v2 「공개 범위」 |
| 배포하는 사이트는 공개 Supabase 설정이 비어 있으면 만들지 않는다 | `collab site`가 주소·anon 키가 비면 `SITE_CONFIG_EMPTY`로 출력 폴더를 건드리기 전에 멈춘다(미리보기만 `--allow-empty-config`). `deploy.sh`는 배포 뒤 라이브 `config.js`를 `collab config-check`로 확인하고 실패하면 되돌린다. 값은 어디에도 출력하지 않는다 | `test_collab_pull`(SiteConfigGuardTest) | 빈 설정 배포 사고(2026-11-28) |
| 익명 사용자는 새 변경 삽입과 조회만 가능하다 | Supabase RLS: anon INSERT `status=new`, SELECT만; UPDATE/DELETE 정책 없음. 실제 배포 후 권한 확인 필요 | 협업 변경함 위키 |
| 개발자 가져오기는 성공한 배치만 전달 처리한다 | `collab pull`의 `apply-changeset` 성공 뒤 PATCH, 실패는 new 유지 | 협업 사이트 v2 「개발자 가져오기」 |
| `art.json`·`audio.json`은 각각 그림·소리 파트 파일 | 변경 묶음 `part`의 연산 제한, `collab check --guard`의 파트 경로 검사 | 협업 도구 2절 |
| 작가가 끈 말투 규칙(`voiceOff` = 작가 예외)은 말투 보고에 보인다 | `voice scene-report`의 「작가 예외」 열·표, 대사 줄에서만 허용(`LINE_SHAPE`), 끌 수 없는 코드 거절(`VOICE_OFF`) | 협업 도구 6절 |
| 협업 도구로 올린 그림·영상·소리는 권리 `unknown`·`private_only`만 | 저장 함수 `BAD_CHANGESET`, `apply-changeset` `RIGHTS`, 출시 채널 A003 | 협업 도구 8절 |

- 게임 콘텐츠 파일은 `python3 db/tools/yeardb.py export` 하나로만 만든다(손으로 `year.json`·`story.json`·`text.ko.json`을 고치지 않는다). 내보낸 파일 모두(`year.json`, actor JSON 4, `annual-bundle.json`, `story.json`, `text.ko.json`, 개발 `story.notes.json`)가 게임 파일과 바이트까지 같아야 한다(`yeardb.py check`). 다르면 그 PR은 화면이나 세이브를 바꾼다는 뜻이니 「알아야 할 것」에 적는다.
- 게임 본편은 판 5(`story.json` + `text.ko.json`)를 읽는다. 사건에 새 칸을 더하면 `save_contract.FIELD_CLASSES`에 분류하고, 칸 안에 화면 글이 있으면 글 표 열쇠로 옮긴다(`format5_event`). 같은 결과 시험(`tests/phase9/test_format5.py`)이 두 카탈로그의 사건 칸을 모두 비교한다.
- 세이브 영향은 구조가 바뀔 때만 생긴다. 이름·그림·문장만 바뀌면 없음([변경 관리](../../plans/2026-11-25-change-management.md) 2절).
- 배역(히로인)이 늘면 구조 지문이 바뀐다. `save_compat.py snapshot` 뒤 `save_migrations.json`에 `castChanges add` 한 줄을 넣어야 출시 관문이 통과한다. 옛 세이브의 새 히로인 호감은 그 세이브의 시작 프로필 값(PR 8 루아).
- 표 모양은 마이그레이션으로만 바꾼다. 시드 파일을 손으로 고쳐 모양을 바꾸지 않는다.
- 출시 채널은 권리 미확인 자산을 막는다(A003).
- 배경 26장(장면 채우기)은 「Founder-commissioned generation, release clearance not yet confirmed」. 원본은 git 밖, 등록표 sha256으로 고정. 제3자 참고 그림(기획서 속 VN 배경·11쪽 기숙사 사진)을 스타일 입력으로 썼다. 출시 전 권리 판단 필요.
- 에이전트 반응은 사람이 하나씩 승인한 것만 시드로 간다. 원고에는 자동 검토 + 사람 결정(통과·고쳐서 통과)을 거친 것만 `gate promote`가 올린다.
- 원고의 생성 줄(`generated`)은 `gate promote`/`gate revert`만 쓴다. 협업 반영은 바꾸지 못한다(`PROMOTED_LINE`). 한 칸은 승인 원본이나 원고 중 하나에만(`slot_twice`).
- 공개 협업 사이트에서 온 검토 결정은 `collab pull --accept-reviews`(개발자 확인)와 시드 권한 없이는 반영되지 않는다. 로그인이 없어 누구나 결정을 보낼 수 있다.

## 비어 있거나 정해야 하는 것

- 시작 호감 궁합표 256칸(기획서 14쪽 색표) 미입력
- 주격·애칭 사람 확인 76줄([003_review.jsonl](../../../db/migrations/003_review.jsonl))
- 선택지 3개 예외 9건([pending_rule_exceptions.json](../../../db/pending_rule_exceptions.json))
- 사다리 층 행(`ladder_template`·`ladder_rung`)은 아직 비어 있다. 값은 F100으로 정해졌다(문턱 20/35/55, 비트 2/1/3, 가장 이른 날 4/19·6/21·9/20, 칸 사이 28일 이상). 사다리 사건을 만들 때 넣는다(최종 게임 범위). 배역 관계(EV38)는 시드 `cast.relation`에 있다(F72·F91)
- ~~판 5 내보내기(구조 파일 + 글 표)~~ → 제작 5단계에서 내보내기·게임 전환(2026-11-26). DB-02 끝남(#39). 남은 것: ~~시드 비트에서 바로 여러 비트 사건 내보내기(DB-01)~~ → 끝남(#47, F92, 판 14), 옛 생성기(`compile_year.py`·`build_annual_module.py` 독립 실행·`annual-bundle.json` 게임 사본) 지울지 커맨더 결정, 말투 변형 대사(`line_variant`)는 3행(생성 대사가 승인될 때마다 늘어남, #53)
- ~~형식 전환 마이그레이션 기준(DB-08)~~ → `OUTPUT_CHANGE` 표시(2026-11-27). 남은 일: ~~템플릿 사건 승인 시드 쓰기(DB-03), 승인 중단 복구(DB-06)~~ → 자동 생성 파이프라인(2026-11-27, 공통 사건 lines-only·job 되돌리기), 플레이 거울 표(DB-09), impact 분류(DB-10) — F145(2026-11-30)로 지금 닫는다(방법 F153, F78 대체). 비트별 대사 연결(DB-01)은 F16 여러 비트 런타임 세션 몫
- ~~EV10(너무 이른 80 기준 달) 미정~~ → 정해짐: 천장이 아니라 사건 배분으로 막는다(F83, F93~F101, #48). R3은 시작 0·10에서 만난 뒤 6개월(늦어도 9/20)로 판정하고 시작 20~40은 INFO
- EV16 = 안 A(3월 3·5월 1·7월 2·10월 2, Founder 승인 2026-11-27, F106). 새얀만 등장한 사건은 보이는 결정 비트 1개여도 됨(Founder 안 나)
- ~~건너뛰는 비트 뒤 대사의 앞 비트 전제~~ → 고침([#prototype-finish](../parts/prototype-finish.md): 5월 b4·b5·마무리, 7월 b4·b5·마무리, 10월 b4)
- 루아·나츠 짧은 결말 대사 54줄은 Claude 초안(파이프라인 PR이 다시 만듦). 루트 없는 히로인을 쫓는 플레이는 5/24 점검(새얀 20 미만 탈락)으로 한 해가 닫히는 경우가 많다(계산기 R13 INFO) — Founder 결정 대기(F113·F114, 새얀 이탈 막기 안)
- ~~5·7·10월 사건의 미정 값 6비트~~ → 장면 채우기에서 채움(F28, [README 3절](../../design/scene-fill/README.md)). Founder 검토 대기
- 7월 사건 이름 「방학 전」과 본편 7/19(이미 방학) 어긋남 — 장면은 계절학기 마지막 날로 둠
- ~~장면 맥락 v1을 에이전트 묶음(v3)에 넣기~~ → 패킷 v3(2026-11-27). 장면을 시드로 옮길 표(`beat_scene` 등)는 아직
- 생성 파이프라인 남은 것: 단계 비트 단계별 반응의 시드 칸(R012), 3월 b6 `textByFocus` 대사, 기억 선택지 규칙 점수(상태 생산자 없음). ~~승인 대사를 원고에 되쓸지~~ → 원고 검토 관문(2026-11-28, [#review-gate](../parts/review-gate.md)). 승인 원본에 남은 6줄(5월 b3 새얀·b1 루아)은 관문을 거쳐 승격할지 Founder 결정 대기
- 관계 원본 질문(F132, 열림): 나츠 5월 이후 기본 판 반말(원고 값, 결정 번호 없음), 나츠 호감 20 미만 해요체 판을 생성으로 채울지
- 350줄 자동 검토(#53)가 짚은 분위기 안 맞음 2줄(`m03.b6.choice.c.line.004` 새얀 tone, `m10.b5.line.004` 서술 flow)은 아직 원고 그대로다(F126, 콘텐츠 할 일). 공통 조기 종료 글의 「가을·시험」 말(F115)과 7월 b4가 루아에게 열리는 것(F116)도 콘텐츠 할 일
- ~~배경 게임 폴더 연결~~ → 26장 게임 사본, 장면 ID로 연결(PR #29). 투명 배경 초상(H8 흰 테두리)은 남음
- 장면 채우기 대사 350줄은 초안. 말투 검사 끝([보고](../../design/voice/reports/scene-fill-draft.md)): 히로인 193줄 중 진짜 말투 실패 0, 경고 7, 콘텐츠 할 일 20(5월 루아 반말 줄의 호감 20 단계 해요체 판, 단계 근거 「어림」, F43). 고쳐 쓰기 전
- ~~나츠 `cast.08`의 `introduced` 효과가 시드에 없음~~ → 3/29 `p3.common.m03.end` 완료 효과로 더함(2026-11-26 후속). 카사노바의 눈·점검·이탈이 나츠도 본다. 옛 세이브는 `flagBackfill`
- 말투 프로필 3유형은 Founder 채택(F40, 0.2.0). 공통·플레이어는 초안
- 배역 관계: 새얀 동기, 루아 선배(F41), 나츠 동기(F72·F91). 정본은 `db/voice/relations.json` 한 곳(#54)이고 시드 `cast.relation`은 거울이다. `year.json`·`story.json`의 `casts[].relation`·`speechTiers`로 나간다(F60). 닿는 호감 단계는 계산기 단계 범위(`ranges`, F43~F47)에서 읽는다
- 서술·나인기 말투 프로필 없음(검사 안 함)
- 단순화(장면 채우기 초안, #29): 감정 이동 없음, 단계별 반응 없음, 셋 동점이면 나츠 침묵. ~~5·7·10월 등장 고정(세 사람)~~ → F86·F87(#47)로 대체됨: 등장은 계산기 `open.presence` 규칙으로 사건 도입에서 한 번 정하고, 등장 안 한 히로인의 줄·점수·선택지는 시드 조건으로 가린다
- ~~달 단위 결론 규칙(경고·이탈)을 장면 사건 묶음에 붙이기~~ → 끝남(F85, #47: 결론·이탈 규칙을 모든 흐름 사건에 켬)
- 계산기: 단계 맞춤 뒤 칸 수(`count`). 엔딩(동시 100 = 실패, F26)은 계산하지 않고 참고 줄만
- ~~단계 범위: 시드 `stage_split` 0, `agentq` 시드 ID 열쇠~~ → 단계 비트 4개 `stage_split = 1`, `ranges --check`가 0이면 `E_STAGE_SPLIT`, `agentq`는 `game_event_id`·`game_beat_id`로 찾음(2026-11-26 후속). 나츠 관계(EV38) 넣으면 `ranges` 다시.
- 단계 비트 4개의 단계별 반응 판(EV30·EV31)을 아직 안 씀 → 내보내기 `WARN F168` 4줄(콘텐츠 할 일). 대사 생성 단계에서 씀
- 공유 모델 맥락 설계(2026-11-30, [#model-context](../parts/model-context.md), F134~F157): 단계 비트는 승격·시드(R012)·내보내기·런타임·세이브 분류·사이트에서 막혀 있고 PR 6이 푼다(사건마다 여러 개 허용, F139). DB-09·DB-10은 지금 닫는다(F145, 방법 F153). F78(PR #46)은 대체됨. 범위 밖: 사람 확인 76줄, 선택지 3개 예외 9건, 시작 호감 256칸, 사다리 문턱 EV26. F149~F157은 Founder 확인(2026-11-30, 고침 포함), F158·F159 추가. 마이그레이션 계획 015(`stage_meaning.relation_ko`와 5행만)·016(카드 표)·017(`event_line.variant_key`). F151 두 번째 고침: 선배·조교 고려는 생성(`relationRead`)
- 생성 틀 PR 9(2026-11-30, [#frame-mirror](../parts/frame-mirror.md)): DB-09 닫음. 플레이 거울 16표·`v_casanova_eye` 은퇴(마이그레이션 018, 시드 판 19, 바이트 같음). 세이브 정의는 `save_contract.py`·`p2_core.validate_state` 한 곳
- 생성 틀 PR 10(2026-12-01, [#frame-emotion](../parts/frame-emotion.md), F175): 마이그레이션 019(시드 판 20) `emotion_override`. 묶은 검토의 감정 고침을 `rules.score`가 다른 태그보다 먼저 읽고, `emotionShift`로 게임에 간다. 빈 표라 지금 바이트는 같다. 확인할 것: 고침이 생기면 `seed-scenes`·`yeardb export`를 다시 돌려 게임 파일에 싣는다.
- 생성 틀 PR 11(2026-12-01, [#emotion-review](../parts/emotion-review.md), F175): 묶은 검토 `manuscript_gate.v5`가 칸마다 감정을 판정하고 고침을 바로 반영(시드 `emotion_override`, agent DB `emotion_correction`). 확인할 것: 고침 목록(`agentq emotion list`), `founder` 칸, 되돌린 고침. 저장소 시드에 쓰는 것은 시드 권한이 있을 때만.
- 생성 틀 PR 12(2026-12-01, [#one-review](../parts/one-review.md), F176): v10 줄 검토는 `manuscript_gate.v6` 한 번(판정 · 고친 줄 · 감정). 따로 읽기와 −5 두 번째 검토 없음. 확인할 것: 고친 줄의 `revision_check`(fail·rejected면 원래 줄), Founder 승인 전 원래 줄과 고친 줄을 함께 본다.
- 생성 틀 PR 6(2026-11-30, [#frame-game](../parts/frame-game.md)): 마이그레이션 017(시드 판 18), EV35를 실제 게임에서 켬(규칙 지문 변경 → 새얀 구조 `f1095099…`·`f24b964a…` → `e6b2f600…` 검토된 이전 줄 applyForward), 게임의 감정 이동(5월·7월 점수가 계산기와 같아짐), 변형 줄 고르기, 세이브 판 7, DB-10 `yeardb export-paths`(verify 단계). 남은 것: 사이트에서 `turn`·승격된 변형의 표시(PR 7), 기억 줄의 EV35, 표정 감정 꼬리표 내보내기(EV36)
- 생성 틀 PR 2(2026-11-30, [#frame-storage](../parts/frame-storage.md)): 마이그레이션 016(시드 판 17, 카드 표 둘, 내보내지 않음), agent DB 판 4(`candidate` 다시 만들기·`card_candidate`), 카드 검사·승격 job, 계산기 `carry_in`·축별 칸 수. 로컬 `build/eventsys/stage_ranges.jsonl`이 있으면 다시 만든다(입구 행에 `carry_in` 칸이 늘어 `ranges --check`가 낡았다고 봄). 모델 호출 없음
- ~~단계 범위 위 끝이 5월에 100~~ → EV10·EV16이 정해진 뒤(F83·F106) 5월 위 끝은 최대 90, 100은 7월부터([`stage_ranges_prototype.csv`](../../design/event-system/data/stage_ranges_prototype.csv))
- 협업 사이트 v2([설계](../../design/collab-tool/README.md)): 장별 정적 화면·Supabase 전송·로컬 가져오기·노출 가드 구현. Vercel 배포, DB 권한·실송신·브라우저 확인 대기. 줄별 효과음은 아직 없음
- 원고 검토 관문(#54) 병합 뒤 할 일(세 가지, 아직 안 함): ① `tools/collab-site`에서 `supabase db push`로 `20261128000000_review_decision.sql` 적용(해야 사이트의 결정 보내기가 된다) ② `gate review`로 승인 원본에 남은 6줄 검토(F129) ③ `bash tools/collab-site/deploy.sh`로 사이트 재배포(공개 Supabase 주소·anon 키가 환경 변수나 `.env.local`에 있어야 한다. 없으면 `SITE_CONFIG_EMPTY`로 멈춘다). 자동 검토 두 경로 합치기(F127)는 코드에 들어갔다(−5 반응 `needs_second_review`, `gate review --needs-second`)
- 사건 표·새 히로인 한 바퀴(2026-11-28, [#event-table-cycle](../parts/event-table-cycle.md)): 파이프라인이 다루는 사건은 `docs/design/scene-fill/event-table.json` 한 장이고 도구는 사건 ID를 갖지 않는다(기존 네 사건 출력은 바이트 그대로). 모아(`cast.16`) 첫 만남 사건 `ev.2024-04.m16.meet`(4/5)로 장면 생성 → 반응 생성 → 두 경로 검토 → 편집자 읽기 → 사람 결정 → 원고 → 게임을 한 번 돌렸다. 본문·선택지 글은 아직 모델이 쓰지 않는다(Claude 초안)
- **사이트 결정 보내기는 400**: Supabase 변경함 제약이 네 사건을 박아 두었다. 마이그레이션 `20261128010000_event_table_chapters.sql`을 더했고 적용은 커맨더 몫(`supabase db push`). 적용 뒤 사이트 결정 → `collab pull --accept-reviews` 한 바퀴를 다시 확인해야 한다
- 새 히로인 사건의 달력 날은 3/29 뒤여야 한다(개발 슬라이스가 달력 앞 세 날을 고정). 계산기 R1~R13은 루트 세 히로인만 보고, 히로인 사건은 `eventsys budget --heroines`가 따로 본다
- 저장 호환 검사(`save_compat.py check`)는 main에서 이미 실패한다(#59 13명 추가). 이 PR의 새 날·새 사건은 추가형이지만 인벤토리·검토한 이전 줄은 Founder 승인 뒤에 만든다
- 국소 수정 읽기(2026-11-28, [#local-edit-revisions](../parts/local-edit-revisions.md)): 읽기의 수정은 `db/tools/agentq/localedit.py` 한도(낱말 hunk ≤ 2, hunk ≤ 3, 한쪽 4어절, 남는 몫 0.45, 새 문장 없음, 끝 부호 같음, 어절 이동 없음)를 지나야 하고 모든 판에 같이 적용돼야 한다. 넘치면 초안을 두고 `revise_rejected_overedit`로 사이트에 간다. **구문 검사는 낱말 하나가 다른 행동의 낱말로 바뀌는 것을 못 본다.** 그래서 규칙을 모델 맥락 묶음의 한 글(`docs/design/model-context/editing-rules.md`, E1~E8)에 고정해 읽기·생성 패킷이 같은 글을 싣고, 읽기 답은 수정마다 `draftVerb`·`editedVerb`·`sameAction`을 진술한다(`false`와 글에 묶이지 않은 진술은 버림). **진술이 거짓인 `true`는 못 막는다** 한도는 Founder가 본 사례(받음 9, 막음 3)의 측정값에서 정했고 표본이 작다
- `gate_reading` 표 개정: `prompt_id`·`proposal_json` 열과 새 상태. 읽기 프롬프트 파일을 제자리에서 고치면 캐시가 낡는다(키는 `prompt_id`): 고치면 새 판으로 올린다(이번에 `editor_reading.v3`). 규칙 글(`editing-rules.md`)을 고치면 `modelctx build`로 색인을 다시 만들어야 하고(안 하면 `MODELCTX_DRIFT`로 멈춤) 읽기·생성 입력 해시가 바뀐다
- 승인 줄(검토 관문 이전 승인)을 사람이 거절하면 `gate decide ID reject`만으로는 시드에 그 줄이 남는다. `gate withdraw ID --write-manuscript`가 승인 원본 행을 빼고 시드를 다시 만든다
- 생성 프롬프트 `heroine_reaction.v6`(−5 서운함)와 생성 패킷의 `sceneContext.modelContext`(고치는 규칙 글)로 장면 생성 패킷 입력 해시가 전부 바뀌었다. 옛 녹음은 낡아 건너뛰므로 다시 녹음한 것만 재생된다
- 등록 명령·사전 점검(2026-11-28, [#register-verify](../parts/register-verify.md)): 새 히로인과 새 히로인 사건은 `python3 -m db.tools.register heroine|event`가 한 거래로 더한다(ID 전 등록부 대조 → 정본 쓰기 길 → 파생 파일 재생성 → 저장 호환 초안 → 사전 점검 → 바뀐 파일만 한꺼번에 쓰기, `--dry-run`은 diff만). 사건은 껍데기(장면·줄 없음)로 등록되고 다음 칸은 `scene-gen`이다. **시드·등록부·내용을 건드린 PR은 `python3 -m db.tools.verify`(또는 `scripts/premerge.sh`) 표를 붙인다**(21단계, 약 45초, Ren'Py 불필요)
- 저장 호환 승인 줄: `register`가 배역을 더하면 `save_compat.py draft`가 인벤토리와 `mapped` 이전 줄을 쓰고 `approvedBy`를 `NEEDS-APPROVAL-REFERENCE: …`로 둔다. 사람이 진짜 승인 근거로 바꾸기 전에는 `save_compat.py check`가 실패한다(= 병합 불가)
- 시험 기대값은 데이터에서 나온다: 사건·선택·달력 날·배역 개수는 사건 표·시드·짧은 결말 원본에서 구한다(`tests/phase3/derived.py`). 개수를 손으로 다시 박지 않는다. 옛 51사건·101선택·125조건 노드만 얼린 값이다
- 협업 사이트 장 규칙은 사건 표에서 나온다(`collab_chapters` 조회표, 마이그레이션 `20261128020000_collab_chapter_lookup.sql`). 새 사건은 마이그레이션이 아니라 `collab chapters sync --apply`(커맨더·Founder 몫)다. 배포된 쪽과의 차이는 `collab chapters check --remote`가 읽기만 해서 보고한다
- **적용 대기**: 마이그레이션 `20261128020000_collab_chapter_lookup.sql`은 아직 원격에 적용되지 않았다(이 저장소 도구는 원격에 쓰지 않는다). 적용 전에는 사이트가 옛 제약(`20261128010000`)으로 동작한다
- 등록된 껍데기 사건(`eventsys event-table`의 상태 `registered`)은 장면 초안이 없어 장면 도구·말투 보고·협업 사이트·`gate`에는 아직 보이지 않는다(`event_table.drafted_entries`). `linereview`는 이런 사건을 건너뛴다
- 등록은 관계 원본을 바꾸므로 모델 맥락 묶음 해시가 바뀌고(#63부터 생성 패킷에 들어간다) 그 해시로 녹음한 재생 시험이 낡아 건너뛴다. 증명 사건(`ev.2024-04.m13.meet`)이 모아 반응 재생(`test_heroine_reactions_replay_through_ingest`) 하나를 건너뜀으로 바꿨다. 다시 녹음하려면 모델 실행(`generate --record`)이 든다
- 줄 그래프(2026-11-29, [#line-graph](../parts/line-graph.md)): `python3.14 -m db.tools.agentq.graph run --event <사건 ID>`가 사건 하나의 모든 비트·선택지·히로인 반응을 한 번에 만든다. **생성은 히로인 × 비트마다 1회, 읽기는 후보마다 1회, 검토는 사건당 1회, −5가 있을 때만 Claude 1회**(호출 수는 오늘의 흐름과 같고 노드별로 기록된다). 처음 판은 사건 한 번 생성·읽기였는데 줄이 덜 자연스러워 되돌렸다(코드는 `batch.py`·`readbatch.py`로 남음). 기존 검사는 한 번도 다시 쓰지 않았다(`validate_parsed`·`insert_reactions`·`review_state`·승격 job). `graph_run`·`graph_step`에 남고 `review verify`가 읽는다
- **기본 길은 v5 때의 길이다: `heroine_reaction.v5` 그대로, 한 (히로인, 비트)마다 초안 하나, 읽기는 `editor_reading.v7`(= `editor_reading.v1`의 글, 후보마다, 판마다 고친 줄)이고 그 수정이 사이트의 제안 줄이다.** 초안 셋을 검토 점수로 고르는 것(`--drafts N`)은 선택이다. 편집 규칙 묶음은 읽지 않는다. v6·v3(규칙 블록·span 수정 검사)은 옛 읽기와 옛 생성용이다.
- **검토는 `manuscript_gate.v3`(점수 계급 +5·0·−5마다 다른 `tone` 기준 + 자연스러움 축)이고 걸러내기만 한다**: fail은 한 번 다시 쓰고, 점수가 3 이하(−5는 두 경로 중 낮은 쪽)이면 자동 상태가 `needs_human`(사이트 「사람 확인」)이다. 사람의 결정이 해소다. 초안 사이의 선택에는 쓰지 않는다(`--drafts N` 옵션만).
- **스테이지 분할 비트와 규칙 점수가 없는 선택지는 만들지 않는다**(승격할 자리·점수가 없다: DB-03 `linesonly` R012, 승인에는 규칙 점수가 필요). 7월 사건은 b5(스테이지 분할)와 b2 a(기억 선택지)가 빠져 33줄이다. 스테이지별 반응 칸(DB-03 이어서)은 본문 생성 PR의 선행 일이다
- 사이트·`gate export`는 읽기가 현재 읽기 프롬프트(`editor_reading.v7`)일 때만 보인다. 옛 읽기(v1~v6)는 남지만 다시 읽기 전에는 사이트로 가지 않는다
- 사이트 결정의 `decidedBy`는 검토자(변경함 `author`), 계정은 `pulledBy`다. 이전에 승격된 줄은 `decidedBy`가 OS 계정으로 남아 있다(고치지 않았다)
- 후보에 `unit_kind`가 있다. 다른 종류(서술·선택지 글·결론)는 `option_id`·`cast_id`를 풀어 주는 마이그레이션이 필요하다. 이번 PR은 자리만 더했다
- 그래프는 `python3.14`에서만 돈다(LangGraph가 그 해석기에만 설치됨). 나머지 `agentq` 도구와 시험은 어느 Python에서도 돈다. `db.tools.verify`의 `unit: line graph (python3.14)`는 그 해석기가 없으면 SKIP이다
- 새 대사 후보는 이미 승격된 줄과 같은 칸에 `pending`으로 들어온다. 사이트에서 통과시키면 기존 `gate promote`가 이전 줄을 교체하고(`replaced`에 남음) `gate revert`로 되돌릴 수 있다
- 2026-12-01 [#frame-wording](../parts/frame-wording.md) (F177 · F178): 카드 · 대사 · 검토의 낱말은 `word-choice` 하나를 따른다(명사는 사람들이 그 순간 부르는 이름, 흔한 외래어). 규칙을 고칠 때는 다시 쓰고 `modelctx build`. 감정은 서운함 · 설렘만 켜져 있다(`emotion.enabled`); 다른 감정을 다시 켜면 sync → 세이브 목록 → 카드 · 줄 다시.
