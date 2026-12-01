# 먼저 볼 것 (2026-11-25)

- [설계도(그래프)](design-book/index.html) · [설계 검토와 PR 진행 방식](process/DESIGN_REVIEW_PROCESS.md) · [설계서 양식](templates/) · [위키 입구](wiki/index.md)
- 커맨더 계획: [마스터 플랜](plans/2026-11-25-event-system-master-plan.md), [커맨더 맥락](plans/2026-11-25-commander-context.md), [용어 사전 초안](plans/2026-11-25-term-dictionary-draft.md), [정본 지도 초안](plans/2026-11-25-canon-map-draft.md), [변경 관리](plans/2026-11-25-change-management.md), [유지보수성 검토](plans/2026-11-25-maintainability-review.md), [프로토타입 규모](plans/2026-11-25-prototype-scale.md)

# 먼저 볼 것 (2026-11-24)

- [README 현재 상태](../README.md) · [용어집](GLOSSARY.md) · [결정](DECISIONS.md) · [로드맵](plans/2026-11-23-pc-vn-roadmap.md). 읽는 순서는 [AGENTS.md](../AGENTS.md) 「읽을 순서」를 따른다.
- 아래 Phase8·Phase7 절은 단계별 기록이다.

# Phase8 최신 문서

- [참고 플레이와 UX 변경 연결](../renpy/phase3-year-runtime/docs/phase8/UX_CHANGE_MAP.md)
- [공식 게임 실제 플레이 기록](../renpy/phase3-year-runtime/docs/phase8/REFERENCE_PLAYLOG.md)
- 최종 검증: renpy/phase3-year-runtime/evidence/phase8 및 phase8-independent. 자동 엔진검수와 실제 클라우드 데스크톱 조작을 구분합니다.

# Phase7 최신 문서

- [모듈 구조·승인 규칙·세이브/회상](../renpy/phase3-year-runtime/docs/phase7/ARCHITECTURE.ko.md)
- [루아 독립 슬라이스](../renpy/phase3-year-runtime/docs/phase7/LUA_SLICE.md)
- [실제 런타임 그래프](../renpy/phase3-year-runtime/docs/phase7/runtime-graph.json)
- [변경 이력](../renpy/phase3-year-runtime/docs/phase7/CHANGELOG.md)
- Native 검수는 runtime/evidence/phase7의 실제 보고서를 따릅니다. Python검수는 실기기 검수가 아닙니다.

# 현재 문서 인덱스

- [2026-11-22 기능 상태](specs/FUNCTIONAL_SPEC.md). 게임 코드 기준 커밋은 `000d25f`다.
- [요구 추적](specs/REQUIREMENTS.md)
- [코드 기준 구현 흐름](ARCHITECTURE.md#impl-flow-2026-11-22). 1–10절은 2026-10-10 설계 초안이다.
- [2026-11-22 플레이 가능 데모 목표](plans/2026-11-22-saeyan-playable-demo.md)
- [그 목표의 프롬프트 원문](plans/2026-11-22-saeyan-playable-demo-prompt.md)
- [2026-11-22 연도 세 질문 플레이 가능 계획](plans/2026-11-22-year-three-question-playable.md)
- [2026-11-25 루아 등장(새얀 사건 두 곳)](plans/2026-11-25-ref-cast-lua-guest.md) — 등장 근거, 점수표, 옛 세이브 이전(PR 8)
- [한 명 껍데기 진행](FRAME_STATUS.md)
- [껍데기 연결 지도](frame-map/메인 룸.md)
- [미연시 플레이 흐름 비교](internal/70-research-dating-sim-play-flow.md)
- [MBTI 성격 반응 기준·규칙 설계안 (승인 전)](research/mbti/README.md)
- [프로젝트 범위와 실행](../README.md)
- [모듈 서사 책임·연결·유지관리](../renpy/phase3-year-runtime/docs/phase5/MODULAR_NARRATIVE_ARCHITECTURE.ko.md)
- [설정 기반 그래프 결정](../renpy/phase3-year-runtime/docs/phase5/ADR-005-configurable-event-graphs.md)
- [전체 실행 그래프](../renpy/phase3-year-runtime/docs/phase5/runtime-graph.json)
- [상황별 UI](../renpy/phase3-year-runtime/docs/PHASE4_SITUATIONAL_UI.md)
- [Phase5 엔진 검수](../renpy/phase3-year-runtime/docs/PHASE5_NATIVE_QA.md)
- [Phase6 최신 입 모션·패키지 검수](../renpy/phase3-year-runtime/evidence/phase6/native/README.md)
- [저장·기능 한계](../renpy/phase3-year-runtime/docs/CAPABILITIES_AND_SAVES.md)
- [자산 권리·라이선스](../renpy/phase3-year-runtime/docs/LICENSES.md)
- [원고와 집필 기준](../renpy/phase3-saeyan-year/README.md)
- [과거 문서의 위치와 한계](history/README.md)
- [제작용 DB 스키마·시드·왕복 검사](../db/README.md) — 2026-11-25. 시드 형식 12(migrate 001–011). 지금 저장소 시드는 11이고, 검토자가 migrate 011을 돌리면 12가 된다. `db/seed/`에서 `year.json`과 actor JSON을 바이트까지 같게 다시 만든다. 변경 관리 명세는 [db/CHANGE_MGMT_SPEC.md](../db/CHANGE_MGMT_SPEC.md). F16 명세는 [db/F16_SCHEMA_SPEC.md](../db/F16_SCHEMA_SPEC.md). F23 함정 명세는 [db/F23_TRAP_SPEC.md](../db/F23_TRAP_SPEC.md). F20 말투 변형 명세는 [db/F20_VARIANT_SPEC.md](../db/F20_VARIANT_SPEC.md).
- [전체 구조](ARCHITECTURE.md) — 있는 아키텍처 정본. `docs/ARCHITECTURE_FLOW.md`는 아직 없다.

현재 구현은 실행 코드와 해당 버전 검증이 기준입니다. 원본 기획, 사용자 결정, 제안 및 개발 가설을 구분합니다. 문서를 변경하면 관련 계약·설정·테스트·이력을 함께 검토합니다.

개발·엔지니어링 변경이 있으면 기능명세/요구사항/아키텍처 문서도 항상 같은 PR에서 함께 갱신한다. 문장은 [AGENTS.md](../AGENTS.md)에 있다. 경로는 `docs/specs/FUNCTIONAL_SPEC.md`, `docs/specs/REQUIREMENTS.md`, `docs/ARCHITECTURE.md`이고, `docs/ARCHITECTURE_FLOW.md`가 있으면 아키텍처 문서에 포함한다. 기능명세와 요구사항은 이 색인에 있다. 흐름 전용 파일 `docs/ARCHITECTURE_FLOW.md`는 없고, 구현 흐름은 `docs/ARCHITECTURE.md`의 2026-11-22 절이다.

## 결정 정본과 알려진 어긋남

- 현재 결정: [DECISIONS.md](DECISIONS.md) (F16 이후 결정은 그 안의 색인이 [마스터 플랜 F표](plans/2026-11-25-event-system-master-plan.md)를 가리킨다), [결정 로그](decisions/DECISION_LOG.md), [DESIGN.md](DESIGN.md) 15절, [min 결정 대기열](plans/2026-10-20-min-decision-queue.md).
- `docs/history/2026-10-10-remote/docs/DECISIONS.md`는 2026-10-10 스냅샷이다. 루트 `AGENTS.md`가 이 스냅샷만 가리키던 모호함은 2026-10-20에 정본과 스냅샷을 문장으로 나눴다. 스냅샷은 삭제하지 않는다.
- 활성 내부 인덱스는 [internal/PROJECT_INDEX.md](internal/PROJECT_INDEX.md)다. 같은 이름의 history 경로 파일은 스냅샷이다.
- 핸드북 DOCX `handbook/Miyeonsi_Development_Handbook_v0.3.docx`는 재생성하지 않았다. 80 이상 미확정, 256칸 전사 필요, 히든 범위 미결이 그대로다. 차이는 [handbook/README.md](../handbook/README.md)에 적었다.
- 런타임 README의 0.5.0 절, 런타임 `PROJECT_CONTEXT.md`의 0.5.0 문단, 원고 `01_STORY_ARC.md` 5절, `02_CONTENT_BUDGET.md`, `04_REVIEW_GATE.md`의 PROD-* 행은 당시 문장이다. 2026-10-20 표식만 붙였고 본문은 고치지 않았다.
- `game/data/content.json`은 `cast.01` 새얀 `playable: false`, `cast.04` 루아 `playable: true`다. 게임 스크립트는 이 파일을 읽지 않고, 빌드 분류에서도 제외한다. 코드는 고치지 않았다.

## Phase8 검증 연결
- [검증 범위·결과·한계](../renpy/phase3-year-runtime/docs/phase8/VERIFICATION.md)
- [독립 검토 결과](../renpy/phase3-year-runtime/evidence/phase8-independent/INDEPENDENT_REVIEW.ko.md)

## 2026-11-23 · Current PC prototype workflow

- [Current PR10–15 roadmap](plans/2026-11-23-pc-vn-roadmap.md) — **PC first, Ren'Py maintained, Steam goal**; PR10/11/12 were merged into `main` on 2026-11-23 (`ddde144`); #13–#15 are planned.
- [PR12 local verification/handoff](handoff/2026-11-23-pr12-local-handoff.md) — fetch the stacked branch, run checks, launch Ren'Py, collect evidence.
- [Prototype sessions handoff](handoff/2026-11-28-prototype-sessions.md) — 2026-11-28: session notes (no-lose beats, collab tool), prototype finish, generation pipeline, review gate and its post-merge steps, the final recorded walk, and the open decisions and to-dos. Decisions F16 onward are indexed in [DECISIONS.md](DECISIONS.md) and live in the master plan F table.
- [PR12 visual implementation reference](design/PR12_UI_SPEC.md) — code-grounded styles and screen scope, not native screenshots.
- [Monthly event system design](design/event-system/README.md) — 2026-11-25 F16 edition: one dialogue branch per event, event conclusions open what comes next (ladders, presence, dropout, endings); prototype scope and counts. **Unconfirmed; no runtime change.**
- [Scene fill (production step 2)](design/scene-fill/README.md) — 2026-11-26: four prototype events, 30 scenes and the background registry. Scene background selection now lives in `art.json`; scene audio lives in `audio.json`. Draft content.
- [Quick endings (early-close exception route)](design/quick-ending/quick-endings.json) — 2026-11-27: when every route heroine has left, a remaining heroine at 80+ gets a short ending (`ending.kind = quick`, `rules.quickEnding`); draft lines by Claude (prototype exception route), seeded by `python3 -m db.tools.eventsys seed-quick-endings`. Wiki [짧은 결말](wiki/rules/quick-ending.md), design-book part `design-book/parts/prototype-finish.md`.
- [UI cleanup](design/ui-cleanup/README.md) — 2026-11-27: every player screen in the scene-fill design (one token set in `screens.rpy`), developer text removed or behind `config.developer`; before/after screenshots. Design-book part `design-book/parts/ui-cleanup.md`.
- [장별 협업 사이트 v2](design/collab-tool/README.md) — 2026-11-26: 표시용 `collab.site.v2`, Supabase 변경함, 개발자 `collab pull`, 공개 번들 `guard`. v1의 Pyodide·GitHub 저장 함수·`collab-inbox.yml`·웹 게임 배포는 제거. 로컬 사이트 생성만 확인, Supabase·Vercel 실연결은 미검증. [ADR-0004](adr/0004-supabase-collab-change-store.md) · [변경함 위키](wiki/data/collab-change-store.md) · [설계도 장](design-book/parts/collab-tool.md).
- [Heroine voice rules](design/voice/README.md) — voice profile schema, Korean ending/speech-level checker, `ingest.py` contract; per-MBTI [type voice doc template](design/voice/types/TEMPLATE.md) (F14: voice comes only from MBTI type docs), [player style draft](design/voice/player.md). Production step 3 (2026-11-26): checker `db/tools/voice/`, profiles `db/voice/profiles/`, type voice drafts [ENFP](design/voice/types/ENFP.voice.md) · [INFP](design/voice/types/INFP.voice.md) · [ISTP](design/voice/types/ISTP.voice.md), [scene-fill draft check report](design/voice/reports/scene-fill-draft.md).
- [Generation pipeline](design-book/parts/generation-pipeline.md) — 2026-11-27: heroine reaction lines and event scene drafts by our scripts + the HQ Grok route (`agentq generate`, `scene-gen`), checked, queued, approved into the seed through `lines/agent-approved.jsonl` and `seed-scenes` (DB-03) under crash-safe jobs (DB-06); [automated review of the 350 lines](design/voice/reports/line-review.md).
- [Shared model context and scalable generation frame](design/generation-frame/README.md) — 2026-11-30 design PR 0 (no code): F134 relationship table, carried-in context (F158), event card → speech plan → option card → lines (F135), one heroine × whole event per call in slot order with heroine body lines (F159), emotion-shift variants, stage beats unblocked, one variant key from generation to runtime, gates on the same context hash, approved cards in seed tables `event_card`/`option_card` (not exported), DB-09/DB-10 closure, implementation PRs 1–9. F149–F157 confirmed by the Founder on 2026-11-30 with amendments. Design-book part `design-book/parts/model-context.md`; wiki [관계 표](wiki/rules/relationship-table.md) · [카드](wiki/data/context-card.md) · [변형 키](wiki/terms/variant-key.md).
- [Word-choice rule](design/model-context/word-choice.md) and [emotion switch review](design/generation-frame/emotion-switch.md) — 2026-12-01 F177 (one pinned word-choice source read by the six generation-frame prompts; E6 rewritten to point at it; model noun proposals for 7월 and 모아 in [design/scene-fill/noun-proposals](design/scene-fill/noun-proposals/README.md), not applied) and F178 (seed `emotion.enabled`, migration 020: only 서운함 and 설렘 on; what re-enabling needs). Design-book part `design-book/parts/frame-wording.md`.
- [Runtime/save contract design](design/runtime-save-contract/README.md) — 2026-11-25, Founder approved RC1–RC23 and implemented (PR 6): saves survive text/name/art patches, structure changes migrate, event flow, speech levels, content format 5 reader. Design book: [#runtime](design-book/index.html#runtime).
- [Local script](../renpy/phase3-year-runtime/scripts/local_verify.sh) — safe source checks/Python regression, optional native lint/launch.

The 2026-10-10 development plan and earlier phase logs are **historical/strategic**, not current completed PR acceptance.
