#!/usr/bin/env python3
"""Authoring database tool for 두근두근 새내기.

  yeardb.py import [--year PATH]          year.json -> db/seed/*.jsonl (bootstrap, once)
  yeardb.py build  [--db PATH]            db/seed/*.jsonl -> SQLite (default db/content.db)
  yeardb.py export [--year PATH]          seed -> SQLite (memory) -> year.json (write)
  yeardb.py check  [--year PATH]          same as export, but only compare bytes; exit 1 on drift

Seed JSONL files are the git source of truth. The .db file is rebuilt and never
committed. The game never opens SQLite; it reads the exported year.json.
Uses the host Python sqlite3 (the Ren'Py SDK Python has none).
"""
import argparse, datetime, json, pathlib, sqlite3, sys

DB_DIR = pathlib.Path(__file__).resolve().parents[1]
REPO = DB_DIR.parent
SCHEMA = DB_DIR / 'schema.sql'
SEED = DB_DIR / 'seed'
PENDING = DB_DIR / 'pending_rule_exceptions.json'
RUNTIME = REPO / 'renpy/phase3-year-runtime'
YEAR = RUNTIME / 'game/data/year.json'

# Content tables written to / read from seed, in a stable order. Play-side tables
# (Part B) are never seeded.
CONTENT_TABLES = [
    'mbti_type', 'personality_pole', 'scene', 'speaker', 'world_flag', 'relationship_flag', 'clue',
    'catalog_meta', 'ruleset', 'ruleset_identity_clue', 'ruleset_identity_flag', 'rule_pole_affection',
    'mbti_affinity', 'initial_profile', 'initial_profile_affection', 'member', 'cast', 'expression_stage',
    'cast_info_reveal', 'route', 'route_milestone', 'calendar_entry', 'calendar_slot', 'event',
    'event_prerequisite', 'event_cast_binding', 'choice', 'choice_option', 'choice_option_appeal',
    'condition', 'event_line', 'event_callback', 'effect', 'boundary', 'boundary_route', 'ending',
    'content_provenance',
    'location', 'quest', 'item', 'memory_fragment',
]

# Rule constants fixed by CHECKs on `effect` (Founder decision 2026-11-25).
AFFECTION_DELTAS = [-5, 0, 5]
BOND_DELTAS = [-10, -5, 0, 5, 10]
REASON_VARIANTS = ['no_eligible_routes', 'explicit_decline']   # same order as the CHECK list
POLES = [('E', 'EI', 'I'), ('I', 'EI', 'E'), ('S', 'SN', 'N'), ('N', 'SN', 'S'),
         ('T', 'TF', 'F'), ('F', 'TF', 'T'), ('J', 'JP', 'P'), ('P', 'JP', 'J')]

# Key order templates: year.json objects are emitted in this order so the export
# is byte-identical. Keys not listed (new authoring notes) are appended in stored order.
ORDER = {
    'top': ['scope', 'versions', 'manifest', 'rules', 'initialProfiles', 'mbtiTypes', 'members', 'casts', 'routes',
            'calendarEntries', 'boundaries', 'events', 'endings', 'speakers', 'scenes', 'worldFlags',
            'relationshipFlags', 'clues'],
    'manifest': ['initialStateProfile', 'enabledRoutes', 'enabledEvents', 'contentStatus', 'officialEndingsComplete',
                 'productionActivated', 'developmentRuntimeEnabled', 'productionRuleApproval', 'sourceSHA256',
                 'independentNarrativeQA'],
    'rules': ['candidateThreshold', 'candidateComparison', 'candidateComparisonsUnderReview', 'approvalStatus',
              'endingPolicy', 'activityBudget', 'affectionDeltas', 'bondDeltas', 'identityRequiredClues',
              'identityPrerequisiteFlags', 'commonCloseEndingID'],
    'event': ['id', 'title', 'type', 'gameCastID', 'effectTargets', 'activeCastIDs', 'repeatPolicy', 'scene',
              'entryNodeID', 'completionNodeID', 'lines', 'after', 'purpose', 'beatContract', 'reads', 'onComplete',
              'availability', 'activityCost', 'returnPoint', 'saveBoundary', 'completionContract', 'status',
              'sourceIDs', 'knowledgeDisclosure', 'callbacks', 'endingID', 'minimumDialogueLines', 'reasonVariants',
              'bindingContract', 'choice', 'presentationContract', 'requiredReasonVariants', 'reasonVariantLines',
              'entryVariantContract', 'displayOrder', 'stageBinding', 'activity'],
    'option': ['id', 'text', 'displayOrder', 'requires', 'effects', 'responseContract', 'response', 'nextContract',
               'visibleWhen', 'enabledWhen', 'effectApplication', 'authoredDialogueStatus', 'textKey'],
    'condition': ['kind', 'scope', 'characterConfigID', 'parameter', 'gameCastID', 'id', 'value', 'condition',
                  'conditions'],
}
EVENT_TYPED = {'id', 'title', 'type', 'gameCastID', 'effectTargets', 'activeCastIDs', 'repeatPolicy', 'scene',
               'lines', 'after', 'purpose', 'onComplete', 'availability', 'callbacks', 'choice', 'displayOrder',
               'activity', 'reasonVariantLines'}
OPTION_TYPED = {'id', 'text', 'displayOrder', 'requires', 'effects', 'responseContract', 'response',
                'visibleWhen', 'enabledWhen', 'textKey'}


class ExportError(RuntimeError):
    pass


def ordered(obj, template):
    out = {k: obj[k] for k in template if k in obj}
    out.update((k, v) for k, v in obj.items() if k not in out)
    return out


def b(v):
    return None if v is None else int(bool(v))


def jtext(v):
    return json.dumps(v, ensure_ascii=False, separators=(',', ':'))


# ----------------------------------------------------------------- import

def year_to_rows(d):
    """Map one year.json dict to {table: [row, ...]} in schema column names."""
    rows = {t: [] for t in CONTENT_TABLES}
    add = lambda t, **r: rows[t].append(r)
    cond_ids, eff_ids = [0], [0]

    for i, code in enumerate(d['mbtiTypes']): add('mbti_type', code=code, sort_order=i)
    for pole, axis, opp in POLES: add('personality_pole', pole=pole, axis=axis, opposite_pole=opp)
    add('rule_pole_affection', id=1, match_amount=5, mismatch_amount=-5, neutral_amount=0)
    for i, (k, v) in enumerate(d['scenes'].items()): add('scene', scene_id=k, image_path=v, sort_order=i)
    for i, (k, v) in enumerate(d['speakers'].items()):
        if set(v) != {'name', 'actorID'}: raise ExportError('Unsupported speaker field: ' + k)
        add('speaker', speaker_id=k, name=v['name'], actor_id=v['actorID'], sort_order=i)
    for t, key, col in (('world_flag', 'worldFlags', 'flag_id'), ('relationship_flag', 'relationshipFlags', 'flag_id'),
                        ('clue', 'clues', 'clue_id')):
        for i, x in enumerate(d[key]): add(t, **{col: x, 'sort_order': i})

    v, m, r = d['versions'], d['manifest'], d['rules']
    if m['enabledRoutes'] != [x['routeID'] for x in d['routes']] or m['enabledEvents'] != [e['id'] for e in d['events']]:
        raise ExportError('manifest.enabled* is not the full route/event list; cannot derive it')
    if r['affectionDeltas'] != AFFECTION_DELTAS or r['bondDeltas'] != BOND_DELTAS:
        raise ExportError('Delta sets differ from the schema CHECK constants')
    add('catalog_meta', id=1, scope=d['scope'], schema_version=v['schemaVersion'], content_version=v['contentVersion'],
        ruleset_version=v['rulesetVersion'], cast_mapping_version=v['castMappingVersion'], build_id=v['buildID'],
        initial_state_profile_id=m['initialStateProfile'], content_status=m['contentStatus'],
        official_endings_complete=m['officialEndingsComplete'], production_activated=b(m['productionActivated']),
        development_runtime_enabled=b(m['developmentRuntimeEnabled']), source_sha256=m.get('sourceSHA256'),
        extra_json={k: x for k, x in m.items() if k not in {
            'initialStateProfile', 'enabledRoutes', 'enabledEvents', 'contentStatus', 'officialEndingsComplete',
            'productionActivated', 'developmentRuntimeEnabled', 'sourceSHA256'}})
    add('ruleset', id=1, candidate_threshold=r['candidateThreshold'], candidate_comparison=r['candidateComparison'],
        activity_budget=r['activityBudget'], approval_status=r['approvalStatus'], ending_policy=r['endingPolicy'],
        common_close_ending_id=r['commonCloseEndingID'],
        extra_json={k: x for k, x in r.items() if k not in {
            'candidateThreshold', 'candidateComparison', 'activityBudget', 'approvalStatus', 'endingPolicy',
            'affectionDeltas', 'bondDeltas', 'identityRequiredClues', 'identityPrerequisiteFlags',
            'commonCloseEndingID'}})
    for i, x in enumerate(r['identityRequiredClues']): add('ruleset_identity_clue', clue_id=x, seq=i)
    for i, x in enumerate(r['identityPrerequisiteFlags']): add('ruleset_identity_flag', flag_id=x, seq=i)

    for i, (pid, p) in enumerate(d['initialProfiles'].items()):
        if list(p) != ['affection', 'bond', 'developmentOnly', 'sourceMeaning']:
            raise ExportError('Unsupported initial profile fields: ' + pid)
        add('initial_profile', profile_id=pid, bond=p['bond'], development_only=b(p['developmentOnly']),
            source_meaning=p['sourceMeaning'], sort_order=i)
        for cid, a in p['affection'].items(): add('initial_profile_affection', profile_id=pid, cast_id=cid, affection=a)
    for i, x in enumerate(d['members']):
        add('member', member_id=x['canonicalMemberID'], source_version=x.get('sourceVersion'),
            canonical_mbti=x.get('canonicalMBTI'), sort_order=i)
    for c in d['casts']:
        add('cast', cast_id=c['gameCastID'], member_id=c['canonicalMemberID'], role_mbti=c['roleMBTI'], name=c['name'],
            speaker_id=c['speakerID'], actor_id=c['actorID'], assignment_kind=c.get('assignmentKind'),
            assignment_status=c['assignmentStatus'], display_order=c['displayOrder'])

    for rt in d['routes']:
        if list(rt['milestones']) != rt['milestoneOrder']: raise ExportError('Milestone map order differs: ' + rt['routeID'])
        add('route', route_id=rt['routeID'], cast_id=rt['gameCastID'], entry_event_id=rt['entryEventID'],
            finale_event_id=rt['finaleEventID'], runtime_enabled=b(rt['runtimeEnabled']),
            content_status=rt['contentStatus'], display_order=rt['displayOrder'])
        for i, k in enumerate(rt['milestoneOrder']):
            add('route_milestone', route_id=rt['routeID'], milestone_key=k, seq=i, event_id=rt['milestones'][k])

    prev = None
    for ce in d['calendarEntries']:
        g = ce['gapFromPrevious']
        if (g is None) != (prev is None): raise ExportError('gapFromPrevious must be null only on the first day')
        if g is not None and (g['from'], g['to'], g['omittedCalendarDays']) != (prev, ce['date'], _days(prev, ce['date']) - 1):
            raise ExportError('gapFromPrevious is not derivable: ' + ce['id'])
        add('calendar_entry', entry_id=ce['id'], date=ce['date'], title=ce['title'], scene_id=ce['scene'],
            allow_activities=b(ce['allowActivities']), activity_budget=ce['activityBudget'],
            time_meaning=ce['timeMeaning'], gap_text_draft=(g or {}).get('textDraft'),
            gap_must_not_imply=(g or {}).get('mustNotImply'))
        for i, e in enumerate(ce['mandatoryEvents']):
            sel = e.startswith('@selected.')
            add('calendar_slot', entry_id=ce['id'], seq=i, event_id=None if sel else e,
                milestone_key=e.split('.', 1)[1] if sel else None)
        prev = ce['date']

    def cond(c, parent=None, seq=0):
        if c is None: return None
        cond_ids[0] += 1; cid = cond_ids[0]
        k, sc = c['kind'], c.get('scope')
        known = {'kind', 'scope', 'gameCastID', 'id', 'value', 'condition', 'conditions', 'characterConfigID', 'parameter'}
        if set(c) - known: raise ExportError('Unsupported condition field: ' + str(set(c) - known))
        add('condition', condition_id=cid, parent_id=parent, seq=seq, kind=k, scope=sc,
            cast_id=c.get('gameCastID'),
            world_flag_id=c['id'] if k == 'flag' and sc == 'world' else None,
            relationship_flag_id=c['id'] if k == 'flag' and sc == 'relationship' else None,
            clue_id=c['id'] if k == 'clue' else None,
            event_id=c['id'] if k == 'completedEvent' else None,
            option_id=c['id'] if k == 'choiceMade' else None,
            int_value=c.get('value') if k in ('affectionAtLeast', 'bondAtLeast') else None,
            bool_value=b(c['value']) if 'value' in c and k in ('flag', 'clue', 'completedEvent', 'choiceMade', 'routeLocked') else None,
            text_value=c.get('value') if k in ('endingReason', 'personality') else None,
            config_id=c.get('characterConfigID'), parameter=c.get('parameter'))
        if k == 'not': cond(c['condition'], cid, 0)
        for i, ch in enumerate(c.get('conditions', [])): cond(ch, cid, i)
        return cid

    def effect(f, seq, option=None, event=None):
        eff_ids[0] += 1
        k, sc = f['kind'], f.get('scope')
        if set(f) - {'kind', 'scope', 'gameCastID', 'id', 'amount', 'value'}: raise ExportError('Unsupported effect field')
        if k == 'clue' and 'value' in f: raise ExportError('Clue effect value is not stored')
        add('effect', effect_id=eff_ids[0], option_id=option, on_complete_event_id=event, seq=seq, kind=k,
            scope=sc, cast_id=f.get('gameCastID'), amount=f.get('amount'),
            world_flag_id=f['id'] if k == 'flag' and sc == 'world' else None,
            relationship_flag_id=f['id'] if k == 'flag' and sc == 'relationship' else None,
            clue_id=f['id'] if k == 'clue' else None, value=b(f.get('value')) if k == 'flag' else None)

    def line(l, eid, section, seq, option=None, variant=None):
        if set(l) - {'id', 'speaker', 'text', 'condition', 'textKey'}: raise ExportError('Unsupported line field: ' + l['id'])
        add('event_line', line_id=l['id'], event_id=eid, section=section, option_id=option, reason_variant=variant,
            seq=seq, speaker_id=l['speaker'], text=l['text'], text_key=l.get('textKey'),
            condition_id=cond(l.get('condition')))

    for e in d['events']:
        av = e['availability']
        if e['type'] == 'ending':
            if list(av) != ['resolvedEndingID']: raise ExportError('Unsupported ending availability: ' + e['id'])
        if 'activity' in e and {k: x for k, x in e['activity'].items() if k != 'cost'} != av:
            raise ExportError('activity must equal availability plus cost: ' + e['id'])
        if 'reasonVariantLines' in e and list(e['reasonVariantLines']) != [x for x in REASON_VARIANTS if x in e['reasonVariantLines']]:
            raise ExportError('reasonVariantLines order differs from the schema order: ' + e['id'])
        add('event', event_id=e['id'], title=e['title'], type=e['type'], cast_id=e['gameCastID'],
            repeat_policy=e['repeatPolicy'], scene_id=e['scene'], purpose=e['purpose'], display_order=e['displayOrder'],
            not_before=av.get('notBefore'), not_after=av.get('notAfter'),
            requires_introduction=b(av.get('requiresIntroduction')), requires_world_flag_id=av.get('requiresWorldFlag'),
            requires_selected_route_id=av.get('requiresSelectedRouteID'), resolved_ending_id=av.get('resolvedEndingID'),
            activity_cost=e['activity']['cost'] if 'activity' in e else None,
            extra_json={k: x for k, x in e.items() if k not in EVENT_TYPED})
        for i, p in enumerate(av.get('prerequisiteEventIDs', [])):
            add('event_prerequisite', event_id=e['id'], required_event_id=p, seq=i)
        for role, key in (('effect_target', 'effectTargets'), ('active', 'activeCastIDs')):
            for i, cid in enumerate(e[key]): add('event_cast_binding', event_id=e['id'], cast_id=cid, role=role, seq=i)
        for i, l in enumerate(e['lines']): line(l, e['id'], 'body', i)
        for i, l in enumerate(e['after']): line(l, e['id'], 'after', i)
        for var, ls in e.get('reasonVariantLines', {}).items():
            for i, l in enumerate(ls): line(l, e['id'], 'reason_variant', i, variant=var)
        for i, f in enumerate(e['onComplete']): effect(f, i, event=e['id'])
        for i, cb in enumerate(e['callbacks']):
            if list(cb) != ['callbackID', 'condition', 'whenTrue', 'whenFalse', 'runtimeForm']:
                raise ExportError('Unsupported callback fields: ' + e['id'])
            add('event_callback', callback_id=cb['callbackID'], event_id=e['id'], seq=i, condition_id=cond(cb['condition']),
                when_true=cb['whenTrue'], when_false=cb['whenFalse'], runtime_form=cb['runtimeForm'])
        ch = e.get('choice')
        if ch is not None:
            if list(ch) != ['id', 'prompt', 'options']: raise ExportError('Unsupported choice fields: ' + e['id'])
            add('choice', event_id=e['id'], choice_id=ch['id'], prompt=ch['prompt'], choice_family='authored')
            for o in ch['options']:
                add('choice_option', option_id=o['id'], event_id=e['id'], display_order=o['displayOrder'], text=o['text'],
                    text_key=o.get('textKey'), requires_condition_id=cond(o['requires']),
                    visible_when_condition_id=cond(o['visibleWhen']), enabled_when_condition_id=cond(o['enabledWhen']),
                    response_contract=o['responseContract'],
                    extra_json={k: x for k, x in o.items() if k not in OPTION_TYPED})
                for i, f in enumerate(o['effects']): effect(f, i, option=o['id'])
                for i, l in enumerate(o['response']): line(l, e['id'], 'response', i, option=o['id'])

    for i, bd in enumerate(d['boundaries']):
        add('boundary', boundary_id=bd['id'], kind=bd['kind'], after_event_id=bd['afterEventID'], route_id=bd.get('routeID'),
            zero_candidate_ending_id=bd.get('zeroCandidateEndingID'), decline_reason=bd.get('declineReason'),
            one_candidate=bd.get('oneCandidate'), priority=bd.get('priority'), resolution=bd.get('resolution'), sort_order=i)
        for j, rid in enumerate(bd.get('eligibleRouteIDs', [])): add('boundary_route', boundary_id=bd['id'], route_id=rid, seq=j)
    for i, n in enumerate(d['endings']):
        add('ending', ending_id=n['endingID'], route_id=n['routeID'], cast_id=n['gameCastID'], kind=n['kind'],
            event_id=n['eventID'], content_scope=n['contentScope'], official=b(n['official']), sort_order=i)
    return rows


def _days(a, b_):
    return (datetime.date.fromisoformat(b_) - datetime.date.fromisoformat(a)).days


# ------------------------------------------------------------ seed <-> db

def _columns(conn, table):
    return [r[1] for r in conn.execute(f'PRAGMA table_info("{table}")')]


def _pk(conn, table):
    cols = sorted((r[5], r[1]) for r in conn.execute(f'PRAGMA table_info("{table}")') if r[5])
    return [c for _, c in cols]


def new_db(path=':memory:'):
    conn = sqlite3.connect(path)
    conn.execute('PRAGMA foreign_keys=ON')
    conn.executescript(SCHEMA.read_text())
    return conn


def write_seed(rows, seed_dir=SEED):
    conn = new_db()
    try:
        _write_seed(conn, rows, seed_dir)
    finally:
        conn.close()


def _write_seed(conn, rows, seed_dir):
    seed_dir.mkdir(exist_ok=True)
    for old in seed_dir.glob('*.jsonl'): old.unlink()
    for table in CONTENT_TABLES:
        if not rows.get(table): continue
        cols, pk = _columns(conn, table), _pk(conn, table)
        ordered_rows = sorted(rows[table], key=lambda r: tuple((r[c] is None, r[c]) for c in pk))
        with open(seed_dir / f'{table}.jsonl', 'w', encoding='utf-8') as fh:
            for r in ordered_rows:
                if set(r) - set(cols): raise ExportError(f'{table}: unknown columns {set(r) - set(cols)}')
                fh.write(json.dumps({c: r.get(c) for c in cols}, ensure_ascii=False, separators=(',', ':')) + '\n')


def load_seed(conn, seed_dir=SEED):
    files = {p.stem: p for p in seed_dir.glob('*.jsonl')}
    unknown = set(files) - set(CONTENT_TABLES)
    if unknown: raise ExportError('Seed files for unknown tables: ' + ', '.join(sorted(unknown)))
    conn.execute('PRAGMA defer_foreign_keys=ON')   # cycles (event<->route, condition<->option) checked at commit
    conn.execute('BEGIN')
    for table in CONTENT_TABLES:
        if table not in files: continue
        cols = _columns(conn, table)
        for n, raw in enumerate(files[table].read_text(encoding='utf-8').splitlines(), 1):
            r = json.loads(raw)
            if set(r) != set(cols): raise ExportError(f'{table}.jsonl:{n}: columns differ from schema')
            vals = [jtext(r[c]) if c.endswith('_json') else r[c] for c in cols]
            try:
                conn.execute(f'INSERT INTO "{table}" ({",".join(cols)}) VALUES ({",".join("?" * len(cols))})', vals)
            except sqlite3.Error as e:
                raise ExportError(f'{table}.jsonl:{n}: {e}') from e
    bad = conn.execute('PRAGMA foreign_key_check').fetchall()
    if bad:
        conn.rollback()
        detail = ', '.join(f'{t} row {rowid} -> {parent}' for t, rowid, parent, _ in bad[:5])
        raise ExportError(f'Foreign key check failed: {detail}')
    try:
        conn.commit()
    except sqlite3.Error as e:
        raise ExportError(f'Foreign key check failed at commit: {e}') from e
    return conn


def build(path=':memory:', seed_dir=SEED):
    if path != ':memory:':
        pathlib.Path(path).unlink(missing_ok=True)
    conn = new_db(path)
    try:
        return load_seed(conn, seed_dir)
    except BaseException:
        conn.close()
        raise


# ----------------------------------------------------------------- export

def _rows(conn, sql, *args):
    conn.row_factory = sqlite3.Row
    return [dict(r) for r in conn.execute(sql, args)]


def check_rules(conn):
    """Export gate: FK check, rule views, and the pending-exception list must agree."""
    fk = conn.execute('PRAGMA foreign_key_check').fetchall()
    if fk: raise ExportError(f'Foreign key violations: {fk[:5]}')
    pending = json.loads(PENDING.read_text(encoding='utf-8')) if PENDING.exists() else {}
    problems = []
    for view in ('v_check_affection_choice_three', 'v_check_personality_choice_shape'):
        found = {r[0] for r in conn.execute(f'SELECT event_id FROM {view}')}
        allowed = set(pending.get(view, {}).get('eventIDs', []))
        for x in sorted(found - allowed): problems.append(f'{view}: {x} violates the rule')
        for x in sorted(allowed - found): problems.append(f'{view}: {x} is fixed; remove it from {PENDING.name}')
    if problems: raise ExportError('Rule check failed:\n  ' + '\n  '.join(problems))


def db_to_year(conn):
    q = lambda sql, *a: _rows(conn, sql, *a)
    one = lambda sql, *a: q(sql, *a)[0]
    meta, rules = one('SELECT * FROM catalog_meta'), one('SELECT * FROM ruleset')

    conds = {r['condition_id']: r for r in q('SELECT * FROM condition')}
    kids = {}
    for r in sorted(conds.values(), key=lambda r: r['seq']):
        kids.setdefault(r['parent_id'], []).append(r['condition_id'])

    def cond(cid):
        if cid is None: return None
        r = conds[cid]; k = r['kind']; o = {'kind': k}
        if k == 'flag':
            o['scope'] = r['scope']
            if r['scope'] == 'relationship': o['gameCastID'] = r['cast_id']
            o['id'] = r['world_flag_id'] or r['relationship_flag_id']
        elif k in ('clue', 'completedEvent', 'choiceMade'):
            o['id'] = r['clue_id'] or r['event_id'] or r['option_id']
        elif k == 'affectionAtLeast':
            o['gameCastID'] = r['cast_id']; o['value'] = r['int_value']
        elif k == 'bondAtLeast':
            o['value'] = r['int_value']
        elif k in ('endingReason', 'personality'):
            if k == 'personality': o.update(characterConfigID=r['config_id'], parameter=r['parameter'])
            o['value'] = r['text_value']
        if r['bool_value'] is not None: o['value'] = bool(r['bool_value'])
        if k == 'not': o['condition'] = cond(kids[cid][0])
        if k in ('all', 'any'): o['conditions'] = [cond(c) for c in kids.get(cid, [])]
        return ordered(o, ORDER['condition'])

    effects = {}
    for f in q('SELECT * FROM effect ORDER BY seq'):
        k = f['kind']; o = {'kind': k}
        if k == 'affection': o.update(gameCastID=f['cast_id'], amount=f['amount'])
        elif k == 'bond': o['amount'] = f['amount']
        elif k == 'flag':
            o['scope'] = f['scope']
            if f['scope'] == 'relationship': o['gameCastID'] = f['cast_id']
            o.update(id=f['world_flag_id'] or f['relationship_flag_id'], value=bool(f['value']))
        elif k == 'clue': o['id'] = f['clue_id']
        effects.setdefault(f['option_id'] or ('event', f['on_complete_event_id']), []).append(o)

    lines = {}
    for l in q('SELECT * FROM event_line ORDER BY seq'):
        o = {'id': l['line_id'], 'speaker': l['speaker_id'], 'text': l['text']}
        if l['condition_id'] is not None: o['condition'] = cond(l['condition_id'])
        if l['text_key'] is not None: o['textKey'] = l['text_key']
        key = l['option_id'] if l['section'] == 'response' else (l['event_id'], l['section'], l['reason_variant'])
        lines.setdefault(key, []).append(o)

    group = lambda sql, key, val: _group(q(sql), key, val)
    prereq = group('SELECT * FROM event_prerequisite ORDER BY seq', 'event_id', 'required_event_id')
    targets = group("SELECT * FROM event_cast_binding WHERE role='effect_target' ORDER BY seq", 'event_id', 'cast_id')
    active = group("SELECT * FROM event_cast_binding WHERE role='active' ORDER BY seq", 'event_id', 'cast_id')
    callbacks = {}
    for cb in q('SELECT * FROM event_callback ORDER BY seq'):
        callbacks.setdefault(cb['event_id'], []).append({
            'callbackID': cb['callback_id'], 'condition': cond(cb['condition_id']), 'whenTrue': cb['when_true'],
            'whenFalse': cb['when_false'], 'runtimeForm': cb['runtime_form']})
    choices = {c['event_id']: c for c in q('SELECT * FROM choice')}
    options = {}
    for o in q('SELECT * FROM choice_option ORDER BY display_order'):
        opt = {'id': o['option_id'], 'text': o['text'], 'displayOrder': o['display_order'],
               'requires': cond(o['requires_condition_id']), 'effects': effects.get(o['option_id'], []),
               'responseContract': o['response_contract'], 'response': lines.get(o['option_id'], []),
               'visibleWhen': cond(o['visible_when_condition_id']), 'enabledWhen': cond(o['enabled_when_condition_id'])}
        if o['text_key'] is not None: opt['textKey'] = o['text_key']
        opt.update(json.loads(o['extra_json']))
        options.setdefault(o['event_id'], []).append(ordered(opt, ORDER['option']))

    events = []
    for e in q('SELECT * FROM event ORDER BY display_order'):
        eid = e['event_id']
        if e['type'] == 'ending':
            av = {'resolvedEndingID': e['resolved_ending_id']}
        else:
            av = {'notBefore': e['not_before'], 'notAfter': e['not_after'],
                  'requiresIntroduction': bool(e['requires_introduction']), 'prerequisiteEventIDs': prereq.get(eid, []),
                  'requiresSelectedRouteID': e['requires_selected_route_id']}
            if e['requires_world_flag_id'] is not None: av['requiresWorldFlag'] = e['requires_world_flag_id']
        ev = {'id': eid, 'title': e['title'], 'type': e['type'], 'gameCastID': e['cast_id'],
              'effectTargets': targets.get(eid, []), 'activeCastIDs': active.get(eid, []),
              'repeatPolicy': e['repeat_policy'], 'scene': e['scene_id'],
              'lines': lines.get((eid, 'body', None), []), 'after': lines.get((eid, 'after', None), []),
              'purpose': e['purpose'], 'onComplete': effects.get(('event', eid), []), 'availability': av,
              'callbacks': callbacks.get(eid, []), 'displayOrder': e['display_order']}
        if eid in choices:
            ev['choice'] = {'id': choices[eid]['choice_id'], 'prompt': choices[eid]['prompt'], 'options': options.get(eid, [])}
        if e['activity_cost'] is not None:
            ev['activity'] = dict(cost=e['activity_cost'], **av)
        variants = {v: lines[(eid, 'reason_variant', v)] for v in REASON_VARIANTS if (eid, 'reason_variant', v) in lines}
        if variants: ev['reasonVariantLines'] = variants
        ev.update(json.loads(e['extra_json']))
        events.append(ordered(ev, ORDER['event']))

    routes = []
    for rt in q('SELECT * FROM route ORDER BY display_order'):
        ms = q('SELECT * FROM route_milestone WHERE route_id=? ORDER BY seq', rt['route_id'])
        ends = q('SELECT * FROM ending WHERE route_id=? ORDER BY sort_order', rt['route_id'])
        routes.append({'routeID': rt['route_id'], 'gameCastID': rt['cast_id'], 'entryEventID': rt['entry_event_id'],
                       'finaleEventID': rt['finale_event_id'], 'milestones': {m['milestone_key']: m['event_id'] for m in ms},
                       'milestoneOrder': [m['milestone_key'] for m in ms], 'endings': {n['kind']: n['ending_id'] for n in ends},
                       'runtimeEnabled': bool(rt['runtime_enabled']), 'contentStatus': rt['content_status'],
                       'displayOrder': rt['display_order']})

    calendar, prev = [], None
    for ce in q('SELECT * FROM calendar_entry ORDER BY date'):
        slots = q('SELECT * FROM calendar_slot WHERE entry_id=? ORDER BY seq', ce['entry_id'])
        gap = None if prev is None else {'from': prev, 'to': ce['date'], 'omittedCalendarDays': _days(prev, ce['date']) - 1,
                                        'textDraft': ce['gap_text_draft'], 'mustNotImply': ce['gap_must_not_imply']}
        calendar.append({'id': ce['entry_id'], 'date': ce['date'],
                         'mandatoryEvents': [s['event_id'] or '@selected.' + s['milestone_key'] for s in slots],
                         'allowActivities': bool(ce['allow_activities']), 'activityBudget': ce['activity_budget'],
                         'gapFromPrevious': gap, 'timeMeaning': ce['time_meaning'], 'scene': ce['scene_id'],
                         'title': ce['title']})
        prev = ce['date']

    boundaries = []
    for bd in q('SELECT * FROM boundary ORDER BY sort_order'):
        o = {'id': bd['boundary_id'], 'kind': bd['kind'], 'afterEventID': bd['after_event_id']}
        for col, key in (('route_id', 'routeID'), ('priority', 'priority'), ('zero_candidate_ending_id', 'zeroCandidateEndingID'),
                         ('one_candidate', 'oneCandidate'), ('decline_reason', 'declineReason'), ('resolution', 'resolution')):
            if bd[col] is not None: o[key] = bd[col]
        if bd['kind'] == 'route':
            o['eligibleRouteIDs'] = [r['route_id'] for r in q('SELECT * FROM boundary_route WHERE boundary_id=? ORDER BY seq', bd['boundary_id'])]
        boundaries.append(o)

    profiles = {}
    for p in q('SELECT * FROM initial_profile ORDER BY sort_order'):
        aff = q('SELECT a.* FROM initial_profile_affection a JOIN "cast" c USING (cast_id) WHERE profile_id=? ORDER BY c.display_order', p['profile_id'])
        profiles[p['profile_id']] = {'affection': {a['cast_id']: a['affection'] for a in aff}, 'bond': p['bond'],
                                     'developmentOnly': bool(p['development_only']), 'sourceMeaning': p['source_meaning']}

    def member(r):
        o = {'canonicalMemberID': r['member_id']}
        if r['source_version'] is not None: o['sourceVersion'] = r['source_version']
        if r['canonical_mbti'] is not None: o['canonicalMBTI'] = r['canonical_mbti']
        return o

    def cast(r):
        o = {'gameCastID': r['cast_id'], 'canonicalMemberID': r['member_id'], 'name': r['name'], 'roleMBTI': r['role_mbti'],
             'speakerID': r['speaker_id'], 'actorID': r['actor_id']}
        if r['assignment_kind'] is not None: o['assignmentKind'] = r['assignment_kind']
        o.update(assignmentStatus=r['assignment_status'], displayOrder=r['display_order'])
        return o

    manifest = {'initialStateProfile': meta['initial_state_profile_id'], 'enabledRoutes': [r['routeID'] for r in routes],
                'enabledEvents': [e['id'] for e in events], 'contentStatus': meta['content_status'],
                'officialEndingsComplete': meta['official_endings_complete'],
                'productionActivated': bool(meta['production_activated']),
                'developmentRuntimeEnabled': bool(meta['development_runtime_enabled'])}
    if meta['source_sha256'] is not None: manifest['sourceSHA256'] = meta['source_sha256']
    manifest.update(json.loads(meta['extra_json']))
    rule_obj = {'candidateThreshold': rules['candidate_threshold'], 'candidateComparison': rules['candidate_comparison'],
                'approvalStatus': rules['approval_status'], 'endingPolicy': rules['ending_policy'],
                'activityBudget': rules['activity_budget'], 'affectionDeltas': AFFECTION_DELTAS, 'bondDeltas': BOND_DELTAS,
                'identityRequiredClues': [r['clue_id'] for r in q('SELECT * FROM ruleset_identity_clue ORDER BY seq')],
                'identityPrerequisiteFlags': [r['flag_id'] for r in q('SELECT * FROM ruleset_identity_flag ORDER BY seq')],
                'commonCloseEndingID': rules['common_close_ending_id']}
    rule_obj.update(json.loads(rules['extra_json']))
    col = lambda sql, c: [r[c] for r in q(sql)]
    return ordered({
        'scope': meta['scope'],
        'versions': {'schemaVersion': meta['schema_version'], 'contentVersion': meta['content_version'],
                     'rulesetVersion': meta['ruleset_version'], 'castMappingVersion': meta['cast_mapping_version'],
                     'buildID': meta['build_id']},
        'manifest': ordered(manifest, ORDER['manifest']),
        'rules': ordered(rule_obj, ORDER['rules']),
        'initialProfiles': profiles,
        'mbtiTypes': col('SELECT code FROM mbti_type ORDER BY sort_order', 'code'),
        'members': [member(r) for r in q('SELECT * FROM member ORDER BY sort_order')],
        'casts': [cast(r) for r in q('SELECT * FROM "cast" ORDER BY display_order')],
        'routes': routes, 'calendarEntries': calendar, 'boundaries': boundaries, 'events': events,
        'endings': [{'endingID': n['ending_id'], 'routeID': n['route_id'], 'gameCastID': n['cast_id'], 'kind': n['kind'],
                     'eventID': n['event_id'], 'contentScope': n['content_scope'], 'official': bool(n['official'])}
                    for n in q('SELECT * FROM ending ORDER BY sort_order')],
        'speakers': {s['speaker_id']: {'name': s['name'], 'actorID': s['actor_id']} for s in q('SELECT * FROM speaker ORDER BY sort_order')},
        'scenes': {s['scene_id']: s['image_path'] for s in q('SELECT * FROM scene ORDER BY sort_order')},
        'worldFlags': col('SELECT flag_id FROM world_flag ORDER BY sort_order', 'flag_id'),
        'relationshipFlags': col('SELECT flag_id FROM relationship_flag ORDER BY sort_order', 'flag_id'),
        'clues': col('SELECT clue_id FROM clue ORDER BY sort_order', 'clue_id'),
    }, ORDER['top'])


def _group(rows, key, val):
    out = {}
    for r in rows: out.setdefault(r[key], []).append(r[val])
    return out


def render(year):
    """Same text format as scripts/compile_year.py."""
    return json.dumps(year, ensure_ascii=False, indent=2) + '\n'


def validate_runtime(year):
    sys.path.insert(0, str(RUNTIME / 'game'))
    from p2_core import compile_catalog
    compile_catalog(year)


def export_text(seed_dir=SEED):
    conn = build(':memory:', seed_dir)
    try:
        check_rules(conn)
        year = db_to_year(conn)
    finally:
        conn.close()
    validate_runtime(year)
    return render(year)


# -------------------------------------------------------------------- cli

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('command', choices=['import', 'build', 'export', 'check'])
    ap.add_argument('--year', type=pathlib.Path, default=YEAR)
    ap.add_argument('--db', default=str(DB_DIR / 'content.db'))
    a = ap.parse_args(argv)
    try:
        if a.command == 'import':
            year = json.loads(a.year.read_text(encoding='utf-8'))
            write_seed(year_to_rows(year))
            print(f'seed written: {SEED}')
        elif a.command == 'build':
            build(a.db).close()
            print(f'database built: {a.db}')
        elif a.command == 'export':
            a.year.write_text(export_text(), encoding='utf-8')
            print(f'exported: {a.year}')
        else:
            text, current = export_text(), a.year.read_text(encoding='utf-8')
            if text != current:
                cur, new = json.loads(current), json.loads(text)
                kind = 'byte drift only (same JSON values)' if cur == new else 'content drift'
                print(f'FAIL: {a.year} differs from the seed export: {kind}', file=sys.stderr)
                return 1
            print(f'OK: seed export is byte-identical to {a.year}')
    except ExportError as e:
        print(f'FAIL: {e}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
