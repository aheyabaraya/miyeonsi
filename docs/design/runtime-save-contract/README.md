# 런타임·세이브 계약 설계: 패치해도 세이브가 살아남게

Status: **Founder 승인 2026-11-25 (RC1~RC7 추천안 전체, 「ㄱㄱㄱㄱ」) · 구현됨** (`claude/runtime-contract-ee66ec`). 구현하며 바뀐 점은 12절.
Owner: runtime-contract 세션.
기준 코드: main `ddde144`, 게임 코드 `renpy/phase3-year-runtime/game/`.
근거: [변경 관리 권장안](../../plans/2026-11-25-change-management.md) 3절(R5, M2, C2 런타임, C9, C10), [유지보수성 검토](../../plans/2026-11-25-maintainability-review.md) M2·R5, 사건 설계(`claude/event-system-design-b31e13` `c3c760d`)의 `docs/design/event-system/README.md` 3.3절·4.3절, `.agents/skills/game-save-migration/SKILL.md`.

이 문서는 기획서의 게임 규칙을 바꾸지 않는다. 세이브와 화면 표시를 다루는 **엔지니어링 확장**이다.

---

## 0. 플레이어 입장에서 무엇이 달라지나

| 업데이트로 바뀐 것 | 지금 | 바뀐 뒤 |
|---|---|---|
| 대사 오타 한 글자 | **모든 세이브가 「불러올 수 없음」** | 세이브 그대로 열린다. 고친 문장이 바로 보인다 |
| 히로인 이름(예: 새얀 → 다른 이름) | 모든 세이브 거절. 대사 179곳을 손으로 고쳐야 함 | 세이브 그대로. 대사·이름표·선택지·대화 기록·회상이 모두 새 이름이고 「은/는」 같은 조사도 맞춰 바뀐다 |
| 배역에 앉힌 멤버(그림) 교체, MBTI는 그대로 | 모든 세이브 거절 | 세이브 그대로. 새 그림으로 보인다 |
| 앱 버전 숫자, 「개발용」 표시를 「정식」으로 | 모든 세이브 거절, 회상도 잠김 | 세이브·회상 그대로 |
| 사건에 대사 줄·비트·선택지 추가 | 모든 세이브 거절 | 자동으로 새 판에 옮겨 이어 간다. 원본 세이브는 숨은 칸에 따로 남는다 |
| 사건 도중 세이브인데 그 자리가 없어짐 | 거절 | 그 사건에서 아직 고른 게 없으면 그 사건 첫 줄부터. 이미 골랐으면 같은 회차의 가장 최근 「밤」 기록에서 이어 가기를 권한다. 원본은 지우지 않는다 |
| 히로인 MBTI 변경, 점수 규칙 변경 같은 큰 변경 | 거절 | 출시 전에 「옛 세이브를 어떻게 할지」를 적지 않으면 **빌드가 나가지 않는다**. 적은 방침대로 옮기거나, 원본을 보존하고 이유를 알린다 |
| 엔딩 대사 오타 | 그 엔딩 회상이 잠김 | 회상 그대로, 고친 문장으로 |

플레이어가 겪지 않는 것: 이미 받은 호감·유대·단서가 다시 들어오거나 사라지는 일. 불러오기·화면 다시 그리기·회상은 효과를 다시 실행하지 않는다(지금 규칙 유지).

---

## 1. 지금 세이브를 깨는 곳 (코드로 확인, main `ddde144`)

| # | 무엇 | 어디 | 결과 |
|---|---|---|---|
| K1 | `contractFingerprint` = 콘텐츠 전체(대사 포함)의 sha256 | `p2_core.py:104` 계산, `:589` 비교. `script.rpy:118`, `shell_frame.py:386` 슬롯 미리 검사 | 무엇이든 한 글자 바뀌면 전부 거절 |
| K2 | `castIdentity` = 배역 → **멤버 ID** | `p2_core.py:339`, `:590`. `script.rpy:119`, `shell_frame.py:382-387` | 멤버 교체만으로 거절 |
| K3 | 버전 라벨 다섯 개(schema, content, ruleset, castMapping, **buildID**)가 모두 같아야 함 | `p2_core.py:99`(콘텐츠), `:583`(세이브). `shell_frame.py:381` | 빌드 번호만 올려도 거절 |
| K4 | 개발 표시 값까지 비교: `contentScope`, 엔딩 정의의 `official`·`contentScope` | `p2_core.py:588`, `:677` | 정식 출시로 표시를 바꾸면 거절 |
| K5 | 저장 폴더 이름에 버전이 들어 있음: `MiyeonsiSaeyanYear-050-private-development` | `options.rpy:6` | 이름을 바꾸면 이전 세이브가 아예 안 보인다 |
| K6 | Ren'Py는 세이브에 「스크립트 몇째 줄」을 적는다. `script.rpy`가 바뀌어 그 줄이 없어지면 불러오기 실패. 복구용 `config.load_failed_label`이 없다 | Ren'Py 8.5.3 `renpy/rollback.py:853`(SDK에서 확인) | 화면 코드 수정만으로 세이브가 못 열릴 수 있다 |
| K7 | 세이브 안에 화면용 복사본이 들어감: `active_line`, `active_speaker`, `pending_choices`(선택지 글), `scene_node`. `catalog`도 실행 중에 다시 대입되어(`route_catalogs.rpy:16`) 세이브에 들어가는 것으로 보인다(추론, 구현 때 확인) | `script.rpy` 322–392행 루프 | 불러온 첫 화면 한 번은 옛 문장·옛 이름이 보일 수 있다 |
| K8 | 회상(책장): 기록의 버전 다섯 개 비교, 대화 기록 **글자**를 현재 대사와 비교 | `p2_core.py:725`, `narrative_replay.py:21-24` | 엔딩 대사 오타 하나로 회상이 잠김 |
| K9 | 이름이 글자로 박힌 곳: `year.json` 문자열 179곳(대사 89, 반응 49, 사건 뒤 대사 24, 선택지 17) + 거기서 만든 `annual-bundle.json` 템플릿 문장 179곳 + 화면 코드 17곳(`screens.rpy` 8, `module_review.rpy` 3, `route_catalogs.rpy` 2, `shell_screens.rpy` 2, `script.rpy` 1, `options.rpy` 1) + `speakers.saeyan.name` + `saeyan_actor.json` `displayNameKo` | — | 이름 하나 바꾸는 데 200곳 이상 |

문제가 아닌 것: `narrative_loader.py:43`의 `sourceSHA256`(묶음 파일이 `year.json`에서 다시 만들어졌는지 보는 **빌드 검사**). 세이브와 상관없으니 그대로 둔다.

---

## 2. 버전 축을 다시 나눈다 (R5)

| 값 | 뜻 | 세이브를 불러올 때 |
|---|---|---|
| `schemaVersion` 4 → **5** | 세이브 칸의 모양. 이제 게임 코드(`p2_core`)가 갖는다. 콘텐츠 파일이 정하지 않는다 | 낮으면 단계 변환(4.4절). 높으면(미래 세이브) 거절, 원본 보존 |
| `structureFingerprint` (구조 지문) | 진행에 영향을 주는 것만 모은 해시. 3절 표의 **S** 필드 | **이것만 비교한다.** 같으면 그대로, 다르면 이전 경로(4절) |
| `textFingerprint` (문장 지문) | 화면에만 보이는 것의 해시. 3절 표의 **T** 필드 | 세이브에 적기만 한다. 비교하지 않는다. 문제 추적과 음성 낡음 표시에 쓴다 |
| `castIdentity` | `{배역 ID: 배역 MBTI}` (예: `{"cast.01": "ENFP"}`). 멤버 ID는 빠진다 | 사람이 읽는 사본. 값은 구조 지문에 이미 들어 있으므로 따로 거절 사유가 되지 않는다. MBTI가 바뀌면 구조 변경 → 이전 경로 |
| `contentVersion`, `rulesetVersion`, `castMappingVersion`, `buildID`, 앱 버전 | 사람이 읽는 라벨 | 적기만 한다 |
| `contentScope`, `official`, `productionActivated` 같은 개발 표시 | 개발/출시 상태 | 비교하지 않는다 |

---

## 3. 지문 필드 표 (R5 정본, C5가 그대로 쓰는 표)

세 가지로 나눈다.

- **S 구조:** 진행·점수·조건·연결·규칙이 읽는 것. 바뀌면 세이브는 이전 경로를 탄다.
- **T 표시:** 화면에만 보이는 것(문장, 이름, 그림, 배경, 말한 사람, 보이는 순서). 바뀌어도 세이브는 그대로.
- **D 설명:** 게임이 읽지 않는 기록(목적, 계약 메모, 출처, 상태 라벨). 어느 지문에도 들어가지 않는다.

**정본은 코드다.** `game/save_contract.py`의 `FIELD_CLASSES`(표준 라이브러리만, Ren'Py 없이 import 가능)가 정본이고, 아래 표는 사람이 읽는 사본이다. `year.json`, `annual-bundle.json`, `lua-slice.json`, `approved-rules.json`의 **모든 값의 경로가 표의 한 줄에 걸려야** 한다. 걸리지 않는 새 필드가 생기면 게임 컴파일(`compile_catalog`)과 `yeardb.py check`가 실패한다(「분류 안 된 필드」). 새 필드를 넣는 사람이 S/T/D를 반드시 고르게 하는 장치다. db-schema의 `yeardb.py impact`(C5)는 이 모듈을 import해 「세이브 영향: 없음(T·D) / 구조(S)」를 낸다.

`*`는 아무 키, `[]`는 목록의 모든 항목이다.

### 3.1 `year.json`

| 경로 | 분류 | 이유 |
|---|---|---|
| `versions.schemaVersion` | D | 세이브 모양은 코드가 정한다(2절). 콘텐츠의 값은 라벨 |
| `versions.*` (나머지 넷) | D | 라벨 |
| `scope` | D | 개발 표시(K4) |
| `manifest.initialStateProfile`, `manifest.enabledRoutes`, `manifest.enabledEvents` | S | 새 회차 시작값, 켜진 루트·사건 |
| `manifest.*` (나머지: `contentStatus`, `officialEndingsComplete`, `productionActivated`, `developmentRuntimeEnabled`, `productionRuleApproval.*`, `sourceSHA256`, `independentNarrativeQA`) | D | 개발·승인 표시. 규칙 값 자체는 `rules`·`approvedRules`에서 S로 잡힌다 |
| `rules.*` | S | 문턱, 비교, 활동 예산, 호감·유대 폭, 정체 조건, 엔딩 방침 |
| `rules.approvalStatus`, `rules.candidateComparisonsUnderReview` | D | 라벨 |
| `initialProfiles.*.affection.*`, `initialProfiles.*.bond` | S | 시작 호감·유대 |
| `initialProfiles.*.developmentOnly`, `initialProfiles.*.sourceMeaning` | D | 라벨 |
| `mbtiTypes` | S | 플레이어 MBTI 목록 |
| `members[].canonicalMemberID` | T | 그림·이름 출처. **멤버 교체는 세이브와 무관** |
| `members[].canonicalMBTI` | D | 멤버 원본 MBTI(출처 기록). 게임은 `casts[].roleMBTI`만 읽는다. PR 8에서 M04가 연간 배역에 들어오며 처음 내보내짐 |
| `casts[].gameCastID`, `casts[].roleMBTI` | S | 배역 ID와 배역 MBTI(시작 호감 열, 반응 규칙) |
| `casts[].name`, `canonicalMemberID`, `speakerID`, `actorID`, `displayOrder` | T | 이름·그림·이름표·보이는 순서 |
| `casts[].assignmentStatus` | D | 라벨 |
| `routes[].routeID`, `gameCastID`, `entryEventID`, `finaleEventID`, `milestones.*`, `milestoneOrder`, `endings.*`, `runtimeEnabled` | S | 루트 구조 |
| `routes[].displayOrder` | T | 후보 화면 순서 |
| `routes[].contentStatus` | D | 라벨 |
| `calendarEntries[].id`, `date`, `mandatoryEvents`, `allowActivities`, `activityBudget` | S | 달력 |
| `calendarEntries[].scene`, `title`, `gapFromPrevious.textDraft` | T | 배경, 제목, 날짜 사이 문장 |
| `calendarEntries[].timeMeaning`, `gapFromPrevious.*` (나머지) | D | 설명 |
| `boundaries[].id`, `kind`, `afterEventID`, `eligibleRouteIDs`, `routeID` | S | 10월 경계, 종장 경계 |
| `boundaries[].*` (나머지: `priority`, `zeroCandidateEndingID`, `oneCandidate`, `declineReason`, `resolution`) | D | 코드가 읽지 않는 설명(코드는 `rules.commonCloseEndingID`를 읽는다) |
| `events[].id`, `type`, `gameCastID`, `effectTargets`, `repeatPolicy`, `availability.*`, `activity.*`, `activityCost`, `reasonVariants` | S | 사건 구조, 가용 조건, 비용 |
| `events[].onComplete[]`, `events[].onEnter[]` (P2), 그 안의 모든 효과 필드와 `when` | S | 효과 |
| `events[].lines[].id`, `after[].id`, `choice.options[].response[].id`, `reasonVariantLines.*[].id` | S | 대사 노드 ID와 순서(줄을 넣거나 빼면 그래프가 바뀐다) |
| 위 대사들의 `condition` | S | 조건 |
| `events[].choice.options[].id`, `requires`, `effects[]`(+`when`) | S | 선택 |
| 위 대사들의 `text`, `speaker`, `textKey`, `pose` | T | 문장, 말한 사람 |
| `events[].choice.prompt`, `choice.options[].text`, `textKey`, `displayOrder` | T | 선택지 글과 순서 |
| `events[].title`, `scene`, `activeCastIDs`, `stageBinding`, `displayOrder` | T | 연출 |
| `events[].sceneInfo` (`sceneID`, `date`, `weather`, `clock`, `place`) | T | 화면 위 오른쪽 정보 띠(장면 채우기, 2026-11-26). 세이브는 그대로 열린다 |
| `outcomeGroups.*` (`events`, `goodMinSum`, `badMaxSum`) | S | 한 달 비트 사건 묶음의 결론(조건 `groupOutcome`). 묶음 안 사건은 사건별 결론·이탈 규칙을 돌리지 않는다 |
| `speakers.*.nameColor` | T | 이름표 색 토큰(시드 `speaker`/`member` `name_color`) |
| `events[].graphBinding.*` | S | 템플릿·ID 대응(실제 값은 묶음 파일에서 들어온다) |
| `events[].*` (나머지: `purpose`, `beatContract`, `reads`, `returnPoint`, `saveBoundary`, `completionContract`, `status.*`, `sourceIDs`, `knowledgeDisclosure`, `callbacks`, `presentationContract.*`, `entryNodeID`, `completionNodeID`, `bindingContract`, `minimumDialogueLines`, `requiredReasonVariants`, `entryVariantContract`, `endingID`) | D | 설명 |
| `events[].choice.options[].*` (나머지: `responseContract`, `nextContract`, `visibleWhen`, `enabledWhen`, `effectApplication`, `authoredDialogueStatus`) | D | 설명 |
| `endings[].endingID`, `routeID`, `gameCastID`, `kind`, `eventID` | S | 엔딩 연결 |
| `endings[].official`, `contentScope` | D | 개발 표시(K4) |
| `speakers.*.name`, `speakers.*.actorID` | T | 이름표 |
| `scenes.*` | T | 배경 그림 |
| `worldFlags`, `relationshipFlags`, `clues` | S | 상태 ID 목록 |

### 3.2 `annual-bundle.json`, `lua-slice.json` (템플릿 묶음)

| 경로 | 분류 | 이유 |
|---|---|---|
| `bindings.*.templateID`, `characterConfigID`, `gameCastID`, `nodeIDMap.*`, `choiceIDMap.*` | S | 사건 ↔ 템플릿, 안정 ID |
| `module.templates.*.version`, `start` | S | 그래프 |
| `module.templates.*.nodes[].id`, `kind`, `next`, `condition`, `cases[]`, `otherwise`, `options[].id`, `options[].next`, `options[].requires`, `options[].effects[]` | S | 그래프, 조건, 효과 |
| `module.templates.*.nodes[].speaker`, `textKey`, `originalTextKey`, `promptKey`, `options[].textKey` | T | 어느 문장을 누가 말하나 |
| `module.templates.*.text.*` | T | 문장 |
| `module.profiles.*.mbti`, `module.profiles.*.parameters.*`, `module.characters.*.profileID`, `module.characters.*.parameterOverrides.*` | S | `personality` 조건이 읽는 값 |
| `module.characters.*.canonicalMemberID` | T | 그림 출처 |
| `module.characters.*.voiceOverrides.*` | T | 문장 |
| `module.moduleVersion`, `module.developmentOnly`, `sourceEventIDs`, `sourceSHA256` | D | 빌드 검사·라벨 |
| `approvedRules.affinity.*`, `approvedRules.*`의 규칙 값 | S | 시작 호감(14쪽 궁합표), 승인 규칙 |
| `approvedRules.approval.*`, `approvedRules.schemaVersion` | D | 승인 근거 라벨 |
| `lua-slice.json`: `events[].title` T, `events[].characterConfigID` S, `module.*`는 위와 같음, `sliceID` S, `developmentOnly` D | | |

### 3.3 표를 믿어도 되는 이유 (자동 확인)

- **문장 변이 시험(7.3절):** 모든 T 값을 바꾼 카탈로그(문장 끝에 글자 추가, 이름 교체, 멤버·그림 교체, 보이는 순서 뒤집기)를 만들어 구조 지문이 같은지, 같은 선택 경로가 같은 상태(문장 기록만 다름)를 내는지 매번 본다. T로 잘못 분류된 구조 필드가 있으면 여기서 깨진다.
- **D 제거 시험:** D 값을 모두 지우거나 바꿔도 컴파일과 경로 결과가 같아야 한다.

---

## 4. 이전 처리 (C9)

### 4.1 불러오기 순서

불러오기는 언제나 **사본 위에서** 한다. 원본 슬롯 파일은 이 과정에서 쓰지 않는다. 순수 함수 `save_contract.prepare_load(state, catalog, migrations)`가 결과 하나를 낸다.

1. `schemaVersion`이 코드보다 높다 → **거절**(미래 세이브). 원본 보존.
2. schema 4 → 5 변환(4.4절). 실패하면 거절.
3. 구조 지문이 같다 → **그대로(READY)**.
4. 다르면 이전 기록(4.2절)을 따라 단계마다 적용 → 새 카탈로그로 `validate_state` 통과 → **옮김(READY_MIGRATED)**. 처음 열 때 원본 파일을 숨은 칸 `_migrated-<슬롯>-<지문 앞 8자리>`로 복사해 둔다(`renpy.copy_save`).
5. 커서가 가리키던 대사·선택 자리가 새 판에 없다:
   - 그 사건에서 아직 **선택을 하지 않았다**(이번 발생의 기록에 선택 ID가 없다) → 커서를 새 판 그 사건의 첫 줄로 → **사건 처음부터(READY_REWOUND)**. 효과는 다시 주지 않는다(들어올 때의 효과는 이미 적용되어 있고, 사건에 다시 들어가지 않는다).
   - 이미 선택했다 → 6으로.
6. 같은 회차(`runID`)의 다른 슬롯 중 **안전 지점**(달력·일정·밤 화면)에서 저장됐고 1~4를 통과하는 가장 최근 기록을 찾는다 → 「이 기록은 옮길 수 없어 ○월 ○일 밤 기록에서 이어 갈 수 있어요」 제안(**SAFE_POINT**). 없으면 **거절(INCOMPATIBLE)**: 원본 보존, 이유와 「새 회차 시작」 안내. 새 회차로 몰래 바꾸지 않는다.

### 4.2 이전 기록 (`game/data/save_migrations.json`)

구조 지문이 바뀔 때마다 한 줄이 생긴다.

```json
{"from": "<옛 구조 지문>", "to": "<새 구조 지문>",
 "kind": "auto-additive | mapped",
 "idMap": {"event": {}, "node": {}, "choice": {}, "route": {}, "boundary": {},
           "calendar": {}, "flag": {}, "clue": {}},
 "castChanges": {"cast.04": {"policy": "add"}},
 "rulesPolicy": "applyForward | none",
 "approvedBy": "<Founder 승인 근거, mapped와 큰 변경에만>",
 "note": "무엇이 바뀌었나"}
```

- **auto-additive:** 옛 판의 S ID가 새 판에 모두 남아 있고 노드 종류가 바뀌지 않았으면 도구가 자동으로 만든다(대사 줄·비트·선택지·사건·플래그 **추가**). 사람 손이 필요 없다.
- **mapped:** 무엇인가 지워지거나 이름이 바뀌었다. event-system의 C8 대응표(옛 ID → 새 ID, 지운 것은 `null`)를 이 모양으로 받는다.
- **`flagBackfill` (2026-11-26 후속):** 새로 더한 사건 완료 효과는 이미 그 사건을 마친 세이브에서는 돌지 않는다. 그런 플래그는 이전 줄에 `{"scope": "relationship", "gameCastID": "cast.08", "flag": "introduced", "value": true, "whenCompletedEvent": "p3.common.m03.end"}`처럼 적는다. 불러올 때 `whenCompletedEvent`가 완료 목록에 있으면 그 플래그만 켠다(`save_contract._backfill_flag`). 점수·점검·탈락·결론은 다시 돌리지 않는다(이미 내린 판정은 그대로, 4.3 「점수·문턱 규칙 변경」과 같은 원칙). 첫 사용: 나츠 첫 만남(`149614a0…` → `fc91d2b5…`).
- **출시 관문:** `game/data/released_structures.json`에 출시한 빌드의 구조 지문을 모두 적는다. 출시 검사는 **출시한 모든 지문에서 지금 지문까지 길이 있는지** 확인한다. 길이 없으면 빌드 실패. 일부러 끊으려면 그 지문에 `unsupported`와 Founder 승인 근거를 적어야 한다.

### 4.3 ID 종류별 규칙

| 바뀐 것 | 세이브 처리 |
|---|---|
| 대사·선택 노드 ID 변경 | 커서, 대화 기록 ID, 처리한 선택을 새 ID로 바꾼다. 처리 기록(`receipts`)과 이력 해시는 과거 기록이라 그대로 두고, 결정 토큰만 새로 계산한다 |
| 대사·선택 노드 삭제 | 커서가 거기 있으면 4.1절 5번. 지난 기록에만 있으면 그대로 둔다(기록일 뿐) |
| 사건 ID 변경 | 완료 목록, 발생 기록(키 `날짜/사건/1` 포함), 커서, 복귀 지점을 바꾼다 |
| **이미 일어난 사건 삭제** | 하지 않는다. 런타임 카탈로그에 「은퇴한 사건」으로 남긴다(일정에 안 나옴, 기록 검증용). db-schema C4 묘비와 같은 원칙 |
| 플래그·단서 삭제 | 세이브에서 뺀다. `note`에 적는다 |
| 히로인 추가 | 관계 칸을 그 세이브의 시작 프로필 값(MBTI 궁합 열)으로 채운다. `castChanges` `add` |
| 히로인 제거 | 그 히로인 루트를 확정한 세이브는 옮기지 않는다(거절 + 안내). 아니면 관계 칸을 뺀다 |
| 배역 MBTI 변경 | `castChanges`에 방침이 있어야 한다(`keepAffection`: 지금 호감을 유지하고 앞으로 새 MBTI 규칙). 없으면 거절 |
| 점수·문턱 규칙 변경 | `rulesPolicy: applyForward`: 이미 받은 점수와 지난 판정은 그대로, 앞으로만 새 규칙. 결정 RC3 |
| 멤버 교체, 이름, 문장, 그림 | 구조 변경이 아니다. 이전 기록이 필요 없다 |

### 4.4 지금의 schema 4 세이브

옛 세이브는 옛 방식 지문(콘텐츠 전체 해시)만 갖고 있어서, 그 세이브의 구조를 직접 알 수 없다. 그래서:

- `save_contract.KNOWN_V4`에 「옛 방식 지문 → 구조 지문」 표를 둔다. 도구가 git 기록의 콘텐츠로 계산해 채운다. 최소한 지금 main(`ddde144`)의 새얀 연간·루아 슬라이스 두 카탈로그.
- 표에 있는 세이브 → schema 5로 변환(`castIdentity`를 `{배역: MBTI}`로, 구조·문장 지문 추가, `contractFingerprint` 제거, 라벨 갱신). 나머지 상태는 그대로이고 결정 토큰도 그대로다.
- 표에 없는 더 옛 개발 세이브 → 지금처럼 원본 보존 + 거절. 결정 RC5.

### 4.5 Ren'Py 쪽

- **불러온 직후 화면 다시 만들기:** `after_load`에서 현재 카탈로그로 대사·이름표·선택지·활동·후보 화면 값을 다시 만들고 명령을 새로 잡는다(K7). 이전·되감기를 했으면 되돌리기 기록을 막고(`renpy.block_rollback`) 진행 루프 처음(`year_resume` 라벨)으로 들어간다. 루프는 `run_state`만 보고 지금 화면을 그리므로 효과를 다시 주지 않는다.
- **스크립트가 바뀐 경우(K6):** `config.load_failed_label = "year_resume"`. 저장된 줄이 없으면 Ren'Py가 저장 변수를 복원한 뒤 이 라벨로 보낸다. 같은 확인을 거쳐 루프로 들어간다.
- **세이브에 넣는 값은 dict·list·문자열·숫자만.** 클래스 객체를 저장 변수에 두지 않는다(다음 판에서 피클이 깨지지 않게).
- **카탈로그를 세이브 밖으로:** 실행 중 고르는 카탈로그를 저장 변수가 아닌 모듈 값에 둔다(세이브 크기와 낡은 사본 문제, K7).
- **저장 폴더 이름(K5):** 결정 RC4.
- **회상(책장) 기록:** 프로필 판 2 → 3. 기록에 구조 지문을 적고 세이브와 같은 이전 경로를 쓴다. 회상 재생은 대화 기록의 **ID 경로**만 현재 그래프와 맞춰 보고 문장은 현재 것을 보인다(K8). 경로가 맞지 않으면 지금처럼 기록을 보관하고 「새 판에서 다시 얻으면 볼 수 있다」고 알린다.

---

## 5. 조건 붙은 효과 (M2)

event-system 4.3절의 펼친 묶음을 그대로 받는 최소 변경이다(P1). event-system EV7이 승인되면 P2(`onEnter`)도 같은 PR에 넣는다(결정 RC7).

### 5.1 모양

효과마다 선택으로 `when`(조건)을 붙인다. 쓰는 곳: 선택지 `effects`, 사건 `onComplete`, 사건 `onEnter`(P2).

```json
{"kind": "affection", "gameCastID": "cast.01", "amount": 5,
 "when": {"kind": "flag", "scope": "relationship", "gameCastID": "cast.01", "id": "last.pos"}}
```

`when`에는 지금 있는 조건 종류만 쓴다. 새 조건 종류는 없다.

### 5.2 언제 평가하나: 목록마다 사진 한 장

- 선택지 효과: **선택 명령이 시작되기 직전 상태** 하나로 모든 `when`을 평가한다(지금 `execute`의 `state`, 바뀌기 전 원본).
- `onComplete`: 완료 효과를 적용하기 직전 상태 하나.
- `onEnter`: 사건에 들어가는 순간의 상태 하나(같은 명령에서 앞 사건이 끝났다면 그 완료 효과까지 반영된 상태).
- 한 목록 안에서는 효과 순서가 결과를 바꾸지 않는다.

### 5.3 지키는 규칙

- `when`은 읽기만 한다(「조건은 읽기, 효과는 변경」).
- **한 선택 한 묶음:** 효과·커서·대화 기록·처리 기록이 한 결과로 확정되거나 모두 거절된다. 같은 토큰 재전송은 지금처럼 `AlreadyApplied`이고 추가 보상이 없다.
- **겹침 막기:** 한 목록에서 실제로 적용되는 효과 중 같은 히로인 호감이 둘 이상, 유대가 둘 이상, 같은 플래그에 서로 다른 값을 쓰는 것이 둘 이상이면 처리기가 명령을 거절한다(아무것도 확정하지 않음). event-system 펼치기가 「묶음은 서로 겹치지 않고 빠짐없이 덮는다」를 내보낼 때 검사하고, 처리기는 마지막 안전장치다.
- 적용된 효과만 `lastChanges`에 남는다. 건너뛴 효과는 남지 않는다.

### 5.4 함께 고칠 곳

- `narrative_graph.py` 템플릿 효과: `when`을 통과시키고 그 안의 `@cast`도 바꾼다.
- `guidance_data`의 「열린 활동 호감 상한」: 선택지마다 효과 **합**이 아니라 히로인별 **최댓값**을 쓴다(묶음이 여럿이어도 하나만 적용되므로).
- 「선택 수치 미리보기」 설정: 지금 상태로 `when`을 평가해 실제로 적용될 효과만 보인다.
- 세이브 모양은 바뀌지 않는다. 감정은 관계 플래그다(event-system 3.3절).

---

## 6. 이름 토큰 (C2 런타임)

### 6.1 문법

| 토큰 | 뜻 | 예 (새얀 / 루아) |
|---|---|---|
| `{cast:cast.01}` | 배역 이름 | 새얀 / 루아 |
| `{cast:cast.01|은}` | 이름 + 받침에 맞는 조사 | 새얀은 / 루아는 |
| `{player}`, `{player|은}` | 플레이어 이름(이미 있는 `{player}` 치환을 넓힘) | |

참고: 지금 코드의 플레이어 치환은 `[player]`가 아니라 `{player}`다(`p2_presentation.safe_text`). 현재 콘텐츠에서 쓰는 곳은 0곳이다.

### 6.2 조사 (2026-11-25 정정: db-schema 문법으로 하나로)

토큰 문법의 정본은 db-schema `db/tools/yeardb/tokens.py`(CHANGE_MGMT_SPEC 4절)이고, 게임의 `name_tokens.py`는 같은 규칙을 그대로 쓴다. 구분자는 `|`(용어 사전), `:` 구분자는 쓰지 않는다.

- 조사: 은/는, 이/가, 을/를, 과/와, 이랑/랑, 으로/로(ㄹ 받침이면 로), 아/야(부를 때, `|야`), 이야/야(서술, `|이야`), 그리고 그대로 붙는 의·에게·도·만. 짝 중 어느 쪽을 써도 이름 끝 받침이 고른다.
- 이름 종류: `{cast:cast.01.short}`, `{cast:cast.01.nick|야}`(그 배역에 그 이름이 있을 때만, 없으면 컴파일 실패).
- 처음 설계의 `애칭`·`이에요`·`이나` 키는 없앴다. 「새얀이」 같은 애칭 접미사는 db-schema가 `.nick` 이름과 사람 확인 목록으로 다룬다.
- 한글로 끝나지 않는 플레이어 이름은 받침 없는 쪽을 붙인다(db 규칙과 같음).

### 6.3 어디서 바꾸나: 한 함수

`p2_presentation.render_text(text, state, catalog)` 하나가 토큰을 푼다(`safe_text`를 대신함). 쓰는 곳: 대사, 이름표, 선택지 질문, 선택지 글, 대화 기록, 회상, 효과 알림, 수첩·밤 요약, 후보 화면, 슬롯 표시. 화면 코드에 글자로 박힌 「새얀」 17곳은 배역 표에서 이름을 읽게 바꾼다.

- **세이브에는 토큰 그대로** 둔다. 대화 기록(`transcript`)은 지금처럼 글을 갖지만, 화면에 보일 때는 **현재 카탈로그에서 그 ID의 문장**을 꺼내 토큰을 푼다. 그 ID가 사라졌으면 저장된 글을 푼다. 그래서 이름을 바꾸면 지난 대화 기록도 새 이름이다(결정 RC6).
- **Ren'Py 텍스트 태그 막기:** 토큰을 푼 뒤 남은 `{`는 `{{`로 바꿔 Ren'Py가 명령으로 읽지 않게 한다. 이야기 글을 그리는 화면 `text`는 `substitute False`로 `[ ]` 치환을 끈다. 대사 줄(`story_character "[active_line]"`)은 한 번만 치환되므로 같은 함수 결과를 그대로 쓴다. `{`, `[`, `%`가 든 시험 문장으로 네 곳(대사, 선택지, 대화 기록, 회상)을 확인한다.
- **컴파일 검사:** T 문장 안의 `{…}`는 모두 알려진 토큰이어야 하고, 배역이 있어야 하고, 조사 키가 표에 있어야 한다. 아니면 빌드 실패(db-schema C6 「풀리지 않은 토큰」과 같은 규칙).
- 이름의 정본은 배역 표 하나(`casts[].name`). `speakers.*.name`과 actor JSON `displayNameKo`는 db-schema가 내보낼 때 만든다. 게임의 이름표는 이미 배역 표를 먼저 읽는다(`p2_presentation.speaker_name`).

---

## 7. 옛 세이브 시험 (C10)

### 7.1 시험 자료 보관

`renpy/phase3-year-runtime/tests/save-fixtures/<앱 버전>/`에 **실제 엔진이 만든 세이브 파일**을 둔다. 한 번 넣은 자료는 고치지 않는다. 새 빌드는 새 폴더를 더한다.

| 자리 | 왜 |
|---|---|
| 첫날 달력 | 안전 지점 |
| 사건 중 대사 | 커서 이전 |
| 선택 화면 | 선택 전, 명령 다시 잡기 |
| 선택 직후 반응 대사 | 선택 뒤 효과가 두 번 들어가지 않는지 |
| 일정(활동 고르기) | 비용 기록 |
| 밤(`auto-night`) | 안전 지점, 4.1절 6번의 대상 |
| 10월 후보 화면 | 경계 |
| 엔딩 결과 + 책장 기록(persistent) | 회상 |
| 루아 슬라이스 중간 | 두 번째 카탈로그 |

`manifest.json`: 만든 앱 버전과 커밋, schema, 구조·문장 지문, 파일마다 sha256, 기대 재개 지점(mode, nodeID, revision).

### 7.2 매번 도는 Python 시험 (`local_verify.sh`)

세이브 파일 안의 JSON 미리 검사 값(`year_state_preflight`)을 꺼내 `prepare_load`에 넣고 기대 결과(READY, schema 4 변환 등)와 상태가 맞는지 본다. Ren'Py 없이 돈다.

### 7.3 문장 변이 시험 (「문장만 바꾼 빌드」)

모든 T 값을 바꾼 카탈로그를 만든다: 문장 끝에 글자 추가, 새얀 이름을 다른 이름으로, 멤버 ID·그림 교체, 이름표·배경 교체, 보이는 순서 뒤집기. 그리고:

- 구조 지문이 같고 문장 지문은 다르다.
- 7.1의 모든 세이브가 READY다.
- 기존 경로 시험(`test_approved_player_paths.py` 등)이 같은 상태를 낸다(대화 기록 글만 다름).

반대 시험: 효과 값 하나를 바꾸면 구조 지문이 바뀌고, 이전 기록이 없으면 INCOMPATIBLE, auto-additive 변경이면 READY_MIGRATED.

### 7.4 실제 엔진 시험 (SDK)

`tests/phase8/native_previous_build.rpy`와 같은 방식으로: 보관한 세이브를 임시 저장 폴더에 복사 → 현재 빌드에서 불러오기 → 화면과 `run_state` 확인 → **첫 입력이 한 번만 확정**되는지 → 원본 파일 바이트가 그대로인지. 환경 변수 `MIYEONSI_QA_TEXT_MUTATION=1`이면 게임이 7.3의 변이 카탈로그로 뜨고 같은 확인을 한다. 이것이 「문장만 바뀐 빌드가 옛 세이브를 불러온다」의 엔진 증거다.

---

## 8. 구현 범위와 순서 (승인 뒤)

| 단계 | 내용 | 파일 |
|---|---|---|
| 1 | 지문 분리, schema 5, schema 4 변환, 불러오기 순서, Ren'Py 재개, 회상 ID 비교, 시험 자료와 시험 (R5·C9·C10) | 새 `game/save_contract.py`, `p2_core.py`, `narrative_replay.py`, `script.rpy`, `route_catalogs.rpy`, `shell_frame.py`, `options.rpy`(RC4에 따라), `game/data/save_migrations.json`, `released_structures.json`, 새 시험 폴더 |
| 2 | 조건 붙은 효과(M2), RC7이면 `onEnter` | `p2_core.py`, `narrative_graph.py`, 화면의 수치 미리보기 |
| 3 | 이름 토큰(C2 런타임), 화면 코드의 이름 17곳 | `p2_presentation.py`, `screens.rpy` 외 rpy |
| 문서 | 기능명세, 요구사항, 아키텍처, 저장 방침 | `docs/specs/FUNCTIONAL_SPEC.md`, `docs/specs/REQUIREMENTS.md`, `docs/ARCHITECTURE.md`, `renpy/phase3-year-runtime/docs/CAPABILITIES_AND_SAVES.md` |

- `year.json`은 손으로 고치지 않는다. 1~3단계는 콘텐츠 변경 없이 된다(새 규칙은 기존 콘텐츠에서 아무것도 안 바꾼다). 토큰으로 바꾸는 일은 db-schema C2가 한다.
- 검증: `scripts/local_verify.sh`, 새 Python 시험, SDK lint, 실제 저장·불러오기(7.4). 결과는 사실대로 적는다.
- `docs/DECISIONS.md`는 고치지 않는다. 2026-10의 「새 카탈로그 전체 지문으로 격리, 이전 세이브는 옮기지 않음」(`CAPABILITIES_AND_SAVES.md` 저장 경계, `narrative_loader.py` 주석, REQUIREMENTS NFR-04)을 대체하는 결정 후보를 커맨더에게 보고한다.

---

## 9. Founder가 정할 것

| ID | 질문 | 추천 |
|---|---|---|
| RC1 | 이 방향 전체: 문장·이름·그림·버전 숫자만 바뀐 업데이트는 세이브를 그대로 연다. 구조가 바뀌면 옮기고, 못 옮기면 원본을 지키고 알린다 | 승인 |
| RC2 | 사건 도중 세이브를 옮길 수 없을 때 | 아직 안 골랐으면 그 사건 첫 줄부터. 이미 골랐으면 같은 회차의 최근 밤 기록을 권한다. 원본은 남긴다 |
| RC3 | 패치로 점수·문턱 규칙이 바뀌면 진행 중 회차는 | 받은 점수는 그대로, 앞으로의 선택만 새 규칙. (옛 규칙 유지는 옛 규칙 코드를 계속 싣고 다녀야 해서 비추천) |
| RC4 | 저장 폴더 이름(지금 `MiyeonsiSaeyanYear-050-private-development`) | 지금은 그대로. 첫 공개 빌드 전에 한 번만 바꾸고 그 뒤로는 절대 안 바꾼다. 바꿀 때 개발 세이브를 한 번 옮겨 준다 |
| RC5 | 지금 schema 4 세이브(지금까지의 플레이 기록) | 지금 main 내용으로 만든 세이브는 자동 변환. 그보다 옛 개발 세이브는 원본만 보존 |
| RC6 | 대화 기록과 회상에서 고친 문장을 보여 줄까, 그때 본 문장을 보여 줄까 | 고친 문장(이름 바꿈도 함께 반영) |
| RC7 | 사건 입장 효과(`onEnter`, event-system EV7)를 이 런타임 PR에 함께 넣을까 | 예(EV7 승인 시) |

## 10. 다른 세션에 넘길 것

- **db-schema:** C5가 `save_contract.FIELD_CLASSES`를 import해 영향 분류를 낸다. C2 시드 변환(179곳, 「새얀이」 85곳 주어/애칭 검토 목록, 왕복 검사). 효과 `when` 내보내기(`effect.when_condition_id`). 출시한 판에 있던 사건은 세이브 기록에 남아 있을 수 있으므로 지우지 않고 「은퇴한 사건」으로 내보내기(C4). `versions`는 라벨로만.
- **event-system:** C8 대응표를 4.2절 `idMap` 모양으로. 펼친 묶음의 「겹침 없음·빠짐없음」 검사.
- **voice-rules:** 검사기가 `{cast:id}`, `{cast:id:조사}`, `{player}`를 이름 자리로 이해.
- **ref-cast:** 루아 대사도 토큰으로(규칙이 들어간 뒤).

## 11. 모르는 것과 위험

- `after_load`에서 진행 루프로 다시 들어가는 방식과 `load_failed_label`이 이 게임의 호출 스택(화면 호출 중 저장)에서 어떻게 동작하는지는 **엔진에서 아직 확인하지 않았다.** 1단계에서 7.4 시험으로 먼저 확인한다.
- 세이브에 `catalog` 전체가 들어간다는 점(K7)은 코드에서 추론했다. 실제 세이브 파일로 확인한다.
- 조사 고르기는 이름 마지막 글자의 받침만 본다. 외래어 이름의 예외는 없다고 가정한다.
- `KNOWN_V4`는 git 기록으로 다시 만들 수 있는 빌드만 덮는다.
- 이 저장소에는 아직 실제 `.save` 시험 자료가 없다(`evidence/`에는 JSON 기록만 있다). 7.1의 첫 자료는 이번 구현 전 빌드(main)로 만들어야 「옛 세이브」가 된다.

---

## 12. 구현하며 확인·변경한 것 (2026-11-25)

- **K7 정정:** 세이브에 카탈로그 전체가 들어간다는 추론은 틀렸다. 실제 세이브의 상태 기록(`log`)은 첫날 약 24KB다. 카탈로그를 세이브 밖으로 빼는 작업은 하지 않았다.
- **K10 (새로 찾음, 가장 위험):** Ren’Py는 세이브를 「저장 순간의 스크립트 문장」에서 다시 연다. 문장 이름이 바뀌면(스크립트 수정·재컴파일) 오류 없이 **더 이른 체크포인트로 되돌아가 저장 변수까지 옛 값으로** 돌린다. 실측: 이전 빌드의 10월·밤 세이브를 다른 프로세스에서 열자 이전 빌드 자신에서도 첫날 상태로 열렸다. 대응: 불러오기의 진행 정본을 세이브 JSON의 `year_state_preflight`로 바꾸고(`p2_presentation.PENDING_LOAD`), 불러온 뒤 언제나 `year_resume`에서 루프를 다시 시작한다. 실기 시험이 이 경우를 덮는다.
- **호환 데이터 파일 하나:** `released_structures.json`을 따로 두지 않고 `game/data/save_migrations.json` 한 파일(`releasedStructures`, `legacySchema4`, `migrations`, `inventoryFiles`)과 구조별 ID 목록 `game/data/save_structures/<지문>.json`으로 했다. 도구는 `scripts/save_compat.py`.
- **자동 이전의 범위:** 옛 구조의 ID(노드 종류·소속 사건, 선택, 사건, 루트, 경계, 날짜, 플래그, 단서, 배역과 MBTI)가 모두 남아 있고 규칙 해시가 같으면 자동으로 옮긴다. 이미 있는 선택의 효과·조건 값이 바뀐 것도 여기 들어가며 앞으로의 선택에만 적용된다. 규칙 해시(`rules`, 시작 프로필, 승인 규칙, MBTI 목록)가 바뀌면 검토된 항목이 필요하다.
- **schema 4 인식:** `legacySchema4`에 새얀 연간 `94eae3ec…` → `bd270f7d…`, 루아 `28f2920f…` → `75b1555d…`를 넣었다. 출시 구조로 개발 0.6.1의 두 구조를 기록했다.
- **손상 판정:** 구조가 같은데 검증에 실패하면 `damaged`다. 옮기지 않은 세이브의 결정 토큰은 다시 계산하지 않는다(위조 토큰을 고쳐 주지 않기 위해).
- **화면 문구:** 플레이어가 보는 연간 화면의 이름(타이틀 부제, 시작 화면, 자동 칸 이름, 책장 안내, 범위 화면, 이야기 선택, 이어하기 안내)은 토큰으로 바꿨다. 개발 도구 화면(`module_review.rpy`, 개발 검수 설명, 껍데기 메인 룸)과 창 제목(`config.window_title`, 카탈로그보다 먼저 정해짐)은 그대로 두었다.
- **`onEnter`:** RC7대로 처리기에 넣었다. 지금 콘텐츠는 쓰지 않는다. 쓰는 콘텐츠는 event-system EV7 승인 뒤 db-schema 내보내기로 들어온다.
- **멤버 교체 시 actor JSON:** 게임 시작 때 `motion.rpy`가 배역과 actor JSON의 멤버 ID 일치를 검사한다. 멤버를 바꾸면 actor JSON도 같이 바뀌어야 한다(db-schema C1이 생성). 세이브와는 무관하다.
- **시험 자료:** `tests/save-fixtures/app-0.6.1-main-ddde144/`에 main `ddde144` 빌드가 실제 UI 진행으로 쓴 세이브 10개(첫날 달력, 사건 중 대사, 선택 화면, 선택 직후 반응, 일정, 밤, 10월 후보, 종장 선택 전, 엔딩, 루아 선택)와 책장 기록을 넣었다. 시작 화면의 개발 옵션 두 개는 헤드리스 macOS에서 스크롤 영역 클릭이 멈춰 변수로 골랐다(진행 상태는 주입하지 않음).


## 13. 검증 기록 (2026-11-25, macOS arm64, Python 3.14, Ren'Py 8.5.3 SDK)

| 무엇 | 명령 | 결과 |
|---|---|---|
| 기존 검사 + 세이브 계약 + lint | `RENPY_SDK=… bash scripts/local_verify.sh --lint` | 통과(exit 0). `save_compat.py check` OK, `tests/phase9/test_save_contract.py` 33건 OK, lint 오류 없음 |
| 이전 빌드 세이브 10개, 현재 빌드 실기 | `run_native.py … --tests p9_native_old_saves` (`MIYEONSI_SAVE_FIXTURES`, `MIYEONSI_TEST_LIB`) | 통과. 10개 모두 저장 지점 그대로(mode·커서·revision), 첫 선택 한 번만 확정, 원본 바이트 그대로, 숨은 사본 생성 |
| 같은 세이브, 문장만 바꾼 빌드(대사·이름 「루미」·멤버 M09·순서) 실기 | `--tests p9_native_old_saves_text_patch` | 통과. 화면 대사가 바뀐 문장으로 보임 |
| 손상·미래·배역 MBTI 불일치 세이브 거절과 원본 보존 | `--tests p8_native_corrupt_preservation` | 통과 |
| 새 schema 5 세이브 저장→다시 시작→불러오기→다음 입력 | `--tests p9_native_new_save_roundtrip` | 통과 |
| 이전 빌드에서 세이브 만들기(시험 자료) | `generate_fixture_capture.py` → `native_fixture_capture.rpy`를 main `ddde144` 사본에서 실행 | 통과(연간 60초, 루아 7초) |

실행하지 않은 것: Windows 실기, 패키지(`build_pc.sh`) 빌드, 사람이 직접 하는 클릭 플레이, `tests/phase3/native_paths.rpy` 같은 옛 생성 UI 경로(PR12 시작 화면과 맞지 않아 main에서도 시작 화면에서 멈춤). `tests/shell/test_shell_frame.py`의 실패 2건과 `tests/phase5/test_modular_graph.py`의 골든 해시 실패 1건은 main에서도 같다. 시험이 다시 쓴 `evidence/` 파일 세 개는 main에서도 같은 값으로 바뀌는 낡은 기록이라 되돌렸다.

---

## 14. F16 사건 흐름에 필요한 런타임 점검 (설계만, 구현 전)

요청: 커맨더 2026-11-25. 근거: 마스터 플랜 1절 F16(사건 안은 한 갈래, 점수·감정·기억은 사건 끝 결론으로만 다음 길을 정함), event-system `fa0e61c`의 `docs/design/event-system/grouping.md` 3절(달 결과·이탈). 코드 기준: 이 브랜치 `p2_core.py`(조건 붙은 효과, `onEnter` 포함). **구현은 event-system·db-schema가 표 모양을 확정하고 Founder가 승인한 뒤에 한다.**

### 14.1 이미 되는 것

| F16에 필요한 것 | 지금 방법 | 근거 |
|---|---|---|
| 활동(일정 화면) 사건을 날짜·선행 사건·소개 여부로 열기 | `availability`의 `notBefore`/`notAfter`/`prerequisiteEventIDs`/`requiresIntroduction` | `p2_core.event_available` |
| 등장을 사건 도입에서 한 번 정하기 | `onEnter` 효과 + `when`(호감 문턱 `affectionAtLeast`, 기억·감정 `flag`, `completedEvent`)으로 관계 플래그 `present` 켜기 | 5절, `p2_core._enter` |
| 감정 결론·기억 플래그 남기기 | 선택 효과나 `onComplete` 효과로 관계 플래그 쓰기. 다음 사건은 `flag` 조건으로 읽음 | `apply_effects` |
| 「호감 20 이상이었다」 기록 | `onComplete`에서 `when: affectionAtLeast 20`이면 플래그 `reached20` 켜기 | 기존 조건 |
| 80 특별 이벤트·엔딩 자격 | 10월 경계 후보(호감 80 이상), 종장 경계 엔딩 판정 | `query_route_candidates`, `resolve_ending` |
| 결론 플래그의 세이브 | 관계 플래그라 세이브 모양 그대로. 새 플래그 ID 추가는 자동 이전(4.3절) | `relationships[c].flags` |

### 14.2 모자라는 것

| # | 모자라는 것 | 지금 코드 | 제안 | 세이브 영향 |
|---|---|---|---|---|
| G1 | **사건 열림에 일반 조건을 못 쓴다.** 호감 문턱 사다리, 「기억 플래그가 켜져 있으면」, 「실망 결론이면」으로 사건을 열 수 없다 | `availability` 키는 날짜·소개·선행 사건·선택 루트·월드 플래그 1개뿐(`p2_core.py` 265행 검사, `event_available`) | `availability.requires`에 기존 조건 트리(`affectionAtLeast`, `flag`, `completedEvent`, `all/any/not`)를 받는다. `event_available`이 `evaluate`로 읽는다. 새 조건 종류는 필요 없다 | 없음(콘텐츠 구조 필드, 분류 S) |
| G2 | **조건으로 막힌 필수 사건이 달력을 멈춘다.** 필수 사건은 `_enter`에서 `event_available`이 거짓이면 `EventUnavailable`로 명령이 거절된다. 컴파일도 「모든 필수 사건이 달력에 있음」을 요구한다 | `_mandatory_id`, `_enter`, `compile_catalog`의 `scheduled_events` 검사 | 달력 칸에 「후보 목록 중 처음으로 열린 사건 하나, 없으면 건너뜀」을 허용한다(예: `{"firstOpen": [eid, …]}`). 건너뛴 칸은 발생 기록 없이 `mandatoryIndex`만 넘긴다. 사다리 사건을 활동으로 두면 G2 없이 G1만으로 된다 → event-system이 고를 것 | 없음. 기존 세이브의 `mandatoryIndex` 뜻은 그대로 |
| G3 | **사건 결론(그 사건에서 받은 Δ의 합: 좋음·그대로·실망)을 읽는 조건이 없다.** 점수는 저장하지 않으므로(R4) 사건 끝에 합을 알 방법이 없다 | `affectionAtLeast`는 절대값만 읽는다 | 처리기가 사건 발생 기록에 히로인별 Δ 합을 더한다: `occurrences[oid].affectionDelta = {cast: 정수}`(clamp 전 값, 적용된 효과만). 조건 종류 하나 추가: `eventAffectionDelta {gameCastID, sign: "pos"|"zero"|"neg"}`, `onComplete`의 `when`에서만 허용. 결론은 `onComplete` 효과로 관계 플래그(`trend.up`, `trend.down1`, `trend.down2` 등)에 남긴다 | **세이브 schema 5 → 6.** 이전: 끝난 발생은 `{}`, 진행 중 사건은 `{}`로 시작(그 사건 결론이 「그대로」 쪽으로 기울 수 있음 — 방침 결정 필요). 대안: 펼치기 단계에서 선택마다 「순 개수」 플래그를 갱신하는 묶음을 만들기(런타임 변경 없음, 묶음 수가 사건당 최대 15배) — 비추천 |
| G4 | **이탈한 히로인이 10월 후보에서 빠지지 않는다** | `query_route_candidates`는 호감·소개·루트 켜짐만 본다 | 규칙 한 곳에 후보 제외 플래그를 둔다(`rules.routeCandidateExcludeFlag: "left"`, 이유 코드 `Departed`). 등장 후보 제외는 데이터 조건(`not flag left`)으로 이미 된다 | 없음 |
| G5 | **모두 이탈하면 그 시점에 공통 조기 종료로 가는 길이 없다.** 엔딩은 10월 경계와 종장 경계에서만 시작된다. 엔딩 이유 값도 `no_eligible_routes`, `explicit_decline` 둘뿐이다 | `_complete_event`의 경계 처리, `validate_state`의 이유 표 | 사건이 끝날 때 「켜진 루트의 히로인이 모두 `left`」이면 `commonCloseEndingID`로 들어가는 규칙과 이유 값 `all_departed`(엔딩 사건 `reasonVariantLines`에 대응 대사) | 없음(새 이유 값은 앞으로의 세이브에만 생김) |
| G6 | **이탈 장면(그 히로인 배드 「이른 판」)을 사건 끝에 바로 붙일 수 없다.** `onComplete`는 다른 사건으로 들어가지 못한다 | `_complete_event` → `_resume` | 둘 중 하나: (a) G1+G2로 「`left` 켜짐 ∧ 아직 안 봄」인 이별 사건을 다음 달력 칸 후보 맨 앞에 둔다(런타임 추가 없음), (b) 사건에 `followUp` 후보 목록을 두고 완료 직후 처음 열린 것으로 들어간다. **(a) 추천** | 없음 |
| G7 | 화면이 등장한 히로인만 그리지 않는다(`activeCastIDs`는 노드에 고정) | `current_node`, `set_node_visuals` | 사건에 등장 플래그 이름을 적으면 `current_node`가 그 플래그가 켜진 배역만 남긴다(읽기 전용, 이전 설계 P4) | 없음 |

이탈의 「되돌리지 않음」은 `left`를 끄는 효과를 내보내기 검사에서 막는 것으로 지킨다(런타임 추가 불필요).

### 14.3 정할 것 (구현 전)

- **G3 방식:** 처리기 필드(추천, schema 6) 또는 펼치기 묶음. 처리기 필드면 「진행 중 사건 세이브의 결론을 어떻게 볼지」(0부터 다시 셈 / 그 사건만 결론 없음으로 처리).
- **G2:** 단계 사다리 사건을 필수 달력 칸으로 둘지 활동으로 둘지(event-system).
- **G6:** (a) 다음 칸 맨 앞 / (b) 사건 직후 붙이기.
- 표 모양(G1의 `availability.requires`, G2의 칸 모양, G3의 결론 플래그 이름)은 event-system·db-schema가 확정한다. 확정되면 이 절을 구현 명세로 바꾼다.

---

## 15. 사건 흐름 런타임 PR 설계 (F16 · 백엔드 검토 G7)

Status: **Founder 승인 2026-11-25 (RC8~RC12 추천안, RC10은 아래처럼 다듬음)** · 이 브랜치에서 구현.
근거: 마스터 플랜 F16, event-system `7ee03c6`의 `backend-review.md` 3·4절(G7)과 `db-shapes.md`, db-schema `db/F16_SCHEMA_DESIGN.md`(Founder 승인 J1·J2), 이 문서 14절. 보류: G10(표정 바뀌는 시점, EV36), 여러 명 장면의 말하는 순서·배치(EV35).

### 15.0 플레이어 입장에서 무엇이 달라지나

- 히로인마다 호감이 문턱(20·40·60·80)을 넘으면 그 히로인의 다음 단계 사건이 일정에 열린다. 기억이나 지난 사건의 결론으로 열리는 사건도 생긴다.
- 공통 사건에는 그달 자격이 되는 히로인이 최대 5명 등장하고, 화면에도 등장한 사람만 선다. 누가 오는지는 무작위가 아니라 순서 규칙으로 정해진다.
- 사건이 끝나면 히로인마다 결론 「좋음 / 보통 / 나쁨」이 정해지고, 다음 길(열리는 사건, 흔들림 경고, 이탈)에 쓰인다.
- 나쁨 결론이 연속 두 번이거나, 호감 20을 찍었다가 0으로 떨어지면 그 히로인은 떠난다(되돌리지 않음). 5월·7월 점검에서 기준에 못 미친 히로인은 후보에서 빠진다. 떠나거나 빠진 히로인은 10월 후보에 나오지 않는다.
- 지금 새얀 1년 51사건은 이 기능을 쓰지 않으므로 플레이가 그대로다. 기존 세이브는 계속 열린다.

### 15.1 이미 이 브랜치에 있는 것

| 항목 | 상태 |
|---|---|
| P1 조건 붙은 효과 `when`(목록마다 사진 한 장, 겹치면 명령 거절) | 구현됨(5절) |
| P2 `onEnter`와 조건 붙은 `onComplete` | 구현됨. 단 `onEnter`의 사진 시점을 15.3에서 「등장 결정 뒤」로 바꾼다 |
| 결론·감정·기억 플래그의 세이브 | 관계 플래그라 모양 그대로. 새 플래그 ID 추가는 자동 이전 |

### 15.2 데이터 모양 (런타임이 읽는 것, `year.json`)

이름은 db-schema 표를 내보낸 결과다. 모두 구조 필드(S)로 `FIELD_CLASSES`에 넣는다. 설정이 없는 사건·카탈로그는 지금과 똑같이 돈다.

| 위치 | 필드 | 출처 표 |
|---|---|---|
| `rules.eventOutcome` | `{"goodMinSum": 5, "badMaxSum": -5}` | `rule_event_outcome` (J2 제안값) |
| `rules.dropout` | `{"consecutiveBad": 2, "floorAfterReached": 20}` | `rule_dropout` (J2) |
| `rules.presence` | `{"lockedMax": 3}` (루트가 잠기면 루트 히로인 + 2) | db-shapes 5.3 |
| `events[].availability.requires` | 조건 나무(지금 있는 잎). 날짜·선행 사건 등과 AND. 「또는 길」은 내보낼 때 `any`로 합친다 | `event.open_condition_id`, `event_open_alt` (P6) |
| `events[].presence` | `{"maxPresent": 1~5, "rankBy": ["ladder_done","affection","fixed"] 중 순서 목록, "candidates": [{"gameCastID","priority","requires"}]}` | `event_presence_rule`, `event_slot_candidate` |
| `events[].conclusion` | `true`면 끝날 때 결론을 계산하고 `concl.<사건 ID>.good/.bad`를 쓴다 | 결론 대상 사건 |
| `events[].checkpoint` | `{"keepMin": 20|null, "contenderMin": 60|null}` | `relationship_checkpoint` (5월 20, 7월 40·60) |
| `events[].ladder` | `{"gameCastID", "rung"}` (`rankBy: ladder_done`이 센다) | `ladder_rung` |
| `farewellEvents` | `{배역 ID: 이별 사건 ID}` (사건 종류 `farewell`, 달력에 없음) | `ending.kind = bad_early`를 사건으로 내보냄(15.6) |

런타임이 소유하는 관계 플래그(이름 고정, 쓰는 기능이 있으면 `relationshipFlags`에 등록돼 있어야 컴파일 통과): `introduced`(만남, 기존), `present`, `trend.down1`, `reached20`, `dropped`, `cut`, `contender`, `concl.<사건>.good`, `concl.<사건>.bad`. 내보내기 검사(db-schema)와 컴파일 검사(런타임) 둘 다: 콘텐츠 효과가 `dropped`·`cut`을 거짓으로 쓰면 실패(되돌리지 않음). `present`·`concl.*`는 콘텐츠 효과가 쓰지 못한다(런타임만 씀).

### 15.3 사건에 들어갈 때 (P2 등장 · P5 시작 기록)

한 명령 안에서 이 순서로 확정한다.

1. **등장 결정**(`presence`가 있을 때): 후보 중 `requires`가 참이고 `dropped`·`cut`이 아닌 사람을 고른다. `rankBy` 순서대로 정렬한다(`ladder_done` = 그 배역의 끝낸 사다리 사건 수 많은 순, `affection` = 호감 높은 순, `fixed` = `priority` 순). 끝까지 같으면 `priority`, 그다음 배역 ID. 위에서 `maxPresent`명(루트가 잠겼으면 루트 히로인을 맨 앞에 두고 `lockedMax`명)에게 `present`를 켠다. 무작위 없음.
2. **시작 기록**: 이 사건의 「추적 대상」(등장한 사람, `presence`가 없으면 `effectTargets`)마다 발생 기록에 시작 호감과 Δ 합 0을 적는다.
3. **`onEnter` 효과**: 1·2가 끝난 상태 한 장으로 `when`을 평가한다(등장 여부를 읽을 수 있게).

### 15.4 사건 안 (P5 Δ 합)

- 추적 대상에게 호감 효과가 적용될 때마다 그 발생 기록의 Δ 합에 **효과 값 그대로**(0·100에서 잘리기 전)를 더한다. 결론은 「받은 점수의 합」이다(결정 RC8).
- **새 조건 잎 하나 `eventOutcome {gameCastID, outcome: good|same|bad}`**: 지금 진행 중인 사건의 Δ 합을 `rules.eventOutcome`으로 판정한다. 읽기 전용이고 사건 안 대사·`branch`·`when`에서만 쓸 수 있다. **필요한 이유:** 결론 대사(「나인기 정리 + 히로인 × 결론 한 줄」)는 완료 노드 **앞**에 나오는데, `concl.*` 플래그는 완료 때 쓰인다. db-shapes 0절의 「새 잎 없음」을 이 한 개만큼 고친다(event-system에 알림).

### 15.5 사건이 끝날 때 (P2·P5 결론, 이탈, 점검)

완료 명령 하나 안에서 이 순서로 확정한다. 앞 단계 결과를 뒤 단계가 읽는다.

1. **결론**: 추적 대상마다 Δ 합 → 좋음(≥ 5) / 보통 / 나쁨(≤ −5). 등장하지 않은 히로인은 보통. `conclusion: true`면 `concl.<사건>.good/.bad`를 쓴다(보통이면 둘 다 거짓). 표기는 F21 T-G: 결론은 좋음·보통·나쁨, 「실망」은 감정 이름으로만 쓴다.
2. **흐름·이탈**(`rules.dropout`이 있을 때, 추적 대상에게): 나쁨이면 `trend.down1`이 이미 켜져 있을 때 `dropped`를 켜고, 아니면 `trend.down1`을 켠다. 좋음이면 `trend.down1`을 끈다. 그 밖에 만난 히로인 모두: 호감 ≥ 20이면 `reached20`을 켜고, `reached20` ∧ 호감 0이면 `dropped`를 켠다.
3. **점검**(`checkpoint`가 있을 때, 만났고 떠나지 않은 히로인 모두): 호감 < `keepMin`이면 `cut`. `contenderMin`이 있으면 호감 ≥ 그 값인 사람에게 `contender`를 켜고 아닌 사람은 끈다.
4. **작성된 `onComplete` 효과**: 1~3이 끝난 상태 한 장으로 `when`을 평가한다(감정 정리, `endemo.*` 옮기기 등).
5. **기록 마감**: 추적 대상마다 끝 호감과 결론을 발생 기록에 적는다(15.7). `present`를 모두 끈다.
6. **이별 장면**: 이번 완료에서 새로 `dropped`가 된 히로인에게 `farewellEvents`가 있으면 바로 그 사건으로 들어간다(결정 RC11). 이별 사건이 끝나면 원래 사건의 복귀 지점으로 돌아간다. 여러 명이면 배역 ID 순.
7. **모두 떠남**(결정 RC12): 켜진 루트의 히로인이 모두 `dropped` 또는 `cut`이고 루트가 아직 잠기지 않았으면, 이별 장면 뒤 공통 조기 종료로 간다. 엔딩 이유 `all_departed`를 새로 둔다.

재전송은 지금처럼 `AlreadyApplied`이고, 불러오기·회상·화면 다시 그리기는 1~7을 다시 실행하지 않는다.

### 15.6 열림 · 경계 · 화면

- **P6 열림:** `event_available`이 `availability.requires`를 `evaluate`로 읽는다. 사다리 사건은 활동(일정 화면)이라 14절 G2(필수 칸 건너뛰기)는 필요 없다. 필수 달력 사건에는 `requires`를 쓰지 못하게 컴파일이 막는다(달력이 멈추지 않게).
- **P7 경계:** `query_route_candidates`가 `dropped`·`cut`인 히로인을 후보에서 빼고 이유 코드 `Departed`·`Cut`을 준다. 화면 문구는 `candidate_reason`에 두 줄 추가.
- **P4 화면(읽기 전용):** `presence`가 있는 사건은 대사 노드의 `activeCastIDs`를 `present`가 켜진 배역으로 좁혀 그린다. 다섯 명 배치·말하는 순서(EV35)는 보류.
- **이별 장면:** `ending.kind = bad_early`는 게임을 끝내지 않으므로 엔딩 기록이 아니라 사건 종류 `farewell`로 내보낸다(db-schema에 요청). 엔딩 3종 검사와 책장 해금에는 넣지 않는다.

### 15.7 회차 안 사건별 기록 (요청: 결론 판단과 밸런스 확인)

지금 세이브에는 현재 호감만 있고 사건별 이력이 없다. **발생 기록(`occurrences`)에 추적 대상별 한 줄을 남긴다.** 발생 기록은 이미 회차 끝까지 세이브에 남으므로 따로 목록을 만들지 않는다.

```json
"occurrences": {
  "2024-03-08/p4.march.event/1": {
    "eventID": "p4.march.event", "entryID": "2024-03-08", "cost": 0, "completed": true,
    "track": {
      "cast.01": {"start": 30, "deltaSum": 10, "end": 40, "outcome": "good"},
      "cast.04": {"start": 0,  "deltaSum": -5, "end": 0,  "outcome": "bad"}
    }
  }
}
```

- 최소 칸: 사건(발생 ID·사건 ID·날짜), 히로인, 시작 호감, Δ 합, 끝 호감, 결론. 끝 호감과 결론은 완료 때 적는다. 진행 중이면 `end`·`outcome`이 없다.
- 지금 51사건도 `effectTargets`(새얀)를 추적하므로 새얀 1년 플레이의 사건별 호감 흐름이 처음부터 남는다.
- 크기: 사건 수 × 등장 인원(최대 5) × 정수 4개. 1년 수백 줄이다.
- 쓰는 곳: 결론 계산(15.4·15.5), 밸런스 확인 도구(세이브 JSON 미리 검사 사본을 그대로 읽음), 나중에 수첩·회상. 점수 규칙의 정본은 아니다(R4 유지: 시드에는 점수를 쓰지 않음).

### 15.8 세이브 (schema 5 → 6)

- 바뀌는 것: `occurrences[*].track`(새 칸), 엔딩 이유 값 `all_departed`(새 값). 다른 모양은 그대로.
- 판 6 세이브는 사건 도중에 저장해도 `track`의 시작 호감과 Δ 합을 그대로 들고 있으므로 따로 할 일이 없다(Founder 지적: RC9 칸이 RC10을 대신한다).
- 이전(5 → 6, 4 → 5 → 6 연쇄): 끝난 발생은 `track: {}`(과거 이력은 알 수 없음). 진행 중 사건은 그 사건에서 이미 고른 선택(대화 기록의 선택 ID)의 호감 효과로 Δ 합을 **되살린다**. 시작 호감 = 지금 호감 − Δ 합. 되살릴 수 없을 때만(고른 선택의 효과에 `when`이 있거나, 호감이 0·100에 닿아 시작값이 모호할 때) 시작을 지금 호감, Δ 합 0으로 두고 `"partial": true`를 표시한다(결정 RC10). 지금 51사건은 조건 없는 효과만 쓰므로 되살리기가 정확하다.
- 이 브랜치의 옛 세이브 시험 자료(schema 4, 10개)가 schema 6으로 열리는지 매번 본다. 실제 엔진 시험은 이전 빌드 세이브 불러오기 하나와 새 세이브 왕복 하나만 다시 돌린다.

### 15.9 시험 (구현 때)

- Python: 등장(순위·동률·최대 인원·루트 잠금·떠난 사람 제외), 결론 경계값(+5/0/−5, 잘림과 무관), 이탈 두 길, 점검 5월·7월, 경계 후보 제외, 이별 장면 진입과 복귀, 모두 떠남, `eventOutcome` 잎, `AlreadyApplied` 재전송, `concl.*`·`dropped` 되돌리기 금지 컴파일 검사, 기존 51사건 경로 결과가 그대로인지(`track` 칸만 추가).
- 시험용 카탈로그는 기존 `year.json`에 작은 가짜 사건 2~3개를 시험 안에서만 덧붙여 만든다. `year.json`은 손대지 않는다.
- Ren'Py 실기: 15.8의 두 가지만.

### 15.10 Founder가 정할 것

| ID | 질문 | 추천 |
|---|---|---|
| RC8 | 사건 결론의 「점수 합」 | 받은 점수를 그대로 더한다(호감이 0이나 100에 막혀 실제로 안 움직여도 셈) |
| RC9 | 사건별 기록(시작·끝 호감, 점수 합, 결론)을 세이브에 남길까 | 예(15.7) |
| RC10 | 진행 중 사건 세이브를 새 판으로 옮길 때 그 사건의 점수 합 | 판 6은 기록 칸(RC9)이 들고 감. 옛 세이브는 고른 선택으로 되살리고, 못 할 때만 「부분」 표시(승인) |
| RC11 | 이별 장면을 언제 보이나 | 이탈이 정해진 사건 바로 뒤(대안: 다음 일정 맨 앞에 열어 둠 — 놓칠 수 있음) |
| RC12 | 히로인이 모두 떠나거나 빠지면 | 그 자리에서 공통 조기 종료(대안: 10월 경계까지 그대로 진행) |

### 15.11 다른 세션에 알릴 것

- **event-system:** 결론 대사는 완료 노드 앞이라 `eventOutcome` 잎이 필요하다(15.4). `onEnter` 사진은 등장 결정 뒤(15.3). 이별 장면을 사건 종류 `farewell`로(15.6). 판정식은 「받은 점수 합」(RC8)으로 `conclude.py`와 맞춘다.
- **db-schema:** 15.2 필드 모양으로 내보내기, `bad_early`는 `farewell` 사건으로, 런타임 소유 플래그 목록 등록과 되돌리기 금지 검사.

### 15.12 구현 기록 (2026-11-25)

- 코드: `p2_core.py`(`_decide_presence`, `_apply_conclusion_rules`, `_after_completion`, `_all_departed`, `outcome_for`, `eventOutcome` 잎, `farewell` 사건 종류, 경계 후보 `Departed`·`Cut`, 등장 화면 거르기, `_validate_track`), `save_contract.py`(schema 6, `_convert_v5`, 새 필드 분류 S: `events[].presence`·`conclusion`·`checkpoint`·`ladder`, `farewellEvents`), `p2_presentation.py`(후보 사유 문구 두 줄).
- 규칙 값이 없는 카탈로그(지금 `year.json`)는 결론·이탈·점검을 계산하지 않는다. 사건별 기록은 모든 사건에서 남는다(`outcome`은 규칙이 없으면 `null`).
- `rules.dropout.consecutiveBad`은 2만 받는다(흐름 플래그 하나로 세기 때문). 다른 값이 필요하면 플래그를 늘리는 변경이 필요하다.
- 「만난 히로인」은 기존 관계 플래그 `introduced`로 읽는다(db-shapes의 `met`과 같은 뜻으로 둠). db-schema가 다른 ID를 쓰면 알려 달라.
- 이별 사건이 경계 사건(10월 시험·종장) 뒤에 붙으면 이별 장면을 먼저 보이고 경계로 간다. 되돌리기 줄(`returnPoint.mode = farewell`)이 원래 사건의 복귀 지점을 들고 간다.
- 시험: `tests/phase9/test_event_flow.py` 21건(등장 순위·떠난 사람 제외·루트 잠금, 결론 좋음·실망·잘림 무관·재전송·도중 세이브, 실망 두 번 → 이별 → 일정 복귀, 0으로 떨어짐, 점검 cut·contender, 모두 떠남 → 조기 종료, 열림 조건, 필수 사건 금지, 경계 제외, 콘텐츠 쓰기 금지, 판 5 → 6 되살리기·부분 표시). `local_verify.sh --lint` 통과(기존 시험, 세이브 계약 33건, 사건 흐름 21건, lint). Ren'Py 실기: 이전 빌드 세이브 10개 → 판 6 불러오기, 새 세이브 왕복 통과.
- 남은 것: 콘텐츠(사다리·공통 사건·이별 사건 데이터)는 db-schema 내보내기 뒤에 들어온다. 다섯 명 배치·말하는 순서(EV35)와 표정 바뀌는 시점(EV36)은 보류.

---

## 16. 말로 반응하는 사람과 단계 오름 표정 (EV35·EV36)

Status: **Founder 승인 2026-11-25 (RC13~RC15 추천안)** · 이 브랜치에서 구현. 표정 그림은 Founder가 파이프라인으로 만들어 함께 시험할 예정이라 그리기는 그때 붙인다(16.3).
근거: 마스터 플랜 F19(EV35·EV36 Founder 승인), event-system `57490c8`의 `README.md` 4.2절·`stage-matching.md` 1절(단계는 선택 **직전** 호감), voice-rules `8bf96c1`(직전 단계 말투), 이 문서 15절 구현(`44097c3`).

### 16.0 플레이어 입장에서 무엇이 달라지나

- 공통 사건에서 여럿이 서 있어도, 한 선택에 **말로 대답하는 사람은 많아야 두 명**이다. 그 선택으로 호감이 가장 크게 움직인 사람부터 말하고, 같으면 먼저 등장한(순위가 높은) 사람부터 말한다. 나머지는 말없이 표정만 바뀐다.
- 그 선택으로 호감 단계(0·20·40·60·80)가 오르면, 반응 대사가 나오는 동안은 **이전 단계 얼굴**이고 다음 대사부터 새 단계 얼굴이 된다. 「무표정으로 고맙다고 말하고, 다음 장면에서 처음 웃는」 흐름이다.
- 지금 새얀 1년 51사건은 한 사람 사건이라 달라지는 것이 없다.

### 16.1 데이터 모양 (내보낸 결과, `year.json`)

| 위치 | 필드 | 분류 | 뜻 |
|---|---|---|---|
| 반응 대사 노드(`lines`/`after`/`response`/템플릿 `nodes`) | `reactionOf: {"option": 선택지 ID, "gameCastID": 히로인}` | S | 이 줄은 그 선택에 대한 그 히로인의 반응이다. 말할 사람으로 뽑히지 않으면 건너뛴다 |
| 같은 노드 | `emotionTag` | T | 감정 꼬리표(표정용). 말하지 않는 사람의 표정에도 쓴다 |
| `rules.reactionSpeakers` | `2` | S | EV35의 「최대 2명」. 규칙 정본 한 곳 |

컴파일 검사: `reactionOf`의 선택지가 그 사건 안에 있고, 히로인이 사건의 `effectTargets` 안에 있으며, 반응 노드는 그 선택지 뒤 경로에만 있고, `reactionOf`를 쓰는 카탈로그는 `rules.reactionSpeakers`가 있어야 한다.

### 16.2 말할 사람 고르기 (EV35) — 선택을 확정하는 명령 안에서

1. 선택지 효과를 적용한다(지금과 같음, 15절).
2. 후보: 이 선택지에 반응 줄이 있는 히로인 중 이 사건의 추적 대상(등장한 사람).
3. 정렬: 이 선택에서 그 히로인이 받은 **점수 크기**(0·100 막힘과 무관, RC8과 같은 값)의 절댓값 큰 순, 같으면 등장 순위, 그다음 배역 ID.
4. 앞에서 `reactionSpeakers`명을 말할 사람으로 정한다.
5. 발생 기록에 남긴다: `occurrences[oid].reaction = {"option", "speakers": [...], "before": {히로인: 선택 직전 호감}}`. 사건의 다음 선택이 덮어쓴다.
6. 커서를 옮길 때 `reactionOf`가 이 선택지이고 히로인이 `speakers`에 없는 줄은 조건이 거짓인 줄처럼 건너뛴다.

등장 순위를 다시 계산하지 않도록 사건에 들어갈 때 정한 순서를 발생 기록 `rank`(목록)로 남긴다. 등장 규칙이 없는 사건은 `effectTargets` 순서다.

### 16.3 표정 단계 (EV36) — 읽기 전용 함수

`face_for(state, catalog, node) -> {히로인: {"stage": 0|20|40|60|80, "emotion": 꼬리표 또는 null}}`

- 단계 = `min(80, floor(호감 / 20) × 20)`(100은 80 얼굴, Founder 결정).
- 지금 줄이 **현재 반응 선택지의 반응 줄**(`reactionOf.option == reaction.option`)이면, 무대의 모든 등장 히로인은 `reaction.before`의 호감으로 단계를 정한다. 그 밖의 줄은 지금 호감으로 정한다.
- 감정: 반응 줄 동안 각 히로인 자기 반응 줄의 `emotionTag`(말하지 않는 사람은 건너뛴 자기 줄에서 읽음). 그 밖에는 없음.
- 저장·불러오기·화면 다시 그리기·회상은 같은 값을 낸다(모두 저장된 `reaction`과 호감에서 계산).
- **그림:** 단계별·감정별 표정 그림은 아직 없다(백엔드 검토 G4, db-schema C1 자산 등록표). 이번 PR은 화면이 이 값을 받는 자리(`store`의 무대 표정 값)까지 만들고, 그림이 생기면 actor JSON의 단계 칸을 읽어 그린다. 그때까지 화면은 지금처럼 기본·미소 두 얼굴이다.

### 16.4 함께 고칠 곳

- `narrative_replay.py`: 회상의 기록 경로 맞추기에서 `reactionOf` 줄도 「건너뛸 수 있는 줄」로 본다(지금은 조건 붙은 줄만).
- 대화 기록: 건너뛴 반응 줄은 기록에 남지 않는다(지금 조건 줄과 같음).
- `FIELD_CLASSES`: `*.reactionOf` S, `*.emotionTag` T.
- 세이브: 발생 기록에 `rank`, `reaction` 칸 추가. 판 6은 아직 출시 전(이 브랜치에만 있음)이라 판 번호는 6 그대로 두고, 없는 칸은 「반응 문맥 없음」(지금 호감 단계, 감정 없음)으로 읽는다.

### 16.5 시험 (구현 때)

Python: 세 명 등장 + 선택 하나에 반응 줄 셋 → 점수 큰 두 명만 대화 기록에 남음, 동점이면 순위, 모두 0이어도 두 명, 반응 줄 없는 히로인은 자리를 차지하지 않음, 재전송 `AlreadyApplied`, 도중 저장·불러오기 뒤 같은 말할 사람·같은 표정, 단계 오름(35 → 40): 반응 줄에서 20, 다음 줄에서 40, 회상 경로 맞추기. Ren'Py 실기는 돌리지 않는다(화면 그림 변경 없음, lint만).

### 16.6 Founder가 정할 것

| ID | 질문 | 추천 |
|---|---|---|
| RC13 | 「호감 변화가 큰 순」의 변화 | 받은 점수 그대로(호감이 0·100에 막혀도 셈, RC8과 같게) |
| RC14 | 그 선택으로 모두 점수가 0이면 | 등장 순위 앞 두 명이 말로 반응(아무도 말하지 않으면 장면이 끊김) |
| RC15 | 반응 대사가 쓰여 있지 않은 히로인 | 두 명 자리를 차지하지 않고 표정만 |

### 16.7 구현 기록 (2026-11-25)

- 코드: `p2_core.py`(`_choose_speakers`, `_speaks`, `stage_of`, `face_for`, 발생 기록 `rank`·`reaction` 검사, 컴파일 색인 `reactionCasts`·`reactionNodes`, `rules.reactionSpeakers`), `narrative_graph.py`(템플릿 반응 줄 `reactionOf`·`emotionTag`, `@cast`와 지역 선택지 ID 풀기), `narrative_replay.py`(말하지 않은 반응 줄 건너뛰기), `save_contract.py`(분류 `reactionOf` S, `emotionTag` T), `script.rpy`(무대 표정 값 `active_faces`만 계산, 그리기 없음).
- 시험: `tests/phase9/test_event_flow.py` 반응 8건 추가(점수 큰 순과 순위, 모두 0, 0·100 막힘, 반응 줄 없는 히로인, 단계 35 → 40에서 반응 줄 20·다음 줄 40, 불러오기 뒤 같은 표정, 재전송, 회상 경로, 남의 사건 선택지를 가리키는 반응 줄 거절). `local_verify.sh --lint` 통과. Ren'Py 실기는 돌리지 않았다(화면 그림 변경 없음).
- 남은 것: 표정 그림(단계 × 감정)과 화면 그리기는 Founder 파이프라인 결과로 함께 붙이고 시험한다. 화면은 `active_faces[배역]`의 `stage`·`emotion`을 읽으면 된다.

---

## 17. 말투 단계와 말투 변형 (F20) · 결론 표기 (F21 T-G)

Status: **Founder 승인 2026-11-25 (RC16~RC19 추천안)** · 이 브랜치에서 구현.
근거: 마스터 플랜 F20·F21, voice-rules `9cfee0d`의 `docs/design/voice/README.md` 3.7(말투 단계 `polite`→`casual`→`close`, 내려가지 않음)·3.8(변형 최대 3개, 이야기는 한 갈래)·`player.md` 3.3, voice-rules `8bf96c1`(단계가 오르는 순간은 직전 단계 말투).

### 17.0 플레이어 입장에서 무엇이 달라지나

- 히로인이 처음에는 해요체로 말하다가, 가까워지면 말을 놓고(반말), 아주 가까워지면 애교·앙탈이 섞인다. 선배는 호감 40과 7월이 넘어야, 동기는 첫 만남 뒤 호감 20이면, 조교는 호감 60과 7월이 넘어야 말을 놓는다. 애교는 모두 호감 80이다.
- 한 번 말을 놓으면 호감이 다시 내려가도 존댓말로 돌아가지 않는다.
- 이야기·선택지·점수는 그대로 한 갈래다. 같은 줄의 말끝만 바뀐다.
- 그 선택으로 말투 단계가 오르면, 반응 대사 동안은 이전 말투, 다음 대사부터 새 말투다(표정과 같은 기준, EV36).
- 대화 기록에는 그때 본 말투가 남는다. 나중에 반말이 되어도 처음 존댓말 대사는 존댓말로 보인다.
- 지금 새얀 1년은 변형이 없는 대사라 달라지는 것이 없다.

### 17.1 말투 단계를 회차 상태에 저장해야 하나 → **저장한다**

말투 단계는 내려가지 않는다. 지금 호감만으로는 다시 계산할 수 없다(7월에 40을 넘어 말을 놓았다가 35로 떨어진 경우). 지난 기록으로 되짚는 방법은 사건 중간의 최고 호감을 알 수 없고 옛 세이브에는 기록도 없다. 그래서 **관계 플래그 두 개로 남긴다:** `tier.casual`, `tier.close`(런타임만 쓰고, 한 번 켜지면 끄지 않음 — `dropped`·`cut`과 같은 종류). 세이브 모양은 그대로이고 플래그 ID만 늘어난다(자동 이전). 플래그가 없으면 `polite`.

### 17.2 데이터 모양 (내보낸 결과, `year.json`)

| 위치 | 필드 | 분류 | 뜻 |
|---|---|---|---|
| `casts[].speechTiers` | `{"casual": {"minAffection", "notBefore": 날짜 또는 null, "afterIntroduced": bool}, "close": {"minAffection", "notBefore", "afterIntroduced"}, "politeInClass": bool}` | S | 그 히로인의 전환 조건. 관계(선배·동기·조교)의 기본값에 유형 말투 문서의 조정을 db-schema가 내보낼 때 합친다(`speechTiers.rules[relation]`). 없으면 그 히로인은 말투 변형을 쓰지 않는다 |
| 글 표(18절) | `textKey` → `{"base", "baseTier", "variants": {수준: 문장}}`(F22: 해요체 `polite`·반말 `casual` 두 수준만. 애교 수준 `close`는 반말 문장을 보이고 꾸밈은 반말 문장 안에 쓴다) | T | 말투 변형. **18절 형식이 승인되면 변형은 대사 노드가 아니라 글 표에 둔다**(db-schema J6 `line_variant`와 같은 모양). 판 4 형식에서 임시로 쓸 때만 대사 노드 `textVariants` |
| 비트·대사 노드 | `classScene: true` | T | 수업 장면. `politeInClass`인 히로인(조교)은 이 줄에서 단계와 관계없이 `polite`로 보인다 |

변형은 문장 지문(T)에만 들어간다. 변형을 고치거나 더해도 세이브는 그대로 열린다(R5). 컴파일 검사: 변형 키는 세 단계 이름만, 말하는 사람이 `speechTiers`가 있는 히로인일 때만, 각 변형도 이름 토큰 검사를 통과.

### 17.3 언제 오르나

- 모든 명령을 확정하기 직전에 한 번, `speechTiers`가 있는 히로인마다 본다: `casual`이 아니면 `casual` 조건(호감 ≥ `minAffection`, 오늘 날짜 ≥ `notBefore`, `afterIntroduced`면 만난 뒤)이 맞을 때 `tier.casual`을 켠다. 그다음 `close` 조건이 맞으면 `tier.close`를 켠다(`close`는 `casual` 뒤에만). 한 명령 안에서 둘 다 오를 수 있다.
- 날짜만 바뀌어도(다음 날로) 오를 수 있으므로 달력 명령도 확정 전에 본다.
- 결정적이고 같은 상태에는 같은 결과다. 재전송은 `AlreadyApplied`라 다시 오르지 않는다.

### 17.4 어떤 변형을 보이나 (읽기 전용)

`speech_tier_for(state, catalog, node, cast)`:

1. `classScene` 줄이고 그 히로인이 `politeInClass`면 `polite`(수업 중 조교는 반응 줄에서도 해요체, 구현 때 순서를 앞으로 옮김).
2. 지금 줄이 현재 반응 선택지의 반응 줄이면(16.3과 같은 판정) **선택 직전 말투**. 선택 확정 때 반응 기록에 `tiersBefore: {히로인: 단계}`를 같이 남긴다.
3. 그 밖에는 플래그로 정한 현재 단계.

`render_text`가 말하는 히로인의 단계로 `textVariants[단계]`를 고르고(없으면 기본 `text`), 그다음 이름 토큰을 푼다. 대화 기록 줄에는 보인 단계를 `tier`로 적어 두고, 대화 기록·회상은 그 단계의 현재 문장을 보인다(RC6의 「고친 문장」 + 「그때의 말투」). 기록에 `tier`가 없는 옛 줄은 기본 `text`.

### 17.5 결론 표기 (F21 T-G)

결론 값의 화면 표기는 **좋음 · 보통 · 나쁨**이다. 내부 값과 플래그 ID(`good`·`same`·`bad`, `concl.<사건>.good/.bad`)는 그대로 두고, 화면 표기는 `p2_presentation.OUTCOME_LABELS` 한 곳에서만 꺼낸다. 「실망」은 감정 이름(`disappointment`)으로만 쓴다. 이 문서 15절의 설명 글도 이 표기로 고쳤다. 지금 결론을 보이는 화면은 없다(수첩·밤 요약에 쓰일 때 이 표를 쓴다).

### 17.6 함께 고칠 곳

- `p2_core`: 단계 오름(17.3), 반응 기록 `tiersBefore`, 런타임 소유 플래그에 `tier.casual`·`tier.close` 추가(콘텐츠가 쓰지 못함), `speechTiers` 검사.
- `p2_presentation`: 변형 고르기, `OUTCOME_LABELS`, 대화 기록 `tier`.
- `save_contract.FIELD_CLASSES`: `casts[].speechTiers` S, `*.textVariants`·`*.textVariantKeys`·`*.classScene` T.
- 세이브: 판 6 그대로(플래그, 대화 기록 줄의 선택 칸 `tier`, 반응 기록의 `tiersBefore`). 없는 칸은 「기본 문장, 지금 단계」로 읽는다.
- 시험: 선배 7월 전 40 → 그대로 `polite`, 7월 첫날 → `casual`, 그 뒤 35로 떨어져도 `casual`, 80 → `close`, 동기 첫 만남 뒤 20, 조교 수업 줄은 `polite`, 단계가 오르는 선택의 반응 줄은 이전 말투, 대화 기록은 그때 말투, 불러오기 뒤 같은 변형, 변형만 바꾼 빌드에서 세이브 READY(문장 지문만 다름). Ren'Py 실기는 돌리지 않는다(화면 그리기 변경 없음, lint만).

### 17.7 Founder가 정할 것

| ID | 질문 | 추천 |
|---|---|---|
| RC16 | 말투 단계를 회차 상태에 저장 | 예. 관계 플래그 두 개, 한 번 켜지면 끄지 않음(17.1) |
| RC17 | 조교의 「수업 장면 밖」 | 단계는 조건이 되면 오르고, 수업 장면 줄에서는 조교가 계속 해요체로 말한다 |
| RC18 | 대화 기록·회상에 보일 말투 | 그때 본 말투(고친 문장은 반영) |
| RC19 | 선택지 글(플레이어 말)의 말투 변형 | 이번에는 넣지 않음. 플레이어 쪽 규칙(`player.md` 3.3)이 사건 상대를 어떻게 정하는지 확정되면 같은 장치로 붙인다 |

---

## 18. 게임이 읽는 콘텐츠 형식 판 5: 구조 파일 + 글 표 (year.json 검토 2·3·4)

Status: **Founder 승인 2026-11-25 (RC20~RC23 추천안)** · 18.5의 1단계(2026-11-25), 2·3단계(2026-11-26, 제작 「판 5 내보내기·게임 연결」, 18.8) 구현. 17절(F20)과 한 묶음.
근거: db-schema `81e3a9a`의 `db/YEAR_JSON_REVIEW.md`(고칠 곳 1~4, 1은 이 문서 1~4절로 이미 고침), `db/F16_SCHEMA_DESIGN.md` J6(`line_variant`, `base_tier`, `relation`), 15·16·17절.

### 18.0 플레이어 입장에서 무엇이 달라지나

- 플레이는 같다. 같은 사건·같은 선택·같은 점수다. 기존 세이브는 자동으로 옮겨져 그대로 열린다.
- 대사 한 곳만 고치면 게임 전체에 반영된다(지금은 두 파일에 같은 대사가 있다).
- 출시판에는 내부 집필 메모가 들어가지 않는다.
- 한 사건 안에 선택이 여러 번 있는 월별 사건(비트)을 담을 수 있다.
- 나중에 다른 언어 글 표를 붙일 자리가 생긴다.

### 18.1 지금 문제 (실측, db-schema 검토와 이 세션 코드 확인)

| # | 문제 | 지금 |
|---|---|---|
| 2 | 대사가 두 파일에 겹침 | `script.rpy`가 `year.json`과 `annual-bundle.json`을 모두 읽는다. 번들 글 1,152줄 중 1,111줄이 `year.json`과 같다. 생성기도 둘(`yeardb export`/`compile_year.py`, `build_annual_module.py`)이고, 게임은 시작할 때마다 번들을 템플릿에서 다시 펼친다(`narrative_graph.install`) |
| 3 | 집필 메모가 배포 파일에 | `presentationContract` 등 게임이 읽지 않는 칸(3절 표의 D)이 사건 쪽 약 6만 바이트 |
| 4 | 사건당 선택 하나 | `year.json`의 `choice`는 사건마다 하나. 지금 51사건의 실제 그래프는 번들 템플릿에서 나온다 |

### 18.2 새 형식

게임 데이터는 **파일 둘**이고, 만드는 곳은 **db-schema 내보내기 하나**다(템플릿 펼치기는 내보낼 때 끝낸다, event-system EV1).

**① 구조 파일 `game/data/story.json` (대사 없음)**

```json
{"format": 5, "versions": {...라벨}, "rules": {...}, "initialProfiles": {...}, "mbtiTypes": [...],
 "casts": [{"gameCastID", "roleMBTI", "relation": "peer|senior|ta", "speechTiers": {...17.2}, "speakerID", "actorID", "canonicalMemberID", "nameKey"}],
 "routes": [...], "calendarEntries": [{"id","date","mandatoryEvents","allowActivities","activityBudget","scene","titleKey"}],
 "boundaries": [...], "endings": [...], "worldFlags": [...], "relationshipFlags": [...], "clues": [...],
 "speakers": {"saeyan": {"nameKey", "actorID"}}, "scenes": {...}, "farewellEvents": {...},
 "events": [{"id","type","gameCastID","effectTargets","repeatPolicy","availability","activity",
            "presence","conclusion","checkpoint","ladder","onEnter","onComplete","titleKey",
            "beats": [{"id","order","scene","location","season","weather","timeOfDay","classScene"}],
            "start": 노드 ID,
            "nodes": [{"id","kind","beat","next","condition","speaker","textKey","pose","reactionOf","emotionTag",
                       "promptKey","options":[{"id","textKey","next","requires","effects","displayOrder"}],
                       "cases","otherwise"}],
            "reasonVariantStarts": {...}}]}
```

- 사건은 **펼쳐진 노드 그래프 그대로**다. 선택 노드가 몇 개든 된다(비트마다 선택, F16·M1). 게임은 템플릿을 펼치지 않는다.
- 노드·선택지·사건 ID는 지금 게임이 쓰는 ID를 그대로 쓴다(지금 51사건은 번들의 `nodeIDMap`·`choiceIDMap`이 낸 ID). 이것이 세이브를 그대로 옮기는 조건이다(18.4).
- 대사·제목·이름은 모두 `…Key`로만 가리킨다.
- 사건의 S/T 필드는 노드 그래프가 대체하는 칸을 제외하고 유지한다. 장면 배지 `sceneInfo.date`와 `sceneID`는 그대로 두고 `weather`·`clock`·`place`는 글 표 열쇠로 옮겼다가 로더에서 복원한다. 사건 오디오 큐의 `captionKo`도 있으면 같은 방식으로 복원한다. 이 필드들은 기존 카탈로그와 값이 같아야 한다.

**② 글 표 `game/data/text.ko.json`**

```json
{"format": 1, "language": "ko",
 "text": {"p3.saeyan.meet.line.001": {"base": "…", "baseTier": "polite", "variants": {"casual": "…", "close": "…"}},
          "cast.cast.01.name": {"base": "새얀"}}}
```

- 열쇠는 db-schema의 `text_key`. 기준 문장 `base`, 그 문장의 말투 단계 `baseTier`(말투가 없는 서술·이름은 없음), 나머지 단계의 변형 `variants`(J6 `line_variant`와 같은 모양).
- 이름 토큰(`{cast:…}`)은 글 표 안에서 쓴다. 배역 이름도 글 표 한 곳이다(C2의 「이름 한 곳」).
- 번역은 같은 열쇠의 `text.<언어>.json`을 더하면 된다(지금은 범위 밖).

**③ 집필 메모 (개발 채널만)**

출시 채널 내보내기(`--channel release`, db-schema A003 자리)는 메모를 아예 쓰지 않는다. 개발 채널은 메모를 `story.notes.json`으로 따로 쓰고, 게임은 이 파일을 읽지 않는다. 바이트 일치 검사는 개발 채널 기준. 판 5 구조 파일에는 D 칸이 없으므로 `FIELD_CLASSES`의 판 5 줄은 S와 T만 남는다.

### 18.3 게임 쪽 변경

| 어디 | 무엇 |
|---|---|
| 새 `game/content_loader.py` | `story.json` + `text.ko.json`을 읽어 지금과 같은 모양의 카탈로그를 만든다: 노드에 기준 문장을 채워 `p2_core`의 진행 규칙은 바뀌지 않게 하고, 글 표 전체는 `catalog['text']`로 둔다. 모든 `…Key`가 글 표에 있는지, 쓰이지 않는 열쇠가 없는지 검사한다 |
| `p2_core.compile_catalog` | 판 5 사건은 노드 목록을 그대로 받는다(지금 `year.json`의 줄 → 사슬 만들기와 번들 설치를 거치지 않음). 노드 검사(도달, 순환 없음, 종류별 칸)는 `narrative_graph`의 기준을 그대로 쓴다 |
| `save_contract` | 구조 지문 = `story.json`의 S 칸, 문장 지문 = 글 표 + `story.json`의 T 칸. 판 5 경로를 `FIELD_CLASSES`에 더한다 |
| `p2_presentation` | 대사·선택지·제목·이름을 글 표에서 꺼낸다. 말투 변형은 17.4대로 고른다(`variants[단계]`, 없으면 `base`). 대화 기록은 `textKey`와 보인 단계로 현재 문장을 꺼낸다 |
| `script.rpy` | `story.json`과 `text.ko.json`을 읽는다. `annual-bundle.json`은 읽지 않는다 |
| 은퇴 | 판 5 전환 뒤 `annual-bundle.json`, `build_annual_module.py`, `compile_year.py`(형제 원고 폴더를 읽는 옛 생성기)는 게임 경로에서 빠진다. 지울지·보관할지는 커맨더가 정한다(콘텐츠 정본을 시드로 넘기는 결정과 같이) |

### 18.4 세이브 (판 5 형식으로 바꿀 때)

- 파일 모양이 바뀌므로 구조 지문은 달라진다. 그러나 사건·노드·선택·플래그·규칙 값이 같으면 **같은 게임**이다. 이것을 기계로 확인한 뒤에만 넘어간다:
  1. **같은 결과 시험:** 지금 형식과 판 5 형식으로 각각 카탈로그를 만들어, 기존 경로 시험 전부(연간 증인 경로, 승인 MBTI 경로, 루아 슬라이스)가 문장 지문을 뺀 같은 상태를 내는지 본다. 노드마다 종류·다음·조건·효과·선택지도 비교한다.
  2. 통과하면 따로 이전 항목을 넣을 필요가 없다. 사건·노드·선택·플래그 ID와 규칙 값이 같으면 4.2절의 자동 이전(추가형 판정)이 그대로 옮긴다(구현 때 확인). 전환할 때 판 5 구조의 ID 목록을 `save_compat.py snapshot`으로 남긴다.
- 그러면 지금 세이브(판 6)와 이전 빌드 세이브(판 4)는 모두 자동으로 옮겨진다. 옛 세이브 시험 자료 10개로 매번 확인한다.
- 세이브 판(6)은 바뀌지 않는다. 세이브 안의 모양이 아니라 콘텐츠 파일 모양이 바뀌는 일이기 때문이다.

### 18.5 순서

1. **이 세션:** 판 5 형식 명세(이 절 + 검사 목록), `content_loader.py`, 컴파일·지문·화면 변경, 시험용 변환기(지금 카탈로그 → 판 5 파일, 시험 안에서만)와 같은 결과 시험, 이전 항목 도구. 이때 게임은 계속 지금 파일을 읽는다(형식은 `format` 칸으로 구별).
2. **db-schema:** 시드 → 판 5 두 파일 내보내기(개발·출시 채널), 바이트 일치 검사.
3. **전환:** db-schema 결과로 같은 결과 시험 통과 → `script.rpy`가 판 5를 읽게 바꾸고 이전 항목 등록, 옛 생성기 은퇴. 이때만 Ren'Py 실기(옛 세이브 불러오기 1건, 새 세이브 왕복 1건)를 돌린다.

### 18.6 Founder가 정할 것

| ID | 질문 | 추천 |
|---|---|---|
| RC20 | 게임 데이터를 「구조 파일 + 글 표」 둘로 나누고, 만드는 곳을 db-schema 내보내기 하나로 | 예 |
| RC21 | 출시판에서 집필 메모 빼기 | 예. 개발판만 메모를 따로 된 파일로 둔다 |
| RC22 | 형식을 바꿀 때 지금 세이브 | 자동으로 옮긴다. 단, 두 형식이 같은 결과를 낸다는 시험을 통과해야만 전환한다 |
| RC23 | 루아 슬라이스(개발용, 지금 `year.json`을 복사해 만듦) | 루아가 본편 사다리로 들어올 때까지 지금 형식으로 두고, 그때 은퇴한다 |

### 18.7 구현 기록 (2026-11-25, 18.5의 1단계)

- 코드: 새 `game/content_loader.py`(글 표 검사: 빠진 열쇠·쓰이지 않는 열쇠·변형 단계 이름, 이름·제목·대사·선택지 글 채우기), `p2_core.py`(`_install_v5_event`: 노드 그래프를 그대로 받고 칸·연결·순환·도달 검사, `narrativeProfiles`, `is_graph_event`로 회상·활동 상한이 판 5 그래프를 읽음), `save_contract.py`(판 5 경로 분류), `p2_presentation.line_text`(글 표의 말투 변형).
- 게임은 아직 지금 파일(`year.json` + 번들)을 읽는다. db-schema 판 5 내보내기가 오면 18.5의 3단계로 넘어간다. (2026-11-26 전환됨: 18.8)
- 같은 결과 시험(`tests/phase9/test_format5.py` 12건): 시험 안 변환기(`v5_convert.py`)가 지금 카탈로그를 판 5 두 파일로 바꾸고, 노드 1,100여 개의 종류·연결·조건·효과·글, 사건 시작점, ID 목록·규칙 해시, 증인 경로(해피·조기 종료) 상태가 모두 같음을 확인했다. 이전 빌드 세이브(새얀 9개)와 10월 경계 세이브가 판 5로 자동 이전(`migrated`)되고, 책장 회상도 판 5 그래프로 열린다. 구조 파일 사건 칸에 대사 글이 남지 않음도 확인한다.
- 루아 슬라이스는 RC23대로 지금 형식이다(그 세이브 1개는 판 5 시험에서 뺀다).

### 18.8 구현 기록 (2026-11-26, 18.5의 2·3단계: 내보내기와 전환)

- **내보내기 하나:** `python3 db/tools/yeardb.py export`가 `year.json`·actor JSON·`annual-bundle.json`·`story.json`·`text.ko.json`·(개발 채널만) `story.notes.json`을 쓴다. 모두 계산한 뒤 임시 파일 → 교체로 쓰고, 하나라도 실패하면 아무 파일도 바꾸지 않는다. `check`는 이 파일들을 모두 바이트 비교한다. 번들은 `build_annual_module.build_bundle`을 같은 실행에서 불러 다시 만든다(따로 돌릴 필요 없음, 스크립트 `--check`는 남김). 판 5 단계는 게임 연간 범위(`scope = phase3.one-route.annual-development`)에서만 돈다.
- **만드는 법:** 연간 카탈로그(`year.json` + 번들, 지금 게임과 같은 컴파일)를 `db/tools/yeardb/format5.py`가 판 5로 옮긴다. 시험 변환기(18.7)와 같은 모양이고, 다른 점은 셋: ① 대화 글 열쇠는 시드 `text_key`(없으면 `line.<노드 ID>`), 같은 열쇠는 같은 문장이어야 함, `baseTier`·`variants`는 시드 `base_tier`·`line_variant`에서. ② 비트는 (장면, 수업 장면) 묶음마다 하나. ③ 사건은 노드 그래프가 대체하는 칸(`lines`·`after`·`choice`·`graphBinding` 등)을 뺀 S·T 칸을 모두 옮긴다(`game/format5_event.py`, 시험 변환기와 공유). `sceneInfo`의 날씨·시각·장소는 글 표 열쇠(`event.<ID>.scene.weather|clock|place`)로, 소리 자막 `captionKo`가 생기면 `captionKey`로 옮기고 `content_loader`가 되돌린다. D 칸은 `story.notes.json`에만.
- **발견:** 시험 변환기(18.7)는 사건 칸을 정해진 목록으로만 옮겨 `sceneInfo`(장면 채우기 #29의 정보 띠)를 버렸다. 같은 결과 시험은 사건 칸을 비교하지 않아 통과했다. 그대로 전환했다면 정보 띠에서 날씨·시각·장소가 사라졌다. 이제 시험이 두 카탈로그의 사건마다 S·T 칸을 모두 비교한다.
- **말투 수준 값 한 곳:** 배역 `relation`(시드 `cast.relation`)과 `speechTiers`를 `year.json`·`story.json` 배역에 넣는다. `speechTiers`는 말투 프로필(전체 → 유형 → 배역 덮어쓰기, 말투 검사기와 같은 파일 선택)에서 `db/tools/voice/tiers.py`가 만든다: `rules[관계].casual.minStage → minAffection`, `minMonth → notBefore(1일)`, `firstMeeting.until = introduced → afterIntroduced`, `outsideClass → politeInClass`, `cute.minStage → close.minAffection`. 관계가 빈 배역(나츠)은 검사기 기본값(동기)으로 계산하고 `relation: null`로 둔다. 관계 플래그 `tier.casual`·`tier.close`를 시드에 등록했다(게임 소유, 콘텐츠는 못 씀). 플래그가 없는 옛 시드(마이그레이션 시험 자료)는 예전처럼 둘 다 내보내지 않는다.
- **전환:** `script.rpy`가 본편 카탈로그를 `content_loader.build_catalog(story.json, text.ko.json)`로 만든다. `annual-bundle.json`은 게임이 읽지 않는다(내보내기 재료·시험). `year.json`은 남는다: 개발용 루아 슬라이스(`route_catalogs.rpy`, RC23)와 모듈 검토(`module_review.rpy`)가 읽는다. `save_compat.py`의 본편 카탈로그도 판 5다.
- **세이브:** 구조 지문 새얀 `96e5b67e…`, 루아 슬라이스 `39166ae7…`(`save_compat.py snapshot`). main(`50397e6`)의 게임 구조 새얀 `fc91d2b5…`·루아 `34438494…`에서 추가형 판정으로 자동 이전된다(ID 모두 남음, 규칙 지문 같음, 새 플래그 두 개). 그보다 앞 `149614a0…`는 기존 `flagBackfill` 줄을 거쳐 같은 길로 온다. 새 이전 줄은 없다. 말투 수준 플래그는 불러온 뒤 다음 명령에서 올라간다(한 방향, 17.3).
- **플레이어에게 보이는 것:** 없음. 지금 시드에는 말투 변형(`line_variant`)이 없어서 어느 수준이든 기준 문장을 보인다.

---

## 19. 설계 PR 꾸러미 정리 때 맞춘 것 (2026-11-25, PR 6)

- **F22 반영:** 말투 변형은 해요체·반말 두 수준만 받는다(`VARIANT_TIERS`). 애교 수준(`tier.close`)은 상태로 남고(애교 표지 허용 판단), 화면에는 반말 문장을 보인다. 세 번째 변형을 쓰면 컴파일·글 표 검사가 실패한다.
- **이름 토큰 문법을 db-schema와 하나로:** 구분자 `|`, 조사 목록·고르기 규칙·이름 종류가 `yeardb/tokens.py`와 같다(6.2절).
- **용어:** 이 문서의 「말투 단계」는 용어 사전의 **말투 수준**이다. 코드 이름(`tier.casual`, `speechTiers`)은 그대로 둔다.
- 확인: Python 시험만 다시 돌렸다(세이브 계약 33, 사건 흐름 29, 말투 10, 판 5 12, 모두 통과). Ren'Py 실기와 lint는 이번에 돌리지 않았다.


---

## 20. 쌓이는 것 정리와 불러오기 실패 처리 단순화 (PR 6 검토 반영)

Status: **승인됨**(RC24~RC30, Founder 「Approve as recommended」 2026-11-25) · 구현함(20.8).
근거: Founder PR 6 검토(「사본이 무한 복사인지 업데이트 방식인지」, 「세이브는 컴파일 실패 복구 경로로 최신 save로 가게 하고 오류 처리를 하면 됨」), PR 2 검토(「테스트용이면 테스트용이라고 명칭」), 커맨더 정리.

### 20.0 플레이어 입장에서 무엇이 달라지나

- 1년 끝 무렵 세이브 하나가 지금보다 크게 줄어든다(아래 표). 저장·불러오기가 가벼워진다.
- 불러오기가 실패하면 묻지 않고 **같은 회차의 가장 최근 정상 세이브**를 열고, 무엇이 왜 실패했는지 알려 준다. 원본 세이브는 지우지 않는다.
- 대화 기록 화면은 최근 200줄까지 보인다(지금은 1년 전체).
- 루아 3날짜 슬라이스는 이름과 화면 문구에 「개발용」이 붙는다.

### 20.1 「한 선택 처리 순서」의 사본은 쌓이지 않는다

- 처리기의 「지금 상태를 복사」는 **명령 하나마다 만들어 쓰고 버리는 임시 사본**이다. 성공하면 그 사본이 새 회차 상태가 되고 옛 상태는 버려진다. 실패하면 사본만 버린다. 회차 안에 사본이 쌓이지 않는다.
- Ren'Py 자체의 되감기 기록(롤백)은 지난 상태를 몇 개 들고 있지만 **개수 상한**이 있다(`config.rollback_length` 128, 플레이어가 되감을 수 있는 한도 `hard_rollback_limit` 40). 세이브에 함께 들어가는 이 기록이 1년 끝 세이브에서 약 5 MB다(실측, 아래). 20.3에서 줄인다.

### 20.2 실제로 쌓이는 것 (실측: 이전 빌드 세이브, 2026-11-25)

| 세이브 | 회차 상태 | 그중 처리 기록 `receipts` | 대화 기록 `transcript` | Ren'Py 되감기 기록 | 세이브 파일(압축) |
|---|---:|---:|---:|---:|---:|
| 첫날 | 1 KB | 0 | 0줄 | 23 KB | 82 KB |
| 7월 무렵 밤 | 30 KB | 18 KB | 47줄 9 KB | 255 KB | 110 KB |
| 10월 경계 | 261 KB | 173 KB | 432줄 78 KB | 3.3 MB | 318 KB |
| 엔딩 | 378 KB | 250 KB | 621줄 114 KB | 5.0 MB | 1.4 MB |

(세이브마다 화면 캡처 약 350 KB가 따로 있다.) 회차 상태의 2/3가 처리 기록, 1/3이 대화 기록이다. 둘 다 대사 한 줄 넘길 때마다 한 줄씩 늘어난다. 세이브 안의 JSON 미리 검사 사본(`year_state_preflight`)은 회차 상태와 같은 크기다(슬롯마다 덮어써서 쌓이지는 않는다).

### 20.3 줄이는 규칙

| 쌓이는 것 | 지금 | 바꾼 뒤 | 근거 |
|---|---|---|---|
| ① 숨은 사본 `_migrated-<칸>-<지문>` | 구조가 바뀔 때마다 칸마다 새로 생기고 지우는 규칙 없음 | **칸마다 하나** `_backup-<칸>`. 옮길 때마다 덮어쓰고, 그 칸에 새 빌드로 저장하면 지운다. 많아야 칸 수(13)만큼 | Founder 「업데이트 방식」 |
| ② 처리 기록 `receipts` | 회차의 모든 명령 | **최근 64개**만 둔다. 그 앞은 「여기까지의 이력 해시」 한 줄(`receiptBase`)로 줄인다. 같은 명령을 다시 보내면 지금처럼 `AlreadyApplied`(최근 64개 안), 그보다 오래된 명령은 「낡은 명령」으로 거절한다. 어느 쪽이든 보상은 두 번 들어가지 않는다 | 중복 방지는 최근 명령에만 필요 |
| ② 대화 기록 `transcript` | 회차의 모든 대사·선택 | **최근 200줄**. 지금까지 고른 선택지 ID는 따로 짧은 목록(`choicesMade`)으로 끝까지 둔다(뒤 사건의 「이 선택을 했나」 조건이 읽음). 엔딩 회상·지금 사건 처리는 최근 줄 안에 있다 | 대화 기록 화면과 조건에 필요한 만큼 |
| Ren'Py 되감기 기록 | 128개 | **40개**(플레이어가 되감을 수 있는 한도와 같게) | 쓰지 않는 기록 |
| ③ JSON 미리 검사 사본 | 회차 상태 크기 | 그대로(①②로 함께 줄어든다) | 불러오기 정본이라 남긴다(K10) |

어림(엔딩 세이브): 회차 상태 378 KB → 약 70 KB(처리 기록 약 22 KB, 대화 기록 약 40 KB, 선택 목록 약 10 KB). 되감기 기록은 상태 크기와 개수가 같이 줄어 약 5 MB → 1 MB 아래. 세이브 파일(압축)은 1.4 MB → 캡처 포함 약 0.5 MB. 실제 값은 구현 뒤 다시 잰다.

세이브 판: 판 6은 아직 출시 전이라 번호를 올리지 않는다. 불러올 때 위 규칙대로 줄인다(옛 판 4 세이브도 변환하며 같이 줄인다). 이력 검사는 `receiptBase`의 해시에서 이어서 확인한다.

### 20.4 불러오기 실패 처리: 기본 경로 하나

지금은 경우마다 다르다(불러오기 전 검사 실패 → 안전 지점 제안 창, 불러온 뒤 검증 실패 → 불러오기 직전 진행으로 복구, 스크립트 위치 상실 → 별도 라벨). Founder 지시대로 **하나로 모은다.**

```
불러오기 요청
  → 그 세이브를 사본 위에서 검사·변환·이전 (지금과 같음, 4.1절)
  → 성공: 연다
  → 실패(미래 판, 옮길 길 없음, 손상, 스크립트 위치 상실 뒤 JSON도 실패):
       같은 회차의 정상 세이브 중 가장 최근 것을 찾아 연다
       + 「○○ 기록은 열 수 없어 같은 회차의 최근 기록(날짜)을 열었어요. 이유: …. 원본은 그대로 둡니다」
     같은 회차의 정상 세이브가 없으면:
       진행 중인 게임이 있으면 그대로 두고 오류만 알린다
       없으면 오류 화면(다른 기록 보기 / 타이틀로)
```

- 「같은 회차」는 세이브 안 회차 ID(`runID`)로 찾는다. 자동 칸(밤·엔딩)과 수동·빠른 칸을 모두 본다. 묻지 않고 바로 연다(지금의 안전 지점 확인 창은 없앤다).
- 사건 도중 자리가 사라졌지만 그 사건에서 아직 고르지 않은 경우의 「사건 첫 줄부터」(RC2)는 실패가 아니라 정상 이전이라 그대로 둔다.
- 스크립트 줄을 못 찾는 경우(K6)도 같은 경로다: JSON 사본으로 열고, 그것도 안 되면 같은 회차 최근 정상 세이브.
- 원본 세이브는 어느 경우에도 쓰지 않는다. 숨은 사본은 ①대로 칸마다 하나.

### 20.5 루아 슬라이스 이름

- **확인:** 루아 3날짜 슬라이스는 개발·시험용이다. 화면 문구가 이미 「개발 슬라이스 · 정식 연간 루트 아님」이고, 정식 연간 루트가 아니다(`lua_loader.py` 머리말). 그런데 타이틀의 「이야기 선택」에서 누구나 들어갈 수 있다.
- **코드 이름에 `dev_`:** 화면 `lua_slice_complete` → `dev_lua_slice_complete`, 라벨 `lua_slice_end` → `dev_lua_slice_end`, 함수 `route_slice_finished` → `dev_route_slice_finished`, `lua_loader.lua_finished` → `dev_lua_slice_finished`, 루아 고르기 버튼 ID `route_select_lua` → `route_select_dev_lua`. 관련 시험(phase7·phase8·phase9)의 이름도 같이 바꾼다.
- **화면 문구에 「개발용」:** 이야기 선택의 루아 버튼, 루아 완료 화면 제목, 자동 칸 이름(「루아의 만남 완료 · 자동」 → 「개발용 · 루아 슬라이스 완료 · 자동」).
- **바꾸지 않는 것(세이브 호환):** 세이브 안에 저장되는 값인 이야기 열쇠 `lua`와 자동 칸 ID `auto-lua-complete`는 그대로 둔다. 바꾸면 이미 있는 루아 세이브가 「알 수 없는 이야기」로 거절되거나 자동 칸이 목록에서 사라진다(공개한 ID는 바꾸지 않는다는 저장소 원칙). 이 둘은 코드에 「개발용, 세이브 호환 때문에 이름 유지」 주석을 단다.

### 20.6 바뀌는 파일 (구현 때)

`game/p2_core.py`(처리 기록·대화 기록 줄이기, `choicesMade`, `receiptBase` 검사, `choiceMade` 조건), `game/save_contract.py`(불러올 때 줄이기), `game/script.rpy`(실패 기본 경로, 숨은 사본 한 칸, 저장하면 사본 지움), `game/route_catalogs.rpy`·`game/lua_loader.py`·`game/screens.rpy`(이름), `game/options.rpy`(`rollback_length` 40), 시험(phase7·8·9의 이름과 기대값), 기능명세·요구사항·아키텍처·위키·설계도 장. 시험은 Python만 돌린다.

### 20.7 Founder가 정할 것

| ID | 질문 | 추천 |
|---|---|---|
| RC24 | 처리 기록은 최근 64개만, 그 앞은 이력 해시 한 줄 | 예 |
| RC25 | 대화 기록 화면은 최근 200줄까지(고른 선택지 목록은 끝까지 보관) | 예 |
| RC26 | 숨은 사본은 칸마다 하나, 덮어쓰고, 그 칸에 새로 저장하면 지움 | 예 |
| RC27 | 불러오기가 실패하면 묻지 않고 같은 회차 최근 정상 세이브를 열고 이유를 알림 | 예 |
| RC28 | 루아 슬라이스: 코드 이름 `dev_`, 화면 문구 「개발용」, 세이브에 저장되는 `lua`·`auto-lua-complete`는 유지 | 예 |
| RC29 | Ren'Py 되감기 기록 128 → 40 | 예 |
| RC30 | 출시판(개발자 모드가 아닌 빌드)에서 「이야기 선택」 버튼을 숨길까 | 예. 개발용 슬라이스가 플레이어 메뉴에 보이지 않게 한다(개발 빌드에서는 보임) |

### 20.8 구현 기록 (2026-11-25)

- **처리 기록·대화 기록(RC24·RC25):** `p2_core.RECEIPT_WINDOW = 64`, `TRANSCRIPT_WINDOW = 200`. 명령을 확정할 때마다 `trim_history`가 가장 오래된 처리 기록을 `receiptBase {revision, digest}`로 접는다(`digest = sha256(앞 digest | 그 기록의 지문)`). 새 회차의 `receiptBase`는 `{revision: 0, digest: sha256(runID)}`. 고른 선택지 ID는 `choicesMade`에 끝까지 남고, 조건 `choiceMade`와 「그 사건에서 이미 골랐나」(RC2) 판단이 이 목록을 읽는다. 검증(`validate_state`)은 처리 기록 수 = `revision − receiptBase.revision` ≤ 64, 대화 기록 ≤ 200, 대화 기록의 선택 ⊆ `choicesMade`, `receiptBase`에서 이어지는 해시 사슬을 본다. `receiptBase`를 고친 세이브는 「손상」이다.
- **불러올 때 줄이기:** `save_contract.prepare_load`가 변환(판 4→6, 판 5 이전) 뒤 `core.compact_history`를 부른다. 옛 세이브는 대화 기록에서 `choicesMade`를 만들고, 회차 시작 해시에서 `receiptBase`를 세운 뒤 줄인다. 다시 불러와도 결과가 같다(멱등).
- **실측(픽스처 연간 경로, Python):** 1년 끝 회차 상태 **378 KB → 76 KB**. 이력 해시·명령 토큰은 줄이기 전과 같다. Ren'Py 되감기 기록과 압축 세이브 파일 크기는 이번에 다시 재지 않았다(Ren'Py 실행 필요, 미실행).
- **숨은 사본(RC26):** `script.rpy`의 `BACKUP_PREFIX = "_backup-"`. 옮기기 전에 `_backup-<칸>`을 지우고 다시 복사한다(덮어쓰기). 그 칸에 저장이 성공하면 `_backup-<칸>`을 지운다.
- **불러오기 실패 기본 경로(RC27):** `fail_over`가 같은 `runID`의 정상 세이브(수동·자동·빠른 칸) 중 가장 최근 것을 열고 「다른 기록으로 열었어요」 알림을 한 번 띄운다. 불러오기 전 검사 실패, 불러온 뒤 검증 실패, 스크립트 위치 상실(`year_load_failed`, K6) 모두 이 경로를 먼저 탄다. 이미 시도한 칸은 다시 열지 않는다. 대체 세이브가 없으면 지금처럼 진행 중인 게임 복구 또는 오류 화면. 안전 지점 확인 창은 없앴다.
- **루아 이름(RC28):** 20.5대로 바꿨다. 세이브에 저장되는 `lua`·`auto-lua-complete`는 그대로다. 역사 기록인 `tests/phase9/native_fixture_capture.rpy`(이전 빌드 세이브를 만든 스크립트)는 고치지 않았다.
- **되감기(RC29):** `options.rpy` `config.rollback_length = 40`.
- **이야기 선택 숨김(RC30):** 타이틀의 「이야기 선택」은 `config.developer`일 때만 보인다.
- **회상 범위:** 게임 안 회상은 엔딩 사건만 대화 기록에서 다시 그린다. 엔딩 사건은 가장 긴 것이 47노드라 200줄 안에 든다(시험이 확인). 이른 사건은 대화 기록에서 다시 그릴 수 없다.
- **검사(Python만):** `scripts/local_verify.sh` 통과. `tests/phase9/test_save_contract.py`에 `BoundedHistory` 5개 추가(1년 경로 상한·`choicesMade`, 창 안 재전송 `AlreadyApplied`·창 밖 거절, 불러올 때 줄이기와 멱등, `receiptBase` 변조 → 손상, 엔딩 회상이 창 안에 듦). `tests/phase7/test_all_event_modules.py`의 회상 시험은 대화 기록 안에 남은 가장 최근 선택 사건으로 바꿨다. 기존부터 실패하던 것(이번 변경과 무관): `tests/shell/test_shell_frame.py` 타이틀 문구 2건, `tests/phase5/test_modular_graph.py` `year.json` 해시 골든 1건.

---

## 21. 여러 비트 사건과 사건 합치기 이전 (F16 런타임, 2026-11-27)

Status: 구현함 · 브랜치 `claude/f16-multibeat-1d4a0b`. 설계도 [`#f16-runtime`](../../design-book/parts/f16-runtime.md).

### 21.1 사건 모양

- 옛 `year.json` 사건은 비트 사슬 칸 `events[].beatChain`(S)을 가질 수 있다: `[{id, order, title, scene, sceneInfo?, audio?, video?, activeCastIDs, lines, choice?, after}]`. 컴파일러가 `lines → (비트마다 lines → choice(선택지마다 response) → after) → after → complete`로 펼친다. 노드는 비트 ID(`beat`), 그 비트의 배경(`scene`)·서 있는 사람(`activeCastIDs`)을 가진다. 비트 하나짜리 옛 사건은 그대로다.
- 판 5 `beats[]`(T)는 `sceneInfo`(글 열쇠)·`audio`·`video`·`activeCastIDs`를 가질 수 있다. 노드의 서 있는 사람은 그 비트 값, 없으면 사건 값이다.
- 화면 보조(읽기만): `p2_core.beat_meta(catalog, node, field)` = 노드 비트의 값, 없으면 사건 값. 정보 띠·영상·소리가 이것을 읽는다. `beat_marker(node)`는 소리·컷인을 비트마다 한 번 부르는 저장 표지다.
- `groupOutcome` 조건, `outcomeGroups`, 「묶음 사건은 결론 규칙을 건너뜀」은 없앴다. 마무리 결론 줄은 15절의 `eventOutcome`(살아 있는 사건의 합)을 읽는다.
- 내보내기가 `rules.eventOutcome`·`rules.dropout`을 넣으므로 15절 결론·이탈 규칙이 모든 흐름 사건(새얀 본편 포함)에 돈다. 공통 사건 4개는 `conclusion: true`, 5·7월은 `checkpoint`, 모두 `presence`를 가진다.

### 21.2 이전 칸 `eventMerge`

옛 사건 여러 개가 새 사건 하나가 될 때(장면 사건 → 여러 비트 사건) 이전 줄에 적는다.

```json
{"from": "96e5b67e…", "to": "1b49f6ac…", "kind": "mapped", "rulesPolicy": "applyForward",
 "eventMerge": {"p3.common.m03": ["p3.common.m03.entry", "p3.common.m03.b1", "…", "p3.common.m03.end"]}}
```

`save_contract._event_merge`가 사본 위에서, 다른 ID 대응표보다 먼저 처리한다.

| 세이브 | 처리 | 결과 |
|---|---|---|
| 옛 부분 사건을 모두 마침 | 발생 기록을 하나로: 시작 = 첫 부분의 시작, 합 = 부분 합, 끝 = 마지막 부분의 끝, 결론 `null`, 부분 중 `partial`이 있으면 `partial`. 완료 목록·완료 발생·오늘 완료는 첫 부분 자리에 새 ID 하나 | `migrated` |
| 커서가 부분 사건 안, 그 사건의 어느 부분에서도 아직 고르지 않음 | 부분 기록을 모두 지우고 새 사건에 보통 입장 규칙으로 들어간다(`p2_core.enter_migrated_event`: 등장·시작 기록. 효과를 다시 주지 않음 — 고르기 전이라 받은 효과가 없다) | `rewound` (RC2 「사건 처음부터」) |
| 커서가 부분 사건 안, 이미 고름 | 옮기지 않는다. 이유 `Saved position no longer exists after a choice; use a safe-point save` | `incompatible` → 20.4 기본 경로(같은 회차 최근 정상 세이브, RC27) |
| 그 밖(사건 전, 다른 날) | 칸 위치만 맞춤 | `migrated` |

- 그날 필수 사건 칸이 줄었으므로 `calendar.mandatoryIndex`와 복귀 지점 `index`를 새 칸 위치로 다시 맞춘다.
- 지난 판정은 다시 하지 않는다(4.3, F49, RC3): 합친 발생 기록의 결론은 비우고, 결론·이탈·점검 플래그를 채우지 않는다.
- `load_compat`가 검사한다: 부분 ID 중복 없음, 새 사건은 대상 구조에 있고 부분은 없음.
- 10월 장면 날(10/24)은 지우지 않는다. 다녀간 날짜를 지우는 이전은 4.3·`_rename` calendar가 거절하기 때문이다.

---

## 22. 호감 속도 (F83, 2026-11-27): 세이브 변화 없음

Status: 구현함 · 브랜치 `f83`. 설계도 [`#affection-cap`](../../design-book/parts/affection-cap.md).

- #48 초안의 `rules.affectionCap`, RunState `metOn`, 세이브 판 7(`_convert_v6`)은 지웠다(Founder 리뷰: 천장 없음). 세이브 판은 6 그대로, 규칙 블록도 F16과 같다.
- 속도는 데이터(공통 사건 비트의 효과 값, 새얀 활동 해금일)로만 바뀐다. 새얀 구조 지문은 `c9e00f82…`이고, 인벤토리는 #47의 `1b49f6ac…`와 지문 빼고 같다(추가형으로도 열림). 내보낸 적 없는 `1b49f6ac`·`7ffaef9e`·`e7f0607b`는 F16의 `f44e7961`처럼 바꾸고, 21절 합치기 이전 줄(`96e5b67e…` → `c9e00f82…`)이 새 지문을 가리킨다. 루아 슬라이스는 `39166ae7…` → `b279f8d0…`(추가형 자동 이전, main 인벤토리 유지). 내보낸 적 없는 `f4d90b86…`와 그 이전 줄은 지웠다.
- 이미 받은 호감은 바꾸지 않는다. 사건 안 세이브의 처리는 21절 그대로.

---

## 23. 지는 선택만 남은 비트 없애기 · 3월 b6 등장 (2026-11-27 플레이 점검): 추가형

Status: 구현함 · 브랜치 `claude/no-lose-beats-b6-focus`. 설계도 [`#no-lose-beats`](../../design-book/parts/no-lose-beats.md).

- 공통 사건 비트의 효과 값(`capSlots` 재배분)과 조건 ID가 바뀌어 새얀 구조 지문이 `c9e00f82…`(main `14e8ff7`) → `b30882ad…`이 됐다. ID 인벤토리(사건·노드·선택지·플래그)는 지문 빼고 같다. 그래서 `c9e00f82` 세이브는 추가형으로 열리고 새 이전 줄은 넣지 않았다. 21절 합치기 이전 줄(`96e5b67e…`)의 도착은 `b30882ad…`으로 옮겼다(22절과 같은 방식, `c9e00f82` 인벤토리는 main 세이브를 위해 남김). `save_compat.py check`: 출시 구조 0.6.1에서 지금 구조까지 길 있음. 루아 슬라이스 `b279f8d0…` 그대로, 세이브 판 6 그대로.
- 이미 받은 호감은 바꾸지 않는다(4.3, F49). 사건 안 세이브는 21절 그대로.
- 비트 `showWhen`(PR #50 검토, 구조 S)은 흐름을 바꾼다. `rotate` 비트의 열린 히로인이 하나도 없으면 `_settle`이 그 비트를 건너뛴다. 건너뛴 비트는 선택·효과·대화 기록을 남기지 않는다. 세이브가 그 비트 안(대사 노드)에 있고 그 비트의 선택이 아직 없으면 다음 명령에서 다음 비트로 넘어간다. 이미 그 비트의 선택을 했으면(옛 세이브) 그 비트를 끝까지 둔다. 21절 합치기(`eventMerge`)는 끝난 사건 기록만 합치므로 영향이 없고, 사건 안 세이브 규칙(선택 전 되감기)도 그대로다.
- 판 5 비트의 `activeCastByChoice`(고른 선택지 → 서 있는 히로인)는 문장(T) 칸이다(`events[].beatChain[].activeCastByChoice`). 보이는 것만 바꾸고 세이브 구조를 바꾸지 않는다. 런타임은 세이브의 `choicesMade`로 고르므로 옛 세이브도 그대로 맞는 사람을 세운다.

---

## 24. 짧은 결말 (2026-11-27): 새얀 구조 이전

`rules.quickEnding`과 두 quick 엔딩·사건은 구조(S)다. 새얀 구조 지문 `b30882ad…`에서 `b1a290f4…`로 옮기는 검토된 `mapped` 이전은 ID 변경 없이 `rulesPolicy: applyForward`를 쓴다. 옛 저장의 관계·호감·커서·완료 기록은 유지된다. 이탈 상태를 로드할 때 재판정하지 않고 다음 사건 완료의 `_after_completion`에서 새 규칙을 한 번 적용한다. 10월 후보 경계보다 이탈 판정을 먼저 본다. 사건 중 저장은 기존 안전 지점 정책을 따른다.

Lua 슬라이스 입력에서 quick 규칙·엔딩·사건을 제외하므로 구조 지문 `b279f8d0…`은 그대로다. 세이브 판은 6 그대로이며, `save_compat.py check`가 이전 길을 검사한다. 이 절의 Python 테스트는 실제 Ren'Py 실행 증거가 아니다.

## 25. 감정 이동 · 변형 줄 · EV35 켜기 (생성 틀 PR 6, 2026-11-30): 세이브 판 7 · 새얀 구조 이전

근거: [생성 틀 설계서](../generation-frame/README.md) 7·8·9·12절, F149·F150·F151·F153·F157, EV35(16절). 설계도: [frame-game](../../design-book/parts/frame-game.md).

- **감정 이동(F149):** 선택지마다 내보낸 `emotionShift`(`{castID: {when?, rows}}`, 선택지 아래 S)로 `_shifted_effects`가 선택 직전 상태에서 그 히로인의 기본 점수(조건이 맞는 효과의 합)와 켜진 감정으로 행을 찾는다. 찾은 실제 준 점수로 그 히로인의 호감 효과를 바꾸고 나가는 감정을 `occurrence.track[cid].emotion`에 둔다(없으면 칸 없음). 행이 없으면 점수·감정 그대로. 규칙을 다시 구현하지 않는다. 사건에 들어갈 때 감정은 없다.
- **변형 줄(F157):** 반응 노드의 `variants: [{key, text, textKey}]`(T). `variant_for`는 읽기 전용이다: 그 선택의 반응 기록에서 단계(`before`)와 실제 준 점수(`given`)를 읽어 모든 축이 같은 변형 중 축이 많은 것(같으면 등록 순서), 없으면 기본 줄. `line_view`가 그 글로 바꾸고 말투 판은 그다음. 대화 기록 행은 `variant` 키를 남긴다.
- **EV35 켜기:** 내보낸 자료에 그동안 `reactionOf`·`rules.reactionSpeakers`가 없어 16절의 말할 사람 고르기가 실제 게임에서 돌지 않았다. 시드가 히로인마다 반응 줄을 표시하고 내보내기가 둘을 낸다. 지금 원고는 선택지마다 반응 히로인이 둘 이하라 보이는 대사는 같다.
- **세이브 판 7:** 더하기만. 발생 기록 `track[cid].emotion`(문자열, 선택), `reaction.given`(추적 히로인마다 정수, 선택), 대화 기록 행 `variant`(선택). 판 6 세이브는 `CONVERTED`로 읽고 아무것도 채우지 않는다: 켜진 감정 없음, `given` 축 변형은 고르지 않음(기본 줄), `stage`는 기록된 `before`로 고른다.
- **구조 이전:** 감정 이동 표와 변형만이면 추가형이다(ID 인벤토리 같음, 규칙 지문 같음; 시험 `test_variant_and_shift_part_is_additive`). EV35를 켠 `rules.reactionSpeakers`가 규칙 지문을 바꾸므로 새얀 `f1095099…`(main)와 `f24b964a…`(PR #59)에서 `e6b2f600…`로 가는 검토된 `mapped` 이전 줄 둘(`rulesPolicy: applyForward`, `idMap`·`castChanges` 없음)을 넣었다. 루아 슬라이스는 `reactionSpeakers`를 빼서 `c5339091…` 그대로다. `save_compat.py check`: 인벤토리 17, 출시 2, 이전 12 통과.
- **분류:** `events[].choice.options[].response[].variants`·`events[].nodes[].variants`·`narrativeModule.templates.*.nodes[].variants` T, `…options[].emotionShift` S, `members[].sourceVersion`·`casts[].assignmentKind` D(DB-10이 모든 내보내는 열을 분류하며 더함).
- **시험:** `tests/phase9/test_variant_lines.py` 9건, `test_format5`(시험용 판 5 변환기도 `variants`·`emotionShift`를 옮김), `test_save_contract`, `test_event_flow`, `test_scene_fill_flow`, `test_speech_tiers`. Ren'Py lint와 7월 걷기 한 번(시험 변형 줄을 메모리에만).

## 26. 세이브 정의는 이 계약 한 곳 (DB-09 닫음, 생성 틀 PR 9, 2026-11-30)

제작 DB 스키마에 있던 플레이 거울 16표와 뷰 `v_casanova_eye`(세이브 판 4 모양, 아무도 읽거나 쓰지 않음)는 마이그레이션 018(시드 판 19)로 뺐다(F145·F153). 세이브의 모양·판·이전은 이 문서와 `save_contract.py`·`p2_core.validate_state`만 정한다. 세이브를 SQL로 볼 일이 생기면 검증기를 따라 푸는 읽기 전용 도구를 그때 만든다. [DB 아키텍처 2절](../../DB_ARCHITECTURE.md).
