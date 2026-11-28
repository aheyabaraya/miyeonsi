"""Approved candidate → seed rows + content_provenance."""
import json, os, pathlib, shutil, sys, tempfile
from .hashing import AgentqError, canonical
from . import contracts, store

_TOOLS = pathlib.Path(__file__).resolve().parents[1]
if str(_TOOLS) not in sys.path:
    sys.path.insert(0, str(_TOOLS))
import yeardb  # noqa: E402

LINE_TABLE = 'event_line'
VARIANT_TABLE = 'line_variant'
EFFECT_TABLE = 'effect'
PROV_TABLE = 'content_provenance'
TOUCHED = (LINE_TABLE, VARIANT_TABLE, EFFECT_TABLE, PROV_TABLE)
AUTHORITY_ENV = 'MIYEONSI_SEED_AUTHORITY'
SEED_WARNING = 'WARNING: seed is content authority; commander approval is required for the real repository.\n'


def is_repo_seed(seed_dir):
    return pathlib.Path(seed_dir).resolve() == store.REPO_SEED.resolve()


def refuse_repo_authority(seed_dir):
    if is_repo_seed(seed_dir) and os.environ.get(AUTHORITY_ENV) != 'db-seed':
        raise AgentqError(
            'R004',
            'seed authority not switched (set MIYEONSI_SEED_AUTHORITY=db-seed after the commander\'s decision)',
        )


def _schema_cols(table):
    conn = yeardb.new_db()
    try:
        return yeardb._columns(conn, table), yeardb._pk(conn, table)
    finally:
        conn.close()


def _read_jsonl(path, cols):
    path = pathlib.Path(path)
    if not path.exists():
        return []
    rows = []
    for n, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not raw.strip():
            continue
        r = json.loads(raw)
        if set(r) != set(cols):
            raise AgentqError('R002', f'{path.name}:{n}: columns differ from schema')
        rows.append(r)
    return rows


def _write_jsonl_bytes(rows, cols, pk):
    ordered = sorted(rows, key=lambda r: tuple((r[c] is None, r[c]) for c in pk))
    parts = [json.dumps({c: r.get(c) for c in cols}, ensure_ascii=False, separators=(',', ':')) + '\n' for r in ordered]
    return ''.join(parts)


def load_seed_tables(seed_dir):
    seed_dir = pathlib.Path(seed_dir)
    out = {}
    meta = {}
    for table in TOUCHED:
        cols, pk = _schema_cols(table)
        meta[table] = (cols, pk)
        out[table] = _read_jsonl(seed_dir / f'{table}.jsonl', cols)
    return out, meta


def _cast_speaker(seed_dir, cast_id):
    path = pathlib.Path(seed_dir) / 'cast.jsonl'
    if not path.exists():
        raise AgentqError('R002', f'cast seed is missing for speaker lookup: {cast_id}')
    for raw in path.read_text(encoding='utf-8').splitlines():
        r = json.loads(raw)
        if r.get('cast_id') == cast_id:
            sid = r.get('speaker_id')
            if not sid:
                raise AgentqError('R002', f'cast has no speaker_id: {cast_id}')
            return sid
    raise AgentqError('R002', f'cast not in seed: {cast_id}')


def _choice_family(seed_dir, event_id, beat_id):
    path = pathlib.Path(seed_dir) / 'choice.jsonl'
    if not path.exists():
        return 'authored'
    for raw in path.read_text(encoding='utf-8').splitlines():
        if not raw.strip():
            continue
        r = json.loads(raw)
        if r.get('event_id') == event_id and r.get('beat_id') == beat_id:
            return r.get('choice_family') or 'authored'
    return 'authored'




def _line_id(option_id, cast_id, stage=None):
    return contracts.response_line_id(option_id, cast_id, stage)


def _pk_json(table, row):
    if table == LINE_TABLE:
        return canonical({'line_id': row['line_id']})
    if table == VARIANT_TABLE:
        return canonical({'line_id': row['line_id'], 'speech_tier': row['speech_tier']})
    if table == EFFECT_TABLE:
        return canonical({'effect_id': row['effect_id']})
    raise AgentqError('R002', f'unsupported provenance table: {table}')


def _prov_index(rows):
    return {(r['seed_table'], r['seed_row_key']): r for r in rows}


def _unused_seq(used):
    n = 0
    used = set(used)
    while n in used:
        n += 1
    return n


def _packet_obj(run_row):
    raw = run_row['packet_json'] if isinstance(run_row, dict) else run_row['packet_json']
    if isinstance(raw, dict):
        return raw
    try:
        obj = json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        return {}
    return obj if isinstance(obj, dict) else {}


def packet_tiers(run_row, beat_id=None):
    pkt = _packet_obj(run_row)
    if beat_id is not None:
        from . import packet as packetmod
        pkt = packetmod.beat_packet(pkt, beat_id)   # a batch run holds one scene packet per beat
    tiers = pkt.get('speechTiers')
    if not isinstance(tiers, list) or not tiers:
        raise AgentqError('R002', 'approval refused: packet has no speechTiers')
    return list(tiers)


def effective_lines(cand):
    raw = cand['edited_lines_json'] if cand['edited_lines_json'] is not None else cand['lines_json']
    return contracts.parse_lines_json(raw)


def effective_line(cand):
    """Back-compat: first reachable tier text."""
    lines = effective_lines(cand)
    for tier in contracts.SPEECH_TIERS:
        if tier in lines:
            return lines[tier]
    if lines:
        return next(iter(lines.values()))
    return ''


def _owned(prov, table, key, cand_id):
    p = prov.get((table, key))
    return p


def plan_candidate_rows(tables, cand, run_row, speaker_id, approved_at, inject_fail=None, template=False):
    """Return (replace_keys, new_rows_by_table) for one candidate. Mutates copies, not tables."""
    option_id, cast_id, event_id = cand['option_id'], cand['cast_id'], cand['event_id']
    stage = cand['stage']
    line_id = _line_id(option_id, cast_id, stage)
    tiers = packet_tiers(run_row, cand['beat_id'])
    lines_map = effective_lines(cand)
    base_tier = tiers[0]
    if base_tier not in lines_map:
        raise AgentqError('R002', f'approval refused for candidate {cand["candidate_id"]}: missing base tier')
    for tier in tiers:
        text = lines_map.get(tier)
        if not isinstance(text, str) or text.strip() == '':
            raise AgentqError('R002', f'approval refused for candidate {cand["candidate_id"]}: empty line for tier {tier}')
    extra_tiers = list(tiers[1:])
    prov = _prov_index(tables[PROV_TABLE])
    event_lines = list(tables[LINE_TABLE])
    variants = list(tables[VARIANT_TABLE])
    effects = list(tables[EFFECT_TABLE])

    superseded = None
    replace_effect = None
    if not template:
        slot_effects = [e for e in effects if e.get('kind') == 'affection' and e.get('option_id') == option_id and e.get('cast_id') == cast_id]
        for e in slot_effects:
            key = _pk_json(EFFECT_TABLE, e)
            p = prov.get((EFFECT_TABLE, key))
            if p is None:
                raise AgentqError('R002', f'approval refused for candidate {cand["candidate_id"]}: authored affection effect exists')
            if p['candidate_id'] == cand['candidate_id']:
                replace_effect = e
            else:
                if superseded not in (None, p['candidate_id']):
                    raise AgentqError('R002', f'approval refused for candidate {cand["candidate_id"]}: unrelated agent effect')
                superseded = p['candidate_id']
                replace_effect = e

    colliding = [ln for ln in event_lines if ln.get('line_id') == line_id]
    replace_line = None
    for ln in colliding:
        key = _pk_json(LINE_TABLE, ln)
        p = prov.get((LINE_TABLE, key))
        if p is None:
            raise AgentqError('R002', f'approval refused for candidate {cand["candidate_id"]}: line_id collision without provenance')
        if p['candidate_id'] == cand['candidate_id']:
            replace_line = ln
        else:
            if superseded not in (None, p['candidate_id']):
                raise AgentqError('R002', f'approval refused for candidate {cand["candidate_id"]}: unrelated agent line')
            superseded = p['candidate_id']
            replace_line = ln

    owned_variants = []
    drop_variant_keys = []
    for vr in variants:
        if vr.get('line_id') != line_id:
            continue
        key = _pk_json(VARIANT_TABLE, vr)
        p = prov.get((VARIANT_TABLE, key))
        if p is None:
            raise AgentqError('R002', f'approval refused for candidate {cand["candidate_id"]}: line_id collision without provenance')
        if p['candidate_id'] == cand['candidate_id'] or (superseded is not None and p['candidate_id'] == superseded):
            owned_variants.append(vr)
            drop_variant_keys.append(key)
            if p['candidate_id'] != cand['candidate_id']:
                if superseded not in (None, p['candidate_id']):
                    raise AgentqError('R002', f'approval refused for candidate {cand["candidate_id"]}: unrelated agent line')
                superseded = p['candidate_id']
        else:
            raise AgentqError('R002', f'approval refused for candidate {cand["candidate_id"]}: unrelated agent line')

    amount = cand['approved_delta'] if cand['approved_delta'] is not None else cand['rule_delta']
    existing_variant_map = {(v.get('speech_tier'), v.get('text')) for v in owned_variants}
    wanted_variant_map = {(tier, lines_map[tier]) for tier in extra_tiers}
    same_line = (
        replace_line is not None
        and replace_line.get('line_id') == line_id
        and replace_line.get('text') == lines_map[base_tier]
        and replace_line.get('emotion_tag') == cand['emotion_tag']
        and replace_line.get('stage') == stage
        and replace_line.get('base_tier') == base_tier
    )
    same_variants = existing_variant_map == wanted_variant_map
    same_effect = template or (
        replace_effect is not None
        and replace_effect.get('amount') == amount
        and replace_effect.get('cast_id') == cast_id
    )
    if (
        superseded is None
        and same_line
        and same_variants
        and same_effect
        and inject_fail is None
    ):
        return None

    drop_line_ids = {replace_line['line_id']} if replace_line else set()
    drop_effect_ids = {replace_effect['effect_id']} if replace_effect else set()
    surviving_lines = [r for r in event_lines if r.get('line_id') not in drop_line_ids]
    surviving_effects = [r for r in effects if r.get('effect_id') not in drop_effect_ids]
    drop_variant_ids = {(v['line_id'], v['speech_tier']) for v in owned_variants}

    line_used = [
        r['seq'] for r in surviving_lines
        if r.get('event_id') == event_id and r.get('section') == 'response'
        and r.get('option_id') == option_id and r.get('reason_variant') is None
        and r.get('stage') == stage
    ]
    if replace_line is not None and replace_line.get('seq') not in line_used:
        line_seq = replace_line['seq']
    else:
        line_seq = _unused_seq(line_used)
    effect_used = [r['seq'] for r in surviving_effects if r.get('option_id') == option_id]
    if replace_effect is not None and replace_effect.get('seq') not in effect_used:
        effect_seq = replace_effect['seq']
    else:
        effect_seq = _unused_seq(effect_used)
    if replace_effect is not None:
        effect_id = replace_effect['effect_id']
    else:
        existing_ids = [r['effect_id'] for r in effects if type(r.get('effect_id')) is int]
        effect_id = (max(existing_ids) + 1) if existing_ids else 1

    speaker = 'speaker.missing' if inject_fail == 'missing_speaker' else speaker_id
    line_row = {
        'line_id': line_id,
        'event_id': event_id,
        'section': 'response',
        'option_id': option_id,
        'reason_variant': None,
        'seq': line_seq,
        'speaker_id': speaker,
        'text': lines_map[base_tier],
        'base_tier': base_tier,
        'emotion_tag': cand['emotion_tag'],
        'stage': stage,
        'text_key': line_id,
        'condition_id': None,
    }
    variant_rows = [
        {
            'line_id': line_id,
            'speech_tier': tier,
            'text': lines_map[tier],
            'text_key': line_id,
        }
        for tier in extra_tiers
    ]
    effect_row = None if template else {
        'effect_id': effect_id,
        'option_id': option_id,
        'on_complete_event_id': None,
        'seq': effect_seq,
        'kind': 'affection',
        'scope': None,
        'cast_id': cast_id,
        'amount': amount,
        'world_flag_id': None,
        'relationship_flag_id': None,
        'clue_id': None,
        'value': None,
    }
    line_key = _pk_json(LINE_TABLE, line_row)
    prov_rows = [
        {
            'seed_table': LINE_TABLE, 'seed_row_key': line_key,
            'candidate_id': cand['candidate_id'], 'run_id': cand['run_id'],
            'input_hash': run_row['input_hash'], 'approved_at': approved_at,
        },
    ]
    for vr in variant_rows:
        prov_rows.append({
            'seed_table': VARIANT_TABLE, 'seed_row_key': _pk_json(VARIANT_TABLE, vr),
            'candidate_id': cand['candidate_id'], 'run_id': cand['run_id'],
            'input_hash': run_row['input_hash'], 'approved_at': approved_at,
        })
    if effect_row is not None:
        prov_rows.append({
            'seed_table': EFFECT_TABLE, 'seed_row_key': _pk_json(EFFECT_TABLE, effect_row),
            'candidate_id': cand['candidate_id'], 'run_id': cand['run_id'],
            'input_hash': run_row['input_hash'], 'approved_at': approved_at,
        })
    drop_prov = []
    if replace_line is not None:
        drop_prov.append((LINE_TABLE, _pk_json(LINE_TABLE, replace_line)))
    if replace_effect is not None:
        drop_prov.append((EFFECT_TABLE, _pk_json(EFFECT_TABLE, replace_effect)))
    drop_prov.extend((VARIANT_TABLE, k) for k in drop_variant_keys)
    return {
        'drop_line_ids': drop_line_ids,
        'drop_effect_ids': drop_effect_ids,
        'drop_variant_ids': drop_variant_ids,
        'drop_prov': drop_prov,
        'line': line_row,
        'variants': variant_rows,
        'effect': effect_row,
        'prov': prov_rows,
        'superseded': superseded,
        'template': template,
    }


def apply_plans(tables, plans):
    event_lines = list(tables[LINE_TABLE])
    variants = list(tables[VARIANT_TABLE])
    effects = list(tables[EFFECT_TABLE])
    prov = list(tables[PROV_TABLE])
    drop_line, drop_effect, drop_variant, drop_prov = set(), set(), set(), set()
    for p in plans:
        drop_line |= p['drop_line_ids']
        drop_effect |= p['drop_effect_ids']
        drop_variant |= p.get('drop_variant_ids') or set()
        drop_prov |= set(p['drop_prov'])
    event_lines = [r for r in event_lines if r.get('line_id') not in drop_line]
    effects = [r for r in effects if r.get('effect_id') not in drop_effect]
    variants = [r for r in variants if (r.get('line_id'), r.get('speech_tier')) not in drop_variant]
    prov = [r for r in prov if (r['seed_table'], r['seed_row_key']) not in drop_prov]
    for p in plans:
        event_lines.append(p['line'])
        variants.extend(p.get('variants') or [])
        if p.get('effect') is not None:
            effects.append(p['effect'])
        prov.extend(p['prov'])
    return {LINE_TABLE: event_lines, VARIANT_TABLE: variants, EFFECT_TABLE: effects, PROV_TABLE: prov}


def _validate_seed_dir(seed_dir):
    conn = yeardb.new_db()
    try:
        yeardb.load_seed(conn, seed_dir)
        yeardb.check_rules(conn)
    except yeardb.ExportError as e:
        raise AgentqError('R002', f'approval refused: seed validation failed: {e}') from e
    except yeardb.CliError as e:
        raise AgentqError('R002', f'approval refused: seed validation failed: {e}') from e
    finally:
        conn.close()
    tables, _meta = load_seed_tables(seed_dir)
    keys = {(r['seed_table'], r['seed_row_key']) for r in tables[PROV_TABLE]}
    line_ids = {canonical({'line_id': r['line_id']}) for r in tables[LINE_TABLE]}
    variant_ids = {canonical({'line_id': r['line_id'], 'speech_tier': r['speech_tier']}) for r in tables[VARIANT_TABLE]}
    effect_ids = {canonical({'effect_id': r['effect_id']}) for r in tables[EFFECT_TABLE]}
    for table, key in keys:
        if table == LINE_TABLE and key not in line_ids:
            raise AgentqError('R003', 'provenance and queue disagree; run review verify')
        if table == VARIANT_TABLE and key not in variant_ids:
            raise AgentqError('R003', 'provenance and queue disagree; run review verify')
        if table == EFFECT_TABLE and key not in effect_ids:
            raise AgentqError('R003', 'provenance and queue disagree; run review verify')


def _restore_bytes(dest, old):
    if old is None:
        dest.unlink(missing_ok=True)
        return
    tmp = dest.with_name('.' + dest.name + '.restore.tmp')
    tmp.write_bytes(old)
    os.replace(tmp, dest)


def stage_and_replace(seed_dir, new_tables, meta, inject_fail=None):
    seed_dir = pathlib.Path(seed_dir)
    seed_dir.mkdir(parents=True, exist_ok=True)
    new_bytes = {}
    for table in TOUCHED:
        cols, pk = meta[table]
        new_bytes[table] = _write_jsonl_bytes(new_tables[table], cols, pk)

    complete = pathlib.Path(tempfile.mkdtemp(prefix='agentq-seed-', dir=str(seed_dir.parent)))
    backups = {}
    tmp_files = []
    try:
        for src in seed_dir.glob('*.jsonl'):
            (complete / src.name).write_bytes(src.read_bytes())
        for table, text in new_bytes.items():
            (complete / f'{table}.jsonl').write_text(text, encoding='utf-8')
        _validate_seed_dir(complete)

        for table in TOUCHED:
            dest = seed_dir / f'{table}.jsonl'
            backups[dest] = dest.read_bytes() if dest.exists() else None

        replaced = 0
        for table in TOUCHED:
            dest = seed_dir / f'{table}.jsonl'
            text = new_bytes[table]
            old = backups[dest]
            if old is not None and old.decode('utf-8') == text:
                continue
            tmp = dest.with_name('.' + dest.name + '.tmp')
            tmp.write_text(text, encoding='utf-8')
            tmp_files.append(tmp)
            os.replace(tmp, dest)
            replaced += 1
            if inject_fail == 'after_first_replace' and replaced == 1:
                raise AgentqError('R002', 'injected failure after first file replacement')
        _validate_seed_dir(seed_dir)
    except Exception:
        for dest, old in backups.items():
            _restore_bytes(dest, old)
        raise
    finally:
        for tmp in tmp_files:
            pathlib.Path(tmp).unlink(missing_ok=True)
        shutil.rmtree(complete, ignore_errors=True)


def plan_all(seed_dir, candidates, run_by_id, approved_at, inject_fail=None):
    tables, meta = load_seed_tables(seed_dir)
    plans = []
    working = {k: list(v) for k, v in tables.items()}
    for i, cand in enumerate(candidates):
        speaker = _cast_speaker(seed_dir, cand['cast_id'])
        fail = inject_fail if i == 0 else None
        template = False  # R4: no template-event marker exists yet (event-system); always the legacy path
        plan = plan_candidate_rows(
            working, cand, run_by_id[cand['run_id']], speaker, approved_at,
            inject_fail=fail, template=template,
        )
        if plan is None:
            continue
        working = apply_plans(working, [plan])
        plans.append(plan)
    final = apply_plans(tables, plans) if plans else {k: list(v) for k, v in tables.items()}
    return tables, meta, plans, final


def _table_name(r):
    if 'seed_table' in r:
        return PROV_TABLE
    if 'speech_tier' in r and 'line_id' in r and 'section' not in r:
        return VARIANT_TABLE
    if 'line_id' in r and 'section' in r:
        return LINE_TABLE
    return EFFECT_TABLE


def _pk_tuple(r):
    name = _table_name(r)
    if name == LINE_TABLE:
        return (r['line_id'],)
    if name == VARIANT_TABLE:
        return (r['line_id'], r['speech_tier'])
    if name == EFFECT_TABLE:
        return (r['effect_id'] is None, r['effect_id'])
    return (r['seed_table'], r['seed_row_key'])


def would_write_rows(seed_dir, candidates, run_by_id, approved_at):
    _tables, meta, _plans, final = plan_all(seed_dir, candidates, run_by_id, approved_at)
    wanted = []
    ids = {c['candidate_id'] for c in candidates}
    line_ids = {_line_id(c['option_id'], c['cast_id'], c['stage']) for c in candidates}
    for table in (LINE_TABLE, VARIANT_TABLE, EFFECT_TABLE, PROV_TABLE):
        cols, pk = meta[table]
        rows = final[table]
        if table == PROV_TABLE:
            rows = [r for r in rows if r['candidate_id'] in ids]
        elif table == LINE_TABLE:
            rows = [r for r in rows if r['line_id'] in line_ids]
        elif table == VARIANT_TABLE:
            rows = [r for r in rows if r['line_id'] in line_ids]
        else:
            keys = set()
            for r in final[PROV_TABLE]:
                if r['candidate_id'] in ids and r['seed_table'] == EFFECT_TABLE:
                    keys.add(json.loads(r['seed_row_key'])['effect_id'])
            rows = [r for r in rows if r['effect_id'] in keys]
        for r in rows:
            wanted.append({c: r.get(c) for c in cols})
    wanted.sort(key=lambda r: (_table_name(r), _pk_tuple(r)))
    return wanted


def write_seed(seed_dir, candidates, run_by_id, approved_at, inject_fail=None):
    _tables, meta, plans, final = plan_all(seed_dir, candidates, run_by_id, approved_at, inject_fail=inject_fail)
    if not plans:
        return
    stage_and_replace(seed_dir, final, meta, inject_fail=inject_fail)


def _load_jsonl_loose(path):
    path = pathlib.Path(path)
    if not path.exists():
        return []
    return [json.loads(raw) for raw in path.read_text(encoding='utf-8').splitlines() if raw.strip()]


def verify(conn, seed_dir):
    """Return a list of 'MISMATCH <kind> <detail>' lines."""
    seed_dir = pathlib.Path(seed_dir)
    prov = _load_jsonl_loose(seed_dir / 'content_provenance.jsonl')
    event_lines = {r['line_id']: r for r in _load_jsonl_loose(seed_dir / 'event_line.jsonl')}
    variants = {(r['line_id'], r['speech_tier']): r for r in _load_jsonl_loose(seed_dir / 'line_variant.jsonl')}
    effects = {r['effect_id']: r for r in _load_jsonl_loose(seed_dir / 'effect.jsonl')}
    mismatches = []
    written = set()
    from . import linesonly
    owned = linesonly.scene_seed()._owned_line
    def _line_of(row):
        try:
            key = json.loads(row.get('seed_row_key') or '{}')
        except json.JSONDecodeError:
            return None
        return key.get('line_id') if isinstance(key, dict) else None
    prov = [p for p in prov if not owned(_line_of(p))]
    for p in prov:
        cid = p.get('candidate_id')
        written.add(cid)
        cand = store.get_candidate(conn, cid)
        if cand is None:
            mismatches.append(f'MISMATCH unknown_candidate {p.get("seed_table")} {p.get("seed_row_key")}')
            continue
        if cand['review_status'] != 'approved':
            mismatches.append(f'MISMATCH not_approved {cid}')
        run = conn.execute('SELECT * FROM agent_run WHERE run_id=?', (cand['run_id'],)).fetchone()
        if run is None or run['run_id'] != p.get('run_id'):
            mismatches.append(f'MISMATCH run_id {cid}')
        if run is not None and run['input_hash'] != p.get('input_hash'):
            mismatches.append(f'MISMATCH input_hash {cid}')
        table, key = p.get('seed_table'), p.get('seed_row_key')
        try:
            key_obj = json.loads(key)
        except Exception:
            mismatches.append(f'MISMATCH seed_bytes {table} {key}')
            continue
        lines_map = effective_lines(cand)
        if table == LINE_TABLE:
            row = event_lines.get(key_obj.get('line_id'))
            base_tier = row.get('base_tier') if row else None
            want = lines_map.get(base_tier) if base_tier else None
            if row is None:
                mismatches.append(f'MISMATCH missing_row {cid} {table}')
            elif (
                row.get('text') != want
                or row.get('emotion_tag') != cand['emotion_tag']
                or row.get('stage') != cand['stage']
            ):
                mismatches.append(f'MISMATCH seed_bytes {table} {key}')
        elif table == VARIANT_TABLE:
            row = variants.get((key_obj.get('line_id'), key_obj.get('speech_tier')))
            want = lines_map.get(key_obj.get('speech_tier'))
            if row is None:
                mismatches.append(f'MISMATCH missing_row {cid} {table}')
            elif row.get('text') != want:
                mismatches.append(f'MISMATCH seed_bytes {table} {key}')
        elif table == EFFECT_TABLE:
            row = effects.get(key_obj.get('effect_id'))
            if row is None:
                mismatches.append(f'MISMATCH missing_row {cid} {table}')
            elif row.get('amount') != cand['approved_delta'] or row.get('cast_id') != cand['cast_id']:
                mismatches.append(f'MISMATCH seed_bytes {table} {key}')
        else:
            mismatches.append(f'MISMATCH unknown_table {table} {key}')
    for cid in written:
        cand = store.get_candidate(conn, cid)
        if cand is None:
            continue
        have = {(p['seed_table'], p['candidate_id']) for p in prov}
        if (LINE_TABLE, cid) not in have:
            mismatches.append(f'MISMATCH missing_seed_row {cid} {LINE_TABLE}')
        run = conn.execute('SELECT * FROM agent_run WHERE run_id=?', (cand['run_id'],)).fetchone()
        template = False  # R4: no template-event marker exists yet (event-system); always the legacy path
        if not template and (EFFECT_TABLE, cid) not in have:
            mismatches.append(f'MISMATCH missing_seed_row {cid} {EFFECT_TABLE}')
        if run is not None:
            try:
                extra = packet_tiers(run)[1:]
            except AgentqError:
                extra = []
            if extra and (VARIANT_TABLE, cid) not in have:
                mismatches.append(f'MISMATCH missing_seed_row {cid} {VARIANT_TABLE}')
    return mismatches
