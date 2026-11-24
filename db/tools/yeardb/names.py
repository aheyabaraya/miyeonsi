"""C2/C3 resolved names and current member assignment."""
from .errors import CliError
from .tokens import DEFAULT_KIND, DEFAULT_LOCALE, KINDS

ASSIGN_APPROVED = 'approved'


def current_member_id(assignments, cast_id):
    """Approved row with unique maximum seq, or None."""
    rows = [
        a for a in assignments
        if a.get('cast_id') == cast_id and a.get('status') == ASSIGN_APPROVED
    ]
    if not rows:
        return None
    best = max(a['seq'] for a in rows)
    top = [a for a in rows if a['seq'] == best]
    if len(top) != 1:
        raise CliError('N002', f'multiple current members for {cast_id} at seq {best}')
    return top[0]['member_id']


def _index_names(rows, id_key):
    out = {}
    for r in rows or []:
        out.setdefault(r[id_key], {})[(r['kind'], r['locale'])] = r['text']
    return out


def resolved_name(cast_id, kind, locale, *, overrides, member_names, member_id):
    over = (overrides.get(cast_id) or {}).get((kind, locale))
    if over:
        return over
    if member_id is None:
        return None
    return (member_names.get(member_id) or {}).get((kind, locale))


def names_by_cast(conn_or_tables, locale=DEFAULT_LOCALE):
    """Map cast_id -> {(kind, locale): text} including overrides.

    Accepts a sqlite connection or a tables dict.
    """
    if hasattr(conn_or_tables, 'execute'):
        return _names_from_conn(conn_or_tables, locale)
    return _names_from_tables(conn_or_tables, locale)


def _rows(conn, sql, *args):
    conn.row_factory = __import__('sqlite3').Row
    return [dict(r) for r in conn.execute(sql, args)]


def _names_from_conn(conn, locale):
    assignments = _rows(conn, 'SELECT * FROM cast_member_assignment')
    overrides = _index_names(_rows(conn, 'SELECT * FROM cast_name_override'), 'cast_id')
    member_names = _index_names(_rows(conn, 'SELECT * FROM member_name'), 'member_id')
    casts = _rows(conn, 'SELECT * FROM "cast"')
    out = {}
    current = {}
    for c in casts:
        cid = c['cast_id']
        mid = current_member_id(assignments, cid)
        current[cid] = mid
        kinds = {}
        for kind in KINDS:
            text = resolved_name(
                cid, kind, locale, overrides=overrides, member_names=member_names, member_id=mid,
            )
            if text:
                kinds[(kind, locale)] = text
        out[cid] = kinds
    return out, current


def _names_from_tables(tables, locale):
    assignments = tables.get('cast_member_assignment') or []
    overrides = _index_names(tables.get('cast_name_override'), 'cast_id')
    member_names = _index_names(tables.get('member_name'), 'member_id')
    out = {}
    current = {}
    for c in tables.get('cast') or []:
        cid = c['cast_id']
        mid = current_member_id(assignments, cid)
        current[cid] = mid
        kinds = {}
        for kind in KINDS:
            text = resolved_name(
                cid, kind, locale, overrides=overrides, member_names=member_names, member_id=mid,
            )
            if text:
                kinds[(kind, locale)] = text
        out[cid] = kinds
    return out, current


def require_exported_cast_names(conn, exported_cast_ids):
    names, current = _names_from_conn(conn, DEFAULT_LOCALE)
    for cid in exported_cast_ids:
        if current.get(cid) is None:
            raise CliError('N001', f'missing approved assignment for exported cast {cid}')
        if (DEFAULT_KIND, DEFAULT_LOCALE) not in names.get(cid, {}):
            raise CliError('N001', f'missing full ko name for {cid}')
    return names, current
