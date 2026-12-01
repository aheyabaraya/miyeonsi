"""C5 impact: reverse FK, tokens, assets, agent queue, literal notes."""
import json, pathlib, sqlite3
from .errors import CliError
from .core import CONTENT_TABLES, _columns, _pk, build
from .names import names_by_cast
from .tokens import TOKEN_FIELDS, parse_token

TEXT_TABLES = {
    'member_name', 'cast_name_override', 'event_line', 'choice_option', 'choice',
    'event', 'event_callback', 'speaker',
}
ASSET_TABLES = {
    'asset', 'asset_revision', 'cast_asset', 'actor_layout', 'scene', 'expression_stage',
}
RULE_TABLES = {
    'rule_pole_affection', 'rule_event_outcome', 'rule_dropout', 'rule_quick_ending', 'emotion',
    'mbti_affinity', 'ruleset', 'effect', 'condition',
    'registry_import', 'situation_tag', 'option_intent', 'type_trap', 'emotion_override',
}
# Tables whose rows build game structure (IDs, order, flow). Their ID and FK matches are classified by the matched
# column's DB-10 class (export_paths: EXPORT_PATHS x save_contract.FIELD_CLASSES), like the mixed tables below.
STRUCTURE_TABLES = {
    'cast', 'route', 'route_milestone', 'calendar_entry', 'calendar_slot',
    'event_prerequisite', 'event_cast_binding', 'boundary', 'boundary_route', 'ending',
    'template_beat', 'beat_option_authored', 'beat_option_memory',
    'event_open_alt', 'event_presence_rule', 'event_slot_candidate',
    'relationship_checkpoint', 'event_outcome_line', 'event_memory_flag',
    'ladder_template', 'ladder_rung', 'emotion_line', 'memory_line',
    'emotion_shift_line', 'stage_tail_line', 'stage_meaning', 'event_card', 'option_card',
}
MIXED_TABLES = {'event', 'choice', 'choice_option', 'event_line', 'event_callback', 'speaker'}
# DB-10 (F153): tables the export never reads. A change to them cannot reach year.json, the format-5 files or a save,
# so impact names them production-only. Every other column has its class in export_paths (generation-frame PR 6).
PRODUCTION_ONLY_TABLES = {'event_card', 'option_card', 'stage_meaning'}
GROUP_ORDER = ('text', 'note', 'asset', 'structure', 'rule', 'production-only', 'unclassified')
LITERAL_FIELDS = {
    'choice_option': ('response_contract', 'extra_json'),
    'event': ('extra_json',),
}


def _category(table):
    if table in TEXT_TABLES:
        return 'text'
    if table in ASSET_TABLES:
        return 'asset'
    if table in RULE_TABLES:
        return 'rule'
    return 'unclassified'


def _column_category(table, columns, seed_dir=None):
    """Category of the matched columns from their DB-10 class (the strongest: structure > text > note)."""
    from . import export_paths
    from .paths import SEED
    mapped = export_paths.EXPORT_PATHS.get(table, {})
    columns = [c for c in columns if c in mapped] or list(mapped)
    kinds = {export_paths.column_class(table, c, seed_dir or SEED) for c in columns}
    for kind in ('S', 'T', 'D', 'asset', 'production-only'):
        if kind in kinds:
            return export_paths.CATEGORY[kind]
    return 'unclassified'


def _classify(table, via, seed_dir=None, pk_cols=()):
    via = str(via)
    if via.startswith('literal:'):
        return 'note'
    if via.startswith('token:'):
        return 'text'
    if via.startswith('asset:'):
        return 'asset'
    if via.startswith('agent:'):
        return 'unclassified'   # an agent queue row, not content
    if table in PRODUCTION_ONLY_TABLES:
        return 'production-only'
    # Structure tables, and mixed tables (IDs + display text) matched through an ID/FK column: classify by the
    # matched column (spec §7), now through its DB-10 class (structure, text or note) instead of unclassified.
    if table in STRUCTURE_TABLES or (table in MIXED_TABLES and (via == 'self' or via.startswith('fk:'))):
        columns = list(pk_cols) if via == 'self' else via[3:].split(',') if via.startswith('fk:') else []
        return _column_category(table, columns, seed_dir)
    category = _category(table)
    return _column_category(table, [], seed_dir) if category == 'unclassified' else category


def _canonical_pk(pk_cols, row):
    return json.dumps({c: row[c] for c in pk_cols}, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def _row_key(table, pk_cols, row):
    return (table, tuple(row[c] for c in pk_cols))


def _all_rows(conn):
    conn.row_factory = sqlite3.Row
    out = {}
    pk = {}
    for table in CONTENT_TABLES:
        try:
            cols = _columns(conn, table)
        except sqlite3.Error:
            continue
        if not cols:
            continue
        pk[table] = _pk(conn, table)
        out[table] = [dict(r) for r in conn.execute(f'SELECT * FROM "{table}"')]
    return out, pk


def _fk_graph(conn):
    """Map parent_table -> list of (child_table, from_cols, to_cols)."""
    rev = {}
    for table in CONTENT_TABLES:
        rows = list(conn.execute(f'PRAGMA foreign_key_list("{table}")'))
        groups = {}
        for r in rows:
            # id, seq, table, from, to, on_update, on_delete, match
            groups.setdefault(r[0], {'parent': r[2], 'from': [], 'to': []})
            groups[r[0]]['from'].append(r[3])
            groups[r[0]]['to'].append(r[4])
        for g in groups.values():
            rev.setdefault(g['parent'], []).append((table, tuple(g['from']), tuple(g['to'])))
    return rev


def _find_self(tables, pk, target):
    hits = []
    for table, rows in tables.items():
        cols = pk.get(table) or []
        for row in rows:
            for c in cols:
                if row.get(c) == target:
                    hits.append((table, row, 'self'))
                    break
    return hits


def _token_hits(tables, names, target):
    hits = []
    for table, field in TOKEN_FIELDS:
        pk_col = {
            'event_line': 'line_id', 'line_variant': 'line_id', 'choice_option': 'option_id', 'choice': 'choice_id',
            'event': 'event_id', 'event_callback': 'callback_id',
        }[table]
        for row in tables.get(table) or []:
            text = row.get(field)
            if not isinstance(text, str):
                continue
            i = 0
            while True:
                j = text.find('{cast:', i)
                if j < 0:
                    break
                k = text.find('}', j)
                if k < 0:
                    break
                tok = text[j:k + 1]
                parsed = parse_token(tok, names)
                if parsed and parsed[0] == target:
                    hits.append((table, row, f'token:{field}'))
                    break
                i = k + 1
    return hits


def _asset_hits(tables, target):
    hits = []
    specs = (
        ('asset', 'asset_id', 'asset:asset_id'),
        ('asset_revision', 'asset_id', 'asset:asset_id'),
        ('asset_revision', 'derived_from', 'asset:derived_from'),
        ('cast_asset', 'asset_id', 'asset:asset_id'),
        ('scene', 'asset_id', 'asset:asset_id'),
        ('expression_stage', 'asset_id', 'asset:asset_id'),
        ('actor_layout', 'base_asset_id', 'asset:base_asset_id'),
    )
    for table, col, via in specs:
        for row in tables.get(table) or []:
            if row.get(col) == target:
                hits.append((table, row, via))
    for row in tables.get('actor_layout') or []:
        raw = row.get('frame_assets_json')
        blob = raw if isinstance(raw, str) else json.dumps(raw or {})
        if target in blob:
            hits.append(('actor_layout', row, 'asset:frame_assets_json'))
    return hits


def _literal_notes(tables, names_to_find):
    hits = []
    if not names_to_find:
        return hits
    for table, fields in LITERAL_FIELDS.items():
        for row in tables.get(table) or []:
            for field in fields:
                val = row.get(field)
                text = val if isinstance(val, str) else (json.dumps(val, ensure_ascii=False) if val else '')
                for nm in names_to_find:
                    if nm and nm in text:
                        hits.append((table, row, f'literal:{field}'))
                        break
    return hits


def _agent_hits(agent_db, target):
    path = pathlib.Path(agent_db) if agent_db else None
    if path is None:
        return []
    if not path.is_file():
        raise CliError('I001', f'unknown ID {target}')  # overwritten by caller for missing explicit path
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    try:
        n = conn.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name='candidate'").fetchone()[0]
        if not n:
            return []
        rows = conn.execute(
            'SELECT candidate_id, event_id, beat_id, option_id, cast_id FROM candidate '
            'WHERE event_id=? OR option_id=? OR cast_id=?',
            (target, target, target),
        ).fetchall()
        return [(dict(r), f'agent:{r["candidate_id"]}') for r in rows]
    finally:
        conn.close()


def impact_rows(seed_dir, target, agent_db=None, agent_required=False):
    conn = build(':memory:', seed_dir)
    try:
        tables, pk = _all_rows(conn)
        names, current = names_by_cast(conn)
        rev = _fk_graph(conn)
        seeds = []
        seeds.extend(_find_self(tables, pk, target))
        seeds.extend(_token_hits(tables, names, target))
        seeds.extend(_asset_hits(tables, target))
        lookup_names = []
        for cid, kinds in names.items():
            if cid == target or current.get(cid) == target:
                lookup_names.extend(kinds.values())
        for row in tables.get('member') or []:
            if row.get('member_id') == target:
                for r in tables.get('member_name') or []:
                    if r.get('member_id') == target:
                        lookup_names.append(r.get('text'))
        seeds.extend(_literal_notes(tables, [n for n in lookup_names if n]))
        if not seeds:
            raise CliError('I001', f'unknown ID {target}')

        visited = set()
        found = []  # (category, table, pk_json, via)

        def add(table, row, via, category=None):
            cols = pk.get(table) or []
            if not cols:
                return
            key = _row_key(table, cols, row)
            cat = category or _classify(table, via, seed_dir, cols)
            item = (cat, table, _canonical_pk(cols, row), via)
            if (key, via, cat) in visited:
                return
            visited.add((key, via, cat))
            found.append(item)
            return key, row, table

        queue = []
        for table, row, via in seeds:
            added = add(table, row, via)
            if added:
                queue.append(added)

        index = {}
        for table, rows in tables.items():
            cols = pk.get(table) or []
            for row in rows:
                index.setdefault((table, tuple(row.get(c) for c in cols)), row)

        parent_index = {}
        for table, rows in tables.items():
            cols = pk.get(table) or []
            by = {}
            for row in rows:
                by[tuple(row.get(c) for c in cols)] = row
            parent_index[table] = (cols, by)

        while queue:
            key, row, table = queue.pop(0)
            for child, from_cols, to_cols in rev.get(table, ()):
                parent_vals = tuple(row.get(c) for c in to_cols)
                for crow in tables.get(child) or []:
                    child_vals = tuple(crow.get(c) for c in from_cols)
                    if child_vals == parent_vals:
                        via = 'fk:' + ','.join(from_cols)
                        added = add(child, crow, via)
                        if added and added[0] not in {q[0] for q in queue}:
                            queue.append(added)

        agent_items = []
        if agent_db:
            path = pathlib.Path(agent_db)
            if agent_required and not path.is_file():
                raise CliError('I001', f'unknown ID {target}')
            if path.is_file():
                try:
                    agent_items = _agent_hits(path, target)
                except CliError:
                    if agent_required:
                        raise
                    agent_items = []
                except sqlite3.Error:
                    if agent_required:
                        raise
                    agent_items = []
        for row, via in agent_items:
            found.append(('unclassified', 'candidate', json.dumps(
                {'candidate_id': row['candidate_id']}, sort_keys=True, separators=(',', ':'),
            ), via))
    finally:
        conn.close()

    # unique by category,table,pk,via
    uniq = []
    seen = set()
    for item in found:
        if item in seen:
            continue
        seen.add(item)
        uniq.append(item)
    uniq.sort(key=lambda x: (GROUP_ORDER.index(x[0]) if x[0] in GROUP_ORDER else 99, x[1], x[2], x[3]))
    return uniq


def format_impact(rows, as_json=False):
    lines = []
    if as_json:
        for cat, table, pk, via in rows:
            lines.append(json.dumps(
                {'category': cat, 'table': table, 'pk': json.loads(pk), 'via': via},
                ensure_ascii=False, separators=(',', ':'),
            ))
        return '\n'.join(lines) + ('\n' if lines else '')
    groups = {g: [] for g in GROUP_ORDER}
    for cat, table, pk, via in rows:
        groups.setdefault(cat, []).append((table, pk, via))
    out = []
    for g in GROUP_ORDER:
        items = groups.get(g) or []
        if not items:
            continue
        for table, pk, via in items:
            out.append(f'{g}\t{table}\t{pk}\t{via}')
    return '\n'.join(out) + ('\n' if out else '')
