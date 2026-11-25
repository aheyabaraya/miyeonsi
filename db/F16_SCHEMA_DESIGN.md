# F16 콘텐츠 표 설계 (db-schema 몫)

작성 2026-11-25 · 상태 **표 모양 승인(Founder, 2026-11-25, J1–J7), 구현 명세 뼈대 작성** · 근거: 마스터 플랜 F16. 표 모양 원문은 event-system의 `docs/design/event-system/db-shapes.md`(브랜치 `claude/event-system-design-b31e13`, 커밋 `ca9316c`·`325dfeb`)다.

## 1 Founder 결정 (2026-11-25 이 세션)

| ID | 결정 |
|---|---|
| J1 | db-shapes.md의 표 모양을 그대로 스키마에 넣는다: 비트(`template_beat`), 비트별 선택(choice PK = 사건+비트, 옛 사건은 `<event_id>.b0`), 선택지의 극 태그·편듦·달래기·흐름, 관계 품질 고정값, 기억 쓰기·읽기, 사건 결론 대사·기억 선언, 열림 조건과 「또는」 길, 단계 사다리 틀과 칸, 등장 규칙과 후보, 결론·이탈 규칙 1행, `ending.kind`의 `bad_early`, 감정·기억 한마디 |
| J2 | 기획서에 없는 확장 규칙은 제안값으로 시작한다. 사건 결론: 점수 합 +5 이상이면 좋음, −5 이하면 실망. 이탈: 실망 2번 연속, 또는 호감 20을 찍은 뒤 0. 되돌리지 않는다. 80점 예산 검사 결과를 보고 다시 정한다 |
| J3 | F17(EV28·EV29)을 같은 묶음으로 넣는다. `relationship_checkpoint(event_id, keep_min, contender_min)`: 5월 공통 사건 끝 (20, 없음), 7월 끝 (40, 60). 10월 경계는 기존 80 규칙이다. 결과 플래그는 `cut`(탈락, 되돌리지 않음)과 `contender`(메인 후보군)이고, 만난 히로인 모두에게 적용한다. 감정 정의 표 `emotion` 7행(점수 이동, `lifetime`): `hurt`는 `next_choice`(다음 선택 한 번), 나머지 여섯은 `event`(사건 끝에서 꺼짐). 「실망 연속 2번 이탈」과 별개다 |
| J4 | 단계 맞춤(EV30~EV33)과 감정 이동 한마디(EV34)를 같은 묶음에 넣는다. 반응 칸 키 = (사건, 비트, 선택지, 히로인, 단계 0/20/40/60/80 또는 공통). 핵심 비트(`template_beat.stage_split`)만 단계별 행을 둔다. 새 표 `stage_tail_line`(히로인, 단계, 결과 +5/0/−5), `emotion_line`에 단계 열, `emotion_shift_line`(히로인, 감정, 이동 종류). 감정마다 이동 종류는 하나이므로 FK로 묶는다. `event_presence_rule.min_affection`: 5월 20, 7월 40, 10월 75. 표정은 「단계+감정 → 단계 → 기본」 순서로 대체하고, 빈칸은 히로인당 한 줄 요약으로 경고한다. 말로 반응하는 히로인 최대 2명(EV35)과 표정 바뀌는 시점(EV36)은 런타임 규칙이라 비트 칸을 더하지 않는다 |
| J5 | 설계 CSV(EV37)는 시드에서 만든다. Founder가 직접 보고 관리하는 대장이라 **읽기 쉽게** 만든다: 한국어 머리줄, 기계용 값은 쉬운 말로(예: `capPositive` → 「+5가 0이 됨」), ID는 맨 뒤 칸, 엑셀에서 바로 열리게 UTF-8 BOM. 뜻·출처 같은 설명은 시드의 메모 열로 둔다(게임은 읽지 않음). 폴더 안내 파일에 「시드에서 만들어진다, 고치려면 시드를 고친다」를 적는다. 시드 대상은 점검·감정·단계·사건 목록이고, 경우의 수·시나리오·결정 목록은 계획용이라 시드 대상이 아니다 |
| J6 | F20 말투 변형을 권장안대로 넣는다(Founder: year.json 검토 후 괜찮으면 권장안대로). 변형 표 하나 `line_variant(line_id, speech_tier ∈ polite/casual/close, text, text_key)`. 기준 대사는 각 줄 표에 두고 말투 단계를 `base_tier`에 적는다. 변형 표에는 나머지 단계만 둔다. 대사를 가진 표들(반응·장면 대사, 단계 꼬리, 감정 이동 한마디, 감정·기억 한마디)은 겹치지 않는 줄 ID를 쓴다. 배역 표에 `relation`(peer/senior/ta)을 더한다. 에이전트 패킷에 `month`, `relation`, 닿는 말투 단계 목록을 넣는다(event-system 계산기). 검사는 voice-rules `check_variants`. 감정 종류는 고정 CHECK 대신 감정 표를 기준으로 검사한다(당황·화남 후보는 감정 표 행으로 추가). year.json 검토 결과는 [YEAR_JSON_REVIEW.md](YEAR_JSON_REVIEW.md) |
| J6a | F22(EV42, Founder): 말투 변형은 해요체·반말 두 수준만이다. `speech_tier`·`base_tier` 값은 `polite`·`casual` 둘이고 `close`는 넣지 않는다. 애교는 반말 대사 안의 꾸밈이라 따로 행이 없다. J6의 「polite/casual/close」를 대체한다 |
| J7 | F23(EV40·EV41, Founder): 함정은 「맞바꿈 계산」이 아니라 「표에서 값 찾기」다. 표 이름은 `type_trap`(Founder 선택: 함정 행은 히로인이 아니라 MBTI 유형에 붙는다, F14). 행 = (`trap_id`, `mbti`, `situation_tag_id`, `intent_id`, `delta` −5/0/+5, `emotion_tag` 선택, `type_doc_ref`, `hint_text_key`, `journal_text_key`). `axis` 없음. 새 표 `option_intent`(`intent_id`, `situation_tag_id`, `label`), 새 칸 `choice_option.intent_id`(함정 비트의 관계 품질 선택지만). 반응 초안의 `rule_trap_id`는 「값을 정한 함정 행」. 내보내기 검사: 이길 길(함정 비트에서 등장 히로인마다 +5 선택지 하나 이상, 함정 적용 뒤), 예상과 반대(함정 값 = 기본값이면 경고), 개수 상한(04 T2), 근거 필수. `situation_tag_id`는 mbti-criteria 등록부가 생길 때까지 FK 없는 글자. 구현은 F16 구현을 들인 뒤 같은 순서로 한다 |
| J7a | 상황 태그 등록부가 생겼다(mbti-criteria `claude/mbti-trait-criteria-7e168f` 커밋 `44a97e5`, `docs/research/mbti/registry/situation_tags.json` 정본, `registryVersion` 1, 상황 태그 21개·하는 일 63개). F23 구현 때 `situation_tag`와 `option_intent` 시드 표를 이 파일에서 가져오는 마이그레이션을 둔다. `type_trap.situation_tag_id`, `option_intent.situation_tag_id`, `template_beat.situation_tag_id`는 FK로 묶는다. 시드에는 등록부의 판과 sha256을 적고, 등록부 판이 바뀌면 다시 가져온다. 등록부 주인은 mbti-criteria다 |
| J7b | 함정 시드 원본은 mbti-criteria 커밋 `3bb1736`의 `docs/research/mbti/registry/type_traps.json`(44행, 14유형, sha256 `6e1eafaa…`, 생성물: 유형 문서 7.5절에서 만든 것)과 `situation_tags.json`(판 1, sha256 `a06cc3d4…`, `44a97e5`와 같음)이다. F23 마이그레이션이 두 파일의 판·sha256을 시드에 적고 가져온다. 열 대응: J7 열 그대로 + `evidence`(git 밖 원자료 줄 위치, 문장 없음)는 메모 열. `hint_text_draft`·`journal_text_draft`는 작가용 초안이라 메모 열로만 두고 게임에 내보내지 않는다. 실제 문장은 `hint_text_key`·`journal_text_key` 대사로 따로 승인받아 들어온다 |

## 2 DB 쪽 원칙

- 결론 결과·점수·이탈 상태는 시드에 적지 않는다. 내보낼 때와 게임에서 계산한다(R4).
- 결론·감정·기억·흐름·이탈은 관계 플래그다. 새 조건 종류는 만들지 않는다. 사건마다 생기는 플래그(`concl.<사건>.good/.bad`)는 내보낼 때 사건 목록에서 만든다.
- 「다음 비트로 / 사건 끝 / +5면 다음 비트」 세 값(`flow`)은 ingest 패킷에도 그대로 넘긴다([INGEST_SPEC.md](INGEST_SPEC.md) 13절).
- 표 추가는 변경 관리 마이그레이션 체인의 다음 번호(006~)로 넣는다. 순서는 db-shapes.md 7절이다: M1 → 비트·선택지·흐름 → 결론·이탈·사다리·등장 → 관계 플래그. 단계마다 `year.json`과 actor JSON 바이트 일치를 확인한다. 새 표는 처음에 비어 있어 게임은 바뀌지 않는다.
- 게임이 새 표를 읽는 일(P1·P2·P5·P6, 등장 순위)은 runtime-contract 몫이다.

## 3 진행

구현 명세 뼈대 → Codex 구체화 → 검토 → Grok 구현 → 검토. 변경 관리 구현을 들인 뒤에 시작한다(같은 파일).
