# 두근두근 새내기 제작용 DB 스키마

작성 2026-11-25 · 상태 **스키마 승인(Founder, 2026-11-25), 변경 관리 도구 구현됨, 시드 형식 12는 migrate 후, 결정 기록 대기** · 정본 스키마 [schema.sql](schema.sql)

이 폴더는 2주 프로토타입에서 쓸 얇은 DB의 테이블 구조와 부모-자식 관계, 시드, 도구를 둔다. 게임 런타임 코드, `year.json`, 세이브 구조는 바꾸지 않았다. 시드 형식은 `seed_meta.seed_format_version`과 `schema.sql` 첫 줄 `-- seed_format_version: 12`가 같아야 한다. 지금 저장소 시드는 11이고, 검토자가 `db/tools/migrate.py`를 돌리면 12가 된다.

도구 최소 판(C7): **Python 3.12 이상**, **SQLite 3.45 이상**. `yeardb.py build`와 `migrate.py`가 이보다 낮으면 각각 `V001`/`V002`로 멈춘다. 말투 변형 검사는 따로 `L001`(부모 대사 없음)·`L002`(기준 말투와 같은 단계)·`L003`(줄 ID 겹침)을 쓴다.

```bash
python3 db/tools/migrate.py --check   # 남은 시드 이동이 있으면 실패, 없으면 OK
python3 db/tools/migrate.py           # 시드 형식 1→12. 시드 JSONL만 다시 씀
python3 db/tools/yeardb.py check      # 시드 → 게임 콘텐츠 파일 모두 바이트 일치(쓰지 않음)
python3 db/tools/yeardb.py export     # 게임 콘텐츠 파일의 공식 입구 하나: year.json·actor JSON·annual-bundle.json·story.json·text.ko.json·(개발만) story.notes.json. 모두 계산한 뒤에만 쓰고, 실패하면 아무것도 안 바꾸고 1
python3 db/tools/yeardb.py export --list  # 쓸 파일 목록만
python3 db/tools/yeardb.py export-csv # 감정/함정/단계/점검/사건 목록 CSV와 README
python3 db/tools/yeardb.py sync-registry --dir db/imports/mbti-registry [--check] [--source-commit COMMIT]
python3 db/tools/yeardb.py build      # db/content.db를 만들어 SQL로 조회 (커밋 금지)
python3 db/tools/yeardb.py impact ID  # 이 ID를 가리키는 시드 행
python3 db/tools/agentq.py packet --event E --beat B --cast C --out DIR [--stage-ranges PATH]
python3 db/tools/agentq.py ingest --run-id R --packet DIR/packet.json [--stage-ranges PATH]
python3 db/tools/agentq.py review list|show|approve|reject|edit-tag|propose-trap|export-trap-proposals|verify|stale|revert
python3 db/tools/agentq.py review edit ID --tier polite|casual --text TEXT
python3 db/tools/agentq.py persona build|check          # 유형 문서 → 페르소나 요약(해시 고정) + 등록부
python3 db/tools/agentq.py generate --event E --cast C [--beats B,..] [--canned DIR|--record DIR] [--dry-run]  # 패킷 → loom-agent → ingest → 대기열
python3 db/tools/agentq.py scene-gen --event ev.2024-05.festival [--canned DIR|--record DIR]  # 장면 초안 → 검사 → 계산기 → 대기열
python3 db/tools/agentq.py scenes list|show|approve|reject [ID] [--write-source]
python3 db/tools/agentq.py line-review [--no-model|--canned DIR]  # 350줄 자동 검토 보고
python3 db/tools/agentq.py review recover               # 끝나지 않은 승인 job 되돌리기 (DB-06)
python3.14 -m db.tools.agentq.graph run --event ev.2024-04.m16.meet [--heroines cast.NN,..] [--canned DIR|--record DIR] [--dry-run]  # 줄 그래프: 사건 하나의 반응 대사 전부(LangGraph는 python3.14만)
python3.14 -m db.tools.agentq.graph resume|status --event ID   # 사이트 결정 뒤 이어서 / 실행 보고
python3 db/tools/agentq.py gate read [--reading-prompt editor_reading.v7|v6|v5|v3] [--workers N]   # 후보마다 읽기(기본 v7: v1의 글, 판마다 고친 줄; v3는 옛 span 길)
python3 db/tools/agentq.py card gen --event p3.common.m07 [--beats b4,b5] [--fresh]   # 카드 단계; --beats는 그 비트의 선택지 카드만(승인된 사건 카드에 묶음), --fresh는 캐시 대신 다시 부름(앞 실행은 기록으로 남음)
python3 db/tools/agentq.py gate read --batch               # 쓰지 않는 선택 길: 사건 한 번에 읽기(editor_reading.v4)
python3 db/tools/agentq.py gate review|read --ids N,..     # 줄 맥락 v10의 줄: 검토 manuscript_gate.v4 · 읽기 editor_reading.v8, 둘 다 히로인 × 사건 1회(F174), 생성과 같은 contextHash(다르면 CONTEXT_MISMATCH)
python3 db/tools/agentq.py gate read --ids N --unit candidate   # 다툼이 있는 한 줄만 다시 읽기(읽기 v8을 후보 하나로)
python3 db/tools/agentq.py aside --cast cast.01 [--kinds emotion,memory,stage] [--dry-run]   # 한마디: 히로인 1회 → 후보(같은 gate review·read)
python3 -m db.tools.eventsys validate|count|budget [--json]  # 사건 설계 검증·대사 칸·80점 예산 R1~R8 (계산기, 읽기만)
python3 -m db.tools.eventsys ranges [--check|--json]  # 장면 × 히로인 단계 범위 → build/eventsys/stage_ranges.jsonl + data/stage_ranges_prototype.csv
python3 -m db.tools.voice check --profile db/voice/profiles/type.ENFP.voice.json --input L.jsonl  # 말투 검사(한 줄·변형)
python3 -m db.tools.voice scene-report [--check]  # 장면 채우기 대사 말투 보고 (docs/design/voice/reports/)
```

`yeardb.py import`는 시드 형식 5 이후 쓰지 않는다. 처음 시드는 이미 들어와 있고, 형식 변경은 `migrate.py`만 한다.

> **결정 후보 (기존 결정 뒤집기):** 2026-10-10 [DEMO_DATA_AND_SERVICES.md](../docs/DEMO_DATA_AND_SERVICES.md) 1·13절은 "데모는 DB 없이, SQLite도 측정된 병목이 생기면 검토"였다. 2026-11-24 Founder가 "데모라도 얇게나마 DB를 두고 부모-자식 관계를 제대로 잡는다"로 방향을 바꿨다. 이 README의 구조가 승인되면 `docs/DECISIONS.md`에 새 결정으로 남기고 2026-10-10 결정을 superseded로 연결해야 한다. 이번 작업은 `DECISIONS.md`를 고치지 않았다.

> 에이전트 결과를 대기열(`agent.db`)에 넣고 승인분만 시드로 옮기는 설계는 [INGEST_DESIGN.md](INGEST_DESIGN.md)다. 구현 명세는 [INGEST_SPEC.md](INGEST_SPEC.md), 도구는 `python3 db/tools/agentq.py`다.

## 1 무엇을 어디에 두나

```text
제작 단계 (개발 Mac) — `yeardb.py export` 한 번 (2026-11-26 판 5 전환)
  db/seed/*.jsonl ─load→ content.db ─→ year.json ─(같은 실행)→ annual-bundle.json ─→ 연간 카탈로그
  db/voice/profiles ─(말투 수준 규칙)─┘                                          │ format5.py
   (git 정본)                                          story.json · text.ko.json · story.notes.json(개발만)

게임 실행 (플레이어 PC)
  story.json + text.ko.json ─content_loader→ p2_core ─명령→ RunState(dict) ─저장→ Ren'Py 세이브
  year.json ─→ 개발용 루아 슬라이스 · 모듈 검토만 (출시 경로 아님)
                                         (세이브 정의 = save_contract.py · p2_core.validate_state 한 곳)
```

판 5 내보내기(설계 [18절](../docs/design/runtime-save-contract/README.md)): 사건은 펼친 노드 그래프, 모든 글은 열쇠로 글 표에 있다. 대화 글 열쇠는 시드 `text_key`(있으면)이고, `base_tier`·`line_variant`가 같은 열쇠에 붙는다. 배역 `relation`과 런타임 `speechTiers`는 시드 `cast.relation`과 말투 프로필(`db/tools/voice/tiers.py`)에서 만들어 `year.json`·`story.json` 모두에 넣는다(시드가 `tier.casual`·`tier.close` 관계 플래그를 등록했을 때만). 말투 검사기 `tier_for`와 같은 프로필을 읽는다.

- **게임은 SQLite를 열지 않는다.** 이 Mac의 Ren'Py 8.5.3 SDK Python 3.12에는 `sqlite3` 모듈이 없다(`No module named 'sqlite3'`). 실행 중 외부 DB는 Ren'Py 세이브·롤백과 함께 되돌아가지도 않는다.
- 제작 도구는 시스템 Python의 `sqlite3`(이 Mac에서 SQLite 3.53.4 확인)를 쓴다.
- **정본은 git의 JSONL 시드다** (Founder 결정 2026-11-25). `.db` 파일은 커밋하지 않는다.
- Steam 출시에 서버 DB는 필요 없다. 로컬 관리로 충분하다.

## 2 관계 그림

### 2.1 이야기 뼈대 (콘텐츠)

```mermaid
erDiagram
  member ||--|{ member_name : "본명·짧은이름·애칭"
  member ||--o{ cast_member_assignment : "맡은 배역"
  cast ||--|{ cast_member_assignment : "현재 멤버"
  cast ||--o{ cast_name_override : "배역만 다른 이름"
  mbti_type ||--o{ cast : "role_mbti (히로인 MBTI 정본)"
  cast ||--o| route : "공략 경로"
  route ||--|{ route_milestone : "entry~finale"
  route_milestone }o--|| event : ""
  cast |o--o{ event : "개별 사건 (공통은 null)"
  event ||--|{ template_beat : "비트"
  event ||--|{ event_line : "본문·후일담"
  event_line ||--o{ line_variant : "말투 변형"
  template_beat ||--o| choice : "선택 0~1"
  choice ||--|{ choice_option : "선택지"
  choice_option }o--o| personality_pole : "appeal"
  choice_option }o--o| option_intent : "하는 일"
  template_beat }o--o| situation_tag : "상황 태그"
  situation_tag ||--|{ option_intent : "하는 일"
  option_intent ||--o{ type_trap : "함정"
  mbti_type ||--o{ type_trap : "유형"
  choice_option ||--o{ event_line : "반응 대사"
  choice_option ||--o{ effect : "고르면"
  event ||--o{ effect : "끝나면"
  condition ||--o{ condition : "all/any/not 자식"
  condition |o--o{ event_line : "보일 조건"
  condition |o--o{ choice_option : "고를 조건"
```

### 2.2 규칙과 시간 (콘텐츠)

```mermaid
erDiagram
  calendar_entry ||--|{ calendar_slot : "그날 필수 사건 순서"
  calendar_slot }o--o| event : "사건 또는 @selected 자리"
  event ||--o| boundary : "끝나면 경계"
  boundary ||--o{ boundary_route : "후보 경로"
  route ||--o{ ending : "happy·hidden·bad"
  ending }o--|| event : "엔딩 장면"
  mbti_type ||--o{ mbti_affinity : "플레이어 × 히로인"
  cast ||--o{ expression_stage : "0·20·40·60·80"
  cast ||--o{ cast_info_reveal : "허브 정보 공개"
```

### 2.3 플레이 쪽 (RunState 모양)

```mermaid
erDiagram
  profile ||--o{ run : "회차 여럿"
  profile ||--o{ profile_unlock : "본 엔딩"
  profile ||--o{ save_slot : "슬롯"
  save_slot }o--|| run : "한 회차의 한 시점"
  run ||--|{ relationship : "배역마다 1줄"
  relationship ||--o{ run_relationship_flag : ""
  run ||--o{ run_world_flag : ""
  run ||--o{ run_clue : ""
  run ||--o{ event_occurrence : "사건 발생"
  run ||--o{ decision_receipt : "명령 1번 = 영수증 1장"
  run ||--o{ run_transcript : "읽은 대사·고른 선택"
  run ||--o{ run_boundary_done : "처리한 경계"
```

**같은 원본 멤버를 두 배역에 써도 호감은 합쳐지지 않는다.** `relationship`의 키가 `(run_id, cast_id)`이고 `member_id`가 아니기 때문이다.

## 3 테이블 한 줄 설명

열 규칙: 런타임이 평가하는 값은 타입 있는 열과 제약으로 둔다. 런타임이 읽지 않는 집필 계약 메모(beatContract, presentationContract, status, sourceIDs 등)는 `extra_json`에 원문 그대로 둔다. 왕복 일치를 위해서다.

### 콘텐츠 (Part A)

| 테이블 | 무엇 | 출처 |
|---|---|---|
| `mbti_type` | 16유형 코드 | 기획서 5–6쪽, year.json `mbtiTypes` |
| `personality_pole` | E/I/S/N/T/F/J/P 8극과 반대극 | mbti-criteria 인계 |
| `scene` | 배경 그림. `asset_id`로 경로를 찾는다 | year.json `scenes` |
| `speaker` | 화자(내레이션, 나, 히로인, 나인기…) | year.json `speakers` |
| `world_flag` / `relationship_flag` / `clue` | 효과·조건이 쓸 수 있는 ID 목록. 새 진행 플래그는 `runtime_ready=0` | year.json 레지스트리, 기획서 8–9쪽 미스터리, F16 |
| `catalog_meta` | 버전·범위·manifest 스위치 (1행) | year.json `versions`, `manifest` |
| `ruleset` | 후보 기준 80, 하루 활동 예산 등 (1행) | 기획서 14쪽, year.json `rules` |
| `ruleset_identity_clue` / `_flag` | 김집착 정체를 밝히기 전에 필요한 단서·플래그 | 기획서 14쪽 해피 조건 |
| `rule_pole_affection` | 성격 반응 +5 / −5 / 0 (1행) | mbti-criteria 인계 |
| `emotion` | 감정 태그 7개와 읽기 이동, `allowed_deltas`. 최종 호감 점수를 바꾸지 않음 | F16, F20 |
| `registry_import` | mbti-criteria 등록부 파일의 커밋·sha256·판. 파일마다 한 줄 | F23 |
| `situation_tag` | 상황 태그 21개와 한국어 이름 | F23, mbti-criteria 등록부 |
| `option_intent` | 상황 태그마다 고를 수 있는 하는 일 63개 | F23, mbti-criteria 등록부 |
| `type_trap` | 유형 × 상황 태그 × 하는 일의 미리 정한 관계 품질 값. 표에서 찾으며 계산으로 맞바꾸지 않는다 | F23 J7 |
| `rule_event_outcome` | 사건 끝 합산 기준 한 줄 (5, −5). 결과는 시드에 안 넣음 | F16 J2 |
| `rule_dropout` | 연속 실패·바닥 한 줄 (2, 20, 0). 결과는 시드에 안 넣음 | F16 J2 |
| `rule_quick_ending` | 짧은 결말 최소 호감 한 줄(80). quick 엔딩이 있을 때만 연간 규칙으로 내보냄 | Founder 2026-11-27 |
| `mbti_affinity` | 플레이어 MBTI × 히로인 MBTI 초기 호감 (256행, 0·10·20·30·40) | 기획서 14쪽 색표. **아직 옮겨 적지 않음** |
| `initial_profile` / `_affection` | QA용 이름 붙은 시작값 (색표 승인 전 임시) | year.json `initialProfiles` |
| `member` | 원본 멤버 M01~M16. `identity_ref`는 초상 가져오기 뒤 | 기획서 5쪽, DEMO 문서 MemberReference, H5 |
| `member_name` / `cast_name_override` / `cast_member_assignment` | 이름과 현재 멤버. 배역 이름 열은 없음 | H1, 시드 형식 10 |
| `asset` / `asset_revision` / `cast_asset` / `actor_layout` | 그림·소리와 actor JSON | C1, H4, H5 |
| `retired_id` | 지운 ID 묘비 | C4 |
| `seed_meta` | 시드 형식 번호 한 줄 | M3 |
| `cast` | 게임 배역. `role_mbti` UNIQUE라 16명이면 유형마다 1명. `relation`은 비어 있음. 이름·멤버는 위 표에서 계산 | 기획서 5–6쪽, year.json `casts`, F20 |
| `expression_stage` | 호감 20점 단위 표정 (0·20·40·60·80, 100은 80 표정). 그림은 `asset_id` | 기획서 14쪽, H8 |
| `cast_info_reveal` | 호감이 오를수록 허브에서 더 보이는 정보 | 기획서 16–17쪽 5번. 자리만 |
| `route` / `route_milestone` | 히로인별 경로와 순서 있는 핵심 사건 | 기획서 14쪽, year.json `routes` |
| `calendar_entry` / `calendar_slot` | 플레이하는 날짜와 그날 필수 사건 순서 | 기획서 8쪽(1년), year.json `calendarEntries` |
| `event` | 장면 단위 (필수·활동·엔딩), 진입 조건, 활동 비용. `open_condition_id` | 기획서 8–9·15쪽, year.json `events` |
| `event_prerequisite` | 먼저 끝내야 하는 사건 | year.json `prerequisiteEventIDs` |
| `event_cast_binding` | 사건이 바꿀 수 있는 배역, 무대에 서는 배역 | year.json `effectTargets`, `activeCastIDs` |
| `template_beat` | 사건의 비트. 옛 사건은 `<event_id>.b0`. `situation_tag_id`는 상황 태그 FK | F16 M1, F23 |
| `choice` | 비트의 선택 지점 (비트당 0~1), `choice_family` | 기획서 14쪽, mbti-criteria, F16 |
| `choice_option` | 선택지 하나. `appeal`은 MBTI 극, `intent_id`는 하는 일, `flow`는 다음 비트/사건 끝 | year.json `choice.options`, F16, F23 |
| `beat_option_authored` / `beat_option_memory` | 비트 선택지의 슬롯 호감·기억 읽기/쓰기. 지금은 비어 있음 | F16 |
| `event_line` | 본문·후일담·선택 반응·엔딩 이유별 대사. `emotion_tag`, `stage`, `base_tier` | year.json `lines`, `after`, `response`, `reasonVariantLines`, F20 |
| `line_variant` | 같은 대사의 다른 말투 문장. `year.json`으로 나가지 않음 | F20 |
| `event_open_alt` | 사건 열기 조건의 다른 갈래. 지금은 비어 있음 | F16 |
| `event_presence_rule` / `event_slot_candidate` | 누가 서는가. 지금은 비어 있음 | F16 |
| `relationship_checkpoint` | 5월/7월 유지·후보 바닥. 지금은 비어 있음 | F16 J3 |
| `event_outcome_line` / `event_memory_flag` | 사건 끝 대사와 기억 쓰기. 지금은 비어 있음 | F16 |
| `ladder_template` / `ladder_rung` | 단계 사다리. 지금은 비어 있음 | F16 §9 |
| `emotion_line` / `memory_line` / `emotion_shift_line` / `stage_tail_line` / `stage_meaning` | 단계·감정 대사와 설계 메모. `stage_meaning.relation_ko`만 F134 관계 이름 5행이 있고(내보내지 않음, `relations.spec()`이 제공) 나머지는 비어 있음 | F16, F134 |
| `event_callback` | 앞선 선택을 기억하는 조건부 대사 | year.json `callbacks` |
| `effect` | 상태 변화. 주인은 선택지 또는 사건 완료 중 하나 | 기획서 14쪽 |
| `condition` | 읽기 전용 조건 나무 (all/any/not + 잎) | AGENTS.md "조건은 읽기" |
| `boundary` / `boundary_route` | 시험 뒤 경로 선택, 경로 피날레 | 기획서 14쪽, year.json `boundaries` |
| `ending` | 경로별 happy·hidden·bad + 공통 조기 종료. `kind`에 `bad_early` | 기획서 14쪽, year.json `endings` |
| `content_provenance` | 에이전트 승인이 쓴 시드 행의 출처. year.json으로 나가지 않음 | ingest |
| `event_card` / `option_card` | 승인된 생성 틀 카드(사건 카드 하나, 선택 비트마다 선택지 카드). `agentq.py card promote`만 쓰고 `yeardb check`가 다시 검사한다. year.json으로 나가지 않음(마이그레이션 016, 시드 판 17) | F152, 생성 틀 PR 2 |
| `location` / `quest` / `item` / `memory_fragment` | 방 허브: 장소, 퀘스트, 인벤토리, 나인기 기억 | 기획서 16–17쪽. 자리만, 아직 내보내지 않음 |

### 플레이 쪽 (Part B) · 은퇴 (시드 판 19)

플레이 거울 16표(`profile`, `run`, `relationship`, `run_*`, `event_occurrence`, `decision_receipt`, `run_transcript`, `run_boundary_done`, `profile_unlock`·`_archive`, `save_slot`)와 뷰 `v_casanova_eye`는 마이그레이션 018로 뺐다(DB-09, F145·F153, 생성 틀 PR 9). 아무것도 쓰거나 읽지 않았고 세이브 판 4 모양에 멈춰 있었다. 세이브의 정의는 런타임 세이브 계약 한 곳이다: `renpy/phase3-year-runtime/game/save_contract.py`, `p2_core.validate_state`. 카사노바의 눈은 `p2_core.casanova_eye`가 계산한다. [DB 아키텍처 2절](../docs/DB_ARCHITECTURE.md).

## 4 기획서 규칙을 제약으로 건 곳

| 규칙 | 기획서 | 거는 방법 | 상태 |
|---|---|---|---|
| 호감 0~100 | 14쪽 | `relationship.affection` CHECK | 걸림 |
| 호감 변화 +5 / 0 / −5 | 14쪽 | `effect` CHECK | **승인 2026-11-25** (스키마 CHECK로 고정) |
| 유대 변화 −10 / −5 / 0 / +5 / +10 | year.json `bondDeltas` (기획서에 단위 없음) | `effect` CHECK | 승인 (위와 같은 결정) |
| 표정 20점 단위 0·20·40·60·80 | 14쪽 | `expression_stage` CHECK | **승인 2026-11-25** (5단계, 100은 80 표정) |
| 초기 호감 색표 0·10·20·30·40 | 14쪽 | `mbti_affinity` CHECK | 걸림. 256칸 값은 미입력 |
| 16명 = 16유형 각 1명 | 5–6쪽 | `cast.role_mbti` UNIQUE | 걸림 |
| 호감이 바뀌는 선택은 선택지 정확히 3개 | 14쪽 | 뷰 `v_check_affection_choice_three` (내보내기 때 0행이어야 통과) | **승인 2026-11-25**. SQLite CHECK는 줄 수를 못 세서 내보내기 검사로 막음 |
| 성격 선택 = 한 축의 반대 두 극 + 중립 1 | mbti-criteria | 뷰 `v_check_personality_choice_shape` | mbti-criteria 승인 대기 |
| 경로 선택 경계는 하나 | 14쪽 (중간고사 후 한 명) | 부분 UNIQUE 인덱스 | 걸림 |
| 효과 대상은 그 사건의 effect_target 배역만 | p2_core | 내보내기 검사 (테이블 사이 비교) | 구현 때 |

**현재 원고와 충돌:** 시험 적재 결과, 호감 효과가 있는데 선택지가 3개가 아닌 선택이 9개다. `p3.saeyan.a01`, `a02`, `a03`, `a05`, `a07`, `a08`, `a10`, `a12`(각 2개)와 `p3.saeyan.project`(7개)다. 이 원고를 고치기 전까지는 내보내기가 실패한다. 원고 수정은 이 스키마 작업의 범위가 아니다.

## 5 시드 형식 (승인: 표마다 JSONL)

`db/seed/<table>.jsonl` 파일에 한 줄당 한 행을 둔다. 열 이름은 schema.sql과 같다. 행 순서는 PK 순서로 고정해서 git diff에 바뀐 행만 보이게 한다. 시드 형식 10부터 배역 이름과 현재 멤버가 `cast` 열이 아니라 `member_name`과 `cast_member_assignment`에 있다. 스키마가 기대하는 한 줄은 아래와 같다. 지금 저장소 시드는 10이다.

```jsonl
{"id":1,"seed_format_version":11}
{"cast_id":"cast.01","role_mbti":"ENFP","speaker_id":"saeyan","actor_id":"actor.saeyan","assignment_kind":null,"assignment_status":"pilot_provisional","display_order":1}
{"cast_id":"cast.01","seq":0,"member_id":"M01","status":"approved","reason":"initial import","decided_on":"2026-11-25"}
{"member_id":"M01","kind":"full","locale":"ko","text":"새얀"}
```

```jsonl
{"effect_id":1,"option_id":"p3.saeyan.meet.choice.lake","on_complete_event_id":null,"seq":0,"kind":"affection","scope":null,"cast_id":"cast.01","amount":5,"world_flag_id":null,"relationship_flag_id":null,"clue_id":null,"value":null}
```

`condition`과 `effect`의 정수 ID는 시드 안에서만 안정적이면 된다. 게임에는 나가지 않는다.

## 6 가져오기 · 내보내기 · 왕복 검증 (구현: [tools/yeardb.py](tools/yeardb.py), [tools/migrate.py](tools/migrate.py))

1. **최초 1회 가져오기 (2026-11-25 실행, `import`는 은퇴):** 지금 게임이 쓰는 `game/data/year.json`에서 시드 파일을 만들었다. 원고 `phase3-saeyan-year/data/saeyan-year.draft.json`과 overlay는 SHA로 잠긴 출처로 남기고 지우지 않는다.
2. **시드 형식 이동 (`migrate.py`):** 기본적으로 이동 뒤 개발 채널에서 생성되는 모든 파일이 현재 런타임 파일과 바이트까지 같아야 한다. 실패하면 시드 파일을 원래 바이트로 되돌린다. 게임 출력 변경을 의도한 이동 모듈은 `OUTPUT_CHANGE = True`를 선언한다. 이 경우에도 빌드·규칙 검사·모든 파일 생성은 수행하지만 현재 런타임 파일과 비교하지 않는다. 성공하면 `OUTPUT_CHANGED run: python3 db/tools/yeardb.py export`가 출력된다. 개발자는 같은 PR에서 이 명령으로 런타임 파일을 재생성해 커밋하고 `yeardb.py check`와 `scripts/local_verify.sh`를 실행한다. v1 이동 체인의 출력까지 바뀌는 경우에만 `db/tests/fixtures/phase1_runtime/`를 재생성하고 PR에 그 사실을 적는다.
3. **적재 (`build`):** schema.sql을 실행하고 시드를 한 트랜잭션으로 넣는다. 시드 형식이 스키마와 다르면 `S001`로 멈추고 migrate를 안내한다. `PRAGMA defer_foreign_keys`로 순환 참조(사건↔경로, 조건↔선택지)를 커밋 직전에 한꺼번에 검사하고, 실패하면 어느 표의 몇 번째 행인지 알려 준다.
4. **내보내기 (`export`):** 레코드 종류마다 키 순서표를 두고 `extra_json` 키를 원래 자리에 끼워 넣는다. 이름 토큰은 이 단계에서 글자로 풀어 쓴다. `compile_year.py`와 같은 형식(`json.dumps(ensure_ascii=False, indent=2)+'\n'`)으로 `year.json`과 actor JSON을 쓴다. 쓰기 전에 다음을 검사한다.
   - `foreign_key_check` 결과가 비어 있어야 한다.
   - 규칙 뷰가 [pending_rule_exceptions.json](pending_rule_exceptions.json) 목록과 정확히 같아야 한다. 새 위반이 생기면 실패하고, 고쳤는데 목록에 남아 있어도 실패한다.
   - 연간 범위 카탈로그는 `p2_core.compile_catalog`를 통과해야 한다.
   - 자산 파일이 있고 해시가 맞아야 한다. 출시 채널(`--channel release`)은 사용 중인 자산 권리가 `cleared_for_release`여야 한다.
5. **왕복 검사 (`check`):** 내보낸 텍스트가 `year.json`과 모든 actor JSON(`saeyan_actor.json`, `lua_actor.json`, `actors.json`)과 바이트까지 같아야 통과한다. 연간 `year.json`이 다르면 예전처럼 `FAIL:` 줄을 남긴다. `scripts/local_verify.sh`가 `compile_year.py --check` 바로 뒤에 이 검사를 돌린다.
6. **영향 (`impact ID`):** 그 ID를 가리키는 시드 행을 문장·메모·자산·규칙 등으로 묶어 보여 준다. 구조 지문 목록이 오기 전에는 경로·달력 같은 행은 `unclassified`로 둔다.
7. `build_annual_module.py`와 그 뒤 단계는 바뀌지 않는다.
8. **CSV (`export-csv`):** 감정/함정/단계/점검/사건 목록과 README 여섯 파일을 쓴다. 기본 칸은 `db/export/csv/`이고 저장소에 미리 만들지 않는다. 사다리·점검·단계 뜻 표는 지금은 비어 있다. 함정 표는 등록부에서 채운다.
9. **등록부 다시 가져오기 (`sync-registry`):** `db/imports/mbti-registry/`는 mbti-criteria가 준 읽기 전용 입력이다. 도구는 이 칸을 고치지 않는다. 새 스냅샷은 `--dir`로 주고, 해시가 바뀌면 `--source-commit`이 필요하다.

**실행 결과 (2026-11-25, 이 Mac, 시스템 Python 3.14.8, SQLite 3.53.4)**

- `yeardb.py check`: 첫 실행에서 바이트 일치였다.
- `scripts/local_verify.sh` 기본 모드: 전체 통과. Ren'Py lint와 실행(`--lint`/`--launch`)은 돌리지 않았다.
- 시드 복사본으로 만든 실패 사례 6가지가 모두 기대대로 잡혔다.
  - 호감 +10: CHECK에서 실패.
  - 없는 화자: FK에서 실패.
  - 표정 50: CHECK에서 실패.
  - 예외 목록에 고쳐진 항목이 남음: 규칙 검사에서 실패.
  - 선택지 하나 삭제: 그 선택지를 가리키던 조건·효과가 FK에서 실패.
  - 대사 한 줄 수정: 내용 차이로 잡힘.
- 시험 스크립트는 작업용 임시 폴더에서 돌렸고 커밋하지 않았다.

**정본 전환 주의:** 시드를 처음 고쳐 `year.json`을 다시 내보내면 `compile_year.py --check`가 실패한다. 그 변경 PR에서 compile 단계를 은퇴시켜야 한다. 그 전에 결정 기록이 필요하다(9절 1번).

## 7 RunState와 테이블 맞추기 (제안, 세이브 변경은 별도 결정)

지금 RunState(`schemaVersion` 4)는 이미 대부분 테이블 모양이다.

| RunState 키 | 테이블 |
|---|---|
| 최상위 스칼라 (`runID`, `revision`, `mode`, `player`, `buddy.bond`, `route`, `ending`, `token`…) | `run` 1행 |
| `relationships[cast].affection` | `relationship` |
| `relationships[cast].flags` | `run_relationship_flag` |
| `flags` / `mystery.clues` | `run_world_flag` / `run_clue` |
| `occurrences` + `completedOccurrences` + `completedEvents` | `event_occurrence` (`completed_seq` 순서로 두 목록을 다시 만듦) |
| `receipts` | `decision_receipt` |
| `transcript` | `run_transcript` |
| `processedBoundaryIDs` | `run_boundary_done` |
| `cursor.returnPoint`, `lastChanges` | `run`의 JSON 열 |

**제안 A (권장, 2주 범위):** 세이브 dict 모양은 그대로 둔다. QA 도구에 `runstate_to_rows` / `rows_to_runstate` 변환만 두고 왕복 일치(dict → 행 → dict)로 검증한다. 세이브 호환은 바뀌지 않는다.

**제안 B (나중):** 세이브 dict를 테이블 이름 → 행 목록 모양으로 바꾼다. `schemaVersion` 5와 이전 세이브 이전 처리가 필요하다(`.agents/skills/game-save-migration`).

어느 쪽으로 갈지는 **열린 결정**이다.

## 8 형제 세션과 겹치는 칸

| 세션 | 받은 것 (2026-11-25 인계 노트) | 스키마 반영 | 남은 것 |
|---|---|---|---|
| mbti-criteria (`claude/mbti-trait-criteria-7e168f`, 9f6f77d) | 8극 표, 선택지당 극 1개, +5/−5/0, `choice_family`, 히로인 MBTI는 `cast.role_mbti` 하나 | `personality_pole`, `choice_option.appeal`, `rule_pole_affection`, `choice.choice_family`, 모양 검사 뷰 | 그 세션 결정 D1–D7 (특히 D5 2지선다 활동, D6 조건 파라미터 이름)이 나오면 다시 맞춤. `type_criteria` 집필 참고문은 DB에 넣지 않음 (계산에 안 씀) |
| casanova-eye (`claude/casanova-eye-564f3d`, f5b978f) | 새 저장 칸 없음. 기존 플래그·호감·`role_mbti`로 계산 | 뷰 `v_casanova_eye` | 60–79·100 단계 이름 → `expression_stage.label`, 허브 추가 정보 → `cast_info_reveal` |

두 세션의 내용은 아직 각자 브랜치의 설계 후보다. 승인되면 위 칸의 모양을 그 결과에 맞춘다.

## 9 결정 상태

**승인 (Founder, 2026-11-25 이 세션)**

- 호감 효과가 있는 선택은 선택지 정확히 3개. 내보내기 검사로 막고, 이야기용 2지선다는 둔다.
- 표정 5단계 0·20·40·60·80. 100은 80 표정.
- 호감·유대 변화량은 스키마 CHECK로 고정.
- 시드 정본은 표마다 JSONL. `.db`는 재생성.

- 관계 그림과 schema.sql 전체 승인, 가져오기·내보내기 구현 진행 (2026-11-25).

**열린 결정**

1. `docs/DECISIONS.md`에 새 결정 기록: 2026-10-10 "DB 없음"을 대체하고, 콘텐츠 정본을 `db/seed/`로 옮기며 `compile_year.py`를 은퇴시키는 시점. 이 세션은 `DECISIONS.md`를 고치지 않았다.
2. RunState 맞추기: 제안 A(세이브 그대로) vs 제안 B(세이브 모양 변경).
3. 14쪽 색표 256칸 옮겨 적기와 축 방향 확인 (원문 예: 플레이어 ENTJ → 히로인 INFP = 40).
4. 선택지 3개 위반 9건의 원고 수정 담당과 시점.
5. 방 허브 자리 테이블(`location`, `quest`, `item`, `memory_fragment`, `cast_info_reveal`)을 2주 프로토타입에 넣을지.
6. 유대 변화 단위: 기획서에 없음. 지금은 year.json 값 ±5·±10.

## 10 규칙을 어디에 고치나

한 규칙을 여러 화면에 복사하지 않는다. 고칠 곳은 아래 하나다.

- 호감 점수가 한 번에 얼마나 바뀌는지는 `effect` 표와 스키마 CHECK다. 에이전트가 제안한 숫자는 최종 점수가 아니다.
- 후보가 되려면 호감이 얼마여야 하는지는 `ruleset` 한 줄의 `candidate_threshold`다.
- 호감이 바뀌는 선택에 선택지가 몇 개인지는 내보내기 검사 뷰다. 아직 고치지 못한 9건만 [pending_rule_exceptions.json](pending_rule_exceptions.json)에 있다. 새로 쓴 비트는 F161이 선택지 3개를 본다.
- 감정 태그 일곱 개는 `emotion` 표다. 에이전트가 붙인 태그는 `review edit-tag`로 고친다. 태그가 허용하는 점수는 `emotion.allowed_deltas`다. 최종 호감 점수는 규칙 표 값이다.
- 말투 변형은 `line_variant`다. 기본 문장은 `event_line.base_tier`다. 패킷의 `speechTiers`와 `event_month`는 사건 시스템 범위 파일에서 온다.
- 함정 값은 `type_trap` 표에서 찾는다. 히로인 유형과 비트의 상황 태그와 선택지의 하는 일이 맞는 행이 있으면 그 값이 규칙 점수다. 에이전트 숫자는 최종 점수가 아니다.
- 선택지가 다음 비트로 가는지 사건이 끝나는지는 `choice_option.flow`다.
- 게임이 아직 읽지 않는 진행 플래그는 `relationship_flag.runtime_ready=0`이다. `year.json`에 나가지 않는다.
- 배역이 화면에 쓰는 이름은 `member_name`이다. 그 배역만 다른 이름을 쓰려면 `cast_name_override`다. 대사 안의 `{cast:cast.01|은}`은 내보낼 때 이 이름으로 풀린다.
- 누가 그 배역을 맡는지는 `cast_member_assignment`에서 승인된 가장 큰 순번이다.
- 서 있는 그림과 배경·소리는 `asset` / `asset_revision`이다. 지금 배역이 쓰는 칸은 `cast_asset`이다. 초상 파일은 `MIYEONSI_HIGHLIGHT_STORAGE` 아래이고, 게임 화면 교체는 이 단계의 시드에 연결하지 않는다.
- 지운 ID를 다시 쓰지 못하게 막는 것은 `retired_id`다. 엔딩 장면 ID는 지우지 못한다.
- 에이전트 반응을 시드에 넣는 것은 `agentq.py review approve --write-seed`다. 점수는 항상 규칙 표가 계산한 값이다. 오래된 승인은 `review stale`로 보고, 직전 승인으로 돌리려면 `review revert`다.

## 11 구현 상태와 다음 단계

끝남 (2026-11-25):

- `yeardb.py`의 build / export / check / impact / export-csv / sync-registry. `import`는 시드 형식 5에서 은퇴.
- `migrate.py`와 `db/migrations/001`–`011` (시드 형식 1→12). 지금 저장소 시드는 11이고, 검토자가 migrate 011을 돌린 뒤에 커밋한다.
- 이름 토큰, 배역↔멤버, 자산·초상, 묘비, 비트, 감정, 진행 규칙, `runtime_ready` 플래그, 함정 등록부, 영향 목록, 내보내기 검사 A001–A004·A101–A105·F160–F172·T002–T003.
- `agentq.py` 대기열 판 3 (`heroine_reaction.v3`). `review edit --tier` / `review stale` / `review revert` / `review edit-tag`. 성격 템플릿 사건은 대사만 쓰고 효과 행은 쓰지 않는다. 패킷 판 2 거절 코드 I301·I303, 승인 재계산 거절 코드 R302·R304.
- 시드 최초 가져오기.
- `local_verify.sh` 연결.
- 기능명세·요구·아키텍처·인덱스 문서 갱신.

다음:

1. 결정 기록(9절 1번) 뒤, 첫 시드 집필 PR에서 `compile_year.py` 단계를 은퇴시킨다. `build_pc.sh`도 `yeardb.py export`를 쓰도록 바꾼다.
2. 선택지 3개 위반 9건의 원고를 고친다. 고칠 때마다 예외 목록에서 하나씩 지운다.
3. mbti-criteria가 승인되면 `choice_option.appeal` 시드와 `choice_family='personality'`를 채운다. 그 값을 `year.json`으로 내보내는 방식은 그 세션의 D1 결정을 따른다.
4. 색표 256칸을 `mbti_affinity` 시드로 옮긴다. `year.json`으로 내보내는 방식은 그때 정한다.
5. 함정 비트의 상황 태그와 `choice_option.intent_id`는 event-system이 채운다. 힌트·수첩 초안은 시드 메모이고 게임에 나가지 않는다.
5. RunState 맞추기(제안 A)의 QA 변환기는 열린 결정 2번이 정해진 뒤에 만든다.
6. `003_review.jsonl`의 「새얀이」 73건과 「새얀이야」 2건은 사람이 분류한다.

- 2026-12-01 생성 틀 PR 10(F175): 시드 판 20. 마이그레이션 019가 `emotion_override`(묶은 검토의 감정 고침, 규칙이 먼저 읽음)를 만든다. 내보내기 바이트는 같다.
- 2026-12-01 생성 틀 PR 11(F175): `python3 db/tools/agentq.py [--seed-dir <dir>] emotion list [--event E]` · `emotion revert <id>` · `emotion redo --event E` — 묶은 검토 v5의 감정 고침 기록·되돌리기·한 번 다시 하기.
- 2026-12-01 생성 틀 PR 12(F176): v10 줄은 `gate review` 한 번(`manuscript_gate.v6`)이 판정·고친 줄·감정을 낸다. `gate read`는 v10에서 건너뛴다(`--unit candidate`로 한 줄만 다시 읽기).
- 2026-12-01 F177 · F178: 생성 틀 프롬프트 새 판(사건 카드 v2 · 본문 계획 v2 · 선택지 카드 v3 · 카드 검토 v4 · 대사 v11 · 검토 v7)이 낱말 고르기 규칙(`word-choice`)을 받는다. 마이그레이션 020(시드 판 21): `emotion.enabled`, 서운함 · 설렘만 켬.
