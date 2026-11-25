# Internal Project Index

Status: canonical
Scope: markdown files under `docs/internal/**`
Last reviewed: 2026-11-24

| file | domain | type | status | audience | owner | depends_on | supersedes | notes |
|---|---|---|---|---|---|---|---|---|
| `docs/internal/README.md` | governance | reference | supporting | internal | governance | `DOC_GOVERNANCE.md`, `PROJECT_INDEX.md` | — | 내부 트리 진입 |
| `docs/internal/DOC_GOVERNANCE.md` | governance | reference | canonical | internal | governance | — | — | 분류·이름·아카이브 규칙 |
| `docs/internal/PROJECT_INDEX.md` | governance | index | canonical | internal | governance | `DOC_GOVERNANCE.md` | — | 파일 목록 |
| `docs/GLOSSARY.md` | governance | reference | current | internal | governance | `docs/DECISIONS.md` | — | 2026-11-24 용어집. 이름의 뜻만 적고 이름을 바꾸지 않음 |
| `docs/internal/10-design-proposal-index.md` | design | index | supporting | internal | design | `docs/sources/공동기획자_창작게임_기획서_두근두근새내기.pdf` | — | 첫 기획서 페이지 인덱스. 원본을 대체하지 않음 |
| `docs/plans/2026-10-20-min-decision-queue.md` | design | plan | supporting | internal | design | `docs/DECISIONS.md` | — | 2026-10-20 min 승인 대기열. 결정 정본은 DECISIONS.md |
| `docs/plans/2026-11-22-year-three-question-playable.md` | flow | plan | supporting | internal | design | `docs/DECISIONS.md`, `docs/plans/2026-11-22-saeyan-playable-demo.md`, `year.json`, `p2_core.py` | — | Year playlist, no shell placeholders, three chained Saeyan questions, path-dependent scores, play to ending |
| `docs/plans/2026-11-25-ref-cast-lua-guest.md` | flow | plan | supporting | internal | design | `docs/DECISIONS.md`, `db/seed/`, `p2_core.py`, `game/data/save_migrations.json` | — | Lua (cast.04) guest appearance in two Saeyan events (PR 8), score table, save migration, reference sources outside git |
| `docs/internal/70-research-dating-sim-play-flow.md` | research | reference | supporting | internal | design | `docs/DECISIONS.md`, `docs/plans/2026-11-20-shell-frame.md`, Our Life play log | — | 2026-11-21 comparison of released play loops. Records that the shell stops before October and the ending, and that the next step is Saeyan's full path, not a second heroine. Does not change locked rules |
| `docs/design/runtime-save-contract/README.md` | architecture | design | supporting | internal | design | `p2_core.py`, `docs/plans/2026-11-25-change-management.md`, `.agents/skills/game-save-migration/SKILL.md` | — | 2026-11-25 runtime/save contract design, sections 1-19 (fingerprints, migration, old-save tests, guarded effects, name tokens, event flow, speakers/faces, speech levels, content format 5). Founder approved RC1-RC23; implemented on claude/runtime-contract-ee66ec (PR 6) |
