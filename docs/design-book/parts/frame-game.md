# 변형과 본문 줄을 게임까지 (생성 틀 PR 6)

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#frame-game
설계서: [docs/design/generation-frame/README.md](docs/design/generation-frame/README.md) 7·8·9·12·17절(PR 순서 6)
결정: F149, F150, F151, F153, F157, EV35 · 앞 장: [frame-storage](frame-storage.md) · [model-context](model-context.md)

## 한눈에

생성된 변형 줄과 본문 줄이 **원고 → 시드 → 내보내기 → 게임**까지 지나가고, 게임이 **감정 이동(규칙 ③)** 을 계산기처럼 적용한다. 모델은 부르지 않았고, 실제 원고에 새 줄을 쓰지 않았다(시험은 시험 줄만 썼다).

1. **원고**: 히로인의 반응 항목에 `variants: [{key, text, generated?}]`, 본문 줄에 `turn`. 승격 자리는 (단위 종류, 자리, 변형 키)다.
2. **시드**(마이그레이션 017, 시드 판 17 → 18): `event_line.variant_key`와 `reaction_cast_id`(그 히로인의 반응 줄 표시). 선택지마다 히로인 한 명당 반응 줄 하나(세 번째 히로인 거절은 없앰).
3. **내보내기**: 키가 있는 줄은 기본 줄의 `variants`로 접힌다(노드 ID 그대로). 반응 줄은 `reactionOf`, 규칙에 `reactionSpeakers` 2.
4. **게임**: 선택지마다 내보낸 감정 이동 표를 찾아 실제 준 점수를 정하고, 켜진 감정과 `given`을 기록한다. `variant_for`가 단계·실제 점수에 맞는 줄을 고른다. 세이브 판 7(더하기만).
5. **DB-10**: 모든 콘텐츠 열(457개)이 내보내는 경로와 세이브 분류(S·T·D·배우 파일·production-only)를 가진다. 빠지면 사전 점검 실패.

```mermaid
flowchart TB
  GEN["생성 후보 · agent DB<br/>칸 = 단위 종류 · 사건 · 비트 · 자리 · 배역 · 변형 키"] --> PROMO["gate promote<br/>반응 '' → 반응 항목 · 키 있음 → 그 항목의 variants<br/>beat_line → turn이 같은 본문 줄"]
  PROMO --> MS[("원고 lines/*.json<br/>reactions[].variants · lines[].turn")]
  MS --> SEED["seed-scenes<br/>반응 줄 reaction_cast_id · 키 줄 variant_key<br/>emotionShift = rules.score 행"]
  RULE[("rules.score<br/>score_table.shift_rows")] --> SEED
  SEED --> DB[("시드 판 18<br/>event_line · choice_option.extra_json<br/>rule_reaction_speaker")]
  DB --> CHK{"yeardb check F168 · F169<br/>export-paths DB-10"}
  CHK --> EXP["yeardb export<br/>기본 줄로 접기 · reactionOf · reactionSpeakers"]
  EXP --> F5[("story.json · text.ko.json<br/>nodes[].variants · options[].emotionShift")]
  F5 --> RT["p2_core<br/>_shifted_effects → given · emotion<br/>_choose_speakers (EV35 2명)<br/>variant_for → 말투 판"]
  RT --> SAVE[("세이브 판 7<br/>track[cid].emotion · reaction.given")]
```

## 감정 이동을 게임에서 (F149)

계산기는 이미 규칙 ③을 적용했고 게임은 하지 않았다. 이제 시드가 `rules.score`의 결과를 표로 내보내고 게임은 **찾기만** 한다.

```mermaid
flowchart LR
  B["비트 b3 선택 a<br/>표 행: 새얀 · from 없음 → emotion flutter"] --> T[("occurrence.track[새얀].emotion = flutter")]
  T --> C["비트 b5 선택지 b<br/>효과의 기본 점수 −5"]
  C --> L{"표 행 찾기<br/>from flutter · base −5"}
  L -- "있음" --> G["given 0 · emotion flutter<br/>호감 변화 0"]
  L -- "없음" --> K["기본 점수 · 감정 그대로"]
  G --> R["reaction.given[새얀] = 0<br/>→ given=0 변형 줄"]
```

- 표의 자리: `choice_option.extra_json.emotionShift` → 선택지 아래 구조(S) 칸. `rules` 아래가 아니어서 이 칸 때문에 규칙 지문이 바뀌지 않는다(설계 7.2).
- 행: 들어온 감정(`from`, 없음 = 감정 없음) × 효과가 주는 기본 점수(`base`) → 실제 준 점수(`given`)·나가는 감정(`emotion`). 질투처럼 선택 직전 호감에 기대는 결과는 `minAffection` 행으로 나눈다. 아무것도 바뀌지 않는 쌍은 행이 없다.
- 3월 b6(같이 걸은 히로인 비트)은 그 히로인에게만(`when` = b5에서 그녀를 골랐음).
- 증명: 모든 시험 칸 × 감정 8 × 기본 점수 × 호감 0~100(5 간격)에서 게임의 찾기 결과 = `rules.score`(1만여 경우).

## 말하는 사람 (EV35)과 찾은 것

- **찾은 것:** 내보낸 게임 자료(`story.json`)에 `reactionOf` 노드가 0개, `rules.reactionSpeakers`가 없었다. EV35 런타임은 있었지만 실제 게임에서는 꺼져 있었고, 등장 히로인의 반응 줄이 모두 나왔다(원고가 손으로 반응 히로인을 둘 이하로 맞춰 왔다).
- 이제 시드가 히로인마다 반응 항목을 반응 줄로 표시하고(128줄), 내보내기가 `reactionOf`와 `rules.reactionSpeakers` 2를 낸다. 지금 원고는 선택지마다 반응 히로인이 둘 이하라 보이는 대사는 같다. 셋이 되면 실제 준 점수 크기 → 등장 순위로 2명이 말한다.
- 규칙 지문이 바뀌므로 옛 세이브는 검토된 이전 줄(`mapped`, `rulesPolicy: applyForward`, ID 그대로)로 옮긴다.
- 기억 줄(`memoryLines`)은 반응 줄이 아니다(지금처럼 조건 줄). 기억 축(G3)이 생기면 변형으로 들어간다.

## 변형 고르기 (F157)

```mermaid
flowchart TB
  N["반응 노드<br/>reactionOf · variants[key]"] --> S{"이 선택지의 반응 기록?"}
  S -- "없음" --> BASE["기본 줄"]
  S -- "있음" --> V["상태의 키<br/>stage = 단계(reaction.before)<br/>given = reaction.given"]
  V --> M{"모든 축이 같은 변형"}
  M -- "여럿" --> MOST["축이 많은 것 → 같으면 등록 순서"]
  M -- "없음" --> BASE
  MOST --> TIER["말투 판(해요체 · 반말)"]
  BASE --> TIER
```

- 다시 그리기·불러오기·회상·대화 기록은 같은 기록(`before`·`given`)과 기록 행의 `variant` 키로 같은 줄을 보인다(표시는 보상이 아님).
- 판 6 세이브는 `given`이 없어 `given` 축 변형은 고르지 않는다(기본 줄). `stage`는 `before`로 고를 수 있다.

## 시드 규칙

| 규칙 | 거절할 때 |
|---|---|
| 선택지마다 히로인 한 명당 반응 줄 하나 | 같은 히로인 반응 항목 둘 |
| 키는 등록부(`db/tools/agentq/variants.py`)의 축·값·순서 | 모르는 축 · 순서 틀림 · 같은 키 둘 · 빈 글 |
| `stage`는 단계 비트에서만, 그 히로인의 첫 만남 사건이면 없음(F151) | 단계 비트 아님 · 첫 만남 |
| `given`은 그 비트에 들고 올 수 있는 감정이 기본 점수를 바꾸는 값만(F150) | 닿지 않는 값 |
| 키 줄에는 기본 반응 줄이 있다(F169), 단계 키는 20 간격으로 빠짐없이(F168) | `yeardb check` 실패 |
| 사건마다 단계 비트 여러 개 | (거절 없음, 시험이 7월 b3·b5 둘로 확인) |

## DB-10

`db/tools/yeardb/export_paths.py`가 콘텐츠 77표 457열을 경로로 잇는다. `yeardb export-paths --check`(verify 단계)가 빠진 열·미분류 경로를 D001로 막는다. `impact`는 ID·FK 일치를 그 열의 분류로 낸다.

| 분류 | 열 수 | 예 |
|---|---|---|
| S 구조 | 137 | `event_line.reaction_cast_id`, `choice_option.extra_json`(emotionShift), `rule_reaction_speaker.max_speakers` |
| T 글 | 59 | `event_line.variant_key`·`text`, `line_variant`(말투 판 글 표) |
| D 문서 | 42 | `event.purpose`, `catalog_meta` 판 이름 |
| 배우 파일 | 47 | `actor_layout`, `asset_revision` |
| production-only | 172 | `event_card`·`option_card`·`stage_meaning`·`content_provenance`, 계산기·생성 입력(`template_beat.stage_split` 등) |

## 확인한 것

- `db/tests/test_generation_frame_game.py` 21건, 런타임 `tests/phase9/test_variant_lines.py` 9건, 기존 `test_save_contract`·`test_format5`·`test_event_flow`·`test_scene_fill_flow`·`test_speech_tiers`, 마이그레이션 시험(015·016·F16·출력)과 `test_change_mgmt` 통과.
- 계산기 R1~R13 PASS, 결과 JSON이 PR 2 기준과 바이트까지 같다(계산기는 원래 이동을 했음). 게임은 이제 같은 규칙을 적용한다: 세 히로인이 45에서 시작해 모든 선택 조합을 걸으면 5월 243길 중 109길, 7월 243길 중 81길에서 사건 점수 합이 바뀌고 10월(486길)은 그대로다.
- Ren'Py 8.5.3 lint 통과. 걷기 한 번: 7월 b1~b4 a, b5 b. 새얀은 b3에서 설렘이 켜져 b5에서 −5 대신 0을 받고 `given=0` 시험 줄이, 루아(선택 직전 30 → 단계 20)는 `stage=20` 시험 줄이 실제 이야기 화면에 나왔다(말한 사람 새얀·루아). 시험 줄은 메모리에만 넣고 지웠다.

## 알아야 할 것

- **보이는 변화:** 지금 원고에는 변형 줄이 없어 대사는 같다. 점수는 바뀐다: 5월·7월에서 켜진 감정이 뒤 선택의 점수를 옮긴다(계산기와 같아짐).
- **세이브:** 판 7(더하기만). 새얀 구조 `f1095099…`·`f24b964a…` → `e6b2f600…`는 EV35를 켠 규칙 지문 변경 때문에 검토된 이전 줄(applyForward)로 옮긴다. 변형·감정 이동 부분만은 추가형으로 확인했다.
- **안 한 것:** 사이트에서 `turn`이 편집 줄로 보이고 승격된 변형 줄이 잠금 표시 없이 보인다(적용은 `generated`로 거절됨) → PR 7. 기억 줄의 EV35, 표정 감정 꼬리표 내보내기(EV36)는 그대로.

## 이번에 바뀐 점

새 장. [model-context](model-context.md)의 「감정 이동과 변형 키」 계획 중 시드·내보내기·런타임 몫이 구현됐다.

## 검토할 것

- EV35를 실제 게임에서 켜는 것(규칙 지문 변경, 검토된 이전 줄)을 이 PR에서 함께 해도 되는가. 대안: 세 번째 히로인 거절을 남기고 EV35는 따로.
- `line_variant`를 DB-10에서 T(글 표)로 분류했다(설계서는 production-only로 적음).

## 문서

- [설계서](docs/design/generation-frame/README.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md)
- [요구사항](docs/specs/REQUIREMENTS.md)
- [아키텍처](docs/ARCHITECTURE.md)
- [DB 아키텍처](docs/DB_ARCHITECTURE.md)
- [변형 키 위키](docs/wiki/terms/variant-key.md)
- [감정 이동 위키](docs/wiki/rules/emotion-shift.md)
- [런타임 세이브 계약](docs/design/runtime-save-contract/README.md)
