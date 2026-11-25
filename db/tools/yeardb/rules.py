"""Trap table lookup and F169–F172 export checks (F23)."""
import datetime, sqlite3
from .errors import CliError


def _rows(conn, sql, *args):
    conn.row_factory = sqlite3.Row
    return [dict(r) for r in conn.execute(sql, args)]


def trap_value(conn, mbti, situation_tag_id, intent_id):
    """Return (delta, trap_id) for a matching type_trap row, or None."""
    row = conn.execute(
        'SELECT delta, trap_id FROM type_trap '
        'WHERE mbti=? AND situation_tag_id=? AND intent_id=?',
        (mbti, situation_tag_id, intent_id),
    ).fetchone()
    if row is None:
        return None
    return (int(row[0]), str(row[1]))


def check_f172(trap_rows):
    for row in sorted(trap_rows, key=lambda r: (r.get('trap_id') is None, r.get('trap_id') or '')):
        ref = row.get('type_doc_ref')
        text = '' if ref is None else str(ref)
        if not text.strip():
            raise CliError('F172', f'함정 근거 없음: {row.get("trap_id")}')


def _candidate_casts(conn, event_id):
    ids = set()
    row = conn.execute('SELECT cast_id FROM event WHERE event_id=?', (event_id,)).fetchone()
    if row and row[0]:
        ids.add(row[0])
    for (cid,) in conn.execute(
        "SELECT cast_id FROM event_cast_binding "
        "WHERE event_id=? AND role IN ('active','effect_target')",
        (event_id,),
    ):
        ids.add(cid)
    for (cid,) in conn.execute(
        'SELECT cast_id FROM event_slot_candidate WHERE event_id=?',
        (event_id,),
    ):
        ids.add(cid)
    return sorted(ids)


def _slot_names(conn, event_id, cast_id):
    names = [
        r[0] for r in conn.execute(
            'SELECT slot FROM event_slot_candidate WHERE event_id=? AND cast_id=? ORDER BY slot',
            (event_id, cast_id),
        )
    ]
    if cast_id not in names:
        names.append(cast_id)
    return names


def _slot_pairs(conn, event_id, beat_id, order_key):
    """(slot, cast_id) pairs to check for one trap beat (event-system traps.md §3, commit 2ba2cab):
    1) fixed casts (event.cast_id, event_cast_binding) sit in the slot named by their cast_id;
    2) every event_slot_candidate (slot, cast) — rank, floor and eligibility are ignored (superset check);
    3) '@focus' (when this beat authors it) = union of the candidates of the slots favoured by the options of the
       beat named by template_beat.focus_from_beat_id, or the previous beat of the same event by order_key when NULL."""
    pairs = set()
    fixed = set()
    row = conn.execute('SELECT cast_id FROM event WHERE event_id=?', (event_id,)).fetchone()
    if row and row[0]:
        fixed.add(row[0])
    for (cid,) in conn.execute(
        "SELECT cast_id FROM event_cast_binding WHERE event_id=? AND role IN ('active','effect_target')",
        (event_id,),
    ):
        fixed.add(cid)
    pairs.update((cid, cid) for cid in fixed)
    by_slot = {}
    for slot, cid in conn.execute('SELECT slot, cast_id FROM event_slot_candidate WHERE event_id=?', (event_id,)):
        by_slot.setdefault(slot, set()).add(cid)
        pairs.add((slot, cid))
    uses_focus = conn.execute(
        "SELECT 1 FROM beat_option_authored a JOIN choice_option o ON o.option_id=a.option_id "
        "WHERE o.event_id=? AND o.beat_id=? AND a.slot='@focus' LIMIT 1",
        (event_id, beat_id),
    ).fetchone()
    if uses_focus:
        explicit = conn.execute(
            'SELECT focus_from_beat_id FROM template_beat WHERE beat_id=?', (beat_id,),
        ).fetchone()
        if explicit is not None and explicit[0]:
            prev = (explicit[0],)
        else:
            prev = conn.execute(
                'SELECT beat_id FROM template_beat WHERE event_id=? AND order_key<? ORDER BY order_key DESC LIMIT 1',
                (event_id, order_key),
            ).fetchone()
        if prev is not None:
            for (fav,) in conn.execute(
                'SELECT DISTINCT favors_slot FROM choice_option '
                'WHERE event_id=? AND beat_id=? AND favors_slot IS NOT NULL',
                (event_id, prev[0]),
            ):
                for cid in by_slot.get(fav, set()) | ({fav} if fav in fixed else set()):
                    pairs.add(('@focus', cid))
    return sorted(pairs)


def _authored_amount(conn, option_id, slots):
    amounts = []
    for slot in slots:
        row = conn.execute(
            'SELECT amount FROM beat_option_authored WHERE option_id=? AND slot=?',
            (option_id, slot),
        ).fetchone()
        if row is not None:
            amounts.append(int(row[0]))
    uniq = set(amounts)
    if len(uniq) != 1:
        return None
    return uniq.pop()


def _f169_lack(beat_id, cast_id):
    token = '-' if not cast_id else cast_id
    raise CliError('F169', f'함정 비트 자료 부족: {beat_id}/{token}')


def _tagged_beats(conn):
    return _rows(
        conn,
        'SELECT b.beat_id, b.event_id, b.order_key, b.situation_tag_id, '
        'e.display_order, e.not_before, e.not_after '
        'FROM template_beat b JOIN event e ON e.event_id=b.event_id '
        'WHERE b.situation_tag_id IS NOT NULL '
        'ORDER BY e.display_order, b.order_key, b.beat_id',
    )


def check_f169_f170(conn):
    warnings = []
    for row in _rows(
        conn,
        'SELECT o.option_id, o.beat_id, o.intent_id, o.event_id, '
        'b.situation_tag_id, ch.choice_family, e.display_order, b.order_key '
        'FROM choice_option o '
        'JOIN template_beat b ON b.beat_id=o.beat_id AND b.event_id=o.event_id '
        'LEFT JOIN choice ch ON ch.event_id=o.event_id AND ch.beat_id=o.beat_id '
        'JOIN event e ON e.event_id=o.event_id '
        'WHERE o.intent_id IS NOT NULL '
        'ORDER BY e.display_order, b.order_key, o.beat_id, o.option_id',
    ):
        tagged = row['situation_tag_id'] is not None
        authored = row['choice_family'] == 'authored'
        if not tagged or not authored:
            _f169_lack(row['beat_id'], None)

    for beat in _tagged_beats(conn):
        beat_id = beat['beat_id']
        event_id = beat['event_id']
        tag = beat['situation_tag_id']
        family = conn.execute(
            'SELECT choice_family FROM choice WHERE event_id=? AND beat_id=?',
            (event_id, beat_id),
        ).fetchone()
        if family is None or family[0] != 'authored':
            _f169_lack(beat_id, None)
        options = _rows(
            conn,
            'SELECT option_id, intent_id, display_order FROM choice_option '
            'WHERE event_id=? AND beat_id=? ORDER BY display_order, option_id',
            event_id, beat_id,
        )
        if len(options) != 3:
            _f169_lack(beat_id, None)
        for opt in options:
            intent = opt['intent_id']
            if not intent:
                _f169_lack(beat_id, None)
            parent = conn.execute(
                'SELECT situation_tag_id FROM option_intent WHERE intent_id=?',
                (intent,),
            ).fetchone()
            if parent is None or parent[0] != tag:
                _f169_lack(beat_id, None)
        pairs = _slot_pairs(conn, event_id, beat_id, beat['order_key'])
        if not pairs:
            _f169_lack(beat_id, None)
        for slot, cast_id in pairs:
            mbti_row = conn.execute(
                'SELECT role_mbti FROM "cast" WHERE cast_id=?', (cast_id,),
            ).fetchone()
            mbti = mbti_row[0] if mbti_row else None
            if not mbti:
                _f169_lack(beat_id, cast_id)
            slots = [slot]
            plus = False
            for opt in options:
                amount = _authored_amount(conn, opt['option_id'], slots)
                if amount is None:
                    raise CliError('F169', f'함정 비트 자료 부족: {beat_id}/{slot}/{cast_id}')
                hit = trap_value(conn, mbti, tag, opt['intent_id'])
                final = hit[0] if hit is not None else amount
                if hit is not None and hit[0] == amount:
                    warnings.append((
                        'F170',
                        (beat_id, cast_id, opt['option_id'], hit[1]),
                        f'예상과 반대 아님: {beat_id}/{cast_id}/{opt["option_id"]}/{hit[1]}',
                    ))
                if final == 5:
                    plus = True
            if not plus:
                raise CliError('F169', f'이길 길 없음: {beat_id}/{slot}/{cast_id}')
    warnings.sort(key=lambda w: w[1])
    return [(code, sid[0], msg) for code, sid, msg in warnings]


def trap_encounters(conn):
    out = []
    for beat in _tagged_beats(conn):
        beat_id = beat['beat_id']
        event_id = beat['event_id']
        tag = beat['situation_tag_id']
        options = _rows(
            conn,
            'SELECT option_id, intent_id FROM choice_option '
            'WHERE event_id=? AND beat_id=? ORDER BY display_order, option_id',
            event_id, beat_id,
        )
        for cast_id in _candidate_casts(conn, event_id):
            mbti_row = conn.execute(
                'SELECT role_mbti FROM "cast" WHERE cast_id=?', (cast_id,),
            ).fetchone()
            mbti = mbti_row[0] if mbti_row else None
            if not mbti:
                continue
            matched = False
            for opt in options:
                if not opt['intent_id']:
                    continue
                if trap_value(conn, mbti, tag, opt['intent_id']) is not None:
                    matched = True
                    break
            if matched:
                out.append({
                    'beat_id': beat_id,
                    'event_id': event_id,
                    'cast_id': cast_id,
                    'situation_tag_id': tag,
                    'display_order': beat['display_order'],
                    'order_key': beat['order_key'],
                    'not_before': beat['not_before'],
                    'not_after': beat['not_after'],
                })
    return out


def october_boundary(conn):
    rows = _rows(conn, "SELECT * FROM boundary WHERE kind='route' ORDER BY boundary_id")
    if len(rows) != 1:
        return None
    event_id = rows[0]['after_event_id']
    ev = conn.execute(
        'SELECT not_before, not_after FROM event WHERE event_id=?', (event_id,),
    ).fetchone()
    if ev is None or not ev[0] or not ev[1] or ev[0] != ev[1]:
        return None
    try:
        day = datetime.date.fromisoformat(ev[0])
    except ValueError:
        return None
    if day.month != 10:
        return None
    return day


def _on_or_before(not_before, not_after, boundary_date):
    if not not_before:
        return None
    try:
        start = datetime.date.fromisoformat(not_before)
    except ValueError:
        return None
    if not_after:
        try:
            datetime.date.fromisoformat(not_after)
        except ValueError:
            return None
    return start <= boundary_date


def f171_first_violation(encounters, boundary_date):
    if not encounters:
        return None
    by_beat = {}
    for e in encounters:
        by_beat.setdefault(e['beat_id'], set()).add(e['situation_tag_id'])
    beat_order = sorted(
        encounters,
        key=lambda e: (e['display_order'], e['order_key'], e['beat_id']),
    )
    seen_beats = set()
    for e in beat_order:
        if e['beat_id'] in seen_beats:
            continue
        seen_beats.add(e['beat_id'])
        n = len(by_beat[e['beat_id']])
        if n > 1:
            return ('F171', f'함정 개수 상한: beat {e["beat_id"]} count={n} max=1')
    by_event_cast = {}
    for e in encounters:
        by_event_cast.setdefault((e['event_id'], e['cast_id']), set()).add(e['beat_id'])
    ev_order = sorted(
        encounters,
        key=lambda e: (e['display_order'], e['event_id'], e['cast_id']),
    )
    seen_ec = set()
    for e in ev_order:
        key = (e['event_id'], e['cast_id'])
        if key in seen_ec:
            continue
        seen_ec.add(key)
        n = len(by_event_cast[key])
        if n > 1:
            return (
                'F171',
                f'함정 개수 상한: event {e["event_id"]} cast {e["cast_id"]} count={n} max=1',
            )
    # No route boundary, or an event whose date cannot be placed: count the encounter as
    # "before the October boundary" (conservative) and apply the normal limit — never fail on count 1.
    by_cast = {}
    for e in beat_order:
        flag = True if boundary_date is None else _on_or_before(e.get('not_before'), e.get('not_after'), boundary_date)
        if flag is None or flag:
            by_cast.setdefault(e['cast_id'], set()).add(e['beat_id'])
    for cast_id in sorted(by_cast):
        n = len(by_cast[cast_id])
        if n > 2:
            return (
                'F171',
                f'함정 개수 상한: before October cast {cast_id} count={n} max=2',
            )
    return None


def check_f171(conn):
    encounters = trap_encounters(conn)
    if not encounters:
        return
    boundary = october_boundary(conn)
    hit = f171_first_violation(encounters, boundary)
    if hit:
        raise CliError(hit[0], hit[1])


def check_f23_traps(conn):
    check_f172(_rows(conn, 'SELECT trap_id, type_doc_ref FROM type_trap ORDER BY trap_id'))
    warnings = check_f169_f170(conn)
    check_f171(conn)
    return warnings
