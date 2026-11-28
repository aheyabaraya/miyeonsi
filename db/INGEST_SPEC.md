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
- R2 The final affection delta is always the rule-table value (`rule_delta`), including any predefined `type_trap` table value for the heroine role MBTI, beat situation tag, and option intent. A trap is a predefined 교차 주의 entry, never an agent opinion. An agent score that differs is only flagged (`score_status = 'mismatch'`).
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

## 4 Packet (packetSchemaVersion 2)

Minimum fields: `eventID`, `beatID`, `beatPhase` (entry|development|ending), `situation` (text),
`situationTag` (nullable), `location` ({id, origin, sourcePage}), `registryProvenance`, `castID`,
`presentCastIDs`, `stateKinds` (which compressed state the beat reads), `options` (exactly 3:
{optionID, text, pole|null, intentID|null, flow}).

Source: `event`, `choice`, `choice_option`, `template_beat`, `location`, `event_cast_binding`,
`registry_import`. `template_beat.situation_tag_id` supplies `situationTag` (null when the beat has
none). `template_beat.location_id` supplies `location.id` through the `location` row; `origin` and
`sourcePage` stay null because no content table stores them. `choice_option.intent_id` supplies each
option `intentID` (null when none). `choice_option.flow` supplies `flow`. `choice_option.appeal`
supplies pole; absent appeal supplies null. `event_cast_binding(role='active')` supplies
`presentCastIDs` ordered `(seq,cast_id)`; require requested cast present and `cast` row with
`speaker_id`. Use `event.purpose` if nonblank, else `event.title`, as `situation`. Use `[]` for
stateKinds and `{}` for state. Do not infer creative data from `event.extra_json`.

Full packet object (no additional keys). Non-split insertion order: `packetSchemaVersion: 2`
(integer), `eventID: string`, `beatID: string`, `beatPhase: "development"`, `situation: nonempty
string`, `situationTag: string|null`, `location: {id:string|null, origin:string|null,
sourcePage:integer|null}`, `registryProvenance: [{registry:string, commit:string, sha256:string}]`,
`castID: string`, then the existing stage-range fields `month`, `relation`, `speechTiers`,
`affectionStage`, `rangeInputHash`, `calcVersion` (inserted after `castID` by `apply_speech_fields`),
then `presentCastIDs: string[]`, `stateKinds: string[]`, `state: object`, `options:
[{optionID:string,text:nonempty string,pole:string|null,intentID:string|null,flow:string}]`. Split
beats add `stages: integer[]` immediately after `beatID` and place `rangeInputHash`/`calcVersion`
before `beatPhase`. The key set is exact for each case.

`registryProvenance` has exactly two entries, ordered by `registry` ascending (`situation_tags`,
`type_traps`), from `registry_import(registry,source_commit,file_sha256)`. All three values nonempty;
SHA-256 is exactly 64 lowercase hex. Missing or duplicate provenance is
`P007: registry provenance unavailable: <registry>`.

Ingest and `check_packet_against_content` refuse `packetSchemaVersion` 1 with
`I301: packetSchemaVersion 1 is obsolete; rebuild packet v2` (stderr
`ERROR I301: packetSchemaVersion 1 is obsolete; rebuild packet v2`, exit 1, no run or candidate). A
packet that is not version 2, or that has extra/missing keys or malformed types, is existing `I006`.
After a consistent bundle rehash, a difference in `situationTag`, `location`, `registryProvenance`,
or an ordered option `intentID`/`text`/`pole`/`flow` versus current content is
`I303: packet context differs from content for beat <beatID>`.

Use `event.event_id`; require one `choice` row, then exactly three `choice_option` rows sorted
`(display_order,option_id)` and unique IDs. Refuse zero, two, four, or more options before writing
either output file, with `ERROR P003: choice requires exactly 3 options: <eventID> (found <n>)`.
Reject absent event/choice/cast/active binding, duplicate display order, or blank option text with
`P001`, `P002`, `P004`, `P005`, `P006` respectively. A cast with no persona or no voice record in the
registry is `P007: no persona/voice registered for cast <castID>`. Build `packet.json` as
`{"inputHash":<64 lowercase hex>,"sampleIndex":<integer>,"bundle":<§3 bundle>}`; all three values are
verified again at ingest. Render `prompt.md` from the template by substituting JSON-encoded
packet/persona/voice content and the hash; reject unresolved placeholders. Write both to temporary
files in `DIR`, then replace atomically only after all validation succeeds. Behaviour when a choice
has ≠ 3 options (must refuse: packet only for 3-option choices, matches Founder rule F1).

Synthetic packet object example (the `packet` member of `packet.json`; the actual hash is computed
from the complete bundle). The example is a non-split beat. Its key serialization order illustrates
the contract; `build_packet_object` insertion order matches `apply_speech_fields` as described above:

```json
{"packetSchemaVersion":2,"eventID":"ev.synthetic","beatID":"ev.synthetic.b0","beatPhase":"development","situation":"Synthetic situation.","situationTag":"tag.synthetic","location":{"id":"loc.synthetic","origin":null,"sourcePage":null},"registryProvenance":[{"registry":"situation_tags","commit":"abc1234","sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},{"registry":"type_traps","commit":"abc1234","sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}],"castID":"cast.synthetic","month":"2024-07","relation":null,"speechTiers":["casual"],"affectionStage":[20,40],"rangeInputHash":"range.synthetic","calcVersion":"eventsys.ranges.v1","presentCastIDs":["cast.synthetic"],"stateKinds":[],"state":{},"options":[{"optionID":"opt.synthetic.a","text":"Synthetic option A","pole":"E","intentID":"intent.synthetic.a","flow":"end_event"},{"optionID":"opt.synthetic.b","text":"Synthetic option B","pole":"I","intentID":"intent.synthetic.b","flow":"end_event"},{"optionID":"opt.synthetic.c","text":"Synthetic option C","pole":null,"intentID":"intent.synthetic.c","flow":"end_event"}]}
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
    # (final delta after authored default, optional type_trap table value, and emotion shift; type_trap.trap_id that supplied a value, or None) — event-system
```
- Loaded from env `MIYEONSI_VOICE_VALIDATOR=module:function` and `MIYEONSI_RULE_TABLE=module:function`.
- (2026-11-26, voice checker) Without the env var, ingest uses the repository checker `db/tools/voice` (`contracts.default_voice`, `check_variants_ingest`); C001 now means that package cannot be loaded.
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
7. predefined type_trap table value returned by the rule stub → rule_trap_id stores type_trap.trap_id and approved_delta equals the returned rule_delta, even when agent_delta differs.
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

## 12 F15 amendment — emotion is a tag, branches only on designated beats (2026-11-25, reviewed)

Source: master plan F15 (Founder, 2026-11-25) and `docs/research/mbti/04-emotions-and-traps.md` §1 (mbti-criteria
commit 63a120e). Implement after the change-management implementation lands (same files). Skeleton by the db-schema
session; filled by Codex (Sol, `gpt-6-sol`, medium, `.work/miyeonsi-command-chat/db-f15/codex-ws`); reviewed by the
db-schema session (review additions at the end of this section).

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

### Exact schema, order, and migration

Use migration `db/migrations/005_event_line_emotion_tag.py`, `FROM_VERSION=5`, `TO_VERSION=6`, after 004. The schema header becomes `-- seed_format_version: 6`; `seed_meta.jsonl` has `{"id":1,"seed_format_version":6}`. Under the change-management transaction and report contract, 005 deep-copies the version-5 tables, inserts `emotion_tag: null` into each `event_line` row immediately after `text`, inserts `branch_key: '{}'` into each `content_provenance` row immediately after `input_hash`, changes only the seed version, and returns the copy. It reads no runtime files and emits no creative text. Stage the complete seed, validate all keys and CHECKs, require byte-identical year and actor exports, then replace/rollback under the existing lock. A version-6 rerun is a no-op. Update version-gate examples from 5 to 6 when the migration lands; do not alter `catalog_meta.schema_version`.

The queue schema is not the seed migration. A fresh `agent.db` uses this column order in `candidate`: `candidate_id, run_id, event_id, beat_id, option_id, cast_id, branch_key, reaction_class, agent_delta, rule_delta, rule_trap_id, score_status, other_heroine_json, emotion_tag, tag_status, line_draft, rationale_json, voice_status, voice_findings_json, review_status, approved_delta, edited_text, edited_voice_status`. Replace `emotion_json` in place with `emotion_tag` after `other_heroine_json`; place `tag_status` immediately after it and `branch_key` immediately after `cast_id`. Exact changed definitions and constraints:

```sql
branch_key TEXT NOT NULL DEFAULT '{}'
  CHECK (json_valid(branch_key) AND json_type(branch_key) = 'object'),
emotion_tag TEXT NULL
  CHECK (emotion_tag IN ('sulk','jealousy','hurt','disappointment','wariness','flutter','moved')),
tag_status TEXT NOT NULL
  CHECK (tag_status IN ('ok','conflict','no_rule')),
CHECK (review_status IS NOT 'approved' OR tag_status = 'ok'),
UNIQUE (run_id, beat_id, option_id, cast_id, branch_key)
```

Replace `candidate_one_approved_per_slot` with `CREATE UNIQUE INDEX candidate_one_approved_per_slot ON candidate(event_id,beat_id,option_id,cast_id,branch_key) WHERE review_status='approved';`. Keep the rule/voice approval CHECKs and append-only triggers. Add `edit_tag` to `review_log.action`'s CHECK; retain existing `revert` from change management. In `event_line`, insert `emotion_tag TEXT NULL CHECK (emotion_tag IN ('sulk','jealousy','hurt','disappointment','wariness','flutter','moved'))` immediately after `text`. In `content_provenance`, insert `branch_key TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(branch_key) AND json_type(branch_key)='object')` immediately after `input_hash`; verification requires exact equality with the candidate's canonical `branch_key`. Its primary key remains `(seed_table,seed_row_key)`, since a seed row cannot have two owners. These enum CHECKs deliberately allow NULL; the queue tag status is derived by the application, not by a CHECK that could trust `agent_delta`. A queue schema rebuild for an existing file must preserve every `agent_run` and `review_log`, backfill `branch_key='{}'`, convert only a legacy `emotion_json` equal to `[]` to NULL, and recompute `tag_status` from `rule_delta`. Refuse any nonempty legacy emotion array for manual review instead of guessing a tag; preserve the original DB on failure. No real v1 runs are expected, but a persistent queue is never dropped.

### Packet branch declaration and validation

Add `branchKey` to the packet object immediately after `state`, with `{}` for a beat that declares no reads. It is an object, not a JSON string in the packet. The stored `candidate.branch_key` is `canonical(packet.branchKey)` using §3 serialization. The canonical string is the entire fifth slot coordinate; comparisons and supersession use exact string equality. Keep `packetSchemaVersion=1` because this amendment adds a required field under the same packet contract; previously written packets lacking it fail preflight `I006` and must be rebuilt. `bundle.outputSchemaVersion=2`, so changing the output contract changes the input hash even for `{}`. No command-line branch override may invent a beat declaration.

For now `build_packet_object` emits only `{}` with `stateKinds=[]` and `state={}` for its legacy synthetic beat. A nonempty branch can be built only from an event-system beat declaration that names its `reads` and provides a validated snapshot. Until that producer exists, refuse a nonempty `branchKey` in packet construction or ingest preflight with `ERROR P011: branchKey requires a declared beat read: <beatID>` (exit 1, no packet files or run row); test nonempty branches by injecting a synthetic declared-beat adapter into the packet builder, never by accepting an arbitrary packet field. The adapter's declaration is an ordered set of at most two of `emotion`, `stage`, or `memory:<flagID>`; `memory:<flagID>` must resolve to an existing declared flag in the synthetic fixture. The corresponding branch object has key `emotion` (one of the seven tags or `none`), `stage` (exact integer 0, 20, 40, 60, or 80), or `memory` (`{"flagID":"<declared ID>","value":true|false}`). Its keys must match the declaration exactly, with no undeclared or missing key, duplicate read, booleans as stages, extra memory fields, or unknown flag ID. Three reads or three branch keys return `ERROR P010: beat reads more than two states` (exit 1); a malformed value or declaration mismatch returns `ERROR P012: branchKey does not match declared beat reads: <beatID>` (exit 1). Validate this before hashing and again during ingest against the selected declaration/snapshot; packet hash equality alone cannot authorize a fabricated branch. `stateKinds`/`state` continue to serve the rule adapter's state snapshot; the declared branch values must be the same values in that snapshot, and `contracts.call_rule` receives that snapshot. A non-designated beat has only the `{}` packet, independent of the incoming emotion or stage. The event-system owner supplies actual beat, appearance, and memory tables; this amendment does not guess them.

### Exact CLI and output changes

`packet` still prints `NEW <hash>` or `CACHED <run_id>`; `ingest` still prints `INGESTED <run_id> candidates=3`, `ALREADY_INGESTED <run_id>`, or `FORMAT_FAILED <run_id> <F-code>: <message>`. In `review list`, replace the header with `ID\tSTATUS\tEVENT\tBEAT\tOPTION\tCAST\tBRANCH\tVOICE\tSCORE\tAGENT\tRULE\tTRAP\tTAG\tTAG_STATUS\n`. Each row keeps candidate ID order, inserts canonical `branch_key` after CAST, and appends `emotion_tag` (or `-` for NULL) and `tag_status` after TRAP. Existing `--status/--event/--beat/--cast` filters keep their exact behavior. In `review show`, change `Slot:` to `Slot: <event_id> / <beat_id> / <option_id> / <cast_id> / <branch_key>`, then insert `Emotion tag: <tag or ->` and `Tag status: <status>` immediately after the existing `Score:` line; all other lines and order remain as in §2. `review approve --clean` adds `tag_status='ok'` to its existing pending/pass/match predicate; its greatest-ID selection groups by the five-coordinate slot. Explicit approval rejects `conflict` or `no_rule` with the existing `ERROR R002: approval refused for candidate <ID>: tag status is <status>` and changes no rows. The DB CHECK is the final guard. `review export-trap-proposals` adds `branchKey` as a canonical JSON object in each JSONL record; this identifies proposals from distinct branches.

Add `agentq.py review edit-tag ID --tag T|none`. Accept exactly the seven lowercase tags or `none`; `none` maps to SQL NULL. On a pending candidate, update `emotion_tag`, recompute `tag_status` from its stored `rule_delta`, and append one `review_log(action='edit_tag', candidate_id=ID, actor=<actor>, note='tag <old-or-none> -> <new-or-none>')` in one transaction. Print `EDITED_TAG <ID> tag=<new-or-none> status=<ok|conflict|no_rule>\n`. Refuse rejected, superseded, or approved candidates with `ERROR R008: edit-tag requires a pending candidate: <ID>`; reject invalid tag with `ERROR R009: invalid emotion tag: <value>` before any mutation; missing ID keeps R001. Use `ERROR R010: tag status requires a rule delta for candidate <ID>` only if a stored rule value is invalid/corrupt (NULL is valid and yields `no_rule`). The tag edit does not change agent output, `agent_delta`, `rule_delta`, `rule_trap_id`, or line. A reviewer may choose `none` to make any existing rule score compatible. `review verify` also checks a written line's `emotion_tag` equals the candidate tag; a mismatch is `MISMATCH seed_bytes event_line <seed_row_key>`. A provenance `branch_key` mismatch is `MISMATCH branch_key <candidate_id>`.

In `output.validate_parsed`, exact reaction keys become `optionID,reactionClass,affectionDelta,line,otherHeroines,emotionTag,rationale`. The value is JSON null or exactly one of the seven strings; array, empty string, `none`, unknown or wrong-case string, number, and boolean all fail `F016: invalid emotionTag` (record one failed run, zero candidates, exit 2). Missing `emotionTag` or extra `emotion` is F005. `outputSchemaVersion=1` with otherwise v2-shaped data is F006. The first-error ordering of §5 stays intact. `emotionTag` is compared to the rule result only after format validation: `rule_delta is None` gives `no_rule`; otherwise NULL/wariness permits all three scores, sulk/hurt permits -5, jealousy/disappointment permits 0, flutter/moved permits +5. This check never consults `agent_delta`; a mismatch there remains independently visible as `score_status`.

The v2 prompt template asks for `emotionTag` and version 2; its bytes change the hash. `seedwrite` writes `event_line.emotion_tag` alongside the effective line text, including in preview, idempotence, replacement, and verification. Legacy effect rows continue to use `approved_delta=rule_delta`; template events follow R4 and write no effect. A nonempty branch cannot be written to the current seed: before preview or `--write-seed`, refuse with `ERROR R011: branch seed slot is unavailable for candidate <ID>` until event-system supplies a branch-bearing response-line key and exporter. This prevents distinct approved queue branches from colliding in one `event_line` ID. Plain `{}` slots retain the current line/effect ID mapping. Approval of a nonempty branch refuses R011 even without `--write-seed`, because §2 requires a seed preview for every approval. Such branches can ingest and remain pending in distinct queue slots; see NOTES.

Change these exact implementation points: `db/tools/agentq/packet.py` (`build_packet_object`, `build_bundle`, `load_packet_doc`, `cmd_packet`); `db/tools/agentq/output.py` (`REACTION_KEYS`, `_check_root_shape`, `validate_parsed`); `db/tools/agentq/contracts.py` (`packet_state`, `call_rule` input wiring, new tag-status helper); `db/tools/agentq/ingest.py` (`cmd_ingest`); `db/tools/agentq/store.py` (`open_agent_db`, `insert_candidate`); `db/tools/agentq/review.py` (`LIST_HEADER`, `cmd_list`, `cmd_show`, `_approval_reason`, `_slot`, `_clean_ids`, `cmd_approve`, new `cmd_edit_tag`, `cmd_export_trap_proposals`, and the R2 revert slot query); `db/tools/agentq/seedwrite.py` (`_line_id`, `plan_candidate_rows`, `would_write_rows`, `verify`); and `db/tools/agentq/__init__.py` (`_build_parser`, `dispatch`). Update `db/prompts/heroine_reaction.v1.md` content or rename its template ID consistently, `db/agent_schema.sql`, `db/schema.sql`, `db/tools/yeardb.py` schema-version handling, `db/tools/migrate.py` chain discovery, and `db/tests/agentq_fixture.py`. No runtime code is part of this amendment.

### Concrete synthetic tests

Use the existing `agentq_fixture.py` event/choice/cast and only `Synthetic` text. Change base output to version 2 and `emotionTag:null`; use temporary seed, queue, runs, registry, persona, and voice files. Assert exact stdout/stderr, exit codes, DB rows, and seed byte hashes:

1. `test_agentq_format.py`: valid null/tag output ingests three candidates; mutate one reaction to each invalid value (`[]`, `""`, `"none"`, `"anger"`, `"Sulk"`, `5`, `true`) and expect `FORMAT_FAILED run.synthetic.f016 F016: invalid emotionTag\n`, exit 2, one failed run, no candidate. A v1 output yields F006; missing `emotionTag` and extra `emotion` yield F005. Verify packet and prompt declare v2 and the hash differs from v1.
2. `test_agentq_ingest.py`/`test_agentq_review.py`: for each of the seven tags, NULL, and each rule delta `-5,0,5`, run a fresh synthetic fixture or sample index and assert 24 `tag_status` values by the table above. Make `agent_delta=5`, `rule_delta=-5`, `emotionTag='sulk'`: `score_status='mismatch'` but `tag_status='ok'`, approval stores `approved_delta=-5`. Make `agent_delta=-5`, `rule_delta=5`, same tag: `tag_status='conflict'` and approval R002. With `rule_delta=None`, every tag is `no_rule` and approval R002. Direct SQL update to `review_status='approved'` with conflict or no_rule raises `sqlite3.IntegrityError`.
3. `test_agentq_review.py`: pending conflict `sulk` with rule +5; `review edit-tag ID --tag flutter` prints `EDITED_TAG <ID> tag=flutter status=ok\n`, stores one `edit_tag` log with actor `tester`, and approval succeeds at +5. `--tag none` also yields `ok` when rule exists; invalid tag R009 and approved candidate R008 leave queue bytes/counts unchanged. `--clean` skips an otherwise pass/match conflict. List/show exact headers and line order for `{}`, NULL tag, and a tagged row; verify export-trap-proposals includes branchKey `{}`.
4. `test_agentq_packet.py`/`test_agentq_ingest.py`: normal beat always has `branchKey={}`. Test-only declared-beat adapter with reads `emotion,stage` creates packets with `{"emotion":"none","stage":0}` and `{"emotion":"sulk","stage":0}`; hashes differ, both runs ingest, and their candidate `branch_key` strings differ. A third distinct branch also ingests without displacing either; a second run for the same five-coordinate slot is a separate candidate, while approval remains gated by R011 until branch-aware seed support exists. A three-read declaration returns P010 before output files. Missing declaration returns P011 for nonempty branch; undeclared/invalid memory flag, `stage=true`, or key mismatch returns P012. Confirm forged packet branch with recomputed hash is refused at ingest with no run row. A normal beat never creates separate packets merely because incoming emotion changes.
5. `test_agentq_seed.py`: migrate a temporary version-5 seed through 005 and assert every new line has `emotion_tag:null`, every existing provenance row has `branch_key:"{}"`, all prior column values and year/actor export hashes stay equal, seed version is 6, second migration run is byte-identical. Approve a `{}` slot tagged `flutter` at rule +5; preview includes `emotion_tag:"flutter"` and provenance `branch_key:"{}"`; write seed, verify line/provenance, then change only the tag in temp seed and expect `MISMATCH seed_bytes event_line <key>`. Change only provenance branch key and expect `MISMATCH branch_key <candidate_id>`. A nonempty branch `--write-seed` gives R011 with unchanged seed and queue. Preserve existing authored-effect refusal and rollback fixtures.

### Review additions (db-schema session)

- Queue versioning: `agent.db` carries `PRAGMA user_version` — 1 for the current queue schema, 2 after this amendment.
  `store.open_agent_db` creates new files at 2. For an existing file at 1 it copies the file to `<name>.v1.bak` (refuse if
  that backup already exists), then upgrades in one transaction with the rebuild rules above (preserve every `agent_run`
  and `review_log` row, backfill `branch_key='{}'`, map only `emotion_json='[]'` to NULL, recompute `tag_status`), and sets
  `user_version=2`. Any other version, or a non-empty legacy `emotion_json`, is `ERROR I007: agent.db schema version <n>
  needs manual upgrade` with the original file untouched. Test: build a v1 queue with one approved and one pending
  candidate, open it, and assert counts, logs, the backup bytes, and user_version 2.
- R2 `review revert` (change management §8) must use the five-coordinate slot and restore the previous candidate's
  `emotion_tag` with its line.
- Accepted from Codex NOTES: approval of non-empty branches stays gated by R011 until event-system defines the
  branch-bearing response-line key; `packetSchemaVersion` stays 1 (old packets fail I006 and are rebuilt).

## 13 F16 amendment — one dialogue path per event (2026-11-25, supersedes parts of §12)

Source: master plan F16 (Founder, 2026-11-25): dialogue has one path inside an event; score, emotion and memory decide
the next path only through the event's end-of-event outcome. F16 removes every state-driven dialogue branch. This section
wins over §12 where they differ; §12 stays as the record of what F15 decided.

**Removed from §12 (do not implement):**
- E-3 branch rows: packet `branchKey`, `candidate.branch_key`, the fifth slot coordinate, declared beat reads, the
  test-only declared-beat adapter, error codes P010/P011/P012, R011, `content_provenance.branch_key`, and the
  "MISMATCH branch_key" verify line. The queue upgrade (§12 review additions) no longer backfills `branch_key`.
- All §12 tests about branches (test group 4 except "normal beat has no branch"; the branch parts of groups 3 and 5).

**Kept from §12:** `emotionTag` (one of seven or null), `tag_status` against the rule delta, `review edit-tag`,
`outputSchemaVersion=2`, migration 005 adding `event_line.emotion_tag` (without the provenance column), `agent.db`
`user_version` 1→2 upgrade, R2 revert restoring the tag. The approval slot stays four coordinates:
(event, beat, option, cast). The emotion tag shows only as the face and a one-line remark; it never selects lines.

**Added — flow mark:**
- Each packet option carries `flow`: `next_beat` | `end_event` | `next_if_positive` (planning doc p.15: after a choice the
  scene either continues or ends; `next_if_positive` = continue only if the focused heroine's rule delta is +5, the p.15
  date-invitation shape, added from event-system db-shapes.md §5.1). It is authored structure from event-system's beat data, not an agent decision; the agent writes a
  reaction consistent with it. Legacy one-choice events (today's seed, `nextContract = "event.after then
  event.complete"`) map every option to `end_event`.
- The output does not repeat `flow`; `candidate.flow` stores the packet value for review display (`review list` column
  FLOW after CAST, `review show` line `Flow: <flow>` after `Slot:`). CHECK `flow IN ('next_beat','end_event','next_if_positive')`.
- Where `flow` lives in the content seed is event-system's beat/option shape; ingest never writes it.

**Not in ingest (new content tables, pending event-system's F16 shapes and Founder review):** end-of-event outcome per
event × heroine (good / same / disappointed, emotion switched on, memory flags), event unlock conditions (affection
threshold, memory, emotion outcome), per-heroine stage-event ladder, departure log. See CHANGE_MGMT_DESIGN or the next
design note once the shapes are fixed. The outcome is computed from rule scores at export/runtime, never from agent deltas.

TODO(codex): diff to the §12 filled text (which paragraphs/lines are deleted or edited), packet `flow` field position,
store/review/test changes for `candidate.flow`, and the reduced §12 test list.

## 14 F23 amendment — trap value by table lookup (2026-11-25)

Founder decision F23 (EV40/EV41; event-system `docs/design/event-system/traps.md`, commit 5d3afaf; db decision J7 in
`F16_SCHEMA_DESIGN.md`). Wherever earlier sections say "trap swap", "swapped rule delta" or `heroine_trap`, read:
the rule delta is a **table lookup** — the option's authored default value, replaced by the `type_trap` row value when the
heroine's MBTI × the beat's situation tag × the option's `intent_id` has a row. `rule_delta(option_id, cast_id, beat_id,
state) -> (delta | None, trap_id | None)` keeps its shape; `rule_trap_id` stores the `type_trap.trap_id` that set the value.
Tests that said "swapped rule delta" assert "the type_trap row value". The text of §0 R2, §6 and §8 test 7 and the
`agent_schema.sql` comments are rewritten in the F23 implementation change (not now, to avoid colliding with the F16
implementation in progress).

## 15 Generation pipeline amendment (2026-11-27)

Founder goal: show that content can be produced automatically through this queue. Design book:
`docs/design-book/parts/generation-pipeline.md`. Everything below reuses sections 2-8; there is no second workflow.

- Persona (section 3/5): `db/personas/type.<MBTI>.persona.md` are derived digests of the mbti research type documents
  (sections 1, 3, 4, 5, 6, 7.3, 7.4, 7.10, 8, 9, 10, 11 copied verbatim, heading anchors `{#s<section>}`, source sha256 and
  type-document version in the header). `agentq.py persona build|check`. Registry version `type.v<doc version>.d1`.
- Rule table (section 6): without `MIYEONSI_RULE_TABLE`, `contracts.resolve_rule` returns
  `db.tools.eventsys.agent_rule.rule_delta`, which reads `score_table.cell` -> `rules.score` (with `rules.plan`). It covers the
  seed options of `p3.common.m03|m05|m07|m10`; memory-recall options and every other option return `(None, None)`.
  `contracts.tools_module` loads `db.tools.eventsys`/`db.tools.voice` under their real package names (they import each other).
- Packet v3 (section 4): a beat whose `template_beat.extra_json.sceneInfo.sceneID` exists builds `packetSchemaVersion: 3`:
  the v2 keys, `situation` = scene `situationKo`, plus `castBinding` (`{slot: castID}` from `event_slot_candidate`) and
  `sceneContext` (scene context v1 of `eventsys scenes --block` without `background`, `present[]` with castID/name/roleMBTI,
  plus `beatBody`, `choicePrompt`, `otherSpeakersByOption`, and `modelContext` = `modelctx.block(('rules.editing',))`, the pinned editing rules
  text with its sha256, which the prompt points at instead of repeating); options add `ruleDelta` and `ruleTag`. Fixed-slot `{slot:@x`
  tokens become `{cast:cast.NN`. Prompt template `heroine_reaction.v4` (same directory as v3). Ingest preflight requires a v3
  packet to equal the freshly built one exactly (I303). Other beats keep v2.
- Output (section 5): `F021: slot token in line for tier <tier>`.
- Driver: `agentq.py generate` (driver.py, runner.py). Live runs call `bin/loom-agent run --profile <provider> --model
  <model> --effort <effort>` with the registry binding; `--canned DIR` replays `DIR/<input hash>/` (G001 when absent);
  `--record DIR` stores a trimmed receipt and the agent text events. Route failures print `ROUTE_ERROR`; nothing is
  substituted. Registry execution is `grok-4.6` / `xhigh` (Founder decision 2026-11-27; the first demo runs used `grok-4.7` and keep their receipts).
- Section 7 for scene-fill events (DB-03, lines-only): approval writes only the approved-override source
  `docs/design/scene-fill/lines/agent-approved.jsonl` (keys `eventID, beatID, optionID, castID, stage, speakerID, baseTier,
  lines, emotionTag, candidateID, runID, inputHash, approvedAt`); `eventsys seed-scenes` applies it (replace the heroine's
  first authored reaction, else add after the authored reactions; EV35 two speaking heroines; no effect rows; extra tiers
  -> `line_variant`; `content_provenance` per written row). Approval stages the seed copy, runs seed-scenes, `load_seed`,
  `check_rules`, then replaces files under a job. Refusals: R012 stage-split, R013 mixed events, R016 slot already seeded
  by another candidate without `--write-seed`, R020 override keys. `review verify` adds override and seed checks
  (`MISMATCH override_bytes|not_seeded|seed_without_override|open_job`). The R004 gate is unchanged.
- DB-06: table `approval_job` (created on open; `user_version` unchanged) and `<agent.db dir>/jobs/<job_id>/manifest.json`.
  Order: begin (backups, before/after sha256) -> atomic replace -> queue approval and job `done` in one commit.
  `review recover` (also run before every `--write-seed`) rolls back open jobs; J002 when a file has other bytes.
- Scene drafts: `agentq.py scene-gen --event <design event>` and `scenes list|show|approve|reject`; table `scene_candidate`;
  D002-D012 format checks, `eventsys scenes` S001-S009 on the draft, `budget` R1-R12; approval replaces the event in
  scenes.json (`generatedBy`) and rebuilds the seed under a job (kind `scene_draft`).
- Line review: `agentq.py line-review` writes `docs/design/voice/reports/line-review.{md,json}` (L002-L010 for model output).

