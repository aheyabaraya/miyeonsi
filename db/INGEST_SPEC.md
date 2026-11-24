# Agent ingest — implementation specification (skeleton)

Status: SKELETON by the db-schema session, 2026-11-25. Sections marked `TODO(codex)` are to be
filled in by Codex (Sol, `gpt-6-sol`, effort medium). The db-schema session reviews the filled
spec; Grok 4.6 (effort xhigh) then implements it; the db-schema session reviews the code and runs
the tests. Design rationale and Founder decisions: [INGEST_DESIGN.md](INGEST_DESIGN.md) (Korean).

Read first: `docs/plans/2026-11-25-commander-context.md`, `docs/plans/2026-11-25-event-system-master-plan.md`,
`db/INGEST_DESIGN.md`, `db/agent_schema.sql`, `db/schema.sql`, `db/README.md`, `db/tools/yeardb.py`.

## 0 Rules that must not be broken

- R1 The game never opens SQLite. Nothing here changes `renpy/phase3-year-runtime/game/**`, `year.json`,
  or save structures.
- R2 The final affection delta is always the rule-table value (`rule_delta`), which already includes the
  trap swap. A trap is a predefined 교차 주의 entry (`heroine_trap`), never an agent opinion.
  An agent score that differs is only flagged (`score_status = 'mismatch'`).
- R3 Same input bundle + same sample index never calls the agent twice (cache key in `agent_run`).
- R4 Ingesting the same `run_id` twice is a no-op. Every ingest is one SQLite transaction.
- R5 A candidate whose effective voice status is `fail` cannot be approved. A reviewer edit is
  re-validated before approval.
- R6 `review_log` is append-only (triggers in `agent_schema.sql`).
- R7 Approved content goes to `db/seed/*.jsonl` only through `review approve --write-seed`, and every
  written seed row gets a `content_provenance` row. Without `--write-seed` the command prints the rows
  it would write and changes nothing in git-tracked files.
- R8 Host Python 3 standard library only (no `jsonschema`, no `pydantic`). Same style as `yeardb.py`.
- R9 No secrets, no network calls. The tool does not launch agents; the operator runs `bin/loom-agent`.
- R10 Missing sibling contracts never pass silently (see §6).

## 1 Files

```
db/agent_schema.sql             queue schema (exists; adjust only if the spec requires, and say why)
db/schema.sql                   add table content_provenance (§7)
db/tools/agentq.py              CLI entry: packet | ingest | review
db/tools/agentq/__init__.py
db/tools/agentq/store.py        open/create agent.db, schema bootstrap, transactions
db/tools/agentq/hashing.py      canonical JSON + input hash
db/tools/agentq/packet.py       build scene packet + prompt file from content.db (via yeardb.build)
db/tools/agentq/output.py       extract + validate agent output (format check)
db/tools/agentq/contracts.py    voice validator + rule table adapters, stub adapters for tests
db/tools/agentq/ingest.py       ingest one run
db/tools/agentq/review.py       list/show/approve/reject/edit/propose-trap/export-trap-proposals
db/tools/agentq/seedwrite.py    approved candidate -> seed rows + provenance
db/tests/test_agentq_*.py       unittest, runnable as `python3 db/tests/test_agentq_x.py`
db/prompts/heroine_reaction.v1.md   prompt template (placeholders only; text TODO(codex))
```

Agent DB path: default `/Users/yuminseog/loom_hq/.work/miyeonsi-agent/agent.db`;
override with `--agent-db PATH` or env `MIYEONSI_AGENT_DB`. Created on first use from
`db/agent_schema.sql`. Tests always use a temp path.

## 2 Commands

| Command | Effect | Exit |
|---|---|---|
| `agentq.py packet --event E --beat B --cast C [--sample N] --out DIR` | Builds the packet, computes `input_hash`. If a successful run exists for `(input_hash, N)`, prints `CACHED <run_id>` and writes nothing. Otherwise writes `DIR/packet.json` and `DIR/prompt.md` and prints `NEW <input_hash>` | 0 / 1 on error |
| `agentq.py ingest --run-id R --packet DIR/packet.json [--runs-dir PATH]` | Reads `<runs-dir>/<R>/receipt.json` and the agent output, runs the three checks, writes `agent_run` (+ candidates if format ok) | 0 ingested or no-op, 1 error, 2 format failed (run recorded) |
| `agentq.py review list [--status S] [--event E] [--beat B] [--cast C]` | Table of candidates | 0 |
| `agentq.py review show ID` | Packet excerpt, agent line, voice findings, agent vs rule delta, trap applied | 0 |
| `agentq.py review approve ID... [--write-seed]` | Approve; supersede earlier approval of the same slot | 0 / 1 if any ID violates an approval rule (none applied) |
| `agentq.py review approve --clean --event E [--beat B] [--write-seed]` | Bulk approve candidates with `voice_status='pass'` and `score_status='match'` | same |
| `agentq.py review reject ID --note TEXT` | Reject | 0 |
| `agentq.py review edit ID --text TEXT` | Store `edited_text`, re-run voice check into `edited_voice_status` | 0 |
| `agentq.py review propose-trap ID --note TEXT` | Log `propose_trap`; no score change | 0 |
| `agentq.py review export-trap-proposals --out FILE` | JSONL of proposals for mbti-criteria | 0 |

`--runs-dir` default: `/Users/yuminseog/loom_hq/.work/agent-runs`.
TODO(codex): exact output formats (columns, ordering, wording) for list/show; `--actor` default.

## 3 Input hash

`input_hash = sha256(canonical(bundle))`, `canonical = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'))`.

Bundle (all required):
```
{ "packet": <packet object>,
  "persona":  {"id", "version", "sha256"},
  "voice":    {"id", "version", "sha256"},
  "prompt":   {"templateID", "sha256"},
  "outputSchemaVersion": 1,
  "execution": {"host", "provider", "model", "effort"} }
```
`sample_index` is NOT in the hash. Persona/voice file paths are resolved via `persona_version` /
`voice_profile_ref` rows when they exist; until then via a JSON registry file
`db/agent_registry.json` (TODO(codex): shape; must give id, version, path; sha256 is computed from file bytes,
never trusted from the registry).

## 4 Packet (packetSchemaVersion 1)

Minimum fields: `eventID`, `beatID`, `beatPhase` (entry|development|ending), `situation` (text),
`situationTag` (nullable), `location` ({id, origin, sourcePage}), `castID`, `presentCastIDs`,
`stateKinds` (which compressed state the beat reads), `options` (exactly 3: {optionID, text, pole|null}).

Source in v1: the existing content tables (`event`, `choice`, `choice_option`, `choice_option_appeal`,
`event_cast_binding`). Until `beat` exists, `beatID = eventID + '.choice'` and `beatPhase = 'development'`.
TODO(codex): full field list with types; how each field is read from content.db; behaviour when a choice
has ≠ 3 options (must refuse: packet only for 3-option choices, matches Founder rule F1).

## 5 Agent output (outputSchemaVersion 1)

Shape is fixed by INGEST_DESIGN §4. Extraction: the agent's final text (concatenated `type: text`
events from `events.jsonl`) must contain exactly one JSON object, either the whole text or one
```` ```json ```` fenced block.
TODO(codex): extraction algorithm; numbered error codes (`F001`…) for every format failure, at least:
not JSON / multiple objects, wrong schema version, `packetHash` ≠ input_hash, castID ≠ packet, option ID
set ≠ packet option set (missing, extra, duplicate), delta ∉ {-5,0,5}, reactionClass not in enum,
empty line, rationale cites a persona section ID not present in the persona file,
`otherHeroines`/`emotion` not lists. Receipt checks: `exit_code == 0`, model/effort equal to the packet's
execution block; `exact_model_match` is recorded, not enforced (TODO(codex): confirm against receipt semantics).

## 6 Sibling contracts (`contracts.py`)

```python
class Finding(TypedDict): ruleID: str; severity: Literal['error','warning']; span: list[int]; message: str
def validate_voice(text: str, profile_id: str, profile_version: str) -> list[Finding]   # voice-rules
def rule_delta(option_id: str, cast_id: str, beat_id: str, state: dict) -> tuple[int|None, str|None]
    # (delta incl. trap swap and emotion shift, applied heroine_trap id) — mbti-criteria / event-system
```
- Loaded from env `MIYEONSI_VOICE_VALIDATOR=module:function` and `MIYEONSI_RULE_TABLE=module:function`.
- Voice validator missing → ingest fails (exit 1) unless `--voice-stub`, which records `voice_status='warn'`
  with one finding `VOICE_STUB`. Rule table missing → `rule_delta=NULL`, `score_status='no_rule'`
  (ingest allowed, approval impossible by schema).
- `voice_status`: any error → `fail`; else any warning → `warn`; else `pass`.
- TODO(codex): stub implementations for tests; how `state` is built for the packet's `stateKinds`.

## 7 Approval → seed (`seedwrite.py`)

Add to `db/schema.sql`:
```sql
CREATE TABLE content_provenance (
  seed_table    TEXT NOT NULL,
  seed_row_key  TEXT NOT NULL,          -- canonical JSON of the PK values
  candidate_id  INTEGER NOT NULL,        -- agent.db candidate (no cross-DB FK)
  run_id        TEXT NOT NULL,
  input_hash    TEXT NOT NULL,
  approved_at   TEXT NOT NULL,
  PRIMARY KEY (seed_table, seed_row_key)
);
```
For one approved candidate (slot = option × cast):
- `event_line`: section `response`, `option_id`, speaker = the cast's `speaker_id`,
  `line_id = "<option_id>.agent.<cast_id>.001"`, text = `edited_text` or `line_draft`.
- `effect`: `kind='affection'`, `cast_id`, `amount = approved_delta`, next free `seq` for the option.
- If an authored (non-provenance) affection effect already exists for that option × cast → refuse (exit 1),
  never overwrite authored content. Superseding a previous agent approval replaces only rows whose
  provenance points to the superseded candidate.
- After writing, run `yeardb.load_seed` on the new seed (FK/CHECK must pass) — rollback the file writes on failure.
- Writing new seed rows changes the content authority (compile_year.py vs seed); the operator must have
  commander approval before using `--write-seed` on the real repository. Print this warning.
TODO(codex): seq allocation, `seed_row_key` format, atomic file replace strategy, rollback test.

## 8 Tests (must exist and pass)

TODO(codex): concrete cases with fixtures. Minimum list:
1. hash is stable across key order and changes when persona/voice/model/effort changes; sample excluded.
2. `packet` returns CACHED for an ingested ok run, NEW after only a failed run.
3. ingest twice same run_id → no-op, row counts unchanged.
4. each `F0xx` format error → run recorded with `format_status='failed'`, zero candidates, exit 2.
5. voice error → `fail`, cannot approve; edit → re-validated → approvable when pass/warn.
6. rule mismatch → cannot approve with agent delta (schema), approve with rule delta works.
7. trap applied by rule (stub) → `rule_trap_id` stored, approved delta = swapped rule delta.
8. no rule → approval refused.
9. bulk `--clean` approves only pass+match.
10. supersede: second approval of same slot marks first `superseded`, seed rows replaced via provenance only.
11. authored effect conflict → refused.
12. `--write-seed` then `yeardb.py` load passes; without the flag no tracked file changes.
13. review_log update/delete raise.
14. existing `python3 db/tools/yeardb.py check` still passes on the untouched repository seed.

## 9 Out of scope (v1)

Launching agents, `beat`/`appearance_rule`/emotion/trap content tables (shapes pending event-system and
mbti-criteria), exporting new tables to `year.json`, Ren'Py changes, fixing the 9 three-option violations,
editing `docs/DECISIONS.md`.

## 10 Acceptance

All §8 tests pass with `python3`; `yeardb.py check` passes; `scripts/local_verify.sh` default mode passes;
no change under `renpy/phase3-year-runtime/game/`; the diff touches only files listed in §1 plus doc updates
(`db/README.md`, `db/INGEST_DESIGN.md` status lines).
