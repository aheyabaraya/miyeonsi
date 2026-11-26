# F16/F17 content tables + ingest F15/F16 amendments — implementation specification (skeleton)

Status: REVIEWED (2026-11-25). Skeleton by the db-schema session; details filled by Codex (Sol, `gpt-6-sol`, medium,
`.work/miyeonsi-command-chat/db-f16/codex-ws`); reviewed by the db-schema session (§9 lists review decisions, which win
over earlier sections). §7–§8 were added after the Codex round and are filled in the same style by the next round.
Grok 4.6 (xhigh) implements; the db-schema session runs and reviews.

Read first: this file, F16_SCHEMA_DESIGN.md, db-shapes.md (path above, read-only), INGEST_SPEC.md §12–13,
CHANGE_MGMT_SPEC.md (§0 K1, §2 migration contract, §12 review notes), db/schema.sql, db/agent_schema.sql,
db/tools/yeardb/*, db/tools/migrate.py, db/migrations/*, db/tools/agentq/*, db/tests/*,
`/Users/yuminseog/loom_hq/miyeonsi/docs/plans/2026-11-25-event-system-master-plan.md` (F15–F17),
`/Users/yuminseog/loom_hq/miyeonsi/docs/plans/2026-11-25-commander-context.md`.

## 0 Rules

- K1 still holds after every migration: `yeardb.py check` reproduces year.json and the three actor JSON files
  byte-for-byte. New tables start empty or hold global rule rows that are not exported.
- R4: no score, outcome, dropout, cut or contender result is ever stored in the seed; they are computed by the
  exporter/runtime from rule rows.
- No new condition kinds (db-shapes §0). Conditions use the existing tree.
- New relationship flags must not change year.json until runtime-contract is ready (see §4).
- Migration tests start from the frozen v1 fixture `db/tests/fixtures/seed_v1/` and run the whole chain.
- Do not fix the 9 three-option exceptions; do not edit `docs/DECISIONS.md`; no runtime (`renpy/**`) changes.

## 1 Migration chain (after 004, seed format 5)

| No. | From→To | Content |
|---|---|---|
| 005 | 5→6 | `event_line.emotion_tag` (INGEST §12 E-6; no provenance `branch_key`, §13) |
| 006 | 6→7 | M1: `template_beat`; every legacy event gets beat `<event_id>.b0` (order_key 0); `choice` PK becomes (`event_id`,`beat_id`); `choice_option` gains `beat_id` |
| 007 | 7→8 | `choice_option.flow` (legacy → `end_event`), `appeal` (moved from `choice_option_appeal`, which is dropped), `favors_slot`, `soothe_for_emotion`; `emotion` (7 rows, §3 — created here because `soothe_for_emotion` references it); `beat_option_authored`; `beat_option_memory`; `choice.choice_family` adds `memory` |
| 008 | 8→9 | rule and progression tables: `rule_event_outcome` (1 row: 5, −5), `rule_dropout` (1 row: 2, 20, 0), `relationship_checkpoint` (empty; J3 values recorded in §3 for when the May/July events exist), `event_outcome_line`, `event_memory_flag`, `event.open_condition_id`, `event_open_alt`, `ladder_template` (empty; rows after Founder confirms EV26 thresholds), `ladder_rung` (empty), `event_presence_rule`, `event_slot_candidate`, `emotion_line`, `memory_line`; `ending.kind` adds `bad_early` |
| 009 | 9→10 | `relationship_flag.runtime_ready` (existing rows 1) and static progression flags with 0: `met`, `present`, `dropped`, `trend.down1`, `reached20`, `cut`, `contender`, `emo.<id>` ×7 |

Use the following SQLite DDL contract. All new IDs are stable TEXT; all booleans are INTEGER with `CHECK (... IN (0,1))`. Every FK uses the existing spelling and is checked with `PRAGMA foreign_key_check` after a deferred-FK build. A nullable metadata value means unknown, not a fabricated legacy setting. `order_key` is a signed INTEGER, nonnegative and divisible by 100 for authored rows; the sole migrated `b0` row is exempt at 0. Insertion between rungs requires renumbering in a later reviewed migration, not an unvalidated fractional key.

| Migration | Table or altered table | Ordered columns and constraints (in addition to existing columns/constraints) |
|---|---|---|
| 005 | `event_line` | Insert `emotion_tag TEXT NULL CHECK(emotion_tag IN ('sulk','jealousy','hurt','disappointment','wariness','flutter','moved'))` immediately after `text`; seed every old row with JSON null. |
| 006 | `template_beat` | `beat_id TEXT PRIMARY KEY`, `event_id TEXT NOT NULL REFERENCES event(event_id) ON DELETE CASCADE`, `order_key INTEGER NOT NULL CHECK(order_key>=0 AND order_key%100=0)`, `location_id TEXT REFERENCES location(location_id)`, `season TEXT`, `weather TEXT`, `time_of_day TEXT`, `situation_tag_id TEXT`; `UNIQUE(event_id,order_key)`, `UNIQUE(event_id,beat_id)`. The situation tag has no FK until its owner supplies a registry. |
| 006 | `choice` | Rebuild in order `event_id TEXT NOT NULL REFERENCES event(event_id) ON DELETE CASCADE`, `beat_id TEXT NOT NULL`, then the existing `choice_id`, `prompt`, `choice_family`; `PRIMARY KEY(event_id,beat_id)`, `UNIQUE(choice_id)`, `FOREIGN KEY(event_id,beat_id) REFERENCES template_beat(event_id,beat_id)`. Preserve the old `choice_family` CHECK until 007. |
| 006 | `choice_option` | Insert `beat_id TEXT NOT NULL` after `event_id`. Replace event-only choice FK with `FOREIGN KEY(event_id,beat_id) REFERENCES choice(event_id,beat_id) ON DELETE CASCADE`; retain `option_id` PK and `(option_id,event_id)` UNIQUE; replace `(event_id,display_order)` UNIQUE with `(event_id,beat_id,display_order)` UNIQUE. Other columns stay in their prior order. |
| 007 | `choice` | Extend `choice_family` CHECK to `('personality','authored','memory')`. |
| 007 | `choice_option` | Insert `appeal TEXT REFERENCES personality_pole(pole)`, `favors_slot TEXT`, `soothe_for_emotion TEXT REFERENCES emotion(emotion_id)` and `flow TEXT NOT NULL DEFAULT 'end_event' CHECK(flow IN ('next_beat','end_event','next_if_positive'))` after `display_order`, before `text`. `favors_slot` is an authored slot label, with no cast FK. Keep the 007 emotion FK deferred until 008 creates the table, or add it in the 008 schema rebuild; no 007 seed row uses soothe. |
| 007 | `beat_option_authored` | `option_id TEXT NOT NULL REFERENCES choice_option(option_id) ON DELETE CASCADE`, `slot TEXT NOT NULL CHECK(length(trim(slot))>0)`, `amount INTEGER NOT NULL CHECK(amount IN (-5,0,5))`, `PRIMARY KEY(option_id,slot)`. |
| 007 | `beat_option_memory` | `option_id TEXT NOT NULL REFERENCES choice_option(option_id) ON DELETE CASCADE`, `relationship_flag_id TEXT NOT NULL REFERENCES relationship_flag(flag_id)`, `mode TEXT NOT NULL CHECK(mode IN ('write','read'))`, `PRIMARY KEY(option_id,relationship_flag_id,mode)`. Only `mem.*` flags are valid here (export check). |
| 008 | `rule_event_outcome` | `id INTEGER PRIMARY KEY CHECK(id=1)`, `good_min_sum INTEGER NOT NULL`, `bad_max_sum INTEGER NOT NULL`, `CHECK(bad_max_sum<good_min_sum)`. |
| 008 | `rule_dropout` | `id INTEGER PRIMARY KEY CHECK(id=1)`, `consecutive_bad INTEGER NOT NULL CHECK(consecutive_bad>=1)`, `floor_after_reached INTEGER NOT NULL CHECK(floor_after_reached BETWEEN 0 AND 100)`, `reversible INTEGER NOT NULL CHECK(reversible IN (0,1))`. |
| 007 | `emotion` | `emotion_id TEXT PRIMARY KEY`, `read_shift TEXT NOT NULL CHECK(read_shift IN ('capPositive','neutralToNegative','negativeToNeutral','none'))`, `lifetime TEXT NOT NULL CHECK(lifetime IN ('event','next_choice'))`. A shift maps a rule score by one step only: `capPositive` 5→0, `neutralToNegative` 0→-5, `negativeToNeutral` -5→0; all other scores remain unchanged. This table never overrides the rule adapter's final delta. |
| 008 | `relationship_checkpoint` | `event_id TEXT PRIMARY KEY REFERENCES event(event_id) ON DELETE CASCADE`, `keep_min INTEGER CHECK(keep_min BETWEEN 0 AND 100)`, `contender_min INTEGER CHECK(contender_min BETWEEN 0 AND 100)`, `CHECK(keep_min IS NOT NULL OR contender_min IS NOT NULL)`, `CHECK(keep_min IS NULL OR contender_min IS NULL OR keep_min<contender_min)`. |
| 008 | `event_outcome_line` | `event_id TEXT NOT NULL REFERENCES event(event_id) ON DELETE CASCADE`, `cast_id TEXT NOT NULL REFERENCES cast(cast_id)`, `outcome TEXT NOT NULL CHECK(outcome IN ('good','same','bad'))`, `line_id TEXT NOT NULL UNIQUE REFERENCES event_line(line_id)`, `PRIMARY KEY(event_id,cast_id,outcome)`. Export validates the line belongs to that event. |
| 008 | `event_memory_flag` | `event_id TEXT NOT NULL REFERENCES event(event_id) ON DELETE CASCADE`, `relationship_flag_id TEXT NOT NULL REFERENCES relationship_flag(flag_id)`, `PRIMARY KEY(event_id,relationship_flag_id)`. Export validates `mem.*` and event writes ≤3. |
| 008 | `event` | Insert `open_condition_id INTEGER UNIQUE REFERENCES condition(condition_id)` immediately after `requires_selected_route_id`. Existing NULL rows export unchanged. |
| 008 | `event_open_alt` | `event_id TEXT NOT NULL REFERENCES event(event_id) ON DELETE CASCADE`, `seq INTEGER NOT NULL CHECK(seq>=0)`, `condition_id INTEGER NOT NULL UNIQUE REFERENCES condition(condition_id)`, `PRIMARY KEY(event_id,seq)`. Export ORs the main and alternative roots, then ANDs the result with legacy availability conditions; do not emit it for the phase-1 rows. |
| 008 | `ladder_template` | `ladder_template_id TEXT NOT NULL`, `rung INTEGER NOT NULL CHECK(rung BETWEEN 0 AND 4)`, `order_key INTEGER NOT NULL CHECK(order_key>=0 AND order_key%100=0)`, `min_affection INTEGER NOT NULL CHECK(min_affection IN (0,20,40,60,80))`, `beat_count INTEGER NOT NULL CHECK(beat_count BETWEEN 1 AND 3)`, `kind TEXT NOT NULL CHECK(kind IN ('meet','stage','special'))`, `PRIMARY KEY(ladder_template_id,rung)`, `UNIQUE(ladder_template_id,order_key)`. |
| 008 | `ladder_rung` | `cast_id TEXT NOT NULL REFERENCES cast(cast_id)`, `rung INTEGER NOT NULL`, `event_id TEXT NOT NULL UNIQUE REFERENCES event(event_id)`, `ladder_template_id TEXT NOT NULL`, `PRIMARY KEY(cast_id,rung)`, `FOREIGN KEY(ladder_template_id,rung) REFERENCES ladder_template(ladder_template_id,rung)`. Export validates the event is an activity and resolves prior rung only if populated. |
| 008 | `event_presence_rule` | `event_id TEXT PRIMARY KEY REFERENCES event(event_id) ON DELETE CASCADE`, `max_present INTEGER NOT NULL DEFAULT 5 CHECK(max_present BETWEEN 1 AND 5)`, `rank_by TEXT NOT NULL CHECK(rank_by IN ('ladder_done','affection','fixed'))`. |
| 008 | `event_slot_candidate` | `event_id TEXT NOT NULL REFERENCES event(event_id) ON DELETE CASCADE`, `slot TEXT NOT NULL CHECK(length(trim(slot))>0)`, `priority INTEGER NOT NULL CHECK(priority>=0)`, `cast_id TEXT NOT NULL REFERENCES cast(cast_id)`, `condition_id INTEGER UNIQUE REFERENCES condition(condition_id)`, `PRIMARY KEY(event_id,slot,priority)`, `UNIQUE(event_id,slot,cast_id)`. |
| 008 | `emotion_line` | `cast_id TEXT NOT NULL REFERENCES cast(cast_id)`, `emotion_id TEXT NOT NULL REFERENCES emotion(emotion_id)`, `line_id TEXT NOT NULL UNIQUE REFERENCES event_line(line_id)`, `PRIMARY KEY(cast_id,emotion_id)`. |
| 008 | `memory_line` | `cast_id TEXT NOT NULL REFERENCES cast(cast_id)`, `relationship_flag_id TEXT NOT NULL REFERENCES relationship_flag(flag_id)`, `line_id TEXT NOT NULL UNIQUE REFERENCES event_line(line_id)`, `PRIMARY KEY(cast_id,relationship_flag_id)`. |
| 008 | `ending` | Extend `kind` CHECK with `bad_early`; change common-only CHECK to `CHECK((route_id IS NULL)=(kind='early_close'))` and keep route/cast nullity parity. A `bad_early` ending belongs to a route/cast. |
| 009 | `relationship_flag` | Add `runtime_ready INTEGER NOT NULL DEFAULT 1 CHECK(runtime_ready IN (0,1))` after `sort_order`. Existing rows are 1; listed new flags are 0. |

006 algorithm: (1) deep-copy all rows; create one `template_beat` with `beat_id=event_id||'.b0'`, `order_key=0`, nullable metadata for **each legacy event**, including events without a choice. (2) Rebuild `choice`, adding that beat ID where a choice exists. (3) Rebuild `choice_option`, adding the same beat ID; preserve every other JSON key and value. (4) `choice_option_appeal`, `event_line`, `effect`, and `condition` reference `option_id`, not `choice(event_id)`, and require no key rewrite; replace their table DDL only if SQLite's table rename updates an FK target. Inspect `PRAGMA foreign_key_list` for every table and fail if an FK still targets the retired event-only choice key. (5) Insert `beat_id` in seed JSONL immediately after `event_id`, write `template_beat.jsonl`, then update seed_meta 6→7. Keep each file sorted by its declared PK, not by source line order. 007 copies `choice_option_appeal.pole` into `choice_option.appeal` (including NULL), drops the appeal table, inserts the four new option keys in schema order, sets every legacy flow to `end_event`, and creates empty beat-option files. 008 and 009 insert the exact rule/flag rows below and empty JSONL files for other new tables. Each step stages and validates the whole seed under the CHANGE_MGMT transaction/rollback contract. `yeardb.db_to_year` must select choices by `(event_id,beat_id)` and options by that pair; phase-1 export takes only the single `b0` choice and retains its existing `choice` object key order, option order, and legacy `nextContract` from `extra_json`. If an event has a second beat while K1 is active, fail export rather than drop it silently. `appeal`, `flow`, tag and other new typed fields must not leak into phase-1 JSON. `CONTENT_TABLES` includes new tables in FK-safe order and removes `choice_option_appeal` at 007; the exporter ignores rule-only rows. Run the four-file byte comparison after **each** migration.

Exact seeded 008 JSONL examples (keys in schema order): `{"id":1,"good_min_sum":5,"bad_max_sum":-5}` and `{"id":1,"consecutive_bad":2,"floor_after_reached":20,"reversible":0}`. The seven `emotion` rows are `("sulk","capPositive","event")`, `("jealousy","neutralToNegative","event")`, `("hurt","capPositive","next_choice")`, `("disappointment","capPositive","event")`, `("wariness","none","event")`, `("flutter","negativeToNeutral","event")`, `("moved","negativeToNeutral","event")`, in `emotion_id` PK order on disk. Seed `ladder_template` rows under ID `prototype`: `(rung,order_key,min_affection,beat_count,kind)` = `(0,0,0,1,meet)`, `(1,100,20,1,stage)`, `(2,200,40,1,stage)`, `(3,300,60,1,stage)`, `(4,400,80,1,special)`. `beat_count=1` is a structural placeholder within the db-shapes 1–3 range; event-system must decide authored counts before ladder data is added (NOTES). The 009 flag rows use sort_order 48–61 in this order: `met`, `present`, `dropped`, `trend.down1`, `reached20`, `cut`, `contender`, `emo.sulk`, `emo.jealousy`, `emo.hurt`, `emo.disappointment`, `emo.wariness`, `emo.flutter`, `emo.moved`; each has `runtime_ready=0`. `relationship_flag` old rows keep sort_order 0–47 and get 1. Future `concl.*` and `mem.*` IDs allocate successive sort_order values deterministically after current maximum, sorted by flag ID, but never enter phase-1 export until runtime-ready. Seed JSONL rows serialize schema column order, sort by declared PK, and use `json.dumps(ensure_ascii=False,separators=(',',':'))+'\n'` per row; empty new tables have an empty file. The migration runner advances `seed_meta.seed_format_version` at the end of each validated step and never changes `catalog_meta.schema_version`.

## 2 Ingest (INGEST §12 kept parts + §13)

Implement in the same change: `emotionTag` / `tag_status` / `review edit-tag`, `outputSchemaVersion=2`, `agent.db`
`user_version` 1→2 upgrade (no `branch_key`), packet option `flow` (three values), `candidate.flow`, and packet
`beatID` = the real `template_beat.beat_id` (legacy `<event_id>.b0`) instead of `eventID + '.choice'`.
Keep §12 E-1, E-2, E-4, E-5, E-6 and the tag/version/upgrade portions of E-7. Keep the filled paragraphs headed **Exact schema, order, and migration** after deleting every `branch_key` addition; **Exact CLI and output changes** after replacing BRANCH with FLOW; and **Concrete synthetic tests** groups 1, 2, 3 and 5 after removing branch assertions. Keep the queue-version and revert review additions without branch backfill. Delete the entire **Packet branch declaration and validation** paragraph group, E-3, all group-4 branch tests, P010–P012, R011, and `content_provenance.branch_key`. The approval slot and provenance stay four-coordinate. In the candidate column order place `flow TEXT NOT NULL CHECK(flow IN ('next_beat','end_event','next_if_positive'))` immediately after `cast_id`, then `reaction_class` through `other_heroine_json`, then `emotion_tag`, `tag_status`, `line_draft` onward; do not add a branch column. The unique candidate key and approved-slot index remain `(event_id,beat_id,option_id,cast_id)` (the per-run UNIQUE remains `(run_id,beat_id,option_id,cast_id)`). Packet option fields retain §4 order and insert `flow` immediately after `displayOrder`; `packetSchemaVersion=1` and bundle `outputSchemaVersion=2`. Populate `flow` from `choice_option.flow`; reject an option without one, and compare packet flow to the content row at ingest preflight. A legacy synthetic packet receives `end_event`. The agent output has no flow field. `review list` header is exactly `ID\tSTATUS\tEVENT\tBEAT\tOPTION\tCAST\tFLOW\tVOICE\tSCORE\tAGENT\tRULE\tTRAP\tTAG\tTAG_STATUS\n`; `review show` inserts `Flow: <flow>` immediately after the four-coordinate `Slot:` line. `edit-tag` retains `EDITED_TAG <ID> tag=<new-or-none> status=<ok|conflict|no_rule>\n`; errors R008–R010 retain their §12 text. Queue v1→2 makes `<name>.v1.bak`, checks `emotion_json='[]'`, rebuilds with `emotion_tag=NULL`, derives tag_status from `rule_delta`, and preserves run/log rows and approved rule scores; v2 creation sets `PRAGMA user_version=2`. Refuse nonempty legacy emotion arrays with I007 and leave the original bytes intact. `review revert` restores prior tag and line in the four-coordinate slot.

The exact v2 prompt template body (UTF-8, LF, including final LF; template file remains the §1-listed `db/prompts/heroine_reaction.v1.md`) is:

```text
# Heroine reaction draft

Read the supplied packet and persona sections. Return exactly one JSON object with outputSchemaVersion 2 and exactly three reactions in packet option order. Each reaction has exactly optionID, reactionClass, affectionDelta, line, otherHeroines, emotionTag, rationale. emotionTag is null or one of sulk, jealousy, hurt, disappointment, wariness, flutter, moved. Cite persona section IDs in rationale. Write no prose outside JSON. Do not invent facts. The packet flow is authored structure; write each reaction to fit it and do not output flow. The rule table, including any predefined trap swap, determines the final affection delta; your proposed affectionDelta cannot approve or change it.
```

This is a new template-byte contract; its SHA-256 is computed from these exact bytes in the existing bundle algorithm. A prompt file adds the packet/persona material using the existing §4 assembly order, so its full bytes are input-dependent. A real receipt's `requested_model`/`model` and `reported_model_ids` can differ (`grok-4.6` versus `grok-4.6-build`); copy the receipt values to `agent_run` and preserve `exact_model_match=false` rather than claiming an exact identity or task acceptance. The receipt's `task_acceptance=false` is not a format or score verdict.

## 3 Rule rows (seeded by 008)

- `rule_event_outcome`: good_min_sum 5, bad_max_sum −5 (J2). Absent heroine → same.
- `rule_dropout`: consecutive_bad 2, floor_after_reached 20, reversible 0 (J2).
- `emotion` (seeded by 007; 04 §1.2 + J3; column `read_shift`): sulk capPositive event; jealousy neutralToNegative event; hurt capPositive next_choice;
  disappointment capPositive event; wariness none event; flutter negativeToNeutral event; moved negativeToNeutral event.
- `ladder_template`: NOT seeded now (§9, §10). When the Founder confirms EV26, seed rung 0 meet min 0 beat_count 0, 1 stage 20 → 2,
  2 stage 40 → 2, 3 stage 60 → 2, 4 special 80 → 0 (event-system e0ea4a6); `beat_count` CHECK 0–3.
- `relationship_checkpoint` values for later rows: May common event (keep 20, contender NULL), July (keep 40,
  contender 60). Rows are added with those events (event-system data step), not invented here.

## 4 Flags and export

- `relationship_flag.runtime_ready` 0 rows are excluded from year.json `relationshipFlags` and from export validation of
  live effects; any effect/condition in exported content that names a not-ready flag fails export (`ERROR F160`).
- Per-event conclusion flags `concl.<event>.good|bad` and memory flags `mem.*` are generated at export from
  `event_outcome_line` / `event_memory_flag` when present, also not-ready until runtime-contract.
- Export checks (fail): any effect writing `dropped=false` or `cut=false`; a beat with ≠ 3 options outside the pending
  exception list; memory reads > 2 per beat or memory writes > 3 per event; `next_if_positive` on a beat without a single
  focused heroine. The exporter runs the views below in code order and then lexicographic ID order, before writing any output; the first violation raises `ERROR <code>: <message>\n` on stderr, exit 1. Keep the existing nine exception event IDs in `pending_rule_exceptions.json` and require exact equality for their old affection-choice violations. F161 applies only to newly authored beats; a legacy `b0` without an affection effect may keep its two-option shape under K1, as noted in NOTES.

```sql
CREATE VIEW v_f160_not_ready_ref AS
  SELECT 'effect' AS source, CAST(effect_id AS TEXT) AS row_id, relationship_flag_id AS flag_id
    FROM effect JOIN relationship_flag ON relationship_flag.flag_id=effect.relationship_flag_id
   WHERE relationship_flag.runtime_ready=0
  UNION ALL
  SELECT 'condition', CAST(condition_id AS TEXT), relationship_flag_id
    FROM condition JOIN relationship_flag ON relationship_flag.flag_id=condition.relationship_flag_id
   WHERE relationship_flag.runtime_ready=0;
CREATE VIEW v_f161_beat_option_count AS
  SELECT b.event_id,b.beat_id,COUNT(o.option_id) AS n
    FROM template_beat b LEFT JOIN choice_option o ON o.event_id=b.event_id AND o.beat_id=b.beat_id
   WHERE EXISTS(SELECT 1 FROM choice c WHERE c.event_id=b.event_id AND c.beat_id=b.beat_id)
   GROUP BY b.event_id,b.beat_id HAVING COUNT(o.option_id)<>3;
CREATE VIEW v_f162_memory_reads AS
  SELECT o.event_id,o.beat_id,COUNT(DISTINCT m.relationship_flag_id) AS n
    FROM choice_option o JOIN beat_option_memory m ON m.option_id=o.option_id AND m.mode='read'
   GROUP BY o.event_id,o.beat_id HAVING COUNT(DISTINCT m.relationship_flag_id)>2;
CREATE VIEW v_f163_memory_writes AS
  SELECT o.event_id,COUNT(DISTINCT m.relationship_flag_id) AS n
    FROM choice_option o JOIN beat_option_memory m ON m.option_id=o.option_id AND m.mode='write'
   GROUP BY o.event_id HAVING COUNT(DISTINCT m.relationship_flag_id)>3;
CREATE VIEW v_f164_positive_without_focus AS
  SELECT o.event_id,o.beat_id,o.option_id
    FROM choice_option o
   WHERE o.flow='next_if_positive'
     AND (SELECT COUNT(DISTINCT c.cast_id) FROM event_slot_candidate c
           WHERE c.event_id=o.event_id AND c.slot='@focus')<>1;
CREATE VIEW v_f165_irreversible_flag_write AS
  SELECT effect_id,relationship_flag_id FROM effect
   WHERE kind='flag' AND scope='relationship' AND value=0
     AND relationship_flag_id IN ('dropped','cut');
```

Messages: `F160: not-ready relationship flag referenced by <source> <row_id>: <flag_id>`; `F161: beat <beat_id> has <n> options (expected 3)`; `F162: beat <beat_id> reads <n> memories (maximum 2)`; `F163: event <event_id> writes <n> memories (maximum 3)`; `F164: next_if_positive requires one @focus cast: <event_id>/<beat_id>/<option_id>`; `F165: irreversible flag cannot be cleared: effect <effect_id> <relationship_flag_id>`. A missing focus candidate is an error for a new event. The old export path with no `event_presence_rule` and only `b0/end_event` never runs F164. Generated conclusion/memory flags are **not added to phase-1 `relationshipFlags`** while runtime_ready is 0; any generated effect that would reference one is likewise withheld until runtime-contract. `SELECT flag_id FROM relationship_flag WHERE runtime_ready=1 ORDER BY sort_order` replaces the current all-flags query. Export validation of `effect` and `condition` must check F160 before assembling year.json, while global rule tables and unreferenced not-ready flags remain ignored.

## 5 Tests (minimum)

1. Chain v1 → 10 from the frozen fixture: K1 byte identity after every step, NOOP rerun, `--check`.
2. 006: every legacy choice moves to `<event>.b0`; option/choice/condition FK integrity; export unchanged.
3. 007: legacy flow `end_event`; `choice_option_appeal` rows (synthetic) move to `appeal`.
4. 008 rule rows exact; CHECK rejects: min_affection 50, max_present 6, keep_min ≥ contender_min, lifetime unknown.
5. 009: not-ready flags absent from export; an effect naming one fails F160.
6. Export checks of §4 on crafted fixtures.
7. Ingest: §12 kept tests (tag enum, tag × rule score, edit-tag, queue upgrade) and §13 flow display; packet beatID b0.
Use `db/tests/test_f16_migrations.py`, `db/tests/test_f16_export.py`, and the existing `db/tests/test_agentq_*.py`; all files listed in §1 are the only production edits. Build fixtures in a temporary directory, never under the real seed/runtime roots. The frozen `seed_v1` fixture starts with no `seed_meta`; assert 1→10 prints `MIGRATED 1 -> 10 steps=001,002,003,004,005,006,007,008,009\n`, repeat prints `NOOP seed_format_version=10\n`, and `--check` prints `OK migration: seed_format_version=10 pending=0\n`. At each step compare SHA-256 and exact bytes for `year.json`, `saeyan_actor.json`, `lua_actor.json`, `actors.json` against the frozen reference. Inject a failure after staging 006 option rows and require `ERROR M003: migration rolled back: <cause>`, all old seed bytes unchanged. Source counts measured in this checkout: 51 events, 40 choices, 101 options, 1,010 event lines, 48 relationship flags, four endings, 149 effects; no `choice_option_appeal.jsonl` exists, so 007's production appeal copy is zero rows. 005 adds 1,010 null tags; 006 adds 51 `b0` beats and 101 option beat IDs; 007 adds 101 `end_event` flows. `test_f16_migrations.py` adds a synthetic appeal file row `{"option_id":"ev.synthetic.choice.a","pole":"E"}` to its fixture and asserts 007 moves `E` to `choice_option.appeal`, removes the appeal file, and preserves the option PK. Test SQL `PRAGMA foreign_key_check` returns zero rows; inspect `condition.option_id`, `effect.option_id`, `event_line(option_id,event_id)`, and `choice_option(event_id,beat_id)` references. Insert `min_affection=50`, `max_present=6`, checkpoint `(40,40)`, and `emotion.lifetime='forever'` separately; each raises `sqlite3.IntegrityError`. Assert exact 008 singleton values, seven emotion rows, five prototype rungs, empty checkpoint/rung/line tables; assert 009's old 48 flags are ready and 14 new static flags are not ready (7 `emo.*` plus 7 others: `met`, `present`, `dropped`, `trend.down1`, `reached20`, `cut`, `contender`).

`test_f16_export.py` inserts a synthetic event `ev.synthetic` with one beat `ev.synthetic.b0`, options `ev.synthetic.choice.a/b/c`, cast `cast.01`, and only text `Synthetic A/B/C`. Add an `effect(kind='flag',scope='relationship',cast_id='cast.01',relationship_flag_id='dropped',value=1)` and assert F160; change to `value=0` and assert F160 is first while flag remains not-ready, then after marking it ready assert F165. Add a newly authored second beat with two options and expect `ERROR F161: beat ev.synthetic.b1 has 2 options (expected 3)\n`. Add three distinct `read` memory flags to one beat for F162, four distinct `write` flags to one event for F163, and `next_if_positive` with zero or two `@focus` candidates for F164. Use isolated fixtures so first-error ordering does not hide the intended check. Assert the original nine exception IDs remain exactly the old list and the original four export files stay byte-identical. Test a new flag with runtime_ready=0 and no effect/condition: excluded from `relationshipFlags`, export succeeds.

In `test_agentq_format.py`, packet JSON option A has `"flow":"end_event"`, `beatID:"ev.synthetic.b0"`, and bundle outputSchemaVersion 2; output with `emotionTag:null` ingests three candidates. Values `[]`, `""`, `"none"`, `"anger"`, `"Sulk"`, `5`, `true` each print `FORMAT_FAILED run.synthetic.f016 F016: invalid emotionTag\n`, exit 2, zero candidates. Version 1 fails F006. `test_agentq_review.py` checks 24 tag/score pairs: NULL and wariness accept -5/0/+5; sulk/hurt only -5; jealousy/disappointment only 0; flutter/moved only +5. With `agent_delta=5`, `rule_delta=-5`, `emotionTag='sulk'`, approved_delta must be -5 and score_status mismatch. With `agent_delta=-5`, `rule_delta=5`, tag conflict refuses approval with R002; `edit-tag --tag flutter` prints `EDITED_TAG 1 tag=flutter status=ok\n` and then approves +5. `review list` and `review show` print FLOW but no BRANCH. A v1 queue fixture with one approved and one pending row, `emotion_json='[]'`, and two logs upgrades to user_version 2 while preserving all rows and a byte-identical `.v1.bak`; a nonempty array fails I007 without changing the DB. A forged packet option flow differing from `choice_option.flow` fails preflight before writing an agent_run. The `review approve --write-seed` test writes effective line text/tag and provenance but never a template-event score effect; verify the final score remains the rule-table value, including a predefined trap swap. Use `unittest` entry commands `python3 db/tests/test_f16_migrations.py`, `python3 db/tests/test_f16_export.py`, and `python3 db/tests/test_agentq_x.py` for each existing relevant module; each exits 0 only when assertions pass.

## 6 Out of scope

Runtime reading of any new table (runtime-contract: P1, P2, P5, P6, presence ranking, checkpoint/dropout application),
authoring new events/ladder rows/checkpoint rows (event-system data step), voice validator, real personas.

## 7 Slot tokens from event templates (event-system commit 0256159; db-schema decision 2026-11-25)

- Order: the event compiler expands a template and rewrites `{slot:@a|은}` to `{cast:<cast_id>|은}` (written particle
  kept verbatim); yeardb then resolves `{cast:…}` to names at export (CHANGE_MGMT §4). `slot:` is not part of the yeardb
  token grammar.
- Check T002 (build fails): any `{slot:` in a tokenised display field of an expanded content table (CHANGE_MGMT §4
  field list: event_line.text, choice_option.text, choice.prompt, event.title, event.purpose, event_callback
  when_true/when_false). Template tables (event-system's, once added) are exempt.
  Message: `ERROR T002: unexpanded slot token at <table>:<pk>:<field>:<offset>: <token>`.
- Check T003 (export fails): the rendered year.json or any generated actor JSON contains `{slot:` or `{cast:`
  (phase 1 resolves every cast token). Message: `ERROR T003: token left in exported file <path>: <token>`.
  This is the last line of defence regardless of how the compiler stage changes.
- Tests: a synthetic event_line with `{slot:@a|은}` → T002; a stubbed exporter output containing `{cast:x}` → T003;
  the real seed passes both.

Place the T002 scanner in `db/tools/yeardb/tokens.py`, beside `_unescape_scan`. Reuse `_unescape_scan` and return the first `(payload,start)` with kind `tok` or `bad` and payload beginning `{slot:`. Its offset is the zero-based Python Unicode code-point index used by T001. `{{slot:` is literal and must not match. An unclosed `{slot:` is a `bad` item; report the payload through the end of the field. In `db/tools/yeardb/core.py`, call the scanner inside `load_seed`, after JSON decoding and before INSERT, for every string in the seven existing `TOKEN_FIELDS` pairs. Obtain the source row key using `TOKEN_PK`; raise `CliError('T002', ...)` before commit. Invoke the same validation on migration staging before replacing seed files. Template source tables are outside `TOKEN_FIELDS`. In `export_bundle`, inspect the fully rendered `year_text` and every text returned by `assetsmod.export_actor_texts`, before returning or writing any bytes. Find the lowest Unicode offset containing literal `{slot:` or `{cast:`; take through the next `}` or end of text, and raise `CliError('T003', ...)` with the basename `year.json`, `saeyan_actor.json`, `lua_actor.json`, or `actors.json`. If multiple files fail, check the files in that listed order. Fixture: `event_line.line_id='line.synthetic'`, text `Synthetic {slot:@a|은}` produces `ERROR T002: unexpanded slot token at event_line:line.synthetic:text:10: {slot:@a|은}\n` on stderr, exit 1, and no committed build. A stubbed rendered year text `{"x":"{cast:x}"}\n` produces `ERROR T003: token left in exported file year.json: {cast:x}\n` on stderr, exit 1, and no exported file writes. Assert an escaped `{{slot:@a|은}` is accepted by T002; malformed open `{slot:@a` reports offset 10. The existing seed and all four phase-1 exports remain byte-identical.

## 8 Stage matching and emotion-shift lines (J4), design CSV export (J5)

Decisions: F16_SCHEMA_DESIGN.md J4–J5 (Founder, 2026-11-25). Shapes: event-system `stage-matching.md` §6,
`backend-review.md` EV34–EV37 (commits 7ee03c6, 57490c8). Folded into the existing steps (none is implemented yet):

- 005 adds `event_line.stage INTEGER NULL CHECK(stage IN (0,20,40,60,80))` next to `emotion_tag`. NULL = all stages.
- 006 adds `template_beat.stage_split INTEGER NOT NULL DEFAULT 0 CHECK(stage_split IN (0,1))` (legacy b0 beats 0).
- 008 adds `stage_tail_line(cast_id, stage, result CHECK(result IN (-5,0,5)), text, text_key, PK(cast_id,stage,result))`,
  `emotion_line.stage` (PK becomes cast_id, emotion_id, stage), `emotion_shift_line(cast_id, emotion_id, shift_kind,
  text, text_key, PK(cast_id,emotion_id,shift_kind), FK(emotion_id, shift_kind) → emotion(emotion_id, score_shift))`
  with `emotion` UNIQUE(emotion_id, score_shift) and `wariness` (shift none) never allowed,
  `event_presence_rule.min_affection INTEGER NULL CHECK(min_affection BETWEEN 0 AND 100)`.
- Ingest: the reaction slot becomes (event, beat, option, cast, stage); `candidate.stage` NULL or a stage; approved-slot
  index includes `coalesce(stage,-1)`. For a beat with `stage_split=1` the packet carries `stages` (the possible stages from
  event-system's range calculator, supplied by the caller) and the output has one reaction per (option, stage); otherwise
  one per option with `stage` null. Response line id: `<option_id>.agent.<cast_id>.001` for null stage,
  `<option_id>.agent.<cast_id>.s<stage>.001` for a stage row.
- Expression fallback (G4): face lookup order (cast, stage, emotion) → (cast, stage) → base. Export warning `A105` once
  per cast: `expression grid <cast_id>: <filled>/<total> filled` (replaces per-stage A102 lines for casts that use the grid).
- J5 `yeardb.py export-csv [--dir PATH] [--check]` writes Founder-readable CSV files from the seed: Korean headers,
  machine values rendered as plain Korean (mapping dict in one place, e.g. `capPositive` → `+5가 0이 됨`,
  `next_choice` → `다음 선택 한 번`), ID in the last column, UTF-8 with BOM, CRLF-free LF, rows in reading order.
  Files: 감정 (emotion), 단계 (expression/stage meaning rows — needs a seed table `stage_meaning(stage, face_note,
  dialogue_note, source)`), 점검 (relationship_checkpoint + presence floor), 사건 목록 (template_beat rows). Seed tables gain
  memo columns (`note`, `source`) that the game never reads. A README in the output folder says the files are generated
  from the seed and edits go to the seed. `--check` fails (`ERROR X001: csv differs: <file>`) when regenerated bytes differ.
- Not added: beat columns for EV35 (max two speaking heroines) or EV36 (face change timing) — runtime rules.

### Migration DDL and row placement

Apply the following deltas to the §1 migration contract, retaining all unrelated columns and constraints. The reviewed §9 decision governs: create and seed `emotion` in 007, with `UNIQUE(emotion_id,read_shift)` added in that step; 008 only references it. The `score_shift` name in the bullet above denotes the existing `emotion.read_shift` column; it is not a second score column. `stage` stores the actual threshold 0, 20, 40, 60, or 80, not an ordinal 0–4. SQLite stage checks allow NULL only where stated. New tables have empty JSONL files unless they are the seven fixed 007 emotion rule rows. None of the new stage or memo columns enters phase-1 year/actor export.

| Step | Exact schema change and seed action |
|---|---|
| 005 (5→6) | Rebuild `event_line`: insert `emotion_tag` directly after `text`, then `stage INTEGER NULL CHECK(stage IN (0,20,40,60,80))` directly after `emotion_tag`, before `text_key`. Copy all legacy rows with both fields NULL. Keep the existing response FK. Replace `event_line_order` with a unique index on `(event_id,section,coalesce(option_id,''),coalesce(reason_variant,''),coalesce(stage,-1),seq)` so stage-specific lines can share a response sequence without colliding, while two NULL-stage lines still collide. |
| 006 (6→7) | In `template_beat`, put `title TEXT NULL` after `order_key`, then `stage_split INTEGER NOT NULL DEFAULT 0 CHECK(stage_split IN (0,1))`, before `location_id`; append `note TEXT`, `source TEXT` after `situation_tag_id`. All migrated `<event_id>.b0` rows have `title=NULL`, `stage_split=0`, `note=NULL`, `source=NULL`. The legacy choice and option rebuild remains §1's 006 operation. |
| 007 (7→8) | Create `emotion(emotion_id TEXT PRIMARY KEY, read_shift TEXT NOT NULL CHECK(read_shift IN ('capPositive','neutralToNegative','negativeToNeutral','none')), lifetime TEXT NOT NULL CHECK(lifetime IN ('event','next_choice')), note TEXT, source TEXT, UNIQUE(emotion_id,read_shift))` before rebuilding `choice_option` with its `soothe_for_emotion` FK. Insert the seven §1 fixed emotion rows, with `note=NULL,source=NULL`; remove the duplicate 008 emotion creation/seed action. |
| 008 (8→9) | Rebuild `emotion_line` before loading its empty file as `cast_id TEXT NOT NULL REFERENCES cast(cast_id), emotion_id TEXT NOT NULL REFERENCES emotion(emotion_id), stage INTEGER NOT NULL CHECK(stage IN (0,20,40,60,80)), line_id TEXT NOT NULL UNIQUE REFERENCES event_line(line_id), PRIMARY KEY(cast_id,emotion_id,stage)`. A common emotion line is not inferred: new rows are authored for each usable stage. Create the two line tables below. Add the memo and presence columns below. |

Exact additional 008 DDL (all line text is authored and stays out of phase-1 JSON until runtime-contract):

```sql
CREATE TABLE stage_tail_line (
  cast_id TEXT NOT NULL REFERENCES cast(cast_id),
  stage INTEGER NOT NULL CHECK(stage IN (0,20,40,60,80)),
  result INTEGER NOT NULL CHECK(result IN (-5,0,5)),
  text TEXT NOT NULL CHECK(length(trim(text))>0),
  text_key TEXT,
  PRIMARY KEY(cast_id,stage,result)
);
CREATE TABLE emotion_shift_line (
  cast_id TEXT NOT NULL REFERENCES cast(cast_id),
  emotion_id TEXT NOT NULL,
  shift_kind TEXT NOT NULL CHECK(shift_kind IN ('capPositive','neutralToNegative','negativeToNeutral')),
  text TEXT NOT NULL CHECK(length(trim(text))>0),
  text_key TEXT,
  PRIMARY KEY(cast_id,emotion_id,shift_kind),
  FOREIGN KEY(emotion_id,shift_kind) REFERENCES emotion(emotion_id,read_shift)
);
CREATE TABLE stage_meaning (
  stage INTEGER PRIMARY KEY CHECK(stage IN (0,20,40,60,80)),
  face_note TEXT,
  dialogue_note TEXT,
  source TEXT,
  note TEXT
);
```

`stage_meaning` starts empty. Its five design notes can be authored in the event-system data step from the approved stage table; migration does not invent or silently copy them. Rebuild `event_presence_rule` with `min_affection INTEGER NULL CHECK(min_affection BETWEEN 0 AND 100)` immediately after `event_id`, before `max_present`; append `note TEXT, source TEXT` after `rank_by`. Rebuild `relationship_checkpoint` with `note TEXT, source TEXT` after `contender_min`. `template_beat` and `emotion` memo columns are placed in 006 and 007 as above. Existing and new memo values are NULL in migration, and the exporter/runtime ignores them. Add `stage_tail_line`, `emotion_shift_line`, `stage_meaning` to `CONTENT_TABLES` after their FK parents and add empty files; keep `emotion` ahead of `choice_option` in 007. Validate FK integrity and the four K1 files after each step.

For new authored `event_line` rows, NULL stage means the one shared line for all stages; a non-NULL stage selects a threshold. A stage-split response slot must have one response row for every stage supplied by the range calculator and no NULL response row for that same `(event,beat,option,cast)` slot. A neutral beat uses one NULL response row per option/cast and no stage rows. Enforce this in export/seed-write validation before choosing a line; do not manufacture missing stage dialogue. `stage_tail_line.result` is the rule result after any emotion shift, but neither this row nor an agent proposal changes the approved affection delta, which remains the rule adapter's final delta. `emotion_shift_line` prepends a remark only when that emotion's declared shift actually applies; `wariness/none` has no row.

### Ingest packet, output, queue, and exact diagnostics

Keep the §2 v2 reaction fields and packet `flow`. Add top-level packet `stages` immediately after `beatID`, as a JSON array of unique ascending integer thresholds, only for `stage_split=1`; omit it for `stage_split=0`. The caller supplies this array from event-system's range calculator for the selected beat and cast; packet construction rejects an absent, empty, duplicate, nonascending, boolean, or out-of-enum value before writing files. `load_packet_doc` and ingest preflight re-check it against the authorized calculator result and content `template_beat.stage_split`; a forged rehash is insufficient. No new `branchKey` or packet schema version is introduced: `packetSchemaVersion=1`, bundle `outputSchemaVersion=2`. For a split beat, each of the three option objects stays in §2 order and retains its `flow`; the v2 output's `reactions` array has exactly `3 × len(stages)` entries, ordered by packet option order and then ascending stage. Each reaction adds `stage` immediately after `optionID`, and this stage is one of the packet stages. For a neutral beat, use exactly three reactions and omit `stage` (stored NULL). Other reaction keys and `emotionTag` validation are unchanged. The v2 prompt must explicitly say to emit every option/stage pair in that order and to omit `stage` for neutral beats; a changed prompt file gets a new SHA-256 in the existing bundle hash. This extends the §2 exact prompt-byte contract, so the final v2 prompt bytes must be fixed and reviewed with the implementation.

Rebuild `candidate` in agent.db user_version 2 with `stage INTEGER CHECK(stage IN (0,20,40,60,80))` immediately after `cast_id`, before `flow`; use NULL for old v1 rows. Change per-run `UNIQUE` to `(run_id,beat_id,option_id,cast_id,stage)` by a unique index on `(run_id,beat_id,option_id,cast_id,coalesce(stage,-1))`, because SQLite's ordinary UNIQUE treats NULLs as distinct. Replace the approved-slot index with a unique partial expression index on `(event_id,beat_id,option_id,cast_id,coalesce(stage,-1)) WHERE review_status='approved'`; all supersession/revert/verify queries use the same five coordinates with `IS` semantics for NULL stage. Queue v1→2 backup/rebuild still follows §2 and preserves the approved rule delta. `seedwrite._line_id` uses the two IDs stated in the bullet above; stage is also written to `event_line.stage`. The preflight rejects stage rows on a neutral beat and missing stage rows on a split beat before an `agent_run` row. Review display appends `STAGE` immediately after `CAST` in `review list`; the exact header is `ID\tSTATUS\tEVENT\tBEAT\tOPTION\tCAST\tSTAGE\tFLOW\tVOICE\tSCORE\tAGENT\tRULE\tTRAP\tTAG\tTAG_STATUS\n`. Render NULL as `공통`, numeric stages as `0`, `20`, `40`, `60`, `80`. `review show` inserts `Stage: common` or `Stage: <number>` after `Slot:` and before `Flow:`. This is an extension of §2's earlier four-coordinate header and is listed in NOTES.

Errors use existing CLI conventions: stderr `ERROR <code>: <message>\n`, exit 1 for packet/ingest preflight and exit 2 for a format-failed agent output. Define `P013: invalid stages for beat <beatID>` for missing/invalid caller stages on a split beat or stages supplied for a neutral beat; `I008: packet stages differ from content for beat <beatID>` for a forged/stale packet at ingest preflight (zero `agent_run` rows); `F019: stage set mismatch` for a parsed output with missing, extra, duplicate, or wrong-typed option/stage coordinates (one failed run, zero candidates). A v2 neutral output carrying a `stage` key, or a split output omitting it, is F019. Keep F005 for other shape errors and F016 for invalid emotionTag. Final score and approval still use the rule delta, including trap swaps and emotion shifts; a candidate stage never sets a score.

For expression lookup, use `cast_asset(use='emotion', affection_stage=stage, emotion_id=<emotion>)`, then the stage asset (`expression_stage.asset_id` or its equivalent `cast_asset(use='expression_stage',affection_stage=stage,emotion_id='')`), then the existing base asset. Do not synthesize an image. For a cast using stage/emotion assets, count 35 possible `(stage,emotion)` cells (5 stages × seven emotions); `filled` counts cells whose first-choice emotion asset exists, even if fallback is available. Emit one stderr warning `WARN A105: expression grid <cast_id>: <filled>/35 filled\n` per cast only when `filled<35`, sorted by cast ID. Suppress its per-stage A102 warnings for that cast; casts still using only the legacy stage path keep A102. The runtime decides when the face changes (EV36).

### Design CSV contract

Default output directory is `db/export/csv/`, a git-tracked projection. Export does not read or alter the current hand-made event-system CSVs. `export-csv --dir PATH` renders exactly the five files below in a temporary directory, then atomically replaces them after validation. `--check` is read-only and compares exact bytes of all five files; a missing or changed file fails in filename order with stderr `ERROR X001: csv differs: <file>\n`, exit 1, and no writes. Successful export prints `EXPORTED CSV: <dir> files=5\n`; successful check prints `OK CSV: <dir> files=5\n`; both exit 0. The file label in X001 is its basename. Use UTF-8 BOM once per `.csv`, Python CSV quoting, comma delimiter, LF record terminator, no CR, no BOM in README, and a final LF on every file including the README. Emit a header for an empty data table. NULL is an empty CSV cell except the displayed stage `공통` in a reaction display; do not print `NULL`, raw JSON, or English machine enum values. Do not prefix cells with apostrophes; reject spreadsheet formula-leading free text at export rather than silently changing content. The README body is exactly `이 파일들은 DB 시드에서 생성됩니다. 수정하려면 db/seed의 원본을 고치고 다시 내보내세요.\n`.

| File | Exact header and column order | Rows and reading order |
|---|---|---|
| `감정.csv` | `감정,점수 이동,지속,설명,출처,ID` | Seven 007 `emotion` rows, in the approved design order 삐짐·질투·서운함·실망·경계·설렘·감동; `note` and `source` are empty until authored. ID = `emotion_id`. |
| `단계.csv` | `단계,호감 범위,표정,대사 거리감,표정 자산,클릭 음성,설명,출처,ID` | One row per existing `expression_stage` row, sorted by cast display order then threshold; left join `stage_meaning` on the threshold. Range is 0–19, 20–39, 40–59, 60–79, 80–100. `표정` and `대사 거리감` come only from authored `stage_meaning.face_note/dialogue_note`; `표정 자산` is `있음` when `expression_stage.asset_id` is set and `없음` otherwise; `클릭 음성` maps its boolean. `설명` is `stage_meaning.note`; `출처` is `stage_meaning.source`. ID = `<cast_id>:<stage>`. Do not insert stage meaning rows in 008. |
| `점검.csv` | `사건,등장 하한,유지 하한,후보 하한,등장 상한,등장 순서,설명,출처,ID` | Union of event IDs in `relationship_checkpoint` or `event_presence_rule`, sorted by `event.display_order`, then ID; left join each optional row and `event.title`. The presence floor is `event_presence_rule.min_affection`; the keep/contender floors are checkpoint values. `설명` and `출처` use checkpoint note/source if set, otherwise presence note/source; if both nonempty and different, join with ` / ` in that order. ID = `event_id`. No May/July rows are invented by migration. |
| `사건 목록.csv` | `사건,종류,비트 순서,비트,단계별 반응,장소,계절,날씨,시간대,상황 태그,흐름,설명,출처,ID` | All `template_beat` rows, sorted by `event.display_order`, `order_key`, `beat_id`. `사건` is `event.title`; `비트` is the authored beat title if present, otherwise empty (no ID-derived pseudo title). `흐름` joins distinct option flows in display order using ` / ` and the label table. `설명/출처` are beat note/source. ID = `beat_id`. Location uses the joined `location.name`; a missing location leaves the cell blank. `situation_tag_id` has no registry or approved Korean label, so its display cell stays blank until the owner supplies one. |
| `README.md` | No CSV header; exact Korean sentence above. | One generated notice. |

The `template_beat` schema currently has no beat title. To make the `비트` column useful without inventing a label, add `title TEXT NULL` after `order_key` in 006, before `stage_split`; migrated b0 title is NULL. The existing `location` table has `name TEXT NOT NULL`; use that authored value. The CSV never treats an ID as a Korean label. Existing event type and option flow are labeled by the complete table below. A future authored title or location name is seed content, subject to ordinary review.

| Machine field | Machine value → Korean label (complete for exported enum domain) |
|---|---|
| `emotion.emotion_id` | `sulk`→`삐짐`; `jealousy`→`질투`; `hurt`→`서운함`; `disappointment`→`실망`; `wariness`→`경계`; `flutter`→`설렘`; `moved`→`감동` |
| `emotion.read_shift` / `emotion_shift_line.shift_kind` | `capPositive`→`+5가 0이 됨`; `neutralToNegative`→`0이 −5가 됨`; `negativeToNeutral`→`−5가 0이 됨`; `none`→`점수 이동 없음` |
| `emotion.lifetime` | `event`→`사건 끝까지`; `next_choice`→`다음 선택 한 번` |
| `event.type` | `mandatory`→`필수 사건`; `activity`→`활동 사건`; `ending`→`엔딩 사건` |
| `choice_option.flow` | `next_beat`→`다음 비트`; `end_event`→`사건 끝`; `next_if_positive`→`+5면 다음 비트` |
| `event_presence_rule.rank_by` | `ladder_done`→`완료한 사다리 순`; `affection`→`호감 순`; `fixed`→`정해진 순서` |
| `template_beat.stage_split` | `0`→`공통 반응`; `1`→`단계별 반응` |
| `expression_stage.voice_on_click` | `0`→`없음`; `1`→`있음` |
| `stage` | `0`→`0단계`; `20`→`20단계`; `40`→`40단계`; `60`→`60단계`; `80`→`80단계` |

All strings in this mapping are sourced from J4/J5, `stage-matching.md` §1, `db-shapes.md` §5, `INGEST_SPEC.md` §13, or the existing event-system `data/emotions.csv` and `data/stages.csv`; labels for `rank_by` are literal readings of its declared sort keys. Unknown enum values fail `ERROR X002: unmapped csv value: <table>.<column>=<value>\n` rather than leaking machine text. Dynamic IDs, authored titles, free notes, asset IDs, and numeric thresholds are not machine enum labels and retain their source values where their columns explicitly call for them.

### Synthetic verification

Add `db/tests/test_f16_stage_csv.py` using temporary copies of `seed_v1`, a temporary queue, and synthetic text only. Run the full 001→009 migration chain and assert after each step that generated `year.json`, `saeyan_actor.json`, `lua_actor.json`, and `actors.json` match the frozen references byte-for-byte; assert 005 gives NULL tags/stages, 006 gives 51 b0 beats with `stage_split=0`, 007 has exactly seven emotion rule rows and no 008 duplicate, and 008's new stage/shift/meaning tables are empty. Assert `PRAGMA foreign_key_check` is empty. Insert synthetic rows and verify CHECK/FK rejection for stage 10, result 4, `emotion_shift_line(wariness,none)`, and a mismatch between `emotion_id` and its `read_shift`. Verify a 60-stage emotion line and a neutral shared response line, then a split response with missing 40 stage fails before export/seed write; stage-tail text never changes the approved rule delta.

In `test_agentq_packet.py`, `test_agentq_format.py`, `test_agentq_ingest.py`, `test_agentq_review.py`, and `test_agentq_seed.py`, build one synthetic split beat with stage range `[20,40]`, three `end_event` options, and a neutral b0 beat. Assert exact packet key placement, six output reactions in option-major/stage-minor order, six distinct queue slots, two stage response IDs per option, and NULL stage for the neutral beat. Test `P013` for `[]`, `[40,20]`, duplicate 20, `true`, 10, and stages on a neutral beat; test rehashed forged stages → I008 with zero runs; test missing/duplicate/extra/wrong-type output stages → F019, exit 2, one failed run and zero candidates. Verify the five-coordinate approved index separates stage 20 and 40, but rejects a duplicate approved row at either stage and rejects duplicate NULL neutral slots. `review list`/`show` must match the exact stage and flow lines above. A rule delta of −5 with agent +5 still approves −5; repeat with a predefined trap swap and an emotion shift.

For CSV, create only synthetic `stage_meaning`, `expression_stage`, `relationship_checkpoint`, `event_presence_rule`, and `template_beat` rows. Compare all five generated files byte-for-byte with expected UTF-8 BOM/LF fixtures, exact headers, Korean labels, ID-last placement, quoting of a comma in a synthetic note, row order, empty-cell handling, and the README's exact bytes. Check empty new tables produce header-only CSVs where applicable. `export-csv --check` passes on matching bytes, detects one changed byte and one missing file with X001 without modifying either, and X002 rejects an unknown enum. Test A105 with one synthetic cast: one emotion asset in a 35-cell grid gives exactly `WARN A105: expression grid cast.synthetic: 1/35 filled\n` and no A102 for that cast; a legacy-only cast retains A102. Run only the relevant new test modules and existing token/agentq regression modules; no real persona, media, or game text is needed.

## 9 Review decisions (db-schema session, 2026-11-25) — these win over earlier sections

- Create `emotion` in 007 (not 008), because 007's `soothe_for_emotion` references it.
- Do not seed `ladder_template` rows: per-rung `beat_count` is not decided; the table starts empty (event-system data step).
- Rename the prompt template to `db/prompts/heroine_reaction.v2.md` with template ID `heroine_reaction.v2` (output schema 2).
- Accepted from Codex NOTES: F161 applies only to beats that have a choice and honours the nine pending exceptions;
  beat location/season/weather/time/situation columns are nullable; `situation_tag_id` is TEXT without FK until an owner
  defines the registry; multi-beat events fail export until runtime-contract defines the export form; `endemo.*` flags and
  `run_dropout` stay out of scope; not-ready flags referenced by exported rows fail F160.

## 10 Review round 2 (db-schema session, 2026-11-25) — wins over earlier sections

- The duplicated §7 is removed; §7–§8 are the Codex round-2 fill (`.work/miyeonsi-command-chat/db-f16b/codex-ws`).
- §1/§3 now agree with §9: `emotion` is created and seeded in 007; `ladder_template` stays empty.
- Column name stays `emotion.read_shift`; §8's `score_shift` wording means that column.
- `ladder_template.beat_count` CHECK is 0–3 (event-system e0ea4a6; meet 0, stages 2, special 0). Rows wait for EV26.
- F168 (2026-11-26 followups): a `stage_split=1` beat whose response lines all have `stage` NULL (stage variants not
  drafted yet) is `WARN F168: stage beat <beat_id>: stage variants not drafted (stage-neutral responses)`, not an error.
  Mixed NULL/staged lines or a missing interior stage stay `ERROR F168`.
- Packet `stages` for split beats comes verbatim from the event-system range artifact `build/eventsys/stage_ranges.jsonl`
  (formulas.md 5.2½): one line per beat × heroine sorted by event_id, beat_id, game_cast_id, fields event_id, beat_id,
  game_cast_id, game_event_id, game_beat_id (agentq looks lines up by game_event_id, game_beat_id, game_cast_id: the seed IDs;
  event_id/beat_id are the design event and scene IDs, F44), min_affection, max_affection, stages (ascending; line absent if empty), stage_split, cells, input_hash,
  calc_version `eventsys.ranges.v1`. `packet --stage-ranges PATH` reads it; a split beat without a matching line is
  `ERROR P013: no stage range for <beat_id> <cast_id>`; the line's `input_hash` and `calc_version` are copied into the packet
  so R1 `review stale` can report a changed range. The artifact is not seed and is never committed by these tools.
- CSV boundary (event-system e0ea4a6): seed-generated = 감정, 단계, 점검, 사건 목록. `stage_ranges.csv` is generated by
  event-system from its jsonl artifact; `decisions.csv` is a summary of the master plan; `cell_counts`, `scenarios`, `gaps`
  stay hand-kept. `export-csv` writes only the four seed files.
- `stage_meaning` starts empty (K1); its rows (기획서 14쪽 faces + Founder's 60 stage) come with an authored data step.
- A105 counts first-choice art (stage+emotion cells), not fallback coverage (Codex NOTES 8 accepted).
- The v2 prompt template text is authored by the implementer within §2/§8 rules (placeholders + output contract, no game
  content); the reviewer checks it. Review list header gains STAGE.
- `situation_tag` registry owner is mbti-criteria (04 T5); `situation_tag_id` stays TEXT without FK until it exists.

## 11 Implementation review (db-schema session, 2026-11-25)

Implemented by Grok 4.6 xhigh (loom-agent run 37718c28, 79 min, no shell). Reviewer ran everything and fixed:
- `change_fixture.Catalog` wrote `pending_rule_exceptions.json` before creating its folder (5 CSV tests errored).
- F164 test built a second cast without speaker/actor (NOT NULL/UNIQUE); now a fully valid second cast, so only the
  ambiguous `@focus` fails.
- Packet key-order tests: `packet.json` is written canonical (sorted keys) for stable hashes; tests now check key presence.
  §8's "immediately after `beatID`" describes construction order only.
- test_14 expected the pre-migration S001; the live seed is migrated in this change, so it expects a passing check.
- F21 term dictionary in CSV labels: wariness 「경계심」 (「경계」 is only the October boundary), checkpoint headers
  「탈락 문턱」/「유력 문턱」, event type 「본편 사건」 instead of 「필수 사건」.
Results: 93 tests pass; real seed `migrate.py` 5→10 then NOOP; `yeardb.py check` byte-identical for year.json and the three
actor JSON files; `local_verify.sh` passes; seeded rules (outcome ±5, dropout 2/20/0), 7 emotions (hurt next_choice),
14 not-ready flags, 51 legacy `b0` beats, flow all `end_event`; ladder/checkpoint/stage-meaning/tail/shift tables empty.
