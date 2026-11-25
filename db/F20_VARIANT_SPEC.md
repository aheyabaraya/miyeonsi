# F20 speech-tier variants — implementation specification (skeleton)

Status: SKELETON by the db-schema session, 2026-11-25. `TODO(codex)` sections are filled by Codex (Sol, `gpt-6-sol`,
medium); the db-schema session reviews; Grok 4.6 (xhigh) implements after the F23 implementation lands (same files);
the db-schema session runs and reviews.
Decisions: [F16_SCHEMA_DESIGN.md](F16_SCHEMA_DESIGN.md) J6 and J6a (Korean): two tiers only, `polite` (해요체) and
`casual` (반말); 애교 is decoration inside casual lines, no row. Review of the game file format:
[YEAR_JSON_REVIEW.md](YEAR_JSON_REVIEW.md). Voice contract: voice-rules `docs/design/voice/README.md` §3.1 LineContext,
§3.7–3.8, `check_variants` (branch `claude/voice-rules-da9141`, commit 9cfee0d and later).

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
TODO(codex): exact DDL, table rebuilds and column positions, error messages, ordering.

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
TODO(codex): exact packet/output shapes, error codes, upgrade algorithm, review list/show changes, prompt template v3.

## 3 Tests (minimum)

1. Chain v1 → 12 from the frozen fixture with K1 byte identity and NOOP rerun.
2. V001–V003 on crafted fixtures; emotion FK accepts a new `emotion` row and rejects an unknown tag.
3. Packet month/relation/speechTiers; output with missing/extra tier → format failure; check_variants stub results.
4. Seed write of a two-tier approval: base row + one variant + provenance; preview without write.
5. agent.db upgrade 2 → 3 keeps runs and logs.
TODO(codex): concrete fixtures and expected outputs.

## 4 Out of scope

Exporting variants to the game (runtime-contract text table), runtime tier selection, assigning `cast.relation` values
(EV38), voice files, the term-dictionary bulk rename of older docs.
