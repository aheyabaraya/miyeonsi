# Decision Log

이 저장소의 제품·구현·문서 권위 결정만 적는다. HQ 회사 운영 로그가 아니다.

형식: 날짜, 결정, 이유, 근거, 아직 열린 것.

## 2026-09-15 — 저장소를 `miyeonsi`로 두고 문서 허브를 연다

- **결정:** GitHub `aheyabaraya/miyeonsi` (private)가 이 게임의 문서·이후 구현 소유 저장소다.
- **이유:** 폴더 이름 그대로 올리라는 요청. 기획 원본을 모아 가며 만든다.
- **근거:** 로컬 경로 `/Users/yuminseog/aheyabaraya_hq_root/miyeonsi`, 원격 `https://github.com/aheyabaraya/miyeonsi`
- **열림:** 엔진, 공개 여부, 스토어 페이지 이름

## 2026-09-15 — 문서 체계는 AHEYA 방법을 따르고 내용은 가져오지 않는다

- **결정:** 허브(`docs/README`, `CORE`, `INDEX`) + 원본 보존 + 권위 순서 + 내부 번호 파일 + 결정 로그 + 핸드오프를 쓴다. AHEYA 제품·Trust·역할·하니스 파일은 복사하지 않는다.
- **이유:** 문서 모아 가며 개발하던 큰 맥락은 같고, 이 레포는 게임이다.
- **근거:** 아카이브된 AHEYA `docs` 허브, `DOC_GOVERNANCE`, working method 5단계. 이 저장소 `AGENTS.md`.
- **열림:** 구현 폴더 레이아웃은 엔진이 정해진 뒤

## 2026-09-15 — 첫 기획 원본을 정본으로 받는다

- **결정:** `docs/sources/임유진_창작게임_기획서_두근두근새내기.pdf`를 현재 기획 정본으로 둔다. 작업 인덱스는 `docs/internal/10-design-proposal-index.md`다. 인덱스는 원본을 대체하지 않는다.
- **이유:** 제작자 임유진 기획서 20쪽이 들어온 유일한 게임 문서다.
- **근거:** 해시 `1345726471fd2dfc49a78f34400eedc95307e993958ec60ad6259e79327aa548`, [sources/MANIFEST.md](../sources/MANIFEST.md)
- **열림:** `캠퍼스로망` vs `두근두근 새내기` 스토어 제목. 나인기 눈 색. 16명 히로인 시트. 14쪽 색표 전 칸 이관

## 2026-10-10 — 설계·스킬 통합과 Ren’Py PC 데모

- **결정:** 사용자 확인에 따라 `aheyabaraya/miyeonsi` 새 개발 브랜치에서 개발 설계·스킬을 통합하고 Ren’Py PC 데모를 만든다.
- **이유:** 전체 구조에 맞춘 실제 플레이 초안 요청과 Steam 목표에 맞춘 PC 데모 승인.
- **근거:** [현재 결정 U08–U10](../DECISIONS.md), [ADR-0001](../adr/0001-renpy-pc-demo.md).
- **좁은 예외:** 기존 창작 멤버 이미지·프로필을 출처와 함께 이 게임에 참조·사용한다. IDOL 원본 수정이나 관계없는 코드·스키마 반입은 제외한다.
- **보존:** 2026-09-15 원본·결정·내부 인덱스와 `docs/sources/**`를 변경하지 않는다.
- **열림:** 최종 배역 배치, 미정 수치, 전체 루트 대본, 목표 OS 지원과 Steam 검증. 병합·공개 배포는 이번 범위가 아니다.

## 2026-10-20 — 0.6.1에 이미 있는 규칙과 루트 결정 문서를 맞춘다

- **결정:** D01(호감 80 이상), 궁합표 축(플레이어 행·상대 열)과 복원된 256칸, D02·D03(`approved-narrow-B`)을 결정됨으로 옮긴다. 기록일은 2026-10-18, 승인 참조는 `Sentinel_31b10954fb1481918b01c46dc8650972`다. ADAPT-D07·ADAPT-TIME·ADAPT-BOND와 D08의 새얀 우선 플레이는 작업용 각색으로 두고 min 승인을 기다린다. D06·D10·cast.14–16·cast.01–13 확인·제목·나인기 눈 색·연령 등급·자산 상업 권리는 열린 상태로 둔다. `productionActivated=false`와 공식 엔딩 0은 유지한다.
- **이유:** 루트 `docs/DECISIONS.md`와 `docs/DESIGN.md` 15절이 2026-10-10의 미결 표를 그대로 두고, 런타임은 세 규칙을 이미 적용하고 있었다. 문서가 승인된 규칙을 다시 제안처럼 보이게 했다.
- **근거:** `renpy/phase3-year-runtime/docs/phase7/ARCHITECTURE.ko.md`, `game/data/narrative/approved-rules.json`, `game/narrative_rules.py`, `game/narrative_loader.py`. 각색의 이름은 `renpy/phase3-saeyan-year/docs/04_REVIEW_GATE.md`에 이미 있었다. 대기열은 `docs/plans/2026-10-20-min-decision-queue.md`.
- **정본 위치:** 현재 결정은 루트 `docs/DECISIONS.md`다. `docs/history/2026-10-10-remote/docs/DECISIONS.md`는 같은 날짜의 스냅샷이라 수정하지 않는다. 루트 `AGENTS.md`는 스냅샷만 가리키고 있었고, 이번 기록에서 정본과 스냅샷을 문장으로 나눈다. 활성 내부 인덱스는 루트 `docs/internal/PROJECT_INDEX.md`다. `AGENTS.md`가 가리키는 `docs/history/.../docs/internal/PROJECT_INDEX.md`는 스냅샷이다.
- **같이 하지 않은 일:** 게임 코드·JSON·이미지·폰트·`docs/sources/**`는 바꾸지 않았다. 핸드북 DOCX는 재생성하지 않았다. `content.json`의 `playable` 불일치는 고치지 않고 결정 문서에만 적었다. 그 파일은 런타임 로더가 읽지 않고 빌드 분류에서 제외된다.
- **열림:** 대기열의 각색·배역·제목·눈 색·등급·권리·D06·D08·D10. 저장 호환은 이 문서 작업으로 바뀌지 않는다.

## 2026-11-22 — 개발 변경은 명세·요구·아키텍처를 같은 PR에서 갱신한다

- **결정:** 개발·엔지니어링 변경이 있으면 기능명세/요구사항/아키텍처 문서도 항상 같은 PR에서 함께 갱신한다. 저장소 경로는 `docs/specs/FUNCTIONAL_SPEC.md`, `docs/specs/REQUIREMENTS.md`, `docs/ARCHITECTURE.md`이고, `docs/ARCHITECTURE_FLOW.md`가 있으면 아키텍처 문서에 포함한다.
- **이유:** min이 2026-11-22에 저장소 규칙으로 정했다. 기존 문장은 관련 문서를 같은 작업 묶음에서 갱신하라고만 했고, 기능명세·요구사항·아키텍처와 같은 PR을 지목하지 않았다.
- **근거:** 루트 `AGENTS.md`, `docs/INDEX.md`, `docs/PROJECT_GOVERNANCE.md` 3절, `.github/pull_request_template.md`, `.agents/skills/game-project-maintenance/SKILL.md`.
- **같이 하지 않은 일:** 위 경로의 명세·요구사항·흐름 문서는 이 결정이 만들지 않는다. 게임 코드·데이터는 바꾸지 않았다.
- **열림:** 기능명세·요구사항 파일은 별도 PR이 둔다. `docs/ARCHITECTURE_FLOW.md`는 이 시점의 `main`에 없다.

## 2026-11-22 — PR #5·#6·#7·#8만 main에 반영한다

- **결정:** 소유자 min이 2026-11-22 15:08 KST에 열린 PR #5, #6, #7, #8만 main에 병합하라고 지시했다. 공개 배포와 Steam은 그 지시에 없다. 다른 브랜치(`dev/phase8-0.6.1-20261020`, `dev/playable-member-draft-20261010`, `utaha/decisions-sync-0.6.1`)는 지우지 않는다.
- **이유:** 그 전까지 데모 PR 본문과 프로젝트 맥락은 main 병합을 하지 않는다고 적혀 있었다. 이번 지시는 그 네 PR에 한정해 그 금지를 걷는다.
- **근거:** 같은 날 지시. PR #7은 `140ce52`로 먼저 main에 들어갔다. PR #8의 명세는 `424f592`로 `shell/saeyan-playable-demo`에 들어갔다. main을 그 브랜치에 병합할 때 충돌은 `docs/INDEX.md`와 `docs/plans/2026-11-22-saeyan-playable-demo.md`뿐이었다.
- **같이 하지 않은 일:** 게임 코드, `year.json`, 세이브, 글꼴 바이트는 충돌 해결에서 고르지 않았다. 데모 계획의 검증 기록은 데모 브랜치 쪽을 남겼다. 위 2026-11-22 규칙 절의 「명세 파일은 이 결정이 만들지 않는다」는 그 결정 시점의 사실로 둔다. 파일은 PR #8이 만들었고, 이 병합이 규칙 문장과 같은 트리에 둔다.
- **열림:** 공개 배포, Steam, `docs/ARCHITECTURE_FLOW.md`. 위 세 개발 브랜치를 main에 넣을지는 이 결정이 닫지 않는다.

## 2026-11-26 — 협업 사이트는 장별 표시 자료와 Supabase 변경함을 쓴다

- **결정:** Founder는 로그인 없는 Vercel 협업 사이트, Supabase DB, 공개 번들에서 원본 Python 코드·규칙 제거, 개발자에게 변경만 전달, 장별 설계도 갱신을 요청했다. v1의 GitHub 저장 함수·Pyodide·웹 게임 미리보기 배포 경로는 [ADR-0004](../adr/0004-supabase-collab-change-store.md)로 대체한다.
- **이유:** 비개발자가 단순한 장별 시제품에서 제안하면서도 게임 정본과 규칙은 로컬 개발 경계에 남겨야 한다.
- **근거:** 2026-11-26 커맨더를 통한 Founder 요청, [협업 사이트 v2 설계](../design/collab-tool/README.md).
- **실행 경계:** 이번 브랜치는 로컬 구현·문서·커밋만 한다. Supabase 적용, Vercel 배포, 실제 송수신, PR 공개·병합은 수행하지 않았다.

## 2026-11-29 — #63의 국소 수정·편집 규칙을 기본 길에서 되돌린다 (기록 2026-11-30)

- **#63이 더한 것:** 읽기 `editor_reading.v3`의 span 국소 수정(판마다 `{span, to, draftVerb, editedVerb, sameAction}`)과 그 검사 `localedit`(`db/tools/agentq/localedit.py`, 넘치면 `revise_rejected_overedit`), 모델 맥락 묶음에 고정한 편집 규칙 글 E1~E8(`docs/design/model-context/editing-rules.md`, 읽기·생성 패킷의 `sceneContext.modelContext`), 생성 프롬프트 `heroine_reaction.v6`(−5 서운함, E8을 가리킴).
- **결정:** 2026-11-29 줄 그래프 PR(#66)에서 Founder가 span 수정, 프롬프트 덧붙임(v6, −5 한 문장의 v8), 사건 한 번 배치(생성 `heroine_reaction.v7`, 읽기 `editor_reading.v4`), 검토자가 초안 셋 중 고르기(best of 3)를 되돌렸다. 기본 길은 v5 때의 길이다.
- **지금 기본 길:** 사건 표 → 장면 패킷 v3(편집 규칙 블록 없음) → 생성 `heroine_reaction.v5`(히로인 × 비트마다 초안 하나) → 형식·말투·점수·꼬리표 검사 → 자동 검토 `manuscript_gate.v3`(걸러내기만, −5는 Claude 경로도, F127) → 읽기 `editor_reading.v7`(후보마다 1회, 판마다 고친 줄 전체, 사이트의 제안 줄) → `gate export` → 협업 사이트 → `collab pull --accept-reviews` → `gate promote` → 원고 `lines/*.json` → `seed-scenes` → `yeardb export` → 게임. 줄 그래프(#66)가 생성부터 승격까지 감싼다.
- **기록된 이유:** 사건 한 번 생성·읽기는 줄이 덜 자연스러웠다. −5 한 문장(v8)은 줄이 감정을 이름으로 말하게 했다(`db/tools/agentq/packet.py` 머리 주석).
- **남은 것:** #63의 코드·프롬프트(v3·v6)·읽기 기록과 배치 코드(`batch.py`·`readbatch.py`)는 옛 실행을 위해 남는다(`gate read --reading-prompt editor_reading.v3`, `--drafts N`). v8 파일은 기록으로만 남고 불러오지 않는다. 사이트와 `gate export`는 v7 읽기만 쓴다.
- **근거:** F146(효율: 검토는 걸러내기만, 초안은 하나), [줄 그래프 장](../design-book/parts/line-graph.md), [국소 수정 장](../design-book/parts/local-edit-revisions.md) 머리 상태, [줄 그래프 실행 기록](../portfolio/2026-11-29-line-graph.md). F 번호는 따로 두지 않았다.

## 2026-11-30 — 공유 모델 맥락과 확장 생성 틀 (설계 PR 0, F134~F157)

- **결정:** Founder가 공유 맥락 결정 F134(관계 표)·F135(사건 카드 → 선택지 카드 → 대사)와 생성 단위(히로인 하나 × 사건 전체, F136)를 정했고, 말하는 사람(F137), 감정 이동 고침(F138), 단계 비트 풀기(F139), 확장 가능한 변형 키(F140), 관문이 같은 맥락을 읽기(F141), 카드 저장(F142), 협업 사이트(F143), 본문 생성기(F144), DB-09·DB-10을 지금 닫기(F145), 효율(F146), 빈칸만 생성(F147), 시험 사건 7월·모아(F148)를 요청했다. 설계 PR 0이 이것을 계약으로 적었다. 설계가 권하고 Founder 확인을 기다리는 것은 F149~F157(게임에 감정 이동 켜기, 실제 준 점수 키, 첫 만남 전 관계 이름과 선배·조교 덧붙임, 카드 파일, DB-09 거울 은퇴와 DB-10 분류, Q4 같은 호출, 본문 호출 나눔, 점수에 따른 선택지는 틀만, 키 글 형식)이다.
- **이유:** v5·v9 생성 줄이 원고보다 딱딱하다. 역할극 틀이 없고, 관계가 동기/선배 + 말투 수준뿐이며, 모델 맥락이 MBTI 특성을 연기하고, 상류에 엉킨 선택지와 약한 사건이 있었다. 게임 전체 규모에서 같은 틀이 사건·선택지·대사·점수와 점수에 따른 변형까지 만들어야 한다.
- **근거:** [설계서](../design/generation-frame/README.md), [설계도 장](../design-book/parts/model-context.md), [마스터 플랜 F134~F157](../plans/2026-11-25-event-system-master-plan.md). 영향 지도 `/Users/yuminseog/loom_hq/.work/miyeonsi-agent/reports/2026-11-30-context-impact.md`, v5·v9 A/B `/Users/yuminseog/loom_hq/.work/miyeonsi-agent/reports/2026-11-30-v9-ab-table.md`(git 밖).
- **새로 찾은 것:** 게임 런타임은 감정 이동을 하지 않는다(장면 채우기 단순화 `docs/design/scene-fill/README.md:281`). 계산기 `simulate`·`ranges`만 이동을 한다. 그래서 F138은 F149(게임에 켤지)와 함께 정한다.
- **대체:** F78(PR #46, DB-09·10 미루기)은 F145로 쓸모가 없어진다. #46은 Founder가 닫는다.
- **같이 하지 않은 일:** 코드·프롬프트·시드·세이브·게임 파일, 모델 호출, 배포. 창작 빈칸(카드 문장, 선배·조교 덧붙임 문장, 반응 형태의 실제 줄)은 채우지 않았다. 콘텐츠 남은 일(사람 확인 76줄, 선택지 3개 예외 9건, 시작 호감 256칸, 사다리 문턱 EV26)은 범위 밖이다.
- **열림:** F149~F157, 구현 PR 1~9(설계서 17절).

## 2026-11-30 — PR #67 검토: F149~F157 확인, 고침과 F158·F159

- **결정:** Founder가 설계 PR 0(#67)을 검토해 확인 대기였던 F149~F157을 확인했다. 고침 넷: F151 선배·조교 덧붙임 문장은 Claude가 기획서 쪽(PAGE 표시)·관계 원본·마스터 플랜의 사실로 쓰고 Founder가 고칠 수 있다. F152 승인 카드는 제작 DB 설계대로 시드 표 `event_card`·`option_card`(마이그레이션, 다음 시드 판, 내보내지 않는 구조 표, DB-10 분류)이고 카드 파일은 버린 안이다. F155 사건 1회는 서술·선택지 글·발화 계획만 쓰고 히로인의 본문 줄(`beat_line`)·도입·반응·결론은 그 히로인의 호출이 쓴다, 선택지 카드는 선택 앞 히로인 발화(`leadIn`)를 담는다. F157 칸 키에 단위 종류와 자리를 더한다. 새 행: F158 물려받는 맥락(사건 카드 `carryIn`, 비트 사이 넘김, 「ENFP라서」 금지는 카드 문장에만), F159 비트 안 히로인 말과 한 사건 안의 히로인 순서(`contextHash`·`scriptHash` 분리).
- **이유:** 뒤 단계가 앞 맥락을 물려받아야 한다(Founder). 시드가 하나의 정본이라는 제작 DB 원칙을 카드에도 지킨다. 플레이어 말만이 아니라 비트 본문의 히로인 말(예: 7월 b2 새얀 「잠깐, 먹기 전에 한 장만!」)도 틀이 만들어야 한다.
- **근거:** [설계서](../design/generation-frame/README.md) 3·4·5·11·13·14·17절, [마스터 플랜 F149~F159](../plans/2026-11-25-event-system-master-plan.md), 기획서 추출문 3쪽·8쪽, `db/voice/relations.json`.
- **같이 하지 않은 일:** 코드·프롬프트·시드·세이브·게임 파일, 모델 호출, 배포. 카드 문장과 반응 형태의 실제 줄은 채우지 않았다(선배·조교 두 문장만 Founder가 맡김).
- **열림:** 구현 PR 1~9(설계서 17절). 선배·조교 문장의 Founder 수정.

## 2026-11-30 — F151 두 번째 고침: 선배·조교 고려는 생성한다

- **결정:** 선배·조교 고려는 따로 둔 고정 문장이 아니라, 그 히로인의 줄을 만드는 히로인 × 사건 호출에서 함께 생성한다(Founder). 관계 종류(`peer`·`senior`·`ta`)·달·이 사건의 단계 범위는 줄 맥락 블록 3에 데이터로만 들어간다. 같은 호출이 `relationRead` 한 줄(이 사건에서 그녀가 플레이어 앞에 어떻게 서 있나)을 내고 그것을 줄로 표현한다. `relationRead`는 실행과 함께 저장되고(`agent_run.relation_read`), 협업 사이트가 그녀의 줄 옆에 보이며, 검토·읽기가 줄을 그것에 비춰 본다. 관계 표는 모두 같은 5행이고, 첫 만남 전은 「처음 보는 사이」 그대로다.
- **대체:** 바로 앞 항목(PR #67 검토)의 F151 고침, 즉 Claude 초안 두 문장, 시드 표 `relation_consideration`, `relations.spec()`의 `relationConsideration`을 없앤다. 마이그레이션 015는 `stage_meaning.relation_ko`와 5행만 더한다.
- **이유:** 선배·조교라는 것이 사건마다 그녀의 자리를 다르게 만들고, 그 판단은 그녀의 줄과 같은 맥락(`carryIn`, 관계 이름)에서 나와야 한다. 고정 문장은 사건을 가리지 않는다.
- **근거:** [설계서 4절](../design/generation-frame/README.md), [마스터 플랜 F151](../plans/2026-11-25-event-system-master-plan.md).
- **같이 하지 않은 일:** 코드·프롬프트·시드·세이브·게임 파일, 모델 호출, 배포.
