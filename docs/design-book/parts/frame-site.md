# 협업 사이트의 카드와 칸 (생성 틀 PR 7)

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#frame-site
설계서: [docs/design/generation-frame/README.md](docs/design/generation-frame/README.md) 13.1·5.1·5.2·9절(PR 순서 7)
결정: F143, F151, F152, F157, F159, F173 · 앞 장: [card-stage](card-stage.md), [collab-tool](collab-tool.md), [review-gate](review-gate.md)

## 한눈에

팀원이 **줄 옆에서 카드를 본다.** 장(사건)마다 사건 카드, 선택 비트마다 선택지 카드가 장면의 대사 목록 아래에 나온다. 모델이 쓴 칸(요약·진행·목적·감각·상태와 바람·발화 계획의 요지, 플레이어 행동·맞는가·히로인마다 묻는 것·이유)을 그 자리에서 고치고 승인·거절을 골라 보낸다. 선택지가 그녀에게 켜는 **감정**(설렘·서운함…·없음)은 규칙이 정하므로 이름으로 보이기만 한다(F173). 원고 검토 항목에는 그 줄이 어느 칸인지(관계 이름·단계·실제 점수, 「관계: 편한 친구 · 실제 0」), 그녀의 `relationRead`, 「대본 바뀜」 표시가 붙는다. **사이트는 아직 배포하지 않았다**(배포와 Supabase 마이그레이션 적용은 Founder의 따로 승인).

```mermaid
flowchart LR
  Q[("agent.db<br/>card_candidate · candidate")] -->|"collab card-export<br/>(읽기 전용)"| CQ["card-queue.json<br/>miyeonsi.card_queue.v1"]
  Q -->|"agentq gate export"| RQ["review-queue.json<br/>칸 · 변형 키 · relationRead"]
  CQ --> SITE["collab site<br/>사건 카드 → 장 · 선택지 카드 → 비트<br/>규칙 값·해시·출처는 빼고"]
  RQ --> SITE
  SITE --> G{"collab guard<br/>카드 칸 허용 목록"}
  G --> WEB["사이트<br/>줄 옆 카드 · 검토 항목"]
  WEB -->|"card.set · card.decision<br/>(따로 한 묶음)"| SB[("Supabase collab_changes")]
  SB -->|"collab pull --accept-cards"| OPS["card_ops<br/>고친 판 하나 · 결정"]
  OPS --> Q
  OPS -->|"승인된 카드"| PR["card promote job<br/>(PR 2)"] --> SEED[("시드 event_card · option_card")]
```

## 사이트가 보이는 것

| 곳 | 보이는 것 | 빼는 것 |
|---|---|---|
| 사건 카드(장마다, 도입 장면에서 펼침) | 카드 번호·승인 전/승인됨·검사(통과·보류·실패)·사람 고침 판 여부, 검사에서 찾은 것(코드·뜻·자리, 카드 검토 K101은 이유 글), 물려받는 맥락(앞 사건 제목·날짜·끝 장면, 히로인마다 관계 범위·지난 결론·끝 감정, 요약), 목적, 감각, 진행(비트마다 일어나는 일·넘기는 것, 지금 비트 표시), 히로인마다 상태와 바람, 이 장면의 발화 계획(말하는 사람·요지) | 뼈대·장면·원고 해시, 비트 목록, 비트마다 관계 이름 표(`relationByBeat`), 기억 키, 차례 ID, 출처(`provenance`), 다른 검사의 메시지(규칙 값을 인용할 수 있음) |
| 선택지 카드(선택 비트마다) | 위 머리 칸, 지금 사건 카드와 묶였는지, 선택 앞에서 히로인이 하는 말(`leadIn`, 고치지 못함), 선택지마다 글·플레이어가 하는 일·장면과 맞는가(맞음·엉킴·장면 밖)와 이유, 히로인마다 묻는 것·이유와 **규칙이 켜는 감정**(한국어 이름, 닿는 감정이 둘 이상이면 그 목록도 · 읽기 전용). F173 전의 v1 초안은 머리에 「옛 판(v1)」, 히로인마다 느낌(편함·보통·부담, 읽기 전용) | `ruleDelta`·`closedByFocus`·`reachableGiven`, `emotion`·`reachableEmotions`의 영어 꼬리표 값, 사건 카드 해시 |
| 원고 검토 항목 | 지금 칸 + 단위 종류(반응·본문 줄·도입 첫마디·결론…)와 자리, `variantKo`(「관계: 편한 친구 · 실제 0」), 변형 키 글(`stage=40\|given=0`, 기본은 「기본」), 단계, 「대본 바뀜」, 후보 줄 위에 「그녀의 자리 (이 사건)」 = `relationRead`(보기만) | 대본 해시 값 자체 |

- 관계 이름은 F134 표 하나(`relations.relation_stages`)와 변형 키 등록부 하나(`agentq.variants`)에서 읽는다. 키에 단계가 있으면 그 단계의 이름, 기본 줄이면 그 비트에서 닿는 단계들의 이름, 첫 만남 전이면 점수와 상관없이 「처음 보는 사이」(F151).
- 「대본 바뀜」은 검토 대기열 항목의 `scriptHash`(그 줄을 쓸 때의 대본)와 `currentScriptHash`(지금 대본)가 둘 다 있고 다를 때만 붙는다. 표시뿐이고 아무것도 다시 부르지 않는다(F159).
- 카드 글은 원고(lines) 파일에 들어가지 않는다. 사이트의 장면 줄은 원고 파일에서만 나오고, 카드는 따로 `eventCard`·`optionCard` 칸이다.

### 선택지 카드의 감정 (F173, 2026-12-01)

PR 3(#72)이 선택지 카드를 `option_card.v2`로 바꿨다: 모델이 쓰던 느낌(편함·보통·부담, 점수 방향의 세 값 사본)을 없애고, **규칙이 켜는 감정**(`emotion`: 삐짐·질투·서운함·실망·경계·설렘·감동·없음)과 그녀가 들고 올 수 있는 상태에서 켜질 수 있는 감정(`reachableEmotions`)을 규칙 칸으로 둔다. 사이트는 이렇게 따른다.

```mermaid
flowchart LR
  R["규칙 (eventsys reach)"] -->|"ruleDelta · closedByFocus · reachableGiven<br/>emotion · reachableEmotions"| C["option_card.v2<br/>히로인마다"]
  M["모델 (PR 3)"] -->|"playerAct · fit · fitReason<br/>asks · why"| C
  C -->|"site_cards: 감정은 한국어 이름만<br/>emotionKo · reachableEmotionsKo(둘 이상일 때)"| S["사이트 선택지 카드"]
  S -->|"card.set: 모델 칸만"| OK["고친 판"]
  S -.->|"card.set: 규칙 칸 · 감정 · 옛 feel"| NO["거절 (읽기 전용)"]
```

| 칸 | 사이트에서 | `card.set` |
|---|---|---|
| `playerAct`·`fit`·`fitReason`·`asks`·`why` | 고칠 칸 | 됨 |
| `emotion` | 「감정 (규칙이 정함, 읽기 전용): 설렘」 | 거절(규칙 칸) |
| `reachableEmotions` | 둘 이상일 때만 「들고 오는 상태에 따라 질투·경계」 | 거절(규칙 칸) |
| `ruleDelta`·`closedByFocus`·`reachableGiven` | 나오지 않음 | 거절(규칙 칸) |
| v1 초안의 `feel` | 「느낌 (옛 판 v1, 읽기 전용): 부담」, 카드 머리에 「옛 판(v1)」 | 거절(옛 판 칸). v1 초안의 다른 칸을 고치면 고친 판도 v1 그대로 |

- 감정 글은 이름만 내보낸다(`emotionKo`·`reachableEmotionsKo`·`feelKo`). 영어 꼬리표 키(`emotion`·`reachableEmotions`·`feel`)는 guard 허용 목록에 없어 실리면 막힌다.
- 검사 C005의 뜻은 「감정 값이 맞지 않음(옛 판: 편함·부담이 규칙 방향과 다름)」으로 바꿨다. 감정이 지금 규칙 계산과 다르면 C012(계산된 값과 다름)다.
- Supabase 마이그레이션 파일은 칸 이름을 보지 않아 바꾸지 않았다.

### 원고의 새 모양 (PR 6이 남긴 것)

PR 6(#71)은 원고 줄에 두 모양을 더한다: 본문 줄의 차례 ID `turn`(`{speaker, text, turn}`)과 반응 줄 아래 변형 `variants: [{key, text, generated?}]`. PR 6 전의 사이트에서는 `turn`이 고칠 수 있는 줄로 보이고, 승격된 변형 줄이 잠금 없이 보였다(적용은 `generated`로 거절). 이 PR에서:

| 모양 | 사이트에서 |
|---|---|
| 본문 줄 `turn` | 줄이 아니라 표시다. 줄 목록에 `[차례 t100]`, 편집 칸에 「본문 차례 … 차례 ID는 고치지 않습니다」 |
| 변형 줄 `variants[].text` | 줄 목록에 `[변형 관계: 편한 친구]`(키를 F134 이름으로), 편집 칸에 키와 「이 상태일 때만 기본 줄 대신 나옵니다」. 말하는 사람은 기본 반응 줄에서만 바꾼다 |
| 승격된 변형(`generated`가 있음) | 승격된 줄처럼 `[잠김]`, 고칠 수 없음 |

PR 6은 이 PR의 기준이 아니다(둘 다 #70 위의 형제 브랜치). 그래서 시험은 **PR 6 출력 모양의 고정 자료**를 쓰고, 줄 항목 판정이 필요한 곳은 `LINE_KEYS`를 PR 6의 값으로 바꿔 넣어 확인한다(`test_collab_cards` `ManuscriptShapesOfPR6`). `LINE_KEYS` 자체는 고치지 않았다(PR 6 몫). 실제 원고에는 아직 두 모양이 없어 미리보기 화면은 없다.

## 고치기와 승인 (`card.set` · `card.decision`)

| op | 칸 | 뜻 |
|---|---|---|
| `card.set` | `scene`, `cardID`, `cardHash`, `path`, `value` | 모델이 쓴 칸 하나를 JSON 포인터로 고친다. 고칠 수 있는 칸만(`card_ops.EDITABLE`): 사건 카드 `/carryIn/summary`·`/purpose`·`/senses/n`·`/progression/n/happens·handsOff`·`/heroines/n/state·wants`·`/speechPlan/n/gist`, 선택지 카드 `/options/n/playerAct·fit·fitReason`·`/options/n/heroines/<cast>/asks·why`. `fit`은 값 목록 안에서만, `fitReason`·`handsOff`는 비우면 없음(null). 규칙 칸(`ruleDelta`·`closedByFocus`·`reachableGiven`·`emotion`·`reachableEmotions`)은 「규칙이 정하는 칸이라 읽기 전용」, 옛 v1 `feel`은 「옛 판 칸이라 읽기 전용」으로 거절(`card_ops.read_only_reason`) |
| `card.decision` | `scene`, `cardID`, `cardHash`, `decision`(approve · reject), `note`(선택) | 보인 카드를 승인·거절한다. 같은 묶음에서 그 카드를 고쳤으면 **고친 판**에 결정한다(사람이 고친 것을 승인) |

- 카드 변경은 **자기 묶음으로만** 보낸다(대사·그림·소리와 섞으면 거절). 사이트는 사건 카드 → 선택지 카드, 고침 → 결정 순으로 보낸다.
- `cardHash`는 낡음 막기다(검토의 `gateKey`와 같은 일): 사이트를 만든 뒤 카드가 바뀌었거나 이미 결정됐으면 그 행은 `CARD_STALE`로 거절되고 대기열은 그대로다.
- `collab pull`은 카드 묶음을 목록만 보인다(행은 `new`로 남음). `--accept-cards`일 때만 대기열에 쓴다: 고친 카드마다 **새 판 하나**(`revision_of` = 보인 카드, 출처에 `revisedBy`: 사람·묶음 행·고친 칸)를 대기열과 같은 검사(계약 + 저장소 C001~C012)로 넣고, 보인 카드가 대기였으면 `superseded`로 물린다(카드마다 지금 초안 하나). 그다음 결정을 행 순서대로, 카드마다 따로 한다(한 카드가 거절돼도 다른 카드의 결정은 남는다). 승인된 카드는 PR 2의 **`card promote` job**이 시드에 쓴다(`MIYEONSI_SEED_AUTHORITY=db-seed`가 없으면 결정은 남고 「`agentq.py card promote --write-seed`로 시드에 씁니다」라고 보고).
- 내려받은 변경 묶음(`part: cards`)을 `collab apply-changeset`으로 넣으면 개발자가 받아들인 것으로 보고 `--accept-cards`와 같은 길을 간다.
- Supabase: 마이그레이션 파일 `tools/collab-site/supabase/migrations/20261130000000_card_ops.sql`이 op CHECK에 둘을 더하고 모양 CHECK(`field_path = /cards/<번호>[포인터]`, 해시 형식, 값 1,000자, 결정 approve·reject, 메모 500자, 4KB)를 둔다. **이 파일은 적용하지 않았다.** 익명 권한은 그대로(넣기·읽기).

## 확인한 화면 (로컬 미리보기, 배포 아님)

실제 대기열의 **사본**에서 내보낸 카드 9장(7월 #17~#22, 모아 #12·#15·#16, 모두 승인 전)과 검토 항목 39개로 `collab site --allow-empty-config`를 만들고 `collab guard`(통과)를 거쳐 로컬에서 열었다. 검토 항목 #242(루아, 7월 b3 a) 하나에는 PR 4·5가 낼 칸을 **시험용 값**으로 넣었다(`stage=40|given=0`, `relationRead`, 다른 대본 해시).

- [선택지 카드 7월 b3 (v2 모양)](docs/design/generation-frame/evidence/pr7-site/option-card-m07-b3.jpg): C007(b 엉킴) · K101 · `leadIn` · 선택지마다 칸 · 히로인마다 「감정 (규칙이 정함, 읽기 전용)」. 2026-12-01 다시 찍음. 실제 대기열에는 아직 v1 초안뿐이라, 이 화면의 #20은 **v1 초안을 v2 모양으로 바꾼 미리보기 사본**이다(감정은 `cards.deterministic`의 규칙 계산 값, 글과 검사 결과는 v1 그대로)
- [선택지 카드 7월 b4 (옛 판 v1)](docs/design/generation-frame/evidence/pr7-site/option-card-m07-b4-v1.jpg): 실제 v1 초안 #21. 머리에 「옛 판(v1)」, 느낌은 읽기 전용
- [사건 카드 7월 위](docs/design/generation-frame/evidence/pr7-site/event-card-m07-top.jpg) · [진행(지금 비트 표시)](docs/design/generation-frame/evidence/pr7-site/event-card-m07-progression.jpg)
- [검토 항목: 관계·변형·대본 바뀜·relationRead](docs/design/generation-frame/evidence/pr7-site/review-item-variant.jpg)
- [고친 칸과 보낼 카드 변경(미리보기는 보내지 못함)](docs/design/generation-frame/evidence/pr7-site/card-edit-pending.jpg)

## 알아야 할 것

- **플레이어에게 보이는 변화 없음.** 게임 파일·시드·세이브 무관. 사이트 데이터는 `--card-queue`가 있을 때만 카드 칸을 가진다(없으면 지금 사이트와 같은 모양).
- **배포·마이그레이션 적용 안 함.** `deploy.sh`는 카드 대기열 내보내기와 `--card-queue`를 더했지만 돌리지 않았다. 실제 Supabase 왕복(보내기 → `pull --accept-cards`)은 배포 뒤 확인한다.
- **`gate.py`를 조금 고쳤다**(생성 쪽 파일, 더하기만): 검토 대기열 항목에 `unitKind`·`slot`·`variantKey`·`stages`·`beforeFirstMeeting`, 그리고 열이 생기면 `relationRead`(`agent_run.relation_read`)·`scriptHash`(`candidate.script_hash`)를 담는다. 지금 대기열에서는 두 값이 없음이다. `currentScriptHash`는 대본을 조립하는 PR 4·5가 더한다.
- **해석으로 정한 것**: 사람 고침 판이 대기 중인 모델 초안을 `superseded`로 물린다(카드마다 대기 초안 하나). 승인된 카드를 고치면 새 판이 대기로 들어가고 옛 승인 카드는 새 판이 승인될 때까지 그대로다. 검사 메시지는 카드 검토(K101)만 글을 보이고 나머지는 코드의 뜻만 보인다(규칙 값 인용을 막음). 사건 카드의 발화 계획은 지금 장면의 차례만 보인다.
- **`collab/common.py`의 `text_rows`·`row_group`을 고쳤다**(줄 표시: `turn` 건너뛰기, 변형 키·잠금, 「변형」 묶음 이름). 같은 파일의 `LINE_KEYS`는 PR 6이 고친다. 서로 다른 줄이라 병합은 겹치지 않을 것으로 본다(병합 순서에 따라 한 번 확인).
- **F173 반영(2026-12-01)**: PR 3의 새 커밋(5f17903까지)을 병합으로 받았다(강제 푸시 없음). 실제 대기열의 선택지 카드는 아직 모두 v1 초안이라 사이트에서는 「옛 판(v1)」으로 보인다. v2 카드는 PR 3이 다시 만들 때 생긴다. 여러 감정이 닿는 경우(`reachableEmotionsKo`)는 시험 자료로만 확인했다(실제 7월 b3는 모두 하나).
- 사건 카드를 고치거나 새로 승인하면 그 사건의 선택지 카드는 새 사건 카드 해시에 맞춰 다시 만들어야 승인된다(PR 2 규칙). 사이트가 「지금 사건 카드와 묶이지 않음」을 보인다.

## 이번에 바뀐 점

- 처음 판(2026-11-30).
- 2026-12-01 F173: 선택지 카드의 느낌 칸 대신 규칙이 켜는 감정을 이름으로 보인다(읽기 전용). `card.set`은 `asks`·`why`와 선택지 칸만 받고, 규칙 칸·감정·옛 `feel`은 거절한다. `card_ops.ENUMS`에서 `feel`을 뺐다. v1 초안은 「옛 판」으로 보인다.

## 검토할 것

1. 사건 카드·선택지 카드 블록의 배치(대사 목록 아래)와 고칠 수 있는 칸의 범위.
2. 사람 고침 판이 대기 중인 모델 초안을 물리는 방식.
3. 승인 뒤 `pull --accept-cards`가 바로 `card promote` job까지 가는 방식(시드 권한이 없으면 결정만 남음).
4. 감정 줄의 자리(묻는 것과 이유 사이)와 문구, v1 초안의 느낌을 「옛 판」으로 보이기만 하는 방식.

## 문서

- [설계서](docs/design/generation-frame/README.md)
- [기능명세](docs/specs/FUNCTIONAL_SPEC.md) FS-MCX-12·16·17
- [요구사항](docs/specs/REQUIREMENTS.md) FR-MCX-11·16, NFR-MCX-06
- [아키텍처](docs/ARCHITECTURE.md)
- 코드: [site_cards.py](db/tools/collab/site_cards.py) · [card_ops.py](db/tools/collab/card_ops.py) · [site.py](db/tools/collab/site.py) · [common.py](db/tools/collab/common.py) · [site_guard.py](db/tools/collab/site_guard.py) · [pull.py](db/tools/collab/pull.py) · [app.js](tools/collab-site/app.js)
- [Supabase 마이그레이션 파일](tools/collab-site/supabase/migrations/20261130000000_card_ops.sql)
- [제작 지도](docs/design-book/db-graph.html)
