# DB 아키텍처

Status: 제작 DB 기준 · 시드 판 12 · 2026-11-25 · 범위 `db`(PR 5)
Owner: db-schema 세션. 정본은 [db/schema.sql](../db/schema.sql)(콘텐츠·플레이 쪽)과 [db/agent_schema.sql](../db/agent_schema.sql)(에이전트 대기열)이다. 이 문서는 그 둘을 읽기 쉽게 정리한 것이고, 어긋나면 SQL이 이긴다.

## 0 한눈에

시드(git의 표별 JSONL)가 정본이다. `content.db`는 시드에서 매번 다시 만들고, 게임은 SQLite를 열지 않는다. 게임 본편은 내보내기가 만든 판 5 `story.json`·`text.ko.json`과 actor JSON을 읽는다(2026-11-26). `year.json`은 같은 내보내기가 계속 만들고, 개발용 루아 슬라이스·모듈 검토와 판 5 변환의 재료로 쓴다. 이 Mac의 Ren'Py 8.5.3 Python에는 `sqlite3`가 없다.

```mermaid
flowchart LR
  seed["db/seed/*.jsonl<br/>시드(정본, git)"] -->|build| cdb["content.db<br/>FK·CHECK·검사"]
  mig["db/migrations<br/>001~013"] -->|시드 판 1→14| seed
  cdb -->|export| year["year.json<br/>actor JSON"]
  voice["db/voice/profiles<br/>말투 프로필"] -->|speechTiers| year
  year -->|같은 export 실행<br/>번들 → format5.py| f5["story.json · text.ko.json<br/>(개발만) story.notes.json"]
  cdb -->|export-csv| csv["설계 CSV<br/>(Founder용)"]
  f5 --> game["Ren'Py 게임(본편)"]
  year -.개발용 루아 슬라이스·모듈 검토.-> game
  agent["agent.db<br/>(git 밖 대기열)"] -->|review approve<br/>--write-seed| seed
  reg["db/imports<br/>mbti 등록부·초상"] -->|migration 004·010| seed
```

- **바이트 일치(K1):** `yeardb.py check`가 시드에서 `year.json`, actor JSON, `annual-bundle.json`, `story.json`, `text.ko.json`, 개발 채널의 `story.notes.json`을 다시 만들어 바이트까지 비교한다. `scripts/local_verify.sh`가 돌린다.
- **점수는 저장하지 않는다(R4):** 결론·이탈·탈락·유력·감정 결과는 규칙 행으로 계산한다. 승인 점수는 언제나 규칙 점수다.

## 1 제작 DB 표 · 시드 판 19 · 기준 커밋 3656d08 (+ 장면 채우기 012, F16 런타임 013, 짧은 결말 014, 관계 표 015, 카드 표 016, 변형 키·반응 줄 017, 플레이 거울 은퇴 018)

### 관계 그림 (이야기 뼈대)

```mermaid
erDiagram
  member ||--o{ cast_member_assignment : "앉힌 이력"
  cast ||--o{ cast_member_assignment : ""
  member ||--|{ member_name : "이름"
  cast ||--o| route : "루트"
  route ||--|{ route_milestone : ""
  calendar_entry ||--|{ calendar_slot : "날짜의 필수 사건"
  calendar_slot }o--o| event : ""
  event ||--|{ template_beat : "비트"
  template_beat ||--o| choice : "비트의 선택"
  choice ||--|{ choice_option : "선택지 3개"
  choice_option ||--o{ effect : "고르면"
  choice_option ||--o{ event_line : "반응"
  event ||--|{ event_line : "본문·마무리"
  template_beat ||--o{ event_line : "비트 본문 (판 14)"
  event_line ||--o{ line_variant : "말투 변형"
  condition ||--o{ condition : "all/any/not"
  event ||--o| boundary : "10월 경계·피날레"
  route ||--o{ ending : "엔딩"
```

### 관계 그림 (진행·함정·자산)

```mermaid
erDiagram
  event ||--o| event_presence_rule : "등장 하한·인원"
  event ||--o{ event_slot_candidate : "자리 후보"
  event ||--o| relationship_checkpoint : "점검"
  event ||--o{ event_outcome_line : "결론 대사"
  ladder_template ||--o{ ladder_rung : "사다리 층"
  ladder_rung |o--|| event : ""
  situation_tag ||--|{ option_intent : "하는 일"
  option_intent ||--o{ type_trap : "함정"
  mbti_type ||--o{ type_trap : ""
  choice_option }o--o| option_intent : ""
  template_beat }o--o| situation_tag : ""
  emotion ||--o{ emotion_shift_line : "감정 이동 한마디"
  cast ||--o{ stage_tail_line : "단계 한마디"
  member ||--o{ asset : "그림 주인"
  asset ||--|{ asset_revision : "판·권리"
  cast ||--o{ cast_asset : "용도별 그림"
```

### 표 목록

**판·기록·묘비**

| 표 | 한 줄 뜻 | 기본 키 | 부모(FK) | 정본 | 근거 |
|---|---|---|---|---|---|
| `seed_meta` | 시드 형식 판(지금 12). 세이브 판과 별개 | id | — | 시드 | M3 |
| `registry_import` | 가져온 mbti 등록부 파일의 커밋·sha256 | registry | — | 시드 | F23 J7b |
| `catalog_meta` | 판 번호·범위·manifest 스위치 1행 | id | initial_profile | 시드 | year.json versions/manifest |
| `content_provenance` | 에이전트 승인 시드 행 → 반응 초안·실행·입력 해시 | seed_table, seed_row_key | — | 시드 | ingest G1 |
| `retired_id` | 묘비: 지운 ID 재사용 금지 | id_kind, id | — | 시드 | C4 |

**어휘와 목록**

| 표 | 한 줄 뜻 | 기본 키 | 부모(FK) | 정본 | 근거 |
|---|---|---|---|---|---|
| `mbti_type` | 16유형 | code | — | 시드 | 기획서 5–6쪽 |
| `personality_pole` | 극 태그 8개와 반대 극 | pole | — | 시드 | mbti 03 |
| `emotion` | 감정 7개: 점수 이동, 지속, 허용 점수, 켜짐(`enabled`, 시드 판 21: 지금 서운함 · 설렘만 1, F178) | emotion_id | — | 시드 | 04 1.2, F17, J6, F178 |
| `scene` | 배경 그림(경로는 자산 판에서) | scene_id | asset | 시드 | year.json scenes |
| `speaker` | 말하는 사람. 판 13: `name_color`(이름표 색 토큰, 비우면 그 배역 멤버의 색) | speaker_id | — | 시드 | year.json speakers(`nameColor`) |
| `world_flag` | 세계 플래그 목록 | flag_id | — | 시드 | year.json |
| `relationship_flag` | 관계 플래그 목록(runtime_ready=0이면 내보내지 않음) | flag_id | — | 시드 | year.json, F16 |
| `clue` | 정체 단서 목록 | clue_id | — | 시드 | 기획서 8–9쪽 |

**함정(F23)**

| 표 | 한 줄 뜻 | 기본 키 | 부모(FK) | 정본 | 근거 |
|---|---|---|---|---|---|
| `situation_tag` | 상황 태그 21개 | situation_tag_id | — | 시드(등록부 사본) | F23 J7a |
| `option_intent` | 상황 태그별 하는 일 63개 | intent_id | situation_tag | 시드(등록부 사본) | F23 J7a |
| `type_trap` | 함정: 유형 × 상황 태그 × 하는 일 → 값 | trap_id | emotion, mbti_type, option_intent, situation_tag | 시드(등록부 사본) | F23 J7, J7b |

**규칙 1행 표와 시작값**

| 표 | 한 줄 뜻 | 기본 키 | 부모(FK) | 정본 | 근거 |
|---|---|---|---|---|---|
| `ruleset` | 진행 규칙 1행(후보 문턱 80, 하루 활동) | id | ending | 시드 | 기획서 14쪽 |
| `ruleset_identity_clue` | 정체 공개에 필요한 단서 | clue_id | clue | 시드 | 기획서 14쪽 |
| `ruleset_identity_flag` | 정체 공개에 필요한 세계 플래그 | flag_id | world_flag | 시드 | 기획서 14쪽 |
| `rule_pole_affection` | 극 태그 맞음 +5·반대 −5·중립 0 | id | — | 시드 | mbti 03 |
| `rule_event_outcome` | 결론 문턱 1행: 합 +5↑ 좋음, −5↓ 나쁨 | id | — | 시드 | F16 J2 |
| `rule_dropout` | 이탈 규칙 1행: 나쁨 2연속 또는 20 뒤 0 | id | — | 시드 | F16 J2 |
| `rule_quick_ending` | 짧은 결말 최소 호감 1행(80) | id | — | 시드 | Founder 2026-11-27 |
| `rule_reaction_speaker` | 한 선택에 말로 반응하는 히로인 수 1행(2, EV35). 반응 줄(`event_line.reaction_cast_id`)이 있을 때만 `rules.reactionSpeakers`로 내보냄. 판 18 | id | — | 시드 | EV35, RC13~RC15, 생성 틀 PR 6 |
| `mbti_affinity` | 플레이어 × 히로인 MBTI 시작 호감(256칸, 미입력) | player_mbti, heroine_mbti | mbti_type | 시드 | 기획서 14쪽 색표 |
| `initial_profile` | 개발용 시작값 묶음 | profile_id | — | 시드 | year.json |
| `initial_profile_affection` | 시작값 묶음의 배역별 호감 | profile_id, cast_id | cast, initial_profile | 시드 | year.json |

**사람·이름·자산**

| 표 | 한 줄 뜻 | 기본 키 | 부모(FK) | 정본 | 근거 |
|---|---|---|---|---|---|
| `member` | 멤버 M01–M16(identity 코드). 판 13: `name_color`(히로인 16명 이름표 색 토큰) | member_id | mbti_type | 시드 | H5, 장면 채우기 |
| `member_name` | 멤버 이름(본명·짧은 이름·애칭) | member_id, kind, locale | member | 시드 | H1, H6 |
| `cast` | 배역(자리·MBTI·관계). 이름·멤버는 계산 | cast_id | mbti_type, speaker | 시드 | 기획서 5–6쪽, C3 |
| `cast_member_assignment` | 배역에 앉힌 멤버 이력 | cast_id, seq | cast, member | 시드 | C3 |
| `cast_name_override` | 배역 이름 덮어쓰기 | cast_id, kind, locale | cast | 시드 | H1 |
| `expression_stage` | 호감 단계 표정 | cast_id, min_affection | asset, cast | 시드 | 기획서 14쪽 |
| `asset` | 자산(그림·음성·UI) | asset_id | member | 시드 | C1 |
| `asset_revision` | 자산 판: 경로·sha256·권리·출처 | asset_id, revision | asset | 시드 | C1, H4, H7 |
| `cast_asset` | 배역 × 용도 × 단계 × 감정 → 자산(감정 용도면 감정 ID 필수·`emotion`에 있어야 함) | cast_id, use, affection_stage, emotion_id | asset, cast | 시드 | C1, J4 |
| `actor_layout` | actor JSON을 만드는 얼굴 배치 | actor_id | asset, cast, member | 시드 | C1, K1 |
| `cast_info_reveal` | 허브: 호감에 따라 더 보이는 정보(자리만) | cast_id, min_affection, info_key | cast | 시드 | 기획서 16–17쪽 |

**이야기 뼈대(사건·비트·선택·대사)**

| 표 | 한 줄 뜻 | 기본 키 | 부모(FK) | 정본 | 근거 |
|---|---|---|---|---|---|
| `route` | 히로인별 루트 | route_id | cast, event | 시드 | 기획서 14쪽 |
| `route_milestone` | 루트 핵심 사건 순서 | route_id, milestone_key | event, route | 시드 | year.json |
| `calendar_entry` | 달력 날짜 | entry_id | scene | 시드 | 기획서 8쪽 |
| `calendar_slot` | 날짜의 필수 사건 순서 | entry_id, seq | calendar_entry, event | 시드 | year.json |
| `event` | 사건과 열림 조건 | event_id | calendar_entry, cast, condition, ending, route, scene, world_flag | 시드 | 기획서 8–9·15쪽 |
| `event_prerequisite` | 먼저 끝내야 하는 사건 | event_id, required_event_id | event | 시드 | year.json |
| `event_cast_binding` | 사건의 고정 배역(효과 대상·무대) | event_id, role, cast_id | cast, event | 시드 | year.json |
| `template_beat` | 비트(옛 사건은 b0): 장소·계절·날씨·시간대·상황 태그. 판 14: `scene_id`(비트 배경), `extra_json`(정보 띠·소리·영상·서 있는 사람) | beat_id | event, location, scene, situation_tag | 시드 | F16 M1, F16 런타임 |
| `choice` | 비트의 선택(비트당 0~1) | event_id, beat_id | event, template_beat | 시드 | 기획서 14쪽 |
| `choice_option` | 선택지: 극 태그·하는 일·흐름·달래기 | option_id | choice, condition, emotion, option_intent, personality_pole | 시드 | F16, F23 |
| `beat_option_authored` | 자리별 관계 품질 기본값 | option_id, slot | choice_option | 시드 | F16, F23 |
| `beat_option_memory` | 선택지의 기억 쓰기·읽기 | option_id, relationship_flag_id, mode | choice_option, relationship_flag | 시드 | F16 |
| `event_line` | 대사(본문·후일담·반응·엔딩 이유). 감정 꼬리표·단계·기준 말투. 판 14: `beat_id`(비트 본문·후일담, NULL = 사건 단위, DB-01). 판 18: `variant_key`(변형 키, 기본 `''`, `stage`는 키의 거울 CHECK, 키 있는 줄은 기본 반응 줄로 접혀 내보냄)·`reaction_cast_id`(그 선택지에 대한 그 히로인의 EV35 반응 줄 → `reactionOf`; 선택지 × 히로인 × 키마다 하나, 고유 색인 `event_line_reaction`) | line_id | cast, choice_option, condition, emotion, event, speaker, template_beat | 시드 | F15, J4, J6, DB-01, F157, EV35 |
| `line_variant` | 대사의 말투 변형(해요체·반말) | line_id, speech_tier | — | 시드 | F20, J6a |
| `event_callback` | 앞선 선택을 기억하는 대사 | callback_id | condition, event | 시드 | year.json |
| `effect` | 상태 변화(호감·유대·플래그·단서). 판 13: `when_condition_id`(선택 직전 상태에서 참일 때만 적용 — 기억 읽기·같이 걸은 사람) | effect_id | cast, choice_option, clue, condition, event, relationship_flag, world_flag | 시드 | 기획서 14쪽, F16 P1 |
| `condition` | 조건 나무(all/any/not + 잎). 판 14: 잎 `eventOutcome`(살아 있는 사건의 그 히로인 합 결론 좋음·보통·나쁨). 판 13의 `groupOutcome`은 없앰 | condition_id | cast, choice_option, clue, event, relationship_flag, world_flag | 시드 | AGENTS.md, F16 결론 |
| `boundary` | 10월 경계와 루트 피날레 | boundary_id | ending, event, route | 시드 | 기획서 14쪽 |
| `boundary_route` | 경계의 후보 루트 | boundary_id, route_id | boundary, route | 시드 | year.json |
| `ending` | 엔딩(해피·히든·배드·조기 종료·이탈·짧은 결말) | ending_id | cast, event, route | 시드 | 기획서 14쪽, F16, Founder 2026-11-27 |

**진행(F16·F17·단계 맞춤)**

| 표 | 한 줄 뜻 | 기본 키 | 부모(FK) | 정본 | 근거 |
|---|---|---|---|---|---|
| `event_open_alt` | 「또는」 열림 길 | event_id, seq | condition, event | 시드 | F16 |
| `event_presence_rule` | 등장: 최대 인원·순위·하한 | event_id | event | 시드 | F16, EV32 |
| `event_slot_candidate` | 자리 후보와 자격 | event_id, slot, priority | cast, condition, event | 시드 | F16 |
| `relationship_checkpoint` | 5월·7월 점검 문턱 | event_id | event | 시드 | F17 J3 |
| `event_outcome_line` | 결론(좋음·보통·나쁨)별 대사 | event_id, cast_id, outcome | cast, event, event_line | 시드 | F16 |
| `event_memory_flag` | 사건이 켤 수 있는 기억(≤3) | event_id, relationship_flag_id | event, relationship_flag | 시드 | F16 |
| `ladder_template` | 사다리 틀(EV26 확인 전 비어 있음) | ladder_template_id, rung | — | 시드 | F16 |
| `ladder_rung` | 히로인별 사다리 층 사건 | cast_id, rung | cast, event, ladder_template | 시드 | F16 |
| `emotion_line` | 감정 한마디(단계별) | cast_id, emotion_id, stage | cast, emotion, event_line | 시드 | F16, J4 |
| `memory_line` | 기억 한마디 | cast_id, relationship_flag_id | cast, event_line, relationship_flag | 시드 | F16 |
| `emotion_shift_line` | 감정 이동 한마디 | cast_id, emotion_id, shift_kind | cast, emotion | 시드 | EV34, J4 |
| `stage_tail_line` | 단계 한마디(결과별) | cast_id, stage, result | cast | 시드 | EV30, J4 |
| `stage_meaning` | 단계마다 F134 관계 이름 `relation_ko`(5행, 모든 히로인 같음, `relations.spec()`이 제공) + 단계 뜻 메모(CSV용, 아직 비어 있음). 내보내지 않음 | stage | — | 시드 | J5, F134 |
| `event_card` | 승인 사건 카드(생성 틀). `contract` `event_card.v1`, `body_json`(`carryIn`·진행·목적·감각·히로인별 상태와 바람·`speechPlan`·비트 목록), `skeleton_hash`·`scenes_hash`·`manuscript_hash`, `provenance_json`. 쓰는 길은 `card promote` 하나, 내보내지 않음(production-only) | event_id | event | 시드(승인 카드만) | F152, F158 |
| `option_card` | 승인 선택지 카드. `contract` `option_card.v2`(v1도 받음, F173), `body_json`(`leadIn`·선택지마다 `playerAct`·`fit`·히로인별 `asks`·`why`와 읽기 전용 점수·감정 칸 `ruleDelta`·`closedByFocus`·`reachableGiven`·`emotion`·`reachableEmotions`), `event_card_hash`(사건 카드 해시에 묶임), `provenance_json`. 내보내지 않음 | event_id, beat_id | event_card, choice | 시드(승인 카드만) | F152, F155 |

**방 허브(자리만, 내보내지 않음)**

| 표 | 한 줄 뜻 | 기본 키 | 부모(FK) | 정본 | 근거 |
|---|---|---|---|---|---|
| `location` | 허브 장소(자리만) | location_id | scene | 시드 | 기획서 16–17쪽 |
| `quest` | 퀘스트(자리만) | quest_id | — | 시드 | 기획서 16–17쪽 |
| `item` | 인벤토리 아이템(자리만) | item_id | — | 시드 | 기획서 16–17쪽 |
| `memory_fragment` | 나인기 기억 조각(자리만) | fragment_id | — | 시드 | 기획서 16–17쪽 |

### 제약과 검사

스키마 CHECK로 막는 것: 호감 0~100, 호감 변화 −5/0/+5, 유대 변화 −10~+10(5 단위), 호감 단계 0·20·40·60·80, 시작 호감 0·10·20·30·40, 배역 MBTI 하나씩(UNIQUE), 함정 값 −5/0/+5, 말투 단계 polite·casual, 사다리 층 문턱 0~80·비트 수 0~3, 등장 인원 1~5. 빈 값(NULL)이 CHECK를 통과하는 구멍은 막았다: 필수 값에는 `IS NOT NULL`을 함께 건다(조건·효과·플래그 범위, TEXT 기본 키 4개). 바이트 일치 검사는 글자가 아니라 바이트로 비교한다(줄바꿈 차이도 잡는다).

| 묶음 | 코드 | 언제 | 무엇 |
|---|---|---|---|
| 판 | S001, M001~M004, M011 | build · migrate | 시드 판 ≠ 스키마 판, 마이그레이션 사슬, 롤백, 내보내기 바이트 차이 |
| 도구 판 | V001, V002 | build | Python 3.12+, SQLite 3.45+ |
| 말투 변형 | L001~L003 | build | 변형 줄 ID가 대사 하나에 대응, 기준 말투와 다른 단계만, 줄 ID 전역 유일 |
| 이름 토큰 | T001, T002, T003 | build · export | 풀리지 않은 `{cast:…}`, 펼치지 않은 `{slot:…}`, 내보낸 파일에 남은 토큰 |
| 이름·멤버 | N001, N002 | export | 내보내는 배역의 현재 멤버 하나 |
| 자산 | A001~A004, A101~A105 | export | 파일·해시, 출시 권리(출시 채널), 게임 폴더 밖 자산, 안 쓰는 자산, 표정 빈칸·대체 |
| 묘비 | C401, C402 | build | 지운 ID 재사용, 엔딩 사건 묘비 금지 |
| 진행 | F160~F168 | export | 준비 안 된 플래그 참조, 비트당 선택지 3개(예외 목록 9건), 기억 읽기 ≤2·쓰기 ≤3, 「+5면 다음 비트」의 대상, 여러 비트 사건(내보내기 형식 전), 기억 이름, 단계 행 빈 단계(단계 비트의 반응이 모두 단계 없음이면 오류가 아니라 `WARN F168` 콘텐츠 할 일, 2026-11-26) |
| 함정 | F169~F172 | export | 이길 길(자리·배역 쌍마다 +5 하나), 예상과 반대(경고), 개수 상한, 근거 |
| 등록부 | G002~G005 | sync-registry | 출처 커밋, 쓰이는 ID 삭제 금지, 판 증가 |
| CSV | X001~X003 | export-csv | 다시 만든 CSV 차이, 수식으로 시작하는 칸 |
| 규칙 예외 | 뷰 `v_check_affection_choice_three` | export | 호감 선택은 선택지 3개. 기존 위반 9건은 [pending_rule_exceptions.json](../db/pending_rule_exceptions.json) |

### 마이그레이션

| 번호 | 판 | 내용 |
|---|---|---|
| 001 | 1→2 | `seed_meta` |
| 002 | 2→3 | 배역 ↔ 멤버 이력, 멤버 이름(C2·C3) |
| 003 | 3→4 | 대사·선택지·제목의 이름 → 조사 토큰. 사람 확인 76줄 [003_review.jsonl](../db/migrations/003_review.jsonl). 003 전용 고정 칸 목록 사용 |
| 004 | 4→5 | 자산 등록표, actor JSON 생성, 초상 16장(H5~H8), 묘비 N01~N03 |
| 005 | 5→6 | 대사 감정 꼬리표·단계 칸 |
| 006 | 6→7 | 비트 표, 옛 51사건 `b0`, 비트별 선택(M1) |
| 007 | 7→8 | 선택지 흐름·극 태그·달래기, 감정 7행, 관계 품질 기본값, 기억 |
| 008 | 8→9 | 결론·이탈 규칙, 점검·열림·사다리·등장·한마디 표 |
| 009 | 9→10 | 관계 플래그 `runtime_ready`, 진행 플래그 14개(준비 안 됨) |
| 010 | 10→11 | 상황 태그·하는 일·함정(mbti 3bb1736), 등록부 출처 |
| 011 | 11→12 | 말투 변형, 기준 말투, 배역 관계(비움), 감정 허용 점수, 앞 비트 칸 |
| 012 | 12→13 | 효과 `when_condition_id`, 조건 잎 `groupOutcome`, 멤버·말하는 사람 `name_color`(장면 채우기, 2026-11-26). 기존 행은 빈 칸만 더함 |
| 013 | 13→14 | F16 런타임(2026-11-27): `event_line.beat_id`(DB-01), `template_beat.scene_id`·`extra_json`(비트 화면 값), 조건 `groupOutcome` → `eventOutcome`(그 행은 그대로 바꾸고 `seed-scenes`가 다시 만든다), 런타임 플래그 6개(`present`·`dropped`·`trend.down1`·`reached20`·`cut`·`contender`) `runtime_ready=1` |
| 014 | 14→15 | `rule_quick_ending` 빈 표를 추가하는 형식 이전. 현재 시드는 최소 호감 80 한 행과 `ending.kind=quick` 두 행을 별도로 넣는다. 옛 시드의 내보내기는 그대로다 |
| 015 | 15→16 | F134 관계 표(생성 틀 PR 1, 2026-11-30): `stage_meaning.relation_ko`(NOT NULL, 빈 글 CHECK)와 5행(0 처음 보는 사이 · 20 얼굴과 이름을 아는 사이 · 40 편한 친구 · 60 호감 있는 친구 · 80 썸). 다른 메모 칸은 그대로. 다른 이름이 이미 있으면 거절. 내보내지 않는 표라 게임 파일 바이트 같음(`OUTPUT_CHANGE` 없음, 실제 시드 보고 `check: passed`) |
| 016 | 16→17 | 생성 틀 카드 표(PR 2, 2026-11-30): `event_card`·`option_card` 빈 표. 행이 이미 있으면 거절(카드는 `card promote`만 쓴다). 내보내지 않는 표라 게임 파일 바이트 같음(`OUTPUT_CHANGE` 없음, 실제 시드 보고 `check: passed`) |
| 017 | 17→18 | 생성 틀 PR 6(2026-11-30): `event_line.variant_key`(기본 `''`)·`reaction_cast_id`(기본 NULL), 정렬 색인이 `coalesce(stage,-1)` 대신 `variant_key`, 반응 줄 고유 색인, `rule_reaction_speaker` 1행(2). 기존 줄은 기본값이라 게임 파일 바이트 같음(`OUTPUT_CHANGE` 없음, 실제 시드 보고 `check: passed`). 같은 PR의 `seed-scenes`가 반응 줄을 표시하고 `choice_option.extra_json.emotionShift`를 써서 게임 파일이 바뀐다(마이그레이션이 아니라 시드 재생성) |
| 018 | 18→19 | 생성 틀 PR 9(2026-11-30, DB-09 닫기 F145·F153): 손으로 맞추던 플레이 거울 16표와 뷰 `v_casanova_eye`를 `db/schema.sql`에서 뺐다. 시드 파일이 없던 표라 시드 행은 그대로이고, 그 표의 시드 파일이 있으면 거절한다. 게임 파일 바이트 같음(`OUTPUT_CHANGE` 없음, 실제 시드 보고 `check: passed`) |

시험은 얼린 판 1 시드([db/tests/fixtures/seed_v1](../db/tests/fixtures/seed_v1))에서 판 1→19(마이그레이션 001~018)을 돌리고(마지막 판은 `change_fixture.FORMAT`이 마이그레이션 파일에서 읽는다), 단계마다 바이트 일치를 본다. 실제 시드에서도 매 단계 바이트 일치였다. 내보낸 결과는 살아 있는 게임 파일이 아니라 함께 얼려 둔 판 1 출력([db/tests/fixtures/phase1_runtime](../db/tests/fixtures/phase1_runtime))과 비교한다. 그래서 콘텐츠 PR이 게임 파일을 바꿔도 마이그레이션 시험은 깨지지 않는다. 지금 시드와 지금 게임 파일의 일치는 `yeardb.py check`가 본다.

**출력이 바뀌는 마이그레이션(DB-08, 2026-11-27):** 마이그레이션은 끝날 때 내보낸 파일 전부(`yeardb.py check`와 같은 묶음, 판 5 파일 포함)가 지금 게임 파일과 바이트까지 같아야 한다. 게임 파일을 일부러 바꾸는 마이그레이션은 모듈에 `OUTPUT_CHANGE = True`를 적는다. 그 실행은 바이트 비교를 건너뛰고(빌드·검사·내보내기 생성은 그대로), 보고 행에 `outputChange: true`·`check: output-changed`를 남기고 `OUTPUT_CHANGED run: python3 db/tools/yeardb.py export`를 출력한다. 개발자는 내보내기로 게임 파일을 다시 만들어 같은 PR에 올린다. 판 1 시드 시험의 출력이 바뀌면 `db/tests/fixtures/phase1_runtime/`도 다시 만들고 PR에 적는다. 명세: [MIGRATION_OUTPUT_SPEC.md](../db/MIGRATION_OUTPUT_SPEC.md).

### 세이브 영향

호감 속도(F83, 2026-11-27, 시드 판 14 그대로): 천장 규칙·표는 없다(#48 초안의 마이그레이션 014·`rule_affection_cap`은 병합 전에 지움). 공통 사건 비트의 `capSlots`(7월 새얀 +5는 b1·b3)가 바뀌어 `seed-scenes`가 효과·조건·대사 행을 다시 만들고(조건 ID 번호가 다시 매겨짐), 새얀 활동 12개의 `event.not_before`를 다시 짰다(Founder 결정 안 가). 새얀 구조 지문 `1b49f6ac…`(#47, 내보낸 적 없음) → `c9e00f82…`, ID·규칙은 같다. 내보내지 않은 인벤토리를 바꾸고 F16 합치기 이전 줄이 `c9e00f82…`를 가리킨다. 루아 슬라이스는 `39166ae7…` → `b279f8d0…`(추가형). 세이브 판 6.

지는 선택만 남은 비트 없애기 · 3월 b6 등장(2026-11-27 플레이 점검, 시드 판 14 그대로, 표 모양 변화 없음): 공통 사건 비트의 `capSlots`를 다시 나눠 `seed-scenes`가 효과·조건·대사 행을 다시 만들었다(조건 ID 번호가 다시 매겨짐, `event_slot_candidate.condition_id`도 따라 바뀜). `template_beat`: `p3.common.m03.b6`의 `extra_json.presentRoles = ["@focus"]`와 `focus_from_beat_id = p3.common.m03.b5`(기존 열, 처음으로 값이 들어감). `yeardb`는 `presentRoles`를 내보내지 않고 `activeCastByChoice`로 풀며, 풀리지 않는 역할은 `check_rules`에서 실패한다(`pending_rule_exceptions.json` `present_roles_unresolved`, 지금 0건). PR #50 검토 뒤: `template_beat.extra_json`에 점수 초점 정책 `scoreFocus`와 건너뛰기 조건 `showWhenConditionID`(조건 표 행), 사건 `extra_json`에 `pacing.mainChances`. 표 모양은 그대로(기존 JSON 칸). 내보내기는 `scoreFocus`·`pacing`을 빼고 `showWhenConditionID`를 비트 `showWhen` 조건으로 바꾼다. 새얀 구조 지문 `c9e00f82…` → `b30882ad…`(ID 인벤토리 같음, 추가형, F16 합치기 이전 줄의 도착을 옮김). 루아 슬라이스 그대로.

F16 런타임(판 14, 2026-11-27): 공통 사건 30개가 4개로 합쳐져 구조 지문이 바뀐다(새얀 `1b49f6ac…`, 루아 슬라이스 `39166ae7…` 그대로). 이전 줄 하나(`96e5b67e…` → `1b49f6ac…`)의 `eventMerge`가 옛 세이브를 옮긴다(세이브 계약 21절). 결론·이탈 규칙과 런타임 플래그가 내보내지므로 규칙 지문도 바뀐다(`rulesPolicy: applyForward`).

판 5 내보내기·게임 연결(2026-11-26, 시드 판 13 그대로): 관계 플래그 `tier.casual`·`tier.close` 두 행(`runtime_ready=1`)을 더했고 배역에 `relation`·`speechTiers`가 내보내진다. 게임은 판 5 파일을 읽어 구조 지문이 바뀐다(새얀 `96e5b67e…`, 루아 슬라이스 `39166ae7…`). main 구조에서 추가형으로 자동 이전되며 새 이전 줄은 없다(설계 18.8). 두 행은 표 모양이 아니라 값이라 마이그레이션을 두지 않았다. 플래그가 없는 시드(마이그레이션 시험 자료)는 말투 자료를 내보내지 않아 얼린 판 1 결과와 바이트가 같다.

장면 채우기(판 13): 사건 30개·나츠 배역이 더해져 구조 지문이 바뀌고 `save_migrations.json` 이전 3줄로 옛 세이브가 열린다(장면 채우기 README 10절). 아래는 판 12까지의 기록.

**없음.** `year.json`과 actor JSON이 바이트까지 같다. 새 관계 플래그는 `runtime_ready=0`이라 내보내지 않는다. 게임이 새 표를 읽는 일(비트, 결론, 등장, 말투 변형 글 표, `year.json` 판 5)은 runtime-contract 몫이다([year.json 검토](../db/YEAR_JSON_REVIEW.md)).

## 2 세이브의 정의는 한 곳: 런타임 세이브 계약 (DB-09 닫음, 생성 틀 PR 9 · 2026-11-30)

세이브(RunState)의 모양과 규칙은 **런타임 세이브 계약 한 곳**에만 있다: [save_contract.py](../renpy/phase3-year-runtime/game/save_contract.py)(판 `SAVE_SCHEMA_VERSION` 7, 지문 분류 `FIELD_CLASSES`, 이전·불러오기)와 `p2_core.validate_state`(칸마다 검사). 설계는 [런타임 세이브 계약](design/runtime-save-contract/README.md).

예전 이 절의 「플레이 쪽 표(세이브 거울)」 16표(`profile`, `run`, `relationship`, `run_relationship_flag`, `run_world_flag`, `run_clue`, `event_occurrence`, `decision_receipt`, `run_transcript`, `run_boundary_done`, `run_item`, `run_quest`, `run_memory_fragment`, `profile_unlock`, `profile_unlock_archive`, `save_slot`)와 뷰 `v_casanova_eye`는 마이그레이션 018(시드 판 19)로 스키마에서 뺐다(F145·F153, [설계서](design/generation-frame/README.md) 12절). 이유:
- 손으로 맞추는 두 번째 정의였고 세이브 판 4 모양에 멈춰 있었다(판 6의 사건 기록, 판 7의 켜진 감정·`given`과 어긋남). 세이브를 풀어 넣는 변환기는 없었다.
- 아무것도 쓰거나 읽지 않았다: 게임은 SQLite를 열지 않고, 도구·시험에도 그 표를 읽는 코드가 없다(시험 `db/tests/test_retire_play_mirror.py`가 코드 전체를 훑어 막는다). 시드 파일도 없었다.
- 카사노바의 눈은 게임이 RunState에서 계산한다(`p2_core.casanova_eye`).

세이브를 SQL로 볼 일이 생기면 그때 이 검증기를 따라 세이브를 풀어 쓰는 읽기 전용 도구(`save inspect`)를 만든다. 버린 안: 거울을 판 7 모양으로 다시 쓰고 변환기와 왕복 시험을 둔다(가장 크고 쓰는 곳이 없음).

## 3 에이전트 대기열 (agent.db)

git 밖 `/Users/yuminseog/loom_hq/.work/miyeonsi-agent/agent.db`. 다시 만들지 않는다(G1). 승인된 반응만 출처와 함께 시드로 간다. 판은 `PRAGMA user_version` 4(생성 틀 PR 2, 2026-11-30: `candidate`를 칸 키 (`unit_kind`, 사건, 비트, `slot_id`, 배역, `variant_key`)로 다시 만듦, 3-3d절). 아래 절들의 「`user_version` 3 그대로」는 그때의 기록이다.

```mermaid
erDiagram
  agent_run ||--o{ candidate : "반응 초안"
  candidate ||--o{ review_log : "검토 기록(덧붙이기만)"
  agent_run ||--o{ card_candidate : "카드 초안(사람 판은 실행 없음)"
  card_candidate ||--o{ card_candidate : "revision_of"
```

| 표 | 한 줄 뜻 | 기본 키 | 규칙 |
|---|---|---|---|
| `agent_run` | 에이전트 실행 1회: 입력 해시, 샘플, 페르소나·말투·프롬프트 판, 모델·노력, 원본 출력 | run_id | 형식 통과한 실행만 같은 (입력 해시, 샘플)의 캐시 |
| `candidate` | 생성 줄 한 칸: (단위 종류, 사건, 비트, 자리, 히로인) + 변형 키(판 4) + 말투별 대사, 감정 꼬리표, 흐름. 반응의 자리는 선택지 | candidate_id | 반응: 승인 점수 = 규칙 점수, 꼬리표는 그 점수에 허용될 때만. 모든 종류: 말투 fail은 승인 불가, 칸(변형 키 포함)마다 승인 하나 |
| `card_candidate` | 카드 초안·사람 고침 판과 검사·결정(판 4, 생성 틀 PR 2). `contract` CHECK는 `event_card.v1`·`option_card.v1`·`option_card.v2`(F173: v2 전의 대기열은 처음 열 때 표를 다시 만들어 넓힌다, 모든 행·card_id 그대로, `<agent.db>.cards-v1.bak` 사본) | card_id | 검사 fail은 승인 불가, (종류, 사건, 비트)마다 승인 하나, 시드로는 `card promote`만 |

카드 단계(생성 틀 PR 3)의 모델 실행도 `agent_run` 한 행씩이다(`prompt_template_id` `event_card.v1`·`event_body_plan.v1`·`option_card.v1`·`card_review.v1`, 페르소나·말투 칸은 `-`, 같은 입력 해시는 캐시). 사건 카드 행의 `run_id`는 본문 계획 실행, 선택지 카드 행의 `run_id`는 선택지 카드 실행이고, 네 실행 모두 카드의 `provenance.runs`에 있다. 표 모양은 바뀌지 않았다.
| `review_log` | 승인·거절·수정·대체·되돌리기·함정 후보 제안 | log_id | 고치기·지우기 금지(트리거) |

검사 코드: 패킷 P001~P016, 출력 형식 F001~F020, 실행·업그레이드 I001~I008·I301(옛 패킷 판 1)·I303(패킷 맥락이 콘텐츠와 다름), 검토 R001~R013·R101·R102·R302(승인 직전 다시 계산한 규칙 점수·함정·꼬리표가 다름)·R304(지금 규칙 결과 없음). 장면 패킷은 판 2: 비트의 상황 태그·장소, 선택지의 하는 일, mbti 등록부 커밋·sha256을 담아 입력 해시에 들어간다. 흐름은 [INGEST_DESIGN.md](../db/INGEST_DESIGN.md), 명세는 [INGEST_SPEC.md](../db/INGEST_SPEC.md).

## 3-1 자동 생성 파이프라인 (2026-11-27)

`agent.db`에 표 두 개를 더했다(열기만 해도 생김, 후보 표와 `user_version` 3은 그대로). 시드 표 모양은 바뀌지 않았다. 공통 사건의 `line_variant`·`content_provenance` 행을 이제 `seed-scenes`가 쓴다(승인 대사가 있을 때만 파일이 생김).

```mermaid
erDiagram
  approval_job ||--o{ candidate : "candidate_ids (JSON)"
  agent_approved_jsonl ||--o{ event_line : "seed-scenes가 바꾸기/더하기"
  event_line ||--o{ line_variant : "다른 말투 수준"
  event_line ||--o| content_provenance : "후보·실행·입력 해시"
```

| 표·파일 | 한 줄 뜻 | 기본 키 | 규칙 |
|---|---|---|---|
| `approval_job` (agent.db) | 파일을 쓰는 승인 1회 | job_id | state started → files_written → done(대기열 승인과 한 커밋) 또는 rolled_back |
| `scene_candidate` (agent.db) | 장면 초안 1개: 실행·모델·출력 해시·초안·문제·계산기 | candidate_id | check pass만 승인. 같은 사건 새 승인은 앞 승인을 superseded |
| `docs/design/scene-fill/lines/agent-approved.jsonl` (git) | 승인 대사 원본 | (eventID, beatID, optionID, castID, stage) | 쓰는 쪽 agentq 하나. 읽는 쪽 seed-scenes |
| `event_line` 공통 사건 반응 줄 | 승인 대사가 원고 줄을 바꾸거나 더함 | line_id | `base_tier`, `emotion_tag` 채움. 점수 행(`effect`)은 바꾸지 않음 |
| `content_provenance` | 승인 대사로 쓴 줄 → 후보 | (seed_table, seed_row_key) | `review verify`가 원본·대기열과 맞춤 |

세이브 영향: 없음(문장만 바뀜, 구조 지문 그대로). 이번 PR에 커밋된 승인 대사는 설계도 7절에 적은 것뿐이다.

## 3-2 원고 검토 관문 (2026-11-28)

`agent.db`에 표 두 개를 더했다(열기만 해도 생김, 후보 표와 `user_version` 3 그대로). `approval_job.kind`에 `manuscript_promote`를 더했다(SQLite는 CHECK를 못 바꿔 표를 다시 만들고 행은 그대로 옮김). 시드 표 모양은 바뀌지 않았다. 원고 반응 줄에 선택 칸 `generated`가 생겼다.

```mermaid
erDiagram
  candidate ||--o{ gate_review : "후보 · 검토한 줄 sha · 경로마다 하나"
  candidate ||--o{ gate_decision : "사람 결정 (CLI · collab)"
  gate_review ||--o{ gate_decision : "본 검토"
  gate_decision ||--o| approval_job : "promoted_job · reverted_job"
  lines_json_generated ||--|| candidate : "generated.candidateID"
  lines_json_generated ||--o{ event_line : "seed-scenes (같은 줄 ID)"
  event_line ||--o{ line_variant : "다른 판"
  event_line ||--o| content_provenance : "후보·실행·입력 해시"
```

| 표·파일 | 한 줄 뜻 | 기본 키 | 규칙 |
|---|---|---|---|
| `gate_review` (agent.db) | 자동 검토 1건: 후보 × 검토한 줄 × 경로 | review_id, 유일 (candidate_id, lines_sha256, provider, model, effort) | host·공급자·모델·노력·실행 ID·입력/출력 해시·보고 모델·모델 판정·자동 상태(이 한 건의 pass·fail)·점수 1~5·표시·메모. 후보의 자동 상태(`needs_second_review` 포함)는 이 행들에서 읽을 때 `gate.review_state`가 계산한다(F127: 규칙 점수 −5는 grok·claude 두 계열의 현재 줄 검토가 모두 통과해야 pass). 표·열은 바뀌지 않음 |
| `gate_decision` (agent.db) | 사람 결정 1건 | decision_id, 유일 source_ref(협업 행) | pass·reject·edit_pass(고친 줄·말투 판정 필수)·over_auto·출처(cli·collab)·promoted_job·reverted_job |
| `approval_job` kind `manuscript_promote` | 승격·되돌리기 1회 | job_id | DB-06 그대로 |
| 원고 `lines/*.json` 반응 줄 `generated` (git) | 원고에 올라간 생성 대사 | (사건, 장면, 선택지, 히로인 첫 반응) | 쓰는 쪽 `gate promote`/`revert` 하나. `text` = 원고 `registers` 판, 다른 판은 `generated.tiers` |
| `agent-approved.jsonl` (git) | 원고 승격 전 승인 줄 | (eventID, beatID, optionID, castID, stage) | 한 칸은 이 파일이나 원고 중 하나에만(`slot_twice`) |
| `db/voice/relations.json` (git) | 관계 원본 | castID | 시드 `cast.relation`은 이 값의 거울(`voice relations --check`) |
| Supabase `collab_changes` op `review.decision` | 공개 사이트의 검토 결정 | id | 새 마이그레이션 `20261128000000_review_decision.sql`: 연산 목록 + 모양 검사(`/candidates/<id>`, decision 값, 4KB) |

세이브 영향: 없음(이 PR은 원고·시드·게임 자료를 바꾸지 않는다). 승격하면 문장만 바뀌고 줄 ID·구조 지문은 그대로.

## 3-3 사건 표와 새 히로인 사건 (2026-11-28)

표 모양은 바뀌지 않았다. 새 값만 들어간다. 사건 표(`docs/design/scene-fill/event-table.json`)는 DB 표가 아니라 `seed-scenes`가 읽는 설계 자료다.

| 표 | 새 행 | 비고 |
|---|---|---|
| `calendar_entry` | `p3.cal.2024-04-05` 하나(`newEntry`, 활동 0) | 앞선 날의 칸 번호는 그대로 |
| `calendar_slot` | 그 날 `p3.m16.meet` 하나 | |
| `event` | `p3.m16.meet`(mandatory, `cast_id` 없음, 결론 없음) | 소유 접두사 `p3.m16.meet` |
| `event_cast_binding` | active·effect_target `cast.16` | |
| `template_beat` · `choice` · `choice_option` | 도입·비트 2·마무리, 선택 2개(선택지 3개씩) | 비트 ID `p3.m16.meet.entry·b1·b2·end` |
| `effect` | 선택마다 `cast.16` 호감 −5·0·+5(조건 없음), 완료 때 `introduced` | 규칙 값 그대로 |
| `event_line` | 본문·반응(손으로 쓴 첫 반응 → 생성 줄로 승격) | 줄 ID 규칙 그대로 |
| `line_variant` · `content_provenance` | 승격된 생성 줄만 | 해요체 한 판이라 변형 없음 |

세이브 영향: 새 날과 새 사건이 더해지는 구조 변화(추가형, 앞선 ID 그대로). 구조 지문과 옛 세이브 처리는 설계도 「확인」과 PR 본문에 적는다.

## 3-3b 편집자 읽기 표 개정 (2026-11-28, 국소 수정)

`agent.db`의 `gate_reading`을 다시 만들었다(SQLite는 CHECK를 못 바꿔 표를 새로 만들고 모든 행을 옮김. 열기만 해도 한 번 자동으로 됨). 후보·검토·결정 표와 `user_version` 3은 그대로. 시드 표·세이브 영향 없음.

```mermaid
erDiagram
  candidate ||--o{ gate_reading : "후보 · 읽은 줄 sha · 경로 · 프롬프트마다 하나"
```

| 열 | 뜻 |
|---|---|
| `prompt_id` | 읽은 프롬프트(`editor_reading.v1`·`v2`·`v3`). 옛 행은 v1. 유일 키 `(candidate_id, lines_sha256, provider, model, effort, prompt_id)`에 들어가서 새 프롬프트는 다시 읽고 옛 읽기는 남는다 |
| `verdict` | `pass` · `revise`(검사를 지난 수정, `revision_json` 필수) · `reject` · **`revise_rejected_overedit`**(모델이 고치자고 했으나 국소 수정 검사가 막아 초안을 둠, `revision_json` 없음) |
| `revision_json` | revise에서만: 후보가 가진 **모든 판**의 수정 줄 `{판: 줄}` |
| `proposal_json` | 모델이 낸 `edits`(v3부터 수정마다 `draftVerb`·`editedVerb`·`sameAction` 포함)와 검사가 찾은 이유(`findings`). pass·reject는 NULL |

규칙: `CHECK ((verdict='revise') = (revision_json IS NOT NULL))`는 그대로다. 사이트·내보내기는 가장 최근 읽기 한 줄만 읽는다(`gate._latest_reading`).

## 3-3c 줄 그래프 표와 열 (2026-11-29)

`agent.db`에 표 셋과 열 넷을 더했다. 모두 더하기만이다: 열기만 해도 한 번 자동으로 만들어지고(`store.open_agent_db`, `gate.ensure_tables`), 옛 코드가 읽고 써도 깨지지 않는다(새 열은 기본값이 있고 옛 코드의 `INSERT`는 열 이름을 적는다). 시드 표·세이브 영향 없음, `user_version` 3 그대로.

```mermaid
erDiagram
  graph_run ||--o{ graph_step : "노드 호출마다 하나"
  graph_run ||--o{ graph_candidate : "이 실행이 만든 후보"
  graph_run }o--o| approval_job : "승격 job(끝난 것만)"
  candidate ||--o{ graph_candidate : ""
  agent_run ||--o{ graph_step : "model_run_id (generate · retry · regen)"
  gate_review ||--o{ graph_step : "model_run_id (review)"
  gate_reading ||--o{ graph_step : "model_run_id (read)"
```

| 표·열 | 뜻 | 규칙 |
|---|---|---|
| `graph_run` | 사건 하나의 그래프 실행: 스레드·그래프 판(`line_graph.v4` = v5 때의 길: 초안 하나·검토는 걸러내기·읽기 v7; v1은 사건 한 번 생성·읽기, v2는 −5 문장 프롬프트, v3는 초안 셋을 검토 점수로 고름)·게임 사건·디자인 사건·`unit_kind`·히로인·고정 해시·상태(running · waiting_human · done · failed)·`approval_job_id` | 증거일 뿐이다(여기서 결정·상태·파일이 나오지 않는다). `approval_job_id`는 끝난(`done`) `manuscript_promote` job이어야 한다 |
| `graph_step` | 노드 호출 하나: 노드·범위(`히로인|비트|d초안`; 다시 쓰기는 `히로인|비트`)·시도·상태(ok · cached · failed · skipped · waiting)·모델·effort·**호출 수·재생 수**·입력 해시·출력 해시·**모델 실행 ID**·판정 개수와 측정(`counts_json`: `modelSeconds`·`tokens`·`tokensReportedFor`·`costUsd`·`cacheHits`·`callDetail`·재시도 이유; `select`는 걸러낸 줄과, `--drafts N`이면 칸마다 초안의 상태·점수·고른 후보)·초·메모 | `model_run_id`는 `agent_run`(generate · retry_format · regen_line), `gate_review`(review · review_second), `gate_reading`(read)에 있어야 하고 입력 해시가 같아야 한다 |
| `graph_candidate` | 실행이 만든 후보(`origin`: generate · retry_format · regen_line) | 키 `(graph_run_id, candidate_id)` |
| `candidate.unit_kind` | 본문 단위 종류: `reaction`(기본) · `narration` · `option_text` · `conclusion` | CHECK로 네 값. 슬롯 유일 색인 둘(`candidate_run_slot`, `candidate_one_approved_per_slot`)에 들어갔다. `reaction` 말고는 만들지 않는다(이번 PR 밖) |
| `agent_run.sample_index` (기존 열) | 독립 초안 번호 0~2(같은 입력의 독립 시도). 줄 그래프는 초안마다 입력 해시에 `draft`를 넣어 모델 실행을 따로 기록한다 | 캐시 키 `(input_hash, sample_index)`는 그대로다. 한 칸의 초안은 서로 다른 `run_id`의 후보이고, 남지 못한 초안은 `review_status='superseded'`(`review_log` `supersede`, `line-graph`) |
| `gate_review.prompt_id` | 검토를 만든 프롬프트(`manuscript_gate.v1`·`v2`·`v3`). 열이 생기기 전 행은 비어 있고 v1이다 | 유일 키에 `coalesce(prompt_id, 'manuscript_gate.v1')`가 들어갔다: 새 프롬프트의 검토는 새 행이고 옛 검토는 남는다. **자동 상태는 현재(v3) 프롬프트의 검토만 본다.** 결정은 자기가 내려진 검토의 프롬프트로 확인된다. 점수 ≤ 3 → `needs_human`은 v3에만 적용된다 |
| `gate_reading.rules_hash` | 편집 규칙 묶음을 읽는 프롬프트(v3·v4)의 읽기가 만들어진 규칙 묶음 해시. 규칙을 읽지 않는 v5·v6·v7 읽기는 비어 있다 | 사이트·내보내기는 현재 읽기 프롬프트(`editor_reading.v7`)의 읽기만 쓴다. v3~v6 읽기는 남지만 사이트로 가지 않는다 |
| `gate_decision.reviewer` | 결정한 사람: 사이트 결정은 변경함 `author`, CLI는 `actor` | `actor`는 행을 쓴 계정(`collab pull`을 돌린 계정)으로 남는다. 승격된 줄 `generated.decidedBy` = reviewer, `generated.pulledBy` = actor |

`review verify`는 `graph_step`·`graph_run`을 본다(`graphdb.verify`: 모르는 노드, 대기열에 없는 모델 실행, 다른 입력 해시, 끝나지 않은 승격 job)와, 승격된 줄의 결정이 자기 검토 위에서 통과 또는 사람 확인 상태인지를 본다.

세이브 영향: 없음.

## 3-3d 공유 모델 맥락 · 변형 키 · 카드 표 (설계 PR 0, 2026-11-30 · Founder 검토 반영 · PR 1·2·6 구현, 나머지 계획)

`stage_meaning.relation_ko`는 PR 1(마이그레이션 015)이, 카드 표·`card_candidate`·`candidate`의 칸 키는 PR 2(마이그레이션 016, agent DB 판 4)가, `event_line.variant_key`·`reaction_cast_id`·`rule_reaction_speaker`와 감정 이동 결과는 PR 6(마이그레이션 017, 시드 판 18)이 만들었다. 나머지 표·열은 아직 없고 구현 PR 4·5·6·9가 만든다([설계서](design/generation-frame/README.md) 4·9·11·12절). 결정 F134~F159. 원칙은 이 문서 0절 그대로다: **시드(표별 JSONL)가 하나의 정본 → `content.db` → 검사 → 바이트까지 같은 내보내기**. 승인 카드는 시드 표이고 내보내지 않는다(F152, 카드 파일은 버린 안).

### 관계 그림

```mermaid
erDiagram
  event ||--o| event_card : "승인 사건 카드 (내보내지 않음)"
  choice ||--o| option_card : "선택 비트마다 승인 카드 (내보내지 않음)"
  card_candidate }o--o| event_card : "card promote job"
  card_candidate }o--o| option_card : "card promote job"
  candidate }o--|| agent_run : "히로인 × 사건 1회"
  candidate ||--o{ gate_review : "context_hash 같음"
  candidate ||--o{ gate_reading : "context_hash 같음"
```

### 표 목록 (PR 1·2·6 구현, 나머지 계획)

| 표·열 | 한 줄 뜻 | 키 | 정본 여부 | 근거 |
|---|---|---|---|---|
| `stage_meaning.relation_ko` (콘텐츠, 새 열) **구현됨(PR 1)** | F134 관계 이름(5행). 비어 있던 표에 처음 값이 들어갔다. `relations.spec()`의 `relationStages`·`currentRelation`이 읽고, `stages.csv`의 같은 열은 시드에서 만든다 | `stage` | 시드 정본, 내보내지 않음(production-only) | F134 |
| `agent.db` `agent_run.relation_read` (새 열) **구현됨(PR 4)** | 히로인 × 사건 호출이 낸 `relationRead` 한 줄(이 사건에서 그녀가 플레이어를 대하는 자리). 실행 한 행에 한 줄, 그 실행의 후보는 `run_id`로 본다. 고정 표 글이 아니고 내보내지 않는다 | — | 대기열(생성 결과) | F151 |
| `event_card` (콘텐츠, 새 표) **구현됨(PR 2)** | 승인 사건 카드: `contract`(`event_card.v1`), `body_json`(`carryIn`·진행·목적·감각·히로인별 상태와 바람·`speechPlan`), `skeleton_hash`·`scenes_hash`·`manuscript_hash`, `provenance_json` | `event_id`(→ `event`) | 시드 정본, 구조 표, 내보내지 않음 | F152, F158 |
| `option_card` (콘텐츠, 새 표) **구현됨(PR 2, v2 F173)** | 승인 선택지 카드: `contract`(`option_card.v2`; CHECK가 v1도 받음 — 표가 비어 있어 데이터 이전 없이 넓힘), `body_json`(`leadIn`·선택지마다 `playerAct`·`fit`·히로인별 `asks`·`why`와 규칙의 읽기 전용 `emotion`·`reachableEmotions`·점수 칸), `event_card_hash`, `provenance_json` | (`event_id`, `beat_id`)(→ `choice`) | 시드 정본, 구조 표, 내보내지 않음 | F152, F155 |
| `agent.db` `card_candidate` (새 표) **구현됨(PR 2)** | 카드 초안과 사람 고침 판: `kind`(event_card · option_card), `event_id`(시드 사건), `beat_id`(선택지 카드만), `contract`, `draft_json`, `card_hash`, `check_status`(ok · hold · fail)·`check_findings_json`, `review_status`(pending · approved · rejected · superseded · stale), `input_hash`, `context_hash`, `run_id`(사람 판은 NULL), `revision_of`, `author`, 결정한 사람·때·메모, `promoted_job`(→ `approval_job`). 승인은 검사 `fail`이 아닐 때만, 키(종류, 사건, 비트)마다 승인 하나. `superseded`는 새 판이 승인될 때(설계서의 상태 넷에 하나를 더함: 승인된 앞 판을 `stale`과 구별) | `card_id` | 대기열(git 밖) | F142, F152 |
| `candidate.variant_key`·`slot_id` (새 열) **구현됨(PR 2)** | 변형 키 글(기본 `''`)과 자리(반응 = 선택지 ID, 본문 줄 = 차례 ID, 도입 = `entry`, 결론 = 결론 값, 한마디 = 한마디 ID). 슬롯 유일 색인 둘이 (`unit_kind`, 사건, 비트, `slot_id`, 배역, `variant_key`)를 쓴다(빈 칸은 `''`로 묶음). `option_id`·`cast_id`는 서술·선택지 글을 위해 NULL 허용, 반응 전용 칸(`flow`·`reaction_class`·`agent_delta`·`score_status`·`tag_status`)도 반응이 아닌 종류는 NULL 허용(다시 만들 때 한 번에; 반응에는 필수). `stage`는 키의 거울(CHECK 둘). 옛 판 쓰기 길이 `slot_id` 없이 반응을 넣으면 트리거가 선택지 ID로 채운다 | — | 대기열 | F140, F159 |
| `candidate.unit_kind` CHECK (넓힘) **구현됨(PR 2)** | `beat_line`·`entry_line`·`aside` 추가. 종류마다 칸 모양 CHECK(반응: 선택지·배역·점수 칸, `beat_line`: 비트·배역, `entry_line`: 자리 `entry`, `conclusion`: good·same·bad, 서술·선택지 글: 배역 없음, `aside`: 사건 없어도 됨). 점수 승인 규칙(규칙 점수·꼬리표 ok)은 반응에만 | — | 대기열 | F144, F155, F159 |
| `gate_review`·`gate_reading`의 `context_hash`·`script_hash` (새 열) **구현됨(PR 5)** | 검토·읽기가 본 줄 맥락 해시(블록 1~5 + 생성 프롬프트)와 대본 해시. v10 후보만 채우고 그 밖의 행은 NULL. 열고 나면 더해진다(`gate._add_columns`) | — | 대기열 | F141, F159 |
| `candidate.context_hash`·`script_hash` (새 열) **구현됨(PR 5)** | 그 줄이 쓰인 `contextHash`·`scriptHash`(생성 때 `linegen.insert_cells`가 쓴다). 관문은 다시 만든 맥락이 이것과 다르면 `CONTEXT_MISMATCH`로 멈추고, 대본이 다르면 「대본 바뀜」만 표시한다(대기열 항목 `scriptHash`·`currentScriptHash`). 더하기만; 열 이전의 대기열은 처음 열 때 저장된 v10 실행 패킷으로 한 번 채운다(`store.ensure_hashes`). 그 밖의 후보는 NULL | — | 대기열 | F141, F159 |
| `candidate` 한마디 행 (`unit_kind` aside) **구현됨(PR 8)** | 히로인 1회 호출(`agent_run.prompt_template_id` `heroine_aside.v1`, 출력 판 6)이 쓴 한마디 한 칸. `event_id`·`beat_id`·`option_id` NULL, `slot_id` = 한마디 ID(`emotion.<감정>.s<단계>` · `memory.<키>` · `stage.s<단계>.r<결과>`), `variant_key` ''(단계는 ID 안에 있고 변형 축이 아니다), `context_hash`·`script_hash`는 다른 v10 줄처럼. 새 열 · 표 다시 만들기 없음(PR 2의 CHECK가 이미 받음). 시드 `emotion_line`·`memory_line`·`stage_tail_line`에 쓰는 길은 아직 없다 | — | 대기열 | F144, F155 |
| `gate_reading.read_unit` (새 열) **구현됨(PR 5)** | 읽기 단위: `event`(히로인 × 사건 한 호출, v10 줄의 기본, F174) · `candidate`(한 줄 다시 읽기; NULL도 같음 — 옛 행과 v7 읽기). 유일 색인에 들어가 같은 줄의 두 읽기가 함께 남고, 사이트·내보내기가 보는 현재 읽기는 그 줄의 가장 최근 읽기 | — | 대기열 | F141 |
| `emotion_correction` (새 표, agent DB) **구현됨(PR 11, F175)** | 묶은 검토의 감정 고침 기록: run_id, event_id, beat_id, option_id, cast_id, rule_delta, old → new, reason, round(1·2), status(`applied`·`rejected`·`founder`·`reverted`), check_note, seed_before_json(되돌리기), created_at, redone_at, reverted_at. 시드 `emotion_override`의 행은 `applied`만 쓴다 |
| `event_line.variant_key` (콘텐츠, 새 열) | 변형 키, 기본 `''`. 정렬 색인 `event_line_order`가 `coalesce(stage,-1)` 대신 이것을 쓴다. `stage` 열은 키의 `stage`와 같아야 한다 | 기존 + variant_key | 시드 정본 | F139, F140 |
| 선택지 × 히로인 × 들어온 감정의 이동 결과 | `rules.score`가 계산한 실제 준 점수·나가는 감정. 시드가 만들고 선택지 아래 구조 칸으로 내보낸다(`rules` 아래 아님) | — | 계산(시드 쓰기 때) | F138, F149 |
| `gate_review`·`gate_reading`의 `context_hash`·`script_hash` (새 열) | 검토·읽기가 본 줄 맥락 해시(블록 1~5)와 대본 해시. `context_hash`가 후보의 생성 해시와 다르면 `CONTEXT_MISMATCH`, `script_hash`가 다르면 「대본 바뀜」 표시 | — | 대기열 | F141, F159 |
| `event_line.variant_key`·`reaction_cast_id` (콘텐츠, 새 열) **구현됨(PR 6)** | 변형 키(기본 `''`)와 EV35 반응 줄 표시(그 히로인, NULL = 보통 줄). 정렬 색인 `event_line_order`가 `coalesce(stage,-1)` 대신 `variant_key`를 쓰고, `stage`는 키의 `stage`와 같아야 한다(CHECK). 키 있는 줄에는 같은 선택지·히로인의 기본 반응 줄이 있어야 하고(F169), 내보내기가 그 줄의 `variants`로 접는다. 고유 색인 `event_line_reaction`(선택지, 히로인, 키) = 런타임의 「선택지·히로인마다 반응 줄 하나」 | 기존 + variant_key | 시드 정본 | F140, F157, EV35 |
| 선택지 × 히로인 × 들어온 감정의 이동 결과 **구현됨(PR 6)** | `rules.score`가 계산한 실제 준 점수·나가는 감정. `seed-scenes`가 `score_table.shift_rows`로 만들어 `choice_option.extra_json.emotionShift`에 쓰고 선택지 아래 구조 칸으로 내보낸다(`rules` 아래 아님). 새 표 없음 | — | 계산(시드 쓰기 때) | F149 |

### 제약과 검사 (PR 2·6 구현, 나머지 계획)
- **(구현됨)** 카드 표 쓰기는 `card promote` job 하나(`approval_job` kind `card_promote`: 사본 시드로 먼저 검사 → 이전 바이트 백업 → 교체 → 대기열과 한 커밋, 멈추면 `recover`가 되돌림). 시드 카드 행을 손으로 고치지 않는다. 새 사건 카드에 묶이지 않는 시드 선택지 카드는 같은 job이 빼고 대기열 행을 `stale`로.
- **(구현됨)** 카드 검사([db/tools/yeardb/cards.py](../db/tools/yeardb/cards.py), 대기열에서와 `yeardb check` 때 다시): 계약 판·칸·값 목록, v2 감정 칸 값 목록(7감정 + `none`)과 지금 규칙의 꼬리표(C012, F173), v1 초안의 편함/부담 방향 = `ruleDelta`(`closedByFocus`면 `neutral`, 기억 선택지는 comfortable·neutral), `fit`이 ok가 아니면 이유 필수 + 보류, `leadIn` = 그 비트의 히로인 본문 차례, 사건 카드 해시·비트·선택지 묶음, 차례 ID·말할 자리, 카드 문장에 유형 글자·점수 말 없음. `yeardb check`에서 계약·묶음 위반은 실패, 뼈대 해시가 지금과 다르면 경고(C011). 대기열에서는 장면·원고 해시와 결정적 칸(`carryIn`·관계 이름·점수 칸)을 지금 계산과 비교한다([db/tools/agentq/cards.py](../db/tools/agentq/cards.py)).
- **(구현됨)** `impact`가 `event_card`·`option_card`·`stage_meaning`을 `production-only` 묶음으로 낸다(DB-10의 첫 행).
- **(구현됨, PR 6)** 변형 키에는 그 칸이 선언한 축만(단계 비트가 아니면 `stage` 없음, 그 히로인의 첫 만남 사건이면 `stage` 없음 F151, 닿는 감정이 기본 점수를 바꾸지 않으면 `given` 없음): `seed-scenes`가 거절한다. 키가 있는 줄에는 같은 칸의 기본 줄(`''`)이 있어야 한다(`yeardb` F169). 단계 키는 (선택지, 히로인)마다 20 간격으로 빠짐없이(F168, 기본 줄이 가장 낮은 단계). 사건마다 단계 비트는 여러 개여도 된다.
- **(구현됨, PR 6)** 선택지마다 히로인 한 명당 반응 줄 하나(`seed-scenes` 거절 + 고유 색인). 세 번째로 말하는 히로인 거절은 없앴다. 말로 반응할 사람은 런타임 EV35가 고른다.
- **DB-10 (구현됨, PR 6):** [db/tools/yeardb/export_paths.py](../db/tools/yeardb/export_paths.py)의 `EXPORT_PATHS`가 콘텐츠 77표 457열 전부를 내보내는 경로로 잇고 `save_contract.FIELD_CLASSES`로 분류한다: S 137, T 59, D 42, 배우 파일 47, production-only 172(`event_card`·`option_card`·`stage_meaning`·`content_provenance`, 계산기·생성 입력 등). `line_variant`는 설계서가 production-only로 적었지만 `text.ko.json` 말투 판으로 가므로 T로 분류했다. `extra_json` 열은 시드에 있는 키마다 분류(빠지거나 이름이 바뀌는 키는 `RENAMED`). 빠진 열·남는 항목·미분류 경로는 `yeardb export-paths --check`가 D001로 실패하고 `db.tools.verify` 단계다. `impact`는 ID·FK 일치를 그 열의 분류로 낸다.

### 마이그레이션 (015·016·017 구현됨)
병합 순서가 설계서 17절대로일 때의 번호다. 셋 다 내보내기 바이트가 같다(`OUTPUT_CHANGE` 없음).

| 번호 | 판 | 내용 | PR |
|---|---|---|---|
| 015 | 15→16 | `stage_meaning.relation_ko` 열과 5행만 **(구현됨)** | 1 |
| 016 | 16→17 | `event_card`·`option_card` 빈 표(행은 `card promote`가 씀) **(구현됨)** | 2 |
| 017 | 17→18 | `event_line.variant_key`·`reaction_cast_id` 열, 정렬 색인 교체, 반응 줄 고유 색인, `rule_reaction_speaker` 1행 **(구현됨)** | 6 |

agent DB: **(구현됨, PR 2)** 판 3 → 4. `card_candidate`(더하기), `candidate` 다시 만들기(`variant_key`·`slot_id`, `unit_kind` 넓히기, `option_id`·`cast_id`와 반응 전용 칸 NULL 허용) — 열 때 한 번 자동, 먼저 `<agent.db>.v3.bak`로 그때 바이트를 복사하고, 모든 행과 `candidate_id`를 옮기고(검토·읽기·결정·그래프 행이 가리킴), 외래 키·무결성·행 수를 본 뒤 판을 4로 올린다. 커밋 전 실패는 아무것도 바꾸지 않고, 뒤 실패는 백업으로 되돌린다. `approval_job.kind`에 `card_promote`(임시 이름으로 새 표를 만들어 옛 표 이름으로 바꿔 `graph_run`의 참조가 그대로). 실제 `agent.db` 사본에서 약 2초, 259행·모든 표 행 수·외래 키 그대로. `agent_run.relation_read`(PR 4, 더하기만: 열 때 `ALTER TABLE … ADD COLUMN`, CHECK 비어 있지 않은 한 줄; 새 대기열은 처음부터). 줄 맥락 v10 실행 행은 `packet_schema_version` 10, `prompt_template_id` `heroine_reaction.v10`, `packet_json`이 블록 1~7, `output_schema_version` 5. 계획: `context_hash`·`script_hash` 열(PR 5).

### 세이브 영향 (PR 6 구현)
카드 표·관계 표·`relationRead`는 내보내지 않아 세이브와 무관하다. 반응 변형은 같은 노드 안의 `variants`(글 T)라 구조 지문이 그대로다. 감정 이동 결과는 선택지 아래 구조(S) 칸이라 구조 지문이 바뀌지만 ID 인벤토리가 그대로라 추가형이다(시험 `test_variant_and_shift_part_is_additive`). 세이브 판 7은 더하기만 한다(`track[cid].emotion`, `reaction.given`, 대화 기록 행 `variant`; 판 6은 채우지 않고 7로 읽음 = 켜진 감정 없음, `given` 축은 기본 줄).

EV35를 실제 게임에서 켠 것(`rules.reactionSpeakers` = 2, 반응 줄 `reactionOf`)은 규칙 지문을 바꾼다. 그래서 새얀 구조 `f1095099…`(main)·`f24b964a…`(PR #59) → `e6b2f600…`를 검토된 `mapped` 이전 줄(`rulesPolicy: applyForward`, ID 바뀜 없음)로 옮긴다. 루아 슬라이스는 `reactionSpeakers`를 빼서 `c5339091…` 그대로다.

## 3-3e 감정 고침 `emotion_override` (F175, 생성 틀 PR 10, 시드 판 20)

선택지 × 히로인 칸의 감정 고침이다. option_id → `choice_option`, cast_id → `cast`, emotion_id → `emotion` 또는 NULL(명시 none), run_id, reason, applied_at. 기본 키는 option_id × cast_id다. 마이그레이션 019가 빈 표를 만든다. agentq 묶은 검토(`manuscript_gate.v5`)의 자동 반영만 쓰고, `eventsys/emotion_override`가 읽어 `rules.score`에 넘긴다(다른 모든 태그보다 먼저, 점수는 그대로). 내보내기 경로 분류는 production-only다. 게임은 결과인 `emotionShift`와 반응 줄 감정을 읽는다. 기록과 되돌리기는 agent DB `emotion_correction`(PR 11)에 있다.

## 3-4 등록 명령이 쓰는 표와 다시 만드는 것 (2026-11-28)

`python3 -m db.tools.register`가 쓰는 정본: `docs/design/scene-fill/event-table.json`(사건 표), `db/tools/eventsys/fixtures/heroine.events.json`(템플릿), `docs/design/scene-fill/lines/<eventID>.json`(줄 껍데기), `db/voice/relations.json`(관계 원본), `db/agent_registry.json`(말투 행), 배역을 더할 때 시드 7표(`cast`·`cast_member_assignment`·`cast_asset`·`speaker`·`actor_layout`·`initial_profile_affection`·`asset_revision`/`asset`)와 저장 호환(`save_migrations.json`, `save_structures/`). 정본 도구로 다시 만드는 것: `score-table.json`, `stage_ranges_prototype.csv`, `docs/design/model-context/index.json`, 말투 보고, `db/personas/`, `year.json`·배우 파일 등 게임 자료. 시드 쓰기는 `relgen.seed_casts`(그 배역이 이미 시드에 있으면 건드리지 않음) 하나이고, 배우 파일 목록(`yeardb.paths.ACTOR_RUNTIME_FILES`)은 `actor_layout` 시드에서 나온다. 사건 상태는 시드·장면 파일에서 `eventsys event-table`이 센다: `registered`(껍데기) → `scenes` → `seeded`.

세이브 영향: 껍데기 사건은 시드를 바꾸지 않아 구조 지문이 그대로다. 배역을 더하면 구조가 바뀌고 인벤토리와 `mapped` 이전 줄(초안, 승인 근거는 사람이 적는다)이 따라온다.

### 협업 변경함의 장 규칙 (2026-11-28)
`public.collab_chapters`(장·비트 접두사·틀 종류·게임 사건 ID·달)는 사건 표의 한 행이 한 줄이다. `collab_changes.chapter`는 그 표의 외래 키(`NOT VALID`: 이미 쌓인 행은 건드리지 않음), 장면 소속은 같은 표를 읽는 `before insert` 트리거가 본다. 익명은 조회표를 읽기만 하고 변경함에는 삽입·조회만 한다(`revoke insert, update, delete, truncate`). 배포 상태는 `collab chapters check --remote`가 읽기만 해서 사건 표와 비교한다. 마이그레이션 `20261128020000_collab_chapter_lookup.sql`은 아직 원격에 적용되지 않았다.

## 4 협업 도구(웹) 입력과 내보내기

| 입력 | 소유 | 시드·게임 출력 |
|---|---|---|
| `docs/design/scene-fill/lines/<eventID>.json` | 기획·작가 | `event_line`·`choice_option` → `year.json` 대사·선택지. 줄의 `voiceOff`는 시드에 들어가지 않고 말투 보고만 읽는다 |
| `docs/design/scene-fill/scenes.json` 글 칸 | 기획 | 사건 `sceneInfo`·제목·`template_beat` |
| `docs/design/scene-fill/art.json` | 그림 | `background` → `event.scene_id` → 사건 `scene`; `video` → `event.extra_json.video` → 사건 `video` |
| `docs/design/scene-fill/audio.json` | 소리 | `bgm`·`ambience` → `event.extra_json.audio` → 사건 `audio` |
| 올린 배경·초상·소리 | 그림·소리 | `apply-changeset`이 `scene`·`asset`·`asset_revision`(권리 열, `generator_json.collab`)과 초상이면 `actor_layout.base_revision`을 쓴다 |

`events[].audio`·`events[].video`는 세이브 문장 지문(T)이며 진행 상태에 저장하지 않는다. 검사를 통과한 뒤 `seed-scenes` → `yeardb export` → `build_annual_module.py`가 게임 입력을 다시 만든다. 실패한 반영은 장면 데이터·`db/seed/`·`game/data/`·게임 그림·소리·영상 폴더·말투 보고·범위 CSV를 모두 복원한다. 줄별 소리 신호는 이번 단계 밖이다.

## 5 결정

| ID | 내용 | 기록 |
|---|---|---|
| G1~G4 | 대기열은 git 밖 SQLite, 반응 하나씩 검토, 점수는 규칙, 기본 1회 실행 | [INGEST_DESIGN.md](../db/INGEST_DESIGN.md) |
| H1~H8 | 이름·그림은 멤버가, 조사 토큰, 출시 빌드만 권리 게이트, 초상 16장, 미루·단아·모아, 표정 대체 | [CHANGE_MGMT_DESIGN.md](../db/CHANGE_MGMT_DESIGN.md) |
| J1~J7b | F16 표, 확장 규칙 값, F17 점검·서운함, 단계 맞춤, CSV, 말투 변형 두 단계, 함정 표 | [F16_SCHEMA_DESIGN.md](../db/F16_SCHEMA_DESIGN.md) |

## 6 문서

- 사용법: [db/README.md](../db/README.md)
- 명세: [INGEST_SPEC](../db/INGEST_SPEC.md), [CHANGE_MGMT_SPEC](../db/CHANGE_MGMT_SPEC.md), [F16_SCHEMA_SPEC](../db/F16_SCHEMA_SPEC.md), [F23_TRAP_SPEC](../db/F23_TRAP_SPEC.md), [F20_VARIANT_SPEC](../db/F20_VARIANT_SPEC.md)
- 검토: [year.json 구조 검토](../db/YEAR_JSON_REVIEW.md)
# Supabase 협업 변경함 · 2026-11-26

`public.collab_changes`와 `public.collab_uploads`, Storage `collab-uploads`는 웹 협업 제안의 **운송용 받은함**이다. 게임의 정본 DB가 아니다. 로컬 `db/seed/**`와 scene-fill 원고가 정본이고 `collab pull`은 `apply-changeset` 성공 뒤에만 받은 행을 `delivered`로 바꾼다. 익명 역할은 새 행 삽입·조회만 허용한다. 권리 상태는 `unknown`·`private_only`만 받는다. 자세한 행·RLS·용량 제한은 [마이그레이션](../tools/collab-site/supabase/migrations/20261126000000_collab_changes.sql)과 [위키](wiki/data/collab-change-store.md)를 따른다. 실서비스 RLS 검증은 아직 없다.

**op `card.set`·`card.decision` (생성 틀 PR 7, 2026-11-30):** 새 마이그레이션 파일 `20261130000000_card_ops.sql`이 연산 목록에 둘을 더하고 모양 검사 `collab_changes_card_shape`를 둔다(`field_path` = `/cards/<카드 번호>` + 고친 칸의 포인터, `cardHash` 형식 `sha256:<64자>`, `card.set` 값은 글 1,000자 이하, `card.decision` 값은 approve·reject와 메모 500자 이하, 4KB). 받은 행은 `collab pull --accept-cards`가 agent DB `card_candidate`에 넣는다(고친 판 `revision_of`, 결정). 시드 `event_card`·`option_card`는 `card promote` job만 쓴다. 익명 권한은 그대로이고, **이 파일은 원격에 적용하지 않았다**(Founder 승인 뒤). 이 파일은 카드 칸 이름을 보지 않아 F173(선택지 카드 감정 칸, 2026-12-01) 뒤에도 그대로다. 고칠 수 있는 칸은 `card_ops.EDITABLE`이 본다.
