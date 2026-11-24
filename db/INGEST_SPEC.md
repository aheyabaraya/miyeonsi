# Agent ingest — implementation specification

Status: REVIEWED, ready for implementation (2026-11-25). Skeleton by the db-schema session; details
filled in by Codex (Sol, `gpt-6-sol`, effort medium, loom-agent run `63cf01b1-0d30-4b6d-b0a4-2529411532e9`,
receipt `model_identity=unverified`); reviewed and amended by the db-schema session (§11 lists the
review changes). Grok 4.6 (effort xhigh) implements it; the db-schema session reviews the code and
runs the tests. Design rationale and Founder decisions: [INGEST_DESIGN.md](INGEST_DESIGN.md) (Korean).

Read first: `docs/plans/2026-11-25-commander-context.md`, `docs/plans/2026-11-25-event-system-master-plan.md`,
`db/INGEST_DESIGN.md`, `db/agent_schema.sql`, `db/schema.sql`, `db/README.md`, `db/tools/yeardb.py`,
`/Users/yuminseog/loom_hq/miyeonsi/docs/plans/2026-11-25-maintainability-review.md` (context only: its M1, M3 and M5
are NOT applied in v1 pending Founder confirmation; M4 means the voice registry path points at the machine voice
profile file, not a prose .md).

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
db/tools/yeardb.py              ONLY add 'content_provenance' to CONTENT_TABLES (after 'ending'); export ignores it
db/agent_registry.json          persona/voice/execution registry (§3); ships with empty persona/voice arrays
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
db/prompts/heroine_reaction.v1.md   prompt template (placeholders only; text: request one JSON object matching §5, three reactions in packet option order, persona section citations, and no prose or invented facts)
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
| `agentq.py review verify [--seed-dir DIR]` | Cross-check `content_provenance.jsonl` against agent.db: every provenance row points to an `approved` candidate with the same run_id/input_hash, every approved candidate whose seed was written has its rows, seed row bytes match the candidate text/delta | 0 consistent, 1 mismatches listed as `MISMATCH <kind> <detail>` |

`--runs-dir` default: `/Users/yuminseog/loom_hq/.work/agent-runs`.
Exact CLI presentation (UTF-8, LF, stdout on success; errors `ERROR <code>: <message>\n` on stderr):

- `review list` prints `ID\tSTATUS\tEVENT\tBEAT\tOPTION\tCAST\tVOICE\tSCORE\tAGENT\tRULE\tTRAP\n`, then one tab-separated row per candidate ordered by `candidate_id ASC`. `RULE` is `-` for NULL, `TRAP` is `-` for NULL; all other cells use the stored value. Filters are exact equality, and an empty result prints only the header. `--status` accepts `pending|approved|rejected|superseded`; invalid filters exit 1.
- `review show ID` prints exactly these lines, in order: `ID: <integer>`, `Run: <run_id>`, `Status: <review_status>`, `Slot: <event_id> / <beat_id> / <option_id> / <cast_id>`, `Situation: <packet.situation>`, `Option: <option text>`, `Line: <edited_text if non-NULL else line_draft>`, `Voice: <effective status>`, `Voice findings: <canonical JSON array>`, `Score: agent=<agent_delta> rule=<rule_delta or -> status=<score_status>`, `Trap: <rule_trap_id or ->`, `Rationale: <canonical JSON array>`. A missing ID exits 1 with `ERROR R001: candidate not found: <ID>`.
- Other successful mutations print `APPROVED <ID>`, `REJECTED <ID>`, `EDITED <ID> voice=<status>`, or `PROPOSED_TRAP <ID>` once per affected ID in numeric order. `approve --clean` prints `APPROVED_COUNT <n>` after its ID lines. `approve` without `--write-seed` then prints `SEED_PREVIEW <canonical JSON object>`, one line per would-be seed row, sorted by table name then primary key. `--write-seed` first prints `WARNING: seed is content authority; commander approval is required for the real repository.` to stderr. Authority gate: when the target seed directory is the repository's `db/seed`, `--write-seed` refuses with `ERROR R004: seed authority not switched (set MIYEONSI_SEED_AUTHORITY=db-seed after the commander's decision)` unless env `MIYEONSI_SEED_AUTHORITY == 'db-seed'`. Tests use a temporary seed directory passed with `--seed-dir`, which is not gated.
- `--actor` is a global optional string, default `getpass.getuser()`; reject empty or whitespace-only values. Store it in every `review_log.actor`. `--sample` defaults to integer 0 and rejects negatives.
- `packet` prints `CACHED <run_id>\n` or `NEW <64 lowercase hex input_hash>\n`; `ingest` prints `INGESTED <run_id> candidates=3\n`, `ALREADY_INGESTED <run_id>\n`, or `FORMAT_FAILED <run_id> <F-code>: <message>\n` (exit 2). `reject`, `edit`, and `propose-trap` use the lines above. `export-trap-proposals` prints `EXPORTED <n> <FILE>\n` and writes one canonical JSON object per `propose_trap` log ordered by `log_id`: `{"logID":integer,"candidateID":integer,"eventID":string,"beatID":string,"optionID":string,"castID":string,"agentDelta":integer,"ruleDelta":integer|null,"ruleTrapID":string|null,"note":string,"actor":string,"at":string}`. Reject missing/empty note; never mutate candidate score or trap ID.
- Approval is all-or-nothing over the selected IDs: sort unique IDs ascending, require each `pending` or `approved` with rule delta present and effective voice `pass|warn`, check that a supplied `--write-seed` can stage every row, then supersede prior approved slot occupants, set `approved_delta=rule_delta`, append `supersede` and `approve` logs, and commit. An already approved ID returns `APPROVED <ID>` without a duplicate log; `--write-seed` still writes its rows if their provenance is absent, and is a no-op if their provenance and bytes already match. A rejected or superseded ID needs an explicit `reopen` operation (not exposed by v1 CLI), so this command refuses it. `--clean` considers pending candidates only, filters `voice_status='pass'` and `score_status='match'`, sorts by candidate ID, and if multiple candidates share a slot selects the greatest candidate ID, so one bulk operation cannot approve competing rows. Each refusal is `ERROR R002: approval refused for candidate <ID>: <reason>`; the entire selection remains unchanged.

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
`db/agent_registry.json` (shape: `{"persona":[{"castID":"cast.synthetic","id":"persona.synthetic","version":"v1","path":"db/personas/synthetic.md"}],"voice":[{"castID":"cast.synthetic","id":"voice.synthetic","version":"v1","path":"db/voices/synthetic.md"}],"execution":{"host":"native-grok","provider":"grok","model":"grok-4.6","effort":"high"}}`; arrays have exactly one selected record per cast and paths are repository-relative regular files; reject absent, ambiguous, escaping, or unreadable paths; sha256 is computed from file bytes,
never trusted from the registry). The `voice` path names the machine-readable voice profile that the voice-rules validator reads (maintainability review M4); the persona path names the persona file that carries the `{#section-id}` anchors.

## 4 Packet (packetSchemaVersion 1)

Minimum fields: `eventID`, `beatID`, `beatPhase` (entry|development|ending), `situation` (text),
`situationTag` (nullable), `location` ({id, origin, sourcePage}), `castID`, `presentCastIDs`,
`stateKinds` (which compressed state the beat reads), `options` (exactly 3: {optionID, text, pole|null}).

Source in v1: the existing content tables (`event`, `choice`, `choice_option`, `choice_option_appeal`,
`event_cast_binding`). Until `beat` exists, `beatID = eventID + '.choice'` and `beatPhase = 'development'`.
Full packet object (no additional keys): `packetSchemaVersion: 1` (integer), `eventID: string`, `beatID: string`, `beatPhase: "development"`, `situation: nonempty string`, `situationTag: string|null`, `location: {id:string|null, origin:string|null, sourcePage:integer|null}`, `castID: string`, `presentCastIDs: string[]`, `stateKinds: string[]`, `state: object`, `options: [{optionID:string,text:nonempty string,pole:string|null}]`. Use `event.event_id`; require one `choice` row, then exactly three `choice_option` rows sorted `(display_order,option_id)` and unique IDs. `choice_option_appeal.pole` supplies pole, absent appeal supplies null. `event_cast_binding(role='active')` supplies `presentCastIDs` ordered `(seq,cast_id)`; require requested cast present and `cast` row with `speaker_id`. The legacy event has no situation, tag, location, or beat state columns: use `event.purpose` if nonblank, else `event.title`, as `situation`; use null for tag/location values, `[]` for stateKinds, `{}` for state. Do not infer creative data from `event.extra_json`. `eventID + '.choice'` and `development` apply only while beat is absent. Refuse zero, two, four, or more options before writing either output file, with `ERROR P003: choice requires exactly 3 options: <eventID> (found <n>)`. Reject absent event/choice/cast/active binding, duplicate display order, or blank option text with `P001`, `P002`, `P004`, `P005`, `P006` respectively. A cast with no persona or no voice record in the registry is `P007: no persona/voice registered for cast <castID>`. Build `packet.json` as `{"inputHash":<64 lowercase hex>,"sampleIndex":<integer>,"bundle":<§3 bundle>}`; all three values are verified again at ingest. Render `prompt.md` from the template by substituting JSON-encoded packet/persona/voice content and the hash; reject unresolved placeholders. Write both to temporary files in `DIR`, then replace atomically only after all validation succeeds. Behaviour when a choice
has ≠ 3 options (must refuse: packet only for 3-option choices, matches Founder rule F1).

Synthetic packet object example (the `packet` member of `packet.json`; the actual hash is computed from the complete bundle):

```json
{"packetSchemaVersion":1,"eventID":"ev.synthetic","beatID":"ev.synthetic.choice","beatPhase":"development","situation":"Synthetic situation.","situationTag":null,"location":{"id":null,"origin":null,"sourcePage":null},"castID":"cast.synthetic","presentCastIDs":["cast.synthetic"],"stateKinds":[],"state":{},"options":[{"optionID":"ev.synthetic.choice.a","text":"Synthetic option A","pole":"E"},{"optionID":"ev.synthetic.choice.b","text":"Synthetic option B","pole":"I"},{"optionID":"ev.synthetic.choice.c","text":"Synthetic option C","pole":null}]}
```

## 5 Agent output (outputSchemaVersion 1)

Shape is fixed by INGEST_DESIGN §4. Extraction: the agent's final text (concatenated `type: text`
events from `events.jsonl`) must contain exactly one JSON object, either the whole text or one
```` ```json ```` fenced block.
Extraction and format validation (first failing code wins in this order; emit `[{"code":"Fnnn","message":"..."}]` into `format_errors_json`):

1. Read receipt and `events.jsonl` from the exact `<runs-dir>/<run_id>` directory; reject a run ID containing separators, `..`, or control characters. Agent text is chosen by `receipt.provider`: `grok` → concatenate `data` from every `{"type":"text","data":string}` event in line order, without separators; `codex` → the `text` of the LAST `{"type":"item.completed","item":{"type":"agent_message","text":string}}` event (observed format, run `afad1294-6071-4551-b6a2-6d03524e7f6d`). Any other provider is an operational error (exit 1). Other event types are ignored. A missing or invalid receipt/events file is an operational error (exit 1, no row); an empty concatenation is `F001: no agent text`.
2. Strip surrounding whitespace. Accept either an entire JSON object or one entire fenced block beginning with three backticks followed by `json` and LF, ending in three backticks, with only whitespace outside. A second fence, prose, trailing JSON, array root, or multiple objects is `F002: expected exactly one JSON object`. A JSON decode error is `F003: invalid JSON`. Reject duplicate JSON keys at any depth as `F004: duplicate JSON key: <key>`. Reject NaN/Infinity.
3. Require exact object keys `outputSchemaVersion,packetHash,castID,beatID,reactions`; each reaction requires exact keys `optionID,reactionClass,affectionDelta,line,otherHeroines,emotion,rationale`. Missing/extra key or wrong primitive type is `F005: output shape mismatch: <JSON path>`. Boolean is never an integer. Require exactly three reaction objects.
4. Compare `outputSchemaVersion` as integer 1 (`F006: unsupported outputSchemaVersion`); `packetHash` to independently recomputed input hash (`F007: packetHash mismatch`); `castID` to packet cast (`F008: castID mismatch`); `beatID` to packet beat (`F009: beatID mismatch`). Compare option IDs as a multiset and reject duplicate/missing/extra IDs (`F010: optionID set mismatch`). Require each `affectionDelta` integer in `{-5,0,5}` (`F011: invalid affectionDelta`), each `reactionClass` in `match,opposite,neutral,sulk,unexpected` (`F012: invalid reactionClass`), and each `line` nonblank after stripping (`F013: empty line`). Preserve original line text.
5. Require `rationale` to be a nonempty list of strings of form `persona:<personaID>#<sectionID>`, with the exact packet persona ID and a section ID present in the selected persona file's explicit section-ID inventory (`F014: unknown persona section: <ref>`). Do not guess section IDs from prose headings. Inventory contract (requested from mbti-criteria): a persona file declares sections only through explicit Markdown anchors `{#section-id}` at the end of a heading line, regex `\{#([a-z0-9][a-z0-9._-]*)\}\s*$`; the inventory is the set of those IDs. Duplicate anchors in one file are an operational error (exit 1). A persona file with zero anchors is an operational error (exit 1), so nothing ingests until real persona files exist. Require `otherHeroines` and `emotion` each to be JSON arrays (`F015: otherHeroines must be a list`, `F016: emotion must be a list`); store canonical JSON without interpreting their elements.
6. Require `receipt.run_id == --run-id`, `exit_code` exactly integer 0, `status == 'provider_completed'`, and `provider_completion == true`; failures are `F017: receipt run or completion mismatch`. Compare `receipt.model` and `receipt.effort` to bundle execution, and also compare `receipt.provider`; any mismatch is `F018: execution binding mismatch`. Store `receipt.exact_model_match` as nullable 0/1, never as a format gate: the observed receipt has `model='grok-4.6'`, `requested_model='grok-4.6'`, `reported_model_ids=['grok-4.6-build']`, `exact_model_match=false`, `exit_code=0`, and `status='provider_completed'`. `exact_model_match=false` means the reported ID did not exactly equal the requested alias; it does not itself mean execution failed. `receipt` has no host field, so host must be pinned by the packet/operator, not asserted as receipt-verified.

On any F-code, insert exactly one `agent_run` with `format_status='failed'`, `raw_output_json` equal to the verbatim concatenated text, its UTF-8 SHA-256, one format error, and no candidates; exit 2. On valid output, insert one candidate per reaction, in packet option order, within the same transaction. Preflight packet integrity, registry bytes and adapters before the transaction; never reuse a failed run as a cache hit.

Ingest order: (1) open queue and check `run_id` existence inside a transaction; if present, return `ALREADY_INGESTED` without rereading packet or run artifacts. (2) For a new ID, verify packet `inputHash`, sample, bundle, and on-disk persona/voice/prompt hashes; reject tampering with exit 1 and no row. (3) Read receipt/events, apply F checks, and either insert the failed run or run all three checks and insert the successful run plus candidates before commit. On an existing successful cache key with a different run ID, refuse with exit 1 rather than overwriting the first run. All database mutations for one ingest use one transaction.

Summary of the required format checks (from the skeleton): not JSON / multiple objects, wrong schema version, `packetHash` ≠ input_hash, castID ≠ packet, option ID
set ≠ packet option set (missing, extra, duplicate), delta ∉ {-5,0,5}, reactionClass not in enum,
empty line, rationale cites a persona section ID not present in the persona file,
`otherHeroines`/`emotion` not lists. Receipt checks: `exit_code == 0`, model/effort equal to the packet's
execution block; `exact_model_match` is recorded, not enforced (confirmed: observed receipt uses a requested model alias and reports a build ID while `exact_model_match` is false and provider completion is true).

Synthetic output example (`packetHash` is substituted with the actual computed 64-character hash):

```json
{"outputSchemaVersion":1,"packetHash":"<computed inputHash>","castID":"cast.synthetic","beatID":"ev.synthetic.choice","reactions":[{"optionID":"ev.synthetic.choice.a","reactionClass":"match","affectionDelta":5,"line":"Synthetic line A","otherHeroines":[],"emotion":[],"rationale":["persona:persona.synthetic#love.approach"]},{"optionID":"ev.synthetic.choice.b","reactionClass":"opposite","affectionDelta":-5,"line":"Synthetic line B","otherHeroines":[],"emotion":[],"rationale":["persona:persona.synthetic#love.approach"]},{"optionID":"ev.synthetic.choice.c","reactionClass":"neutral","affectionDelta":0,"line":"Synthetic line C","otherHeroines":[],"emotion":[],"rationale":["persona:persona.synthetic#love.approach"]}]}
```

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
- Test stubs are injected as Python callables (no external modules): voice stub returns one `{"ruleID":"VOICE_STUB","severity":"warning","span":[0,0],"message":"voice validator unavailable"}` finding; deterministic rule stub maps `(option_id,cast_id,beat_id,state)` from a fixture dictionary to `(delta,trap_id)` and returns `(None,None)` for unknown keys. Production `--voice-stub` uses the same warning and cannot claim `pass`; never activate test rule stubs via CLI. Validate adapter return types, delta membership, trap ID type, finding fields, and spans (`0 <= start <= end <= len(text)`); adapter errors exit 1 with no partial transaction.
- Build `state` only from the packet's `stateKinds`: require a `state` object whose keys exactly equal `stateKinds`, with each value JSON-compatible and loaded from an explicit operator-supplied state snapshot. For legacy packets both are empty (`[]`, `{}`). Reject nonempty `stateKinds` until event-system defines the snapshot source and names; never synthesize current gameplay state or silently use defaults. Record this missing producer in NOTES.
- For each reaction, call `validate_voice(line, voice.id, voice.version)` and the rule adapter with `(optionID, castID, beatID, state)`. Store all returned findings as canonical JSON. Set `score_status='no_rule'` when delta is NULL, otherwise `match` iff the integer equals the agent delta and `mismatch` otherwise. Store only the adapter's trap ID; require trap ID NULL when delta is NULL. Never compute a score from `reactionClass` or approve the agent delta. Editing calls the same validator on `edited_text` and overwrites `edited_voice_status` only after validation succeeds; an empty edit is refused.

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
Seed mapping and safe replacement:

1. `seed_row_key` is canonical JSON of an object containing only the primary key, for example `{"line_id":"ev.synthetic.choice.a.agent.cast.synthetic.001"}` and `{"effect_id":42}`. Provenance rows are stored in `content_provenance.jsonl`; its own rows do not get provenance. The `event_line` row has exactly schema columns: `line_id`, `event_id`, `section='response'`, `option_id`, `reason_variant=null`, `seq`, `speaker_id`, `text`, `text_key=line_id`, `condition_id=null`. The `effect` row has `effect_id`, `option_id`, `on_complete_event_id=null`, `seq`, `kind='affection'`, `scope=null`, `cast_id`, `amount=approved_delta`, and all flag/clue/value fields null.
2. Read all three JSONL files and verify exact schema column sets. For the slot, find existing rows by provenance `candidate_id`; only those rows may be replaced. If any affection effect for `(option_id,cast_id)` lacks matching provenance, fail before writing. Likewise refuse a collision on generated `line_id` that lacks provenance. The previous approved candidate must be the one being superseded; do not delete unrelated agent rows.
3. Allocate each new `seq` as the smallest nonnegative integer unused by any surviving row in its unique scope: event lines use `(event_id,'response',option_id,null)`; effects use `option_id`. Reuse the superseded row's sequence if available after removal. Allocate new integer `effect_id = max(all existing effect_id)+1` (or 1 if empty), unless replacing a provenance-owned effect, in which case preserve its ID. Sort complete rows by their table PK as `yeardb.write_seed` does. Timestamp `approved_at` in UTC RFC 3339 (`YYYY-MM-DDTHH:MM:SSZ`).
4. Stage exact new bytes for all touched seed files in the same filesystem and a private backup of their previous bytes/missing state. Validate the staged complete seed directory with `yeardb.load_seed`, `yeardb.check_rules`, and provenance references. Then atomically replace each touched file and run the same checks against the final directory. If any check or replace fails, restore all prior bytes/missing state using atomic replacement, leave the approval transaction uncommitted, and exit 1. Use one process lock around read→stage→replace→queue commit to prevent concurrent writers. Crash recovery (v1): the queue commit is the LAST step. `review approve --write-seed` first runs the `review verify` check and refuses (`ERROR R003: provenance and queue disagree; run review verify`) while any mismatch exists. Repair is manual in v1: the operator restores the seed files from git or completes the approval; `review verify` must then report consistent.
5. Rollback fixture: start with effect ID 41 and event line seq 2; inject a missing `speaker_id` in the staged line, assert FK failure, byte-identical originals for all three files, unchanged candidate/review_log rows, and no orphan temp file. Repeat with an injected failure after the first file replacement to exercise restoration.

## 8 Tests (must exist and pass)

Concrete shared fixture: use a temporary `content.db` built from minimal synthetic rows: `event_id='ev.synthetic'`, one choice `choice_id='ev.synthetic.choice'`, three options `ev.synthetic.choice.a|b|c` with display orders 0|1|2 and poles `E|I|null`, `cast_id='cast.synthetic'`, `speaker_id='speaker.synthetic'`, one active and one effect_target binding, and synthetic text `Synthetic option A|B|C`. Stub persona inventory contains `persona.synthetic#love.approach`; voice profile bytes and prompt bytes are fixed in temp files. Use a temporary `agent.db`, runs directory, and seed directory. Base output: version 1, matching packetHash/castID/beatID, reactions in a,b,c order with classes `match,opposite,neutral`, deltas `5,-5,0`, lines `Synthetic line A|B|C`, empty otherHeroines/emotion arrays, and rationale `["persona:persona.synthetic#love.approach"]`. Base receipt uses `run_id='run.synthetic.1'`, `exit_code=0`, `status='provider_completed'`, `provider_completion=true`, `model='grok-4.6'`, `provider='grok'`, `effort='high'`, `exact_model_match=false`. Assert exact stdout/stderr and exit code for each CLI case. In addition to the numbered minimum below, run a table of one mutation per F001–F018, checking the specified error code, one failed run, zero candidates, and no cache hit. Use synthetic strings only.

Concrete assertions for the numbered cases: (1) permute object key insertion order, then alter one persona byte, one voice byte, model `grok-4.6`→`grok-4.7`, effort `high`→`xhigh`, and sample 0→1; only sample leaves the hash equal. (2) ingest `run.synthetic.1` successfully, then packet sample 0 returns `CACHED run.synthetic.1`; an F011 run at sample 1 yields `NEW <hash>` on the next packet. (3) ingest the same ID twice and compare counts of `agent_run`, `candidate`, `review_log`. (4) for each F-code use a fresh run ID and mutate exactly the relevant field or receipt. (5) voice stub returns an error finding for `Synthetic line A`; explicit approval fails, edit to `Synthetic corrected line A` returns pass and approval succeeds. (6) stub returns rule 5 while agent says -5; inspect mismatch, approve and assert `approved_delta=5`; direct SQL attempt at -5 must fail. (7) stub returns `(-5,'trap.synthetic')` for option a and assert stored trap ID and approved -5 despite agent +5. (8) stub returns `(None,None)` and approval exits 1. (9) create pass/match, warn/match, pass/mismatch, and fail/match pending rows in distinct slots; `--clean` approves only the first. (10) approve candidate 1, then candidate 4 for the same slot; assert candidate 1 superseded and only its provenance-owned rows replaced. (11) add an authored affection effect for option a and cast.synthetic; seed write refuses and bytes stay equal. (12) compare seed bytes before a preview, then write and run `yeardb.load_seed` plus export checks on the staged seed. (13) SQL UPDATE and DELETE on `review_log` each raise `sqlite3.IntegrityError` with `review_log is append-only`. (14) run the existing `yeardb.py check` in the read-only source checkout before any generated seed modifications; expect exit 0. Add a schema guard test: setting `approved_delta=NULL` and `edited_text` nonnull with `edited_voice_status=NULL` must be rejected by the adjusted `agent_schema.sql` CHECKs.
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
15. `review verify` reports a mismatch after deleting one provenance row in the temp seed, and `approve --write-seed` then refuses with R003.
16. `--write-seed` against the repository `db/seed` path without `MIYEONSI_SEED_AUTHORITY` refuses with R004 and changes nothing.
17. ingest of a codex-format events file (`item.completed`/`agent_message`) extracts the last message.
18. persona file with zero `{#id}` anchors or a duplicate anchor → exit 1, no row.

## 9 Out of scope (v1)

Launching agents, `beat`/`appearance_rule`/emotion/trap content tables (shapes pending event-system and
mbti-criteria), exporting new tables to `year.json`, Ren'Py changes, fixing the 9 three-option violations,
editing `docs/DECISIONS.md`.

## 10 Acceptance

All §8 tests pass with `python3`; `yeardb.py check` passes; `scripts/local_verify.sh` default mode passes;
no change under `renpy/phase3-year-runtime/game/`; the diff touches only files listed in §1 plus doc updates
(`db/README.md`, `db/INGEST_DESIGN.md` status lines).

## 11 Review changes by the db-schema session (2026-11-25)

- Status header rewritten (Codex's token replacement had damaged it); dangling skeleton fragment in §5 labelled as a summary.
- `agent_schema.sql` CHECKs fixed for NULL (Codex NOTES item 3, confirmed: approval with NULL `approved_delta` and an
  edited line without re-validation were both accepted before the fix). Uses `IS`/`IS NOT`/`coalesce`.
- §1: `yeardb.py` may only gain `content_provenance` in `CONTENT_TABLES`; `db/agent_registry.json` added (NOTES items 1–2).
- §5: agent text extraction by provider (grok `type:text`; codex last `agent_message`), from observed runs.
- §5: persona section inventory contract = `{#section-id}` heading anchors (NOTES item 6, rationale part).
- §2/§7: `review verify`, R003 refusal while provenance and queue disagree; manual repair in v1 (NOTES item 8).
- §7: R004 authority gate on the repository seed (NOTES item 9; the commander owns the cutover decision).
- §4: P007 for a cast without registry records.
- §8: tests 15–18.
- Still open (not blocking v1): non-empty `stateKinds` producer (event-system), real persona/voice files (mbti-criteria,
  voice-rules), host is pinned by the registry/operator because receipts carry no host (NOTES items 5 and 7).

## 12 F15 amendment — emotion is a tag, branches only on designated beats (2026-11-25, skeleton)

Source: master plan F15 (Founder, 2026-11-25) and `docs/research/mbti/04-emotions-and-traps.md` §1 (mbti-criteria
commit 63a120e). Implement after the change-management implementation lands (same files). `TODO(codex)` marks the
parts Codex fills before review.

- E-1 Output: replace the reaction key `emotion` (list) with `emotionTag`: `null` or exactly one of
  `sulk|jealousy|hurt|disappointment|wariness|flutter|moved`. `outputSchemaVersion` becomes 2; version 1 outputs are
  rejected with F006 (no v1 compatibility path is needed: no real runs exist yet). F016 becomes
  `F016: invalid emotionTag`.
- E-2 Queue: `candidate.emotion_json` → `candidate.emotion_tag TEXT NULL CHECK(emotion_tag IN (…7…))`, plus
  `candidate.tag_status TEXT NOT NULL CHECK(tag_status IN ('ok','conflict','no_rule'))`. Allowed rule scores per tag
  (04 §1.2): sulk −5; jealousy 0; hurt −5; disappointment 0; wariness any; flutter +5; moved +5; NULL any.
  `tag_status` compares the tag with **rule_delta** (never agent_delta): no rule → `no_rule`, compatible → `ok`, else
  `conflict`. Approval CHECK: an approved candidate must have `tag_status='ok'`. The reviewer's fix for a conflict is
  `review edit-tag ID --tag T|none` (re-evaluates `tag_status`, logs action `edit_tag`).
  Context-only conditions (jealousy needs the favoured heroine at affection ≥ 40; wariness needs start affection 0 and a
  first meeting) are NOT checked here; the rule adapter owns them.
- E-3 Branch rows: a packet carries `branchKey`: canonical JSON object of the values the beat reads (empty `{}` for
  ordinary beats). Keys ⊆ `memory|emotion|stage`, at most 2 keys (else `P010: beat reads more than two states`);
  `emotion` value is one tag or `none`; `stage` ∈ 0|20|40|60|80; `memory` is a declared memory flag ID with true/false.
  `branchKey` is part of the packet and therefore of the input hash. `candidate.branch_key TEXT NOT NULL DEFAULT '{}'`
  joins the slot: UNIQUE/approved-slot index and provenance slot become (event, beat, option, cast, branch_key).
  One packet per branch value; no packets per emotion for non-designated beats (F15 (1)).
- E-4 Appearance: no per-combination rows. `presentCastIDs` comes from the event's entry appearance (event-system);
  until that table exists, from `event_cast_binding(role='active')` as today.
- E-5 Score: unchanged rule — the approved delta is the rule delta. For template events no effect row is written (R4).
- E-6 Seed: the approved tag is written with the response line. Column `event_line.emotion_tag` (nullable, same CHECK)
  is added to `db/schema.sql` via a seed migration in the change-management chain (next free number); export to
  year.json ignores it until runtime-contract defines rendering (K1 byte identity holds because existing rows are NULL).
- E-7 Tests: tag enum (F016), each tag × each rule score → ok/conflict, approval refused on conflict, edit-tag fixes it,
  branchKey with 3 keys → P010, two packets differing only in branchKey have different hashes and both ingest into
  distinct slots, legacy `{}` slots unchanged.

TODO(codex): exact column order and migration number; `edit-tag` CLI output and error codes; how `stage`/`memory`
branch values are declared on a beat before event-system's beat table exists (proposal: refuse non-empty branchKey
with P011 until then, keeping the code path tested via fixtures only); review list/show columns for tag and branch.
