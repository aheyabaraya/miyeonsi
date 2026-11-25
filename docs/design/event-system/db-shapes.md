# F16 표 모양: db-schema 세션 전달용

Status: supporting (설계 후보, Founder 확인 전. 스키마 반영은 db-schema가 하고 Founder에게 먼저 보인다)
Domain: design · Type: spec · Audience: internal
작성: 2026-11-25, event-system 세션. 로직 정본은 [README.md](README.md)(F16판).

db-schema가 물은 다섯 가지에 답한다. 기준은 `db/schema.sql`·`db/INGEST_SPEC.md` 13절(브랜치 `claude/db-schema-design-43edee` 커밋 `9e07c84`). 이미 정한 것(반응 칸 키 = 사건·비트·선택지·히로인, 감정 꼬리표 하나, R4 점수 비저장, `db/migrations` 체인)은 그대로 따른다. 열 이름은 제안이고 db-schema가 최종으로 정한다.

## 0. 원칙: 새 조건 잎 없이 간다

결론·감정·기억·흐름·이탈은 모두 **관계 플래그**로 회차 상태에 남긴다. 그러면 열림 조건은 지금 `condition` 나무(`all`/`any`/`not` + `flag`·`affectionAtLeast`·`completedEvent`)로 다 쓸 수 있다. `outcomeIs` 같은 새 잎은 **필요 없다**. 세이브 모양(`relationships[h].flags`)도 그대로이고 플래그 ID 목록만 늘어난다.

새로 필요한 런타임 능력은 두 가지뿐이다(`runtime-contract` 몫, README 8절 P5·P6).

- P5: 사건 시작 때 등장 히로인의 호감을 남겨 결론(점수 합)을 계산.
- P6: 사건 열림(`availability`)에 일반 조건 나무 하나를 허용.

등장 순위(5.3)는 정적 조건으로 다 표현되지 않아 열거형 정렬 키 하나가 런타임에 필요하다.

## 1. 사건 결론

| 표 | 열 | 비고 |
|---|---|---|
| `rule_event_outcome` (1행) | `good_min_sum` 5, `bad_max_sum` −5 | 판정식의 유일한 값. 합 ≥ 5 → 좋음, ≤ −5 → 나쁨, 그 밖 → 보통. 사건에 등장하지 않은 히로인은 보통 |
| `event_outcome_line` | (`event_id`, `cast_id`, `outcome` ∈ good/same/bad) PK, `line_id` FK → 대사 | 결론 대사 한 줄. 나인기 정리나 그 히로인 마지막 한마디 |
| `event_memory_flag` | (`event_id`, `relationship_flag_id`) PK, 사건당 ≤3 검사 | 그 사건이 켤 수 있다고 선언한 기억 |

**판정식 위치:** 규칙 값은 `rule_event_outcome` 한 행. 계산 코드는 `db/tools/eventsys/conclude.py`(제작 검사)와 런타임 `_complete_event`(P5) 두 곳에 같은 식으로 두고, 계산기 시험이 둘을 대조한다. 시드에는 결론 결과를 적지 않는다(R4).

**회차 상태에 남는 것(관계 플래그, 내보낼 때 사건마다 생성):**

| 플래그 | 뜻 |
|---|---|
| `concl.<event_key>.good` / `.bad` | 그 사건 결론. 둘 다 거짓이면 그대로(또는 미등장) |
| `emo.<emotion_id>` | 사건 **안에서** 켜진 감정(04 1.4). 사건 끝 `onComplete`에서 모두 끔. `hurt`는 다음 선택 한 번에 쓰이면 그 묶음에서 끔(EV28) |
| `endemo.<emotion_id>` | 끝 감정(04 1.6). 사건 끝에 켜져 있던 감정 하나를 옮겨 적음. 점수를 옮기지 않고 열림 조건으로만 읽음 |
| `mem.<memory_id>` | 기억 |
| `trend.down1` | 직전 등장 사건의 결론이 실망 |

플래그는 `relationship_flag` 행으로 등록한다. 수: 프로토타입 공통 사건 4 × 2 + 사건 안 감정 7 + 끝 감정 7 + 기억 4 + 흐름·이탈 3 = 29.

감정 꼬리표는 반응 칸의 `emotion_tag`(INGEST 13절)와 같은 값이다. 어느 반응에 어떤 꼬리표가 붙는지는 유형 문서 7절 표(mbti-criteria)가 정하고, 컴파일러가 그 표로 묶음마다 켤 `emo.*`를 정한다. 에이전트 출력 꼬리표가 표와 다르면 `tag_status`로 걸린다.

## 2. 사건 열림 조건

| 표 | 열 | 비고 |
|---|---|---|
| `event.open_condition_id` | FK → `condition` NULL | 새 열. 기존 `not_before`·`not_after`·`requires_*`와 **AND**. P6 |
| `event_open_alt` | (`event_id`, `seq`) PK, `condition_id` | 「또는」으로 여는 길(예: 기억 열쇠). 내보낼 때 `any(open_condition, alt…)`로 합침 |

조건 예(모두 지금 잎으로):

```
사다리 2칸(루아):   all( flag rel cast.04 met,
                        not flag rel cast.04 dropped,
                        completedEvent ladder.cast.04.1,
                        affectionAtLeast cast.04 40 )
기억 열쇠(사다리 1): flag rel cast.04 mem.m03_walk          (event_open_alt)
화해 사건:          flag rel cast.04 endemo.sulk
흔들림 경고 한마디:   flag rel cast.04 trend.down1             (대사 노드 조건)
```

## 3. 단계 사다리

| 표 | 열 | 비고 |
|---|---|---|
| `ladder_template` | (`ladder_template_id`, `rung`) PK, `order_key` INT(100 간격), `min_affection` ∈ {0,20,40,60,80}, `beat_count` 0~3(0 = 다른 사건 안에서 처리), `kind` ∈ (`meet`,`stage`,`special`) | 16명 공통 틀. 프로토타입: 0 meet(공통 사건 안, `beat_count` 0) / 1 stage 20 (`beat_count` 2) / 2 stage 40 (2) / 3 stage 60 (2) / 4 special 80(= 10월 경계·루트 진입, 비트는 루트 틀이 정하므로 0). 문턱은 EV26(Founder 확인 대기) |
| `ladder_rung` | (`cast_id`, `rung`) PK, `event_id` UNIQUE FK, `ladder_template_id` | 히로인별 실제 사건. 사건 `type`은 `activity`(일정 칸에서 고름, 16~17쪽) |

내보낼 때 `ladder_rung` 사건의 `open_condition`을 2절 모양으로 자동 생성한다(만남 ∧ 이탈 아님 ∧ 앞 칸 끝 ∧ 호감 ≥ 문턱). 손으로 적지 않는다. 새얀은 기존 활동 12개를 사다리로 보며, 기존 사건에 열림 조건을 덧붙이지 않는다(51사건 그대로).

## 4. 이탈

| 표 | 열 | 비고 |
|---|---|---|
| `rule_dropout` (1행) | `consecutive_bad` 2, `floor_after_reached` 20, `reversible` 0 | 나쁨 결론 연속 2번, 또는 호감 20 이상을 찍은 뒤 0 |
| `ending` | `kind`에 `bad_early` 추가 | 히로인별 이별 장면 |

**언제 생기나:** 사건 완료(`onComplete`, P2·P5)에서. 실망이면 `trend.down1`이 이미 켜져 있을 때 `dropped`를 켜고, 아니면 `trend.down1`을 켠다. 좋음이면 `trend.down1`을 끈다. 그대로는 바꾸지 않는다. 같은 자리에서 `reached20`(호감 ≥ 20을 한 번이라도 찍음)을 켜 두고, `reached20` ∧ 호감 0이면 `dropped`를 켠다.

**무엇을 막나:** 공통 사건 등장 후보(`event_slot_candidate` 기본 조건에 `not dropped`), 사다리 칸 열림, 화해 사건, 10월 경계 후보(`query_route_candidates`, P7), 일정 메뉴. 내보내기 검사: 어떤 효과도 `dropped = false`를 쓰지 못한다(되돌리지 않음).

**회차 상태:** 관계 플래그 `dropped`, `trend.down1`, `reached20`. 저장 모양은 그대로다. Part B 표(설명용)에는 기록 행 `run_dropout`(`run_id`, `cast_id`, `occurrence_id`, `reason` ∈ (`consecutive_bad`,`fell_to_zero`))을 두어 수첩·회상에 쓴다. 이 행은 플래그와 `transcript`에서 다시 만들 수 있는 파생 기록이라 세이브의 정본이 아니다.

### 4.1 월별 점검 (EV29)

| 표 | 열 | 비고 |
|---|---|---|
| `relationship_checkpoint` | `event_id` PK(그 공통 사건이 끝날 때 점검), `keep_min` NULL, `contender_min` NULL | 프로토타입: 5월 (20, NULL), 7월 (40, 60), 10월 경계는 기존 경계 규칙 80. 값은 Founder 결정(EV29) |

회차 상태: 관계 플래그 `cut`(탈락, 되돌리지 않음), `contender`(유력). 사건 `onComplete`에서 등장 여부와 상관없이 **만난 히로인 모두**에게 적용한다(점검은 시간이 지났다는 뜻이라 그 사건에 안 나온 히로인도 본다). `cut`은 `dropped`와 같은 곳을 막는다. 경계 후보는 `not cut ∧ not dropped ∧ 호감 ≥ 80`. 내보내기 검사: `cut = false`를 쓰는 효과 금지.

## 5. 비트·선택지·등장

### 5.1 비트와 선택 (M1)

| 표 | 열 | 비고 |
|---|---|---|
| `template_beat` | `beat_id` PK(안정), `event_id` FK, `order_key` INT(사건 안 UNIQUE, 100 간격), `location_id` FK, `season`, `weather`, `time_of_day`, `situation_tag_id` NULL, `focus_from_beat_id` NULL | 계절·날씨·시간대·장소는 비트 속성(F15 (6)). 갈래가 아니다. `focus_from_beat_id`: `@focus` 자리를 넘겨주는 비트. NULL이면 같은 사건에서 `order_key`로 바로 앞 비트(프로토타입은 모두 이 경우) |
| `choice` | **PK (`event_id`, `beat_id`)**, `choice_id` UNIQUE, `prompt`, `choice_family` ∈ (`personality`,`authored`,`memory`) | M1. 옛 51사건은 `beat_id = '<event_id>.b0'` 하나 |
| `choice_option` | `option_id` PK, (`event_id`, `beat_id`) FK, `display_order`, `appeal` NULL, `favors_slot` NULL, `soothe_for_emotion` NULL, **`flow`**, `requires_condition_id`(옛 사건) | 비트당 정확히 3행(검사 뷰, 옛 위반 9개는 기존 예외 목록) |
| `beat_option_authored` | (`option_id`, `slot`) PK, `amount` ∈ (−5,0,5) | 관계 품질 고정값(규칙 입력) |

`situation_tag` 등록부의 주인은 mbti-criteria(04 T5: 유형 문서의 교차 주의에서 뽑아 확정). DB는 그 목록을 시드로 받아 FK를 건다.
| `beat_option_memory` | (`option_id`, `relationship_flag_id`, `mode` ∈ (`write`,`read`)) PK | 읽기 ≤2, 사건 쓰기 ≤3 |

**`flow` 값:** `next_beat` | `end_event` | **`next_if_positive`**. 세 번째는 15쪽 데이트 권유 모양이다: 그 비트 상대(`@focus`)의 Δ가 +5면 다음 비트, 아니면 사건 끝(「나 일이 있어서, 다음에」). INGEST_SPEC 13절의 CHECK(두 값)에 이 값을 더해 달라. 에이전트 패킷에는 그대로 넘기고, 반응은 거기에 맞춰 쓴다. 옛 51사건은 모두 `end_event`.

### 5.2 반응·한마디 칸

| 표 | 열쇠 | 비고 |
|---|---|---|
| 반응 칸(INGEST 13절 그대로) | (`event_id`, `beat_id`, `option_id`, `cast_id`) + `emotion_tag` | 감정은 꼬리표 하나. 갈래 아님 |
| `emotion_line` | (`cast_id`, `emotion_id`) PK | 감정 한마디. 조건 붙은 대사 노드로 펼침 |
| `memory_line` | (`cast_id`, `relationship_flag_id`) PK | 기억 한마디 |

**EV30 추가(검토 뒤 반영):** 반응 칸 열쇠에 `stage`(0~4 또는 NULL = 모든 단계 공통) 추가, 새 표 `stage_tail_line`(히로인, 단계, 결과), `template_beat.stage_split` BOOL, `emotion_line`에 `stage`. [stage-matching.md](stage-matching.md) 6절.

### 5.3 등장

| 표 | 열 | 비고 |
|---|---|---|
| `event_presence_rule` | `event_id` PK, `max_present` 1~5 (기본 5), `rank_by` ∈ (`ladder_done`,`affection`,`fixed`) 순서 목록 | 사건 도입에서 한 번 |
| `event_slot_candidate` | (`event_id`, `slot`, `priority`) PK, `cast_id` FK, `condition_id` NULL | 후보와 자격. 기본으로 `not dropped`가 AND된다 |

자격(조건)은 정적이다. 「사다리를 더 많이 끝낸 사람부터」 같은 **순위**는 히로인끼리 비교라 정적 조건으로 쓰기 어렵다(16명 쌍 비교를 다 펼쳐야 함). 그래서 `rank_by` 열거 키 하나만 런타임이 해석한다: 자격 있는 후보를 `rank_by` 순(동률이면 `priority`)으로 세워 `max_present`명까지 등장시키고 `present` 플래그를 켠다. 이것은 P2(`onEnter`)에 붙는 런타임 변경이다. 루트 잠금 뒤에는 `max_present` = 3(루트 히로인 + 2).

## 6. 펼치면 생기는 것 (시드에는 없음)

내보낼 때 컴파일러가 만든다. 시드에는 적지 않는다(R4).

- 선택지별 히로인별 점수 효과(조건 `when`, P1)
- 결론·흐름·이탈 플래그를 쓰는 `onComplete` 효과(P2)
- 사다리 사건의 `open_condition`
- 한마디의 조건 붙은 대사 노드
- `flow`의 `next_if_positive`를 위한 `branch` 노드

## 7. 마이그레이션 순서 제안

db 쪽 001~005 다음으로:

1. `choice` 비트 단위(M1)와 옛 사건 `b0` 채우기
2. `template_beat`·`beat_option_*`·`flow`
3. 결론·이탈·사다리·등장 규칙 표
4. `relationship_flag` 행 추가

마이그레이션마다 `yeardb.py check`가 지금 `year.json`과 바이트 일치해야 한다. 새 표는 처음에는 비어 있어 내보내기 결과가 바뀌지 않는다.
