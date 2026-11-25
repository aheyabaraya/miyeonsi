# F20 speech-tier variants — implementation specification (skeleton)

Status: REVIEWED (2026-11-25). Skeleton by the db-schema session; filled by Codex (Sol, `gpt-6-sol`, medium,
`.work/miyeonsi-command-chat/db-f20/codex-ws`); reviewed by the db-schema session (§5 wins over earlier sections).
The seed is format 11 (F23 merged, commit 188d2ac); migration 011 takes it to 12. Grok 4.6 (xhigh) implements; the
db-schema session runs and reviews.

Read first: this file, F16_SCHEMA_DESIGN.md (J6, J6a), YEAR_JSON_REVIEW.md, the voice README sections above,
INGEST_SPEC.md (§5, §6, §12–14), F16_SCHEMA_SPEC.md and F23_TRAP_SPEC.md (migration conventions), db/schema.sql,
db/agent_schema.sql, db/tools/yeardb/*, db/tools/agentq/*, db/tests/*, the term dictionary §2.

## 0 Rules

- K1: year.json and the three actor JSON files stay byte-identical. Variants are not exported to year.json in this
  change; the text-table export belongs to runtime-contract's year.json v5 (YEAR_JSON_REVIEW items 2–4).
- Story, choices and scores stay one path; only the surface wording varies by tier (F20). Variants never change
  `delta`, `emotion_tag`, flow or conditions.
- `cast.relation` is added empty (EV38 undecided). Nothing infers relation values.
- Same tooling rules as earlier specs (stdlib only, no runtime changes, tests from the frozen v1 fixture).

## 1 Migration 011 (seed format 11 → 12)

- `line_variant(line_id TEXT, speech_tier TEXT CHECK IN ('polite','casual'), text TEXT NOT NULL, text_key TEXT,
  PRIMARY KEY(line_id, speech_tier))`.
- `base_tier TEXT NULL CHECK IN ('polite','casual')` on `event_line`, `stage_tail_line`, `emotion_shift_line`
  (NULL = legacy line written before tiers).
- `line_id TEXT NOT NULL UNIQUE` on `stage_tail_line` (`tail.<cast_id>.<stage>.<result>`) and `emotion_shift_line`
  (`shift.<cast_id>.<emotion_id>.<shift_kind>`); both tables are empty today.
- `cast.relation TEXT NULL CHECK IN ('peer','senior','ta')`.
- `event_line.emotion_tag`: replace the 7-value CHECK with FK → `emotion(emotion_id)` (J6: new emotions such as
  flustered/anger become `emotion` rows, not schema changes).
Build checks: V001 every `line_variant.line_id` resolves to exactly one line in event_line ∪ stage_tail_line ∪
emotion_shift_line; V002 a variant's tier ≠ that line's `base_tier` and the base tier is not NULL when variants exist;
V003 line IDs are unique across the three tables.

Implementation contract:

1. Set the first `db/schema.sql` line to `-- seed_format_version: 12`, `yeardb/paths.py:SEED_FORMAT_CURRENT=12`, and add `db/migrations/011_line_variant.py` with `FROM_VERSION=11`, `TO_VERSION=12`. Add `line_variant` to `CONTENT_TABLES` immediately after `event_line`, and one initially empty `db/seed/line_variant.jsonl`. Preserve `catalog_meta.schema_version`. Migration copies all existing rows, adds SQL NULL to `cast.relation` and each existing `event_line.base_tier`, creates no stage/shift content, and creates no variant. It must refuse rather than erase unexpected preexisting rows in the newly named table. A repeat prints `NOOP seed_format_version=12\n` and writes nothing.
2. Exact DDL for the new table (no SQLite FK is possible across three parent tables):

   ```sql
   CREATE TABLE line_variant (
     line_id TEXT NOT NULL,
     speech_tier TEXT NOT NULL CHECK(speech_tier IN ('polite','casual')),
     text TEXT NOT NULL CHECK(length(trim(text))>0),
     text_key TEXT,
     PRIMARY KEY(line_id,speech_tier)
   );
   ```

   Rebuild `cast` in existing column order with `relation TEXT CHECK(relation IN ('peer','senior','ta'))` after `role_mbti`. Rebuild `event_line` in existing order, replacing `emotion_tag` with `emotion_tag TEXT REFERENCES emotion(emotion_id)` and inserting `base_tier TEXT CHECK(base_tier IN ('polite','casual'))` immediately after `text`; retain `event_line_order`, every other CHECK/FK, and their original order. Rebuild `emotion_shift_line` and `stage_tail_line` with `line_id TEXT NOT NULL UNIQUE` first, then their existing coordinates, `text`, `base_tier TEXT CHECK(base_tier IN ('polite','casual'))`, `text_key`, and the original PK/FK/CHECK constraints. Existing stage/shift seed files are empty; if either has rows, refuse `ERROR M011: nonempty stage/shift seed requires line IDs\n` before staging rather than guessing IDs. For new rows construct `tail.<cast_id>.<stage>.<result>` or `shift.<cast_id>.<emotion_id>.<shift_kind>`; negative results use `-5` literally. The derived ID must be unique globally (V003). Do not rewrite existing `event_line.line_id` or `text_key`.
3. `yeardb` build/check runs V001, V002, V003 after loading the whole seed with FK checking and before export writes. Scan `line_variant` by `(line_id,speech_tier)` and all parent IDs lexicographically; emit the first error only, to stderr, exit 1: `ERROR V001: variant line has no unique parent: <line_id>\n` for parent count 0 or >1; `ERROR V002: invalid variant tier for base line: <line_id>/<speech_tier>\n` for NULL/equal base tier; `ERROR V003: duplicate line ID across line tables: <line_id>\n` for the first duplicated parent ID. Run V003 before V001 so a cross-parent duplicate has the specific V003 message. A blank variant text fails the SQL CHECK during load. `line_variant` is never joined into phase-1 export and never modifies `year.json` or actor JSON. Keep all four K1 byte comparisons as a pre-replace migration gate, including in a failed migration rollback.
4. New seed JSONL column order is `line_id,speech_tier,text,text_key`; new `cast` order inserts `relation` after `role_mbti`; `event_line` inserts `base_tier` after `text`; stage/shift orders follow DDL above. All new optional fields serialize as JSON `null`, not omitted. Sort rows by table PK using the existing seed serializer. A new emotion ID must first exist in `emotion.jsonl`; unknown `event_line.emotion_tag` fails FK validation. Existing seven emotion rows remain unchanged.

## 2 Ingest

- Packet adds `month` (`YYYY-MM` of the event's calendar date), `relation` (from `cast.relation`, may be null) and
  `speechTiers` (ascending subset of polite/casual reachable in that event, taken verbatim from the event-system range
  artifact line, same mechanism as `stages`; P0xx when missing for a cast that needs it).
- Output schema 3: each reaction carries `lines` = {tier: text} with keys exactly `speechTiers` (replaces `line`).
- Voice: call voice-rules `check_variants(variants, profile, ctx)` with ctx from the packet (addressee player, month,
  relation, affectionStage, emotion tag, lineKind reaction); `voice_status` = worst of the result.
- Queue: `candidate.lines_json` (canonical) replaces `line_draft` as the source of variants; edit becomes
  `review edit ID --tier T --text TEXT` and re-runs `check_variants`. `candidate.emotion_tag` is validated against the
  content `emotion` table instead of a fixed list. `agent.db` user_version 2 → 3 with the same safe-upgrade rules.
- Seed write: the lowest reachable tier becomes the `event_line` row (`base_tier` set); the other tier goes to
  `line_variant`; provenance covers both rows.

Implementation contract:

1. Packet schema remains version 1. Insert `month:string`, `relation:string|null`, `speechTiers:string[]`, `affectionStage:integer[]` after `castID` in the packet object; leave all earlier fields and option order intact. `month` must match `^[0-9]{4}-(0[1-9]|1[0-2])$`; `relation` is exactly `cast.relation`; `speechTiers` is nonempty, unique, ascending in order `polite,casual`; `affectionStage` is nonempty, unique, ascending subset of `0,20,40,60,80`, taken from the same range line's `stages`. For a split beat it is the selected single stage. The range artifact must provide `speech_tiers` in that exact order and the existing `stages`, `input_hash`, `calc_version`, `event_id`, `beat_id`, `game_cast_id`; copy the stage and tier arrays verbatim, reject a mismatched key, unrecognized tier, empty array, or a stale range hash before packet files are written. `relation=null` does not authorize inferring a tier: the artifact must explicitly resolve it or packet construction fails. Store the range identity in the packet and hence the input hash. For events with one fixed date, derive `month` from the unique `calendar_slot` date or equal `event.not_before`/`not_after`; for a date range, require the event-system artifact's exact `event_date` and verify it lies within the event's bounds. Never choose the machine date. Missing/ambiguous date is `ERROR P014: event calendar date unavailable: <eventID>\n`; missing or invalid tier data is `ERROR P015: no speech tier range for <beatID> <castID>\n`. Continue to use P013 for missing stage range. Both P errors exit 1, with no packet files and no run row. The producer and field addition are listed in NOTES.
2. Keep the §3 canonical bundle serialization and receipt binding; set `bundle.outputSchemaVersion=3`, so v2 and v3 hashes differ. The exact output root keys are `outputSchemaVersion,packetHash,castID,beatID,reactions`; each reaction has exactly `optionID,reactionClass,affectionDelta,lines,otherHeroines,emotionTag,rationale`. Example with a synthetic two-tier packet (`speechTiers=["polite","casual"]`):

   ```json
   {"outputSchemaVersion":3,"packetHash":"<computed inputHash>","castID":"cast.synthetic","beatID":"ev.synthetic.b0","reactions":[{"optionID":"opt.synthetic.a","reactionClass":"match","affectionDelta":5,"lines":{"polite":"Synthetic response A, please.","casual":"Synthetic response A."},"otherHeroines":[],"emotionTag":null,"rationale":["persona:persona.synthetic#love.approach"]},{"optionID":"opt.synthetic.b","reactionClass":"neutral","affectionDelta":0,"lines":{"polite":"Synthetic response B, please.","casual":"Synthetic response B."},"otherHeroines":[],"emotionTag":null,"rationale":["persona:persona.synthetic#love.approach"]},{"optionID":"opt.synthetic.c","reactionClass":"opposite","affectionDelta":-5,"lines":{"polite":"Synthetic response C, please.","casual":"Synthetic response C."},"otherHeroines":[],"emotionTag":null,"rationale":["persona:persona.synthetic#love.approach"]}]}
   ```

   The English strings above are format fixtures only; voice tests use a stub, not Korean speech classification. Require `lines` to be an object with exactly the packet tiers and each value a nonblank string; booleans, arrays, unknown/duplicate/missing tier keys fail `F019: lines tiers differ from packet` (duplicate JSON keys still fail F004), and blank text fails `F020: empty line for tier <tier>`. Apply F019 after F005 shape and F006 version checks, before F013 and rationale checks. Replace the old F013 single-line check for schema 3. A v2 output returns existing F006. Failed format is one failed `agent_run`, zero candidates, `FORMAT_FAILED <run_id> F019: lines tiers differ from packet\n` or the specific F020 line, exit 2.
3. Resolve `emotionTag` against `emotion.emotion_id` at ingest and on `review edit-tag`; JSON null remains allowed. Unknown ID is `F016: invalid emotionTag` during output validation, so it is a format failure, and `ERROR R009: invalid emotion tag: <value>\n` during review. This needs the current content DB or a rebuilt temporary one; never use a hardcoded seven-value set. Existing score/tag rules remain based on `rule_delta` and `emotion.read_shift`; any newly added emotion with no published tag-status mapping must yield `no_rule` for approval until that mapping is supplied, never approve by `agent_delta`.
4. Load the pinned voice profile and call `check_variants(lines, profile, ctx)` once per reaction, with `ctx={"speakerID":<cast speaker_id>,"roleMBTI":<cast role_mbti>,"addressee":"player","channel":"spoken","register":"normal","lineKind":"response","month":packet.month,"relation":packet.relation,"affectionStage":packet.affectionStage,"emotion":reaction.emotionTag,"stageBeat":<beat.stage_split==1>,"voiced":false,"lineID":<generated response line ID>}`. The validator fills `speechTier` per variant. Treat missing/malformed result as operational error, no partial queue transaction. Map `verdict` pass/warn/fail to `voice_status`; retain the result's `issues` as canonical JSON in `voice_findings_json`, preserving tier/stage context. An issue's fail outranks warn, and warn outranks pass. `--voice-stub` returns one warning finding and cannot claim pass. Re-run the full variant map after each edit; a failed edited map cannot be approved. Profile or range changes remain stale under the existing R1 mechanism. Voice approval does not override rule score.
5. Fresh queue schema uses `PRAGMA user_version=3`. In `candidate`, replace `line_draft` in place by `lines_json TEXT NOT NULL CHECK(json_valid(lines_json) AND json_type(lines_json)='object')`; replace `edited_text` by `edited_lines_json TEXT CHECK(edited_lines_json IS NULL OR (json_valid(edited_lines_json) AND json_type(edited_lines_json)='object'))`. Keep `edited_voice_status` and all other columns/indexes, but replace the `emotion_tag` fixed CHECK with nullable `TEXT`; the application validates it against content `emotion` on ingest/edit/verify. Approval CHECK uses `edited_lines_json` in place of `edited_text` and still requires `approved_delta IS rule_delta`, `tag_status='ok'`, and effective voice not fail. Preserve `agent_run` and append-only `review_log` exactly.
6. Upgrade 2→3 only after `PRAGMA quick_check`, schema introspection, and backup existence checks. Copy the original to `<name>.v2.bak` (refuse if present), rebuild `candidate` in one transaction with foreign keys off for rebuild and on before commit, restore its indexes, copy `agent_run` and `review_log` without changes, then set user_version 3 and run FK/integrity checks. For each v2 candidate, put `canonical({"casual":line_draft})` into `lines_json` only when its stored packet/range proves casual was the sole reachable tier; otherwise preserve the queue and return `ERROR I007: agent.db schema version 2 needs manual upgrade\n`. Apply the same rule to `edited_text`; if NULL, `edited_lines_json=NULL`. Do not invent a polite variant or silently turn legacy wording into an approved tier. Any unknown version or failed validation uses existing I007, leaves the original bytes untouched, and retains the backup for manual recovery. The requirement that an old packet prove a tier is unresolved for current v2 packets and is listed in NOTES.
7. `review edit ID --tier polite|casual --text TEXT` requires pending status and a tier in the stored packet's `speechTiers`; start from effective `edited_lines_json` or `lines_json`, replace only that tier, re-run `check_variants` over the entire map, then store canonical `edited_lines_json` plus `edited_voice_status` and findings and append one `review_log(action='edit')` in one transaction. Success stdout is `EDITED <ID> tier=<tier> voice=<pass|warn|fail>\n`. Missing/extra tier is `ERROR R012: tier is not reachable for candidate <ID>: <tier>\n`; blank text is `ERROR R013: empty edit for tier <tier>\n`; both exit 1 with no mutation. Do not expose an unqualified `--text` edit. `review list` header becomes `ID\tSTATUS\tEVENT\tBEAT\tOPTION\tCAST\tSTAGE\tFLOW\tTIERS\tVOICE\tSCORE\tAGENT\tRULE\tTRAP\tTAG\tTAG_STATUS\n`; `TIERS` is comma-joined packet tier names in canonical order. Rows remain ID ascending and preserve existing filters. `review show` retains the existing order through `Option:`, then prints `Lines: <canonical effective map>`, `Tiers: <comma-joined tiers>`, `Month: <YYYY-MM>`, `Relation: <relation or ->`, `Affection stages: <comma-joined integers>`, followed by existing `Voice:`, `Voice findings:`, `Score:`, `Emotion tag:`, `Tag status:`, `Trap:`, `Rationale:` lines. The old `Line:` line is removed. Example: `Lines: {"casual":"Synthetic response A.","polite":"Synthetic response A, please."}\n`.
8. Seed preview/write plans exactly one `event_line` plus zero or one `line_variant` per approved candidate. The base tier is first in `speechTiers` (polite before casual); set `event_line.text` to that tier text, `base_tier` to its name, and preserve `emotion_tag`, `stage`, generated `line_id`, `text_key`, and existing effect mapping. For every other reachable tier, write `{line_id:<same ID>,speech_tier:<tier>,text:<text>,text_key:<line_id>}`. Add one `content_provenance` row for each event_line, line_variant, and effect row; variant `seed_row_key` is canonical `{"line_id":"...","speech_tier":"casual"}`. Supersession may replace only provenance-owned rows; remove the old variant/provenance when a new approved candidate has fewer tiers. Preview stdout retains `SEED_PREVIEW <canonical JSON object>\n` sorted table name then PK; no tracked bytes change. Write uses the existing lock, staged validation, rollback, and real-seed R004 authority gate. `review verify` compares the effective complete map with base and variant bytes and returns `MISMATCH seed_bytes event_line <key>` or `MISMATCH seed_bytes line_variant <key>` in sorted table/key order; missing/foreign provenance is also a mismatch. `APPROVED <ID>\n` and `INGESTED <run_id> candidates=3\n` remain unchanged.
9. Prompt template v3 keeps only placeholders for packet, persona, voice profile, and input hash; states `outputSchemaVersion=3`, exact reaction keys above, exactly one `lines` entry per `speechTiers`, same core meaning across tiers, no invented facts, one JSON object and no prose. It explicitly says `affectionDelta` is an agent observation for mismatch review and cannot set the final score. A template-byte change changes the bundle hash. Keep prompt files within the existing §1 path list.

## 3 Tests (minimum)

1. Chain v1 → 12 from the frozen fixture with K1 byte identity and NOOP rerun.
2. V001–V003 on crafted fixtures; emotion FK accepts a new `emotion` row and rejects an unknown tag.
3. Packet month/relation/speechTiers; output with missing/extra tier → format failure; check_variants stub results.
4. Seed write of a two-tier approval: base row + one variant + provenance; preview without write.
5. agent.db upgrade 2 → 3 keeps runs and logs.

Concrete fixture assertions (all text below is synthetic):

1. Copy `db/tests/fixtures/seed_v1` to a temp seed, migrate 001→011, and compare SHA-256 bytes of `year.json`, `saeyan_actor.json`, `lua_actor.json`, `actors.json` after each step with the frozen references. At version 12 assert every old `event_line.base_tier is NULL`, every `cast.relation is NULL`, `line_variant.jsonl` is empty, `PRAGMA foreign_key_check` has no rows, and a second migrate prints exactly `NOOP seed_format_version=12\n` with identical seed bytes. Repeat with a stage/shift row before 011: expect M011, unchanged bytes.
2. In a temp v12 seed add `event_line(line_id='line.synthetic',base_tier='polite',text='Synthetic base.')` with all required existing synthetic parent fields. Add `line_variant(line_id='missing.synthetic',speech_tier='casual',text='Synthetic alternate.',text_key=null)` and expect V001. Change its ID to `line.synthetic`, tier to `polite` and expect V002; change tier to `casual` and pass. Insert `stage_tail_line` with `line_id='line.synthetic'` and valid synthetic cast/stage/result: expect V003. Add `emotion(emotion_id='flustered',read_shift='none',lifetime='event')`, set the event line tag to it and pass; set `emotion_tag='unknown.synthetic'` and expect FK failure. No test invents an MBTI fact or real heroine line.
3. Synthetic packet: `eventID='ev.synthetic'`, `beatID='ev.synthetic.b0'`, `castID='cast.synthetic'`, `month='2024-07'`, `relation='senior'`, `affectionStage=[20,40]`, `speechTiers=['polite','casual']`, range line `event_date='2024-07-01'`, `stages=[20,40]`, `speech_tiers=['polite','casual']`, `calc_version='eventsys.ranges.v1'`, valid hash. Assert those exact packet values and changed input hash versus schema 2. Delete range line → P013; retain stage data but delete `speech_tiers` → P015; give an ambiguous event date → P014. Use the §2 output example with actual computed packetHash. Delete `casual` or add `close` → `FORMAT_FAILED run.synthetic.f019 F019: lines tiers differ from packet\n`, exit 2, one failed run, zero candidates. Empty casual text → F020. Change version to 2 → F006. Stub `check_variants` returning pass, then warning `VARIANT_IDENTICAL`, then fail `VARIANT_TIER_LEVEL`; assert candidate `voice_status` pass, warn, fail respectively and fail cannot approve. Rule stub `(−5,'trap.synthetic')` with agent +5 still approves only `approved_delta=-5` after voice pass and tag ok.
4. Approve synthetic option a with map `{'polite':'Synthetic response A, please.','casual':'Synthetic response A.'}`, rule delta +5, no trap, null emotion. Preview prints four `SEED_PREVIEW` rows for a template event: `event_line`, `line_variant`, and their two provenance rows. A legacy effect slot prints six rows, adding `effect` and its provenance. Compare temp seed bytes before/after preview. With `--write-seed`, assert `event_line.base_tier='polite'`, `event_line.text='Synthetic response A, please.'`, variant casual text, exact two text-row provenance keys, and `review verify` success. A second write changes no bytes. Corrupt only variant text → `MISMATCH seed_bytes line_variant {"line_id":"opt.synthetic.a.agent.cast.synthetic.001","speech_tier":"casual"}`. Inject failure after first replacement and assert full rollback.
5. Build a v2 queue with one run, one pending casual-only candidate, one approved casual-only candidate, and two review logs; give each packet a valid single-tier casual range proof. Open queue: assert `user_version=3`, both candidate maps `{"casual":"Synthetic line."}`, run/log IDs and bytes unchanged, `.v2.bak` equals original file, and triggers still reject UPDATE/DELETE. A second open makes no backup or row change. Build another v2 queue with a two-tier packet and one `line_draft`: expect I007 and byte-identical original; assert no invented polite text.

## 4 Out of scope

Exporting variants to the game (runtime-contract text table), runtime tier selection, assigning `cast.relation` values
(EV38), voice files, the term-dictionary bulk rename of older docs.

## 5 Review decisions (db-schema session, 2026-11-25) — win over earlier sections

- Accepted: nonblank CHECK on `line_variant.text`; 011 refuses unexpected rows in `stage_tail_line` / `emotion_shift_line`
  instead of inventing IDs; the K1 test covers all four exported files.
- Tier and month source: the event-system range artifact line must carry `speech_tiers` (ascending subset of
  polite/casual) and `event_month` (`YYYY-MM`), bound by its `input_hash` (requested from event-system). Until a line has
  both, `packet` refuses a cast that needs tiers with `ERROR P015: no speech tiers/month for <beat_id> <cast_id>`. The tool
  never derives month from `event.not_before` or relation from anything; `relation` stays NULL until EV38.
- Emotion score rules move into the content table: add `emotion.allowed_deltas TEXT NOT NULL CHECK(json_valid(...))` (JSON
  list ⊆ [-5,0,5]) in 011, seeded for the seven rows from mbti 04 §1.2 (sulk [-5], jealousy [0], hurt [-5], disappointment
  [0], wariness [-5,0,5], flutter [5], moved [5]). `tag_status` reads it; the hard-coded table in agentq is removed. A new
  emotion row (e.g. flustered, anger) must state its allowed deltas when it is added (mbti-criteria owns the values).
- Voice result: the adapter takes voice-rules `miyeonsi.voice_check_result.v1` per tier (README §6.3). `voice_status` is the
  worst `verdict` across tiers (pass < warn < fail); `voice_findings_json` stores `{tier: issues}`; add
  `candidate.voice_checker_version`. Profile id and sha256 stay on `agent_run` (README §6.4).
- Seed write decides effect rows by event kind: legacy events write the effect as today; template events write none (R4).
- The queue upgrade 2→3 refuses rows it cannot map losslessly (I007), keeping the original file and backup.

## 6 Implementation review (db-schema session, 2026-11-25)

Implemented by Grok 4.6 xhigh (no shell). Reviewer ran everything and fixed:
- Structural: migration 003 tokenised through the live `TOKEN_FIELDS`, which F20 extended with `line_variant`, so every
  chain from v1 failed (27 tests). Migrations must keep the behaviour of their own version: added the frozen
  `TOKEN_FIELDS_V003` that 003 uses; `TOKEN_FIELDS` may keep growing for export and impact.
- `seedwrite.is_template_event` treated `choice_family='personality'` as a template event and skipped the affection effect
  — an invented marker that R4 forbids (personality choices in legacy events would have lost their effect). Removed; the
  legacy path is used until event-system supplies a typed marker. The R4 contract test caught it.
- Grok wrote an empty `db/seed/line_variant.jsonl` by hand (seed edited outside migrations); removed, 011 creates it.
- `emotionTag` given as a list crashed with TypeError instead of F016; `impact` lacked `line_variant` in its key map;
  missing `pathlib` imports in two test files; a voice test reused one (input_hash, sample) for four runs (I001 by design).
- Added from event-system ee75af2: `template_beat.focus_from_beat_id` (NULL = previous beat; F169 `@focus` reads it) and
  packet `relation` taken from the range artifact line, cross-checked with `cast.relation` when set (P016).
Results: 125 tests pass; real seed `migrate.py` 11→12 then NOOP; `yeardb.py check` byte-identical for year.json and the
three actor JSON files; emotion rows carry `allowed_deltas`; `cast.relation` NULL; `line_variant` empty; `local_verify.sh`
passes.
- Error-code rename (PR 5 preparation): the line-variant build checks are `L001`–`L003` (were V001–V003), because
  V001/V002 already mean "Python/SQLite too old" (CHANGE_MGMT C7). Same conditions, new codes.
