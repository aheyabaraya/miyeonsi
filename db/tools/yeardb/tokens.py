"""C2 name tokens: parse, resolve Hangul particles, and migrate literals to tokens."""
import re
from .errors import CliError

KINDS = ('full', 'short', 'nick')
DEFAULT_KIND = 'full'
DEFAULT_LOCALE = 'ko'

# Longest first. Complete supported suffix list from CHANGE_MGMT_SPEC §4.
PARTICLES_LONGEST = (
    '에게서', '이야', '이랑', '으로', '에게', '은', '는', '이', '가', '을', '를',
    '과', '와', '아', '야', '랑', '로', '의', '도', '만',
)
PAIRS = (
    ('은', '는'),
    ('이', '가'),
    ('을', '를'),
    ('과', '와'),
    ('아', '야'),
    ('이야', '야'),
    ('이랑', '랑'),
    ('으로', '로'),
)
FIXED_PARTICLES = ('의', '에게', '에게서', '도', '만')
AMBIGUOUS_PARTICLES = {'이', '이야', '이랑'}

TOKEN_FIELDS = (
    ('event_line', 'text'),
    ('line_variant', 'text'),
    ('choice_option', 'text'),
    ('choice', 'prompt'),
    ('event', 'title'),
    ('event', 'purpose'),
    ('event_callback', 'when_true'),
    ('event_callback', 'when_false'),
)

_IDENT = re.compile(r'[A-Za-z0-9_]')


def jongseong_index(ch):
    """Hangul final-consonant index, or None if ch is not a syllable."""
    o = ord(ch)
    if 0xAC00 <= o <= 0xD7A3:
        return (o - 0xAC00) % 28
    return None


def is_hangul_syllable(ch):
    o = ord(ch)
    return 0xAC00 <= o <= 0xD7A3


def is_bare_delimiter(ch):
    """True when a bare name may end here (end-of-field handled by caller)."""
    if is_hangul_syllable(ch):
        return False
    if _IDENT.match(ch):
        return False
    return True


def _pair_for(particle):
    for cons, vow in PAIRS:
        if particle == cons:
            return cons, vow
    for cons, vow in PAIRS:
        if particle == vow:
            return cons, vow
    return None


def select_particle(name, particle):
    """Normalize particle to the form required by name's final consonant."""
    if particle is None or particle == '':
        return ''
    if particle in FIXED_PARTICLES:
        return particle
    pair = _pair_for(particle)
    if pair is None:
        return None
    cons, vow = pair
    if not name:
        return vow
    jong = jongseong_index(name[-1])
    if jong is None or jong == 0:
        chosen = vow
    else:
        chosen = cons
    if (cons, vow) == ('으로', '로') and jong == 8:
        chosen = '로'
    return chosen


def token_text(cast_id, kind=None, particle=None):
    body = cast_id
    if kind and kind != DEFAULT_KIND:
        body += '.' + kind
    if particle:
        body += '|' + particle
    return '{cast:' + body + '}'


def _known_cast_ids(names_by_cast):
    return sorted(names_by_cast, key=lambda c: (-len(c), c))


def parse_token(token, names_by_cast):
    """Return (cast_id, kind, particle) or None if token is not a well-braced cast token."""
    if not (token.startswith('{cast:') and token.endswith('}')):
        return None
    inner = token[6:-1]
    kind = DEFAULT_KIND
    particle = None
    rest = inner
    if '|' in rest:
        rest, particle = rest.split('|', 1)
        if not particle or '|' in particle:
            return None
    matched_id = None
    for cid in _known_cast_ids(names_by_cast):
        if rest == cid:
            matched_id = cid
            break
        prefix = cid + '.'
        if rest.startswith(prefix):
            maybe_kind = rest[len(prefix):]
            if maybe_kind in KINDS:
                matched_id = cid
                kind = maybe_kind
                break
    if matched_id is None:
        return None
    if particle is not None:
        if particle not in PARTICLES_LONGEST:
            return None
    return matched_id, kind, particle


def resolve_token(token, names_by_cast, locale=DEFAULT_LOCALE):
    parsed = parse_token(token, names_by_cast)
    if parsed is None:
        return None
    cast_id, kind, particle = parsed
    names = names_by_cast.get(cast_id) or {}
    text = names.get((kind, locale))
    if text is None and kind != DEFAULT_KIND:
        return None
    if text is None:
        text = names.get((DEFAULT_KIND, locale))
    if not text:
        return None
    if particle:
        chosen = select_particle(text, particle)
        if chosen is None:
            return None
        return text + chosen
    return text


def find_unexpanded_slot(text):
    """Return the first (payload, start) whose kind is tok/bad and payload starts with {slot:."""
    if not isinstance(text, str) or not text:
        return None
    for kind, payload, start, _end in _unescape_scan(text):
        if kind in ('tok', 'bad') and payload.startswith('{slot:'):
            return payload, start
    return None


def find_leftover_export_token(text):
    """Return (payload, offset) for the lowest {slot: or {cast: in rendered text, else None."""
    if not isinstance(text, str) or not text:
        return None
    hits = []
    for needle in ('{slot:', '{cast:'):
        start = 0
        while True:
            i = text.find(needle, start)
            if i < 0:
                break
            hits.append(i)
            start = i + 1
    if not hits:
        return None
    offset = min(hits)
    close = text.find('}', offset)
    payload = text[offset:] if close < 0 else text[offset:close + 1]
    return payload, offset


def _unescape_scan(text):
    """Yield (kind, payload, start, end) over the string.

    kind is 'lit' or 'tok'. Offsets are Unicode code points (Python str indices).
    '{{' / '}}' become a literal brace.
    """
    i = 0
    n = len(text)
    while i < n:
        if text.startswith('{{', i):
            yield 'lit', '{', i, i + 2
            i += 2
            continue
        if text.startswith('}}', i):
            yield 'lit', '}', i, i + 2
            i += 2
            continue
        if text.startswith('{cast:', i):
            end = text.find('}', i + 6)
            if end < 0:
                yield 'bad', text[i:], i, n
                return
            yield 'tok', text[i:end + 1], i, end + 1
            i = end + 1
            continue
        if text[i] == '{':
            end = text.find('}', i + 1)
            if end < 0:
                yield 'bad', text[i:], i, n
                return
            yield 'tok', text[i:end + 1], i, end + 1
            i = end + 1
            continue
        yield 'lit', text[i], i, i + 1
        i += 1


def resolve_text(text, names_by_cast, locale=DEFAULT_LOCALE, loc=None):
    """Resolve all tokens in text. loc is (table, pk, field) for T001."""
    if text is None:
        return None
    if not isinstance(text, str):
        return text
    out = []
    for kind, payload, start, _end in _unescape_scan(text):
        if kind == 'lit':
            out.append(payload)
            continue
        if kind == 'bad' or not payload.startswith('{cast:'):
            where = _loc(loc, start, payload)
            raise CliError('T001', f'unresolved token at {where}: {payload}')
        resolved = resolve_token(payload, names_by_cast, locale)
        if resolved is None:
            where = _loc(loc, start, payload)
            raise CliError('T001', f'unresolved token at {where}: {payload}')
        out.append(resolved)
    return ''.join(out)


def _loc(loc, offset, token):
    if loc is None:
        return f'?:?:?:{offset}'
    table, pk, field = loc
    return f'{table}:{pk}:{field}:{offset}'


def find_unresolved(text, names_by_cast):
    """Return the first bad token payload or None. Does not raise."""
    if not isinstance(text, str):
        return None
    try:
        resolve_text(text, names_by_cast)
    except CliError as e:
        if e.code == 'T001':
            return e.message
        raise
    return None


def tokenize_field(text, names_by_member_cast, table, pk, field):
    """Replace registered full names with tokens. Return (new_text, review_rows).

    names_by_member_cast: list of (name, cast_id) sorted longest name then cast id.
    """
    if not isinstance(text, str) or not text:
        return text, []
    review = []
    # Walk left to right, applying the first matching name at each index.
    i = 0
    out = []
    n = len(text)
    while i < n:
        hit = None
        for name, cast_id in names_by_member_cast:
            if name and text.startswith(name, i):
                hit = (name, cast_id)
                break
        if hit is None:
            out.append(text[i])
            i += 1
            continue
        name, cast_id = hit
        start = i
        after = start + len(name)
        rest = text[after:]
        particle = ''
        for p in PARTICLES_LONGEST:
            if rest.startswith(p):
                particle = p
                break
        left_hangul = start > 0 and is_hangul_syllable(text[start - 1])
        if particle:
            token = token_text(cast_id, particle=particle)
            rendered = name + select_particle(name, particle)
            original = name + particle
            if rendered != original:
                raise CliError(
                    'M004',
                    f'phase-1 export differs: {table}:{pk}:{field}:{start} particle normalization',
                )
            row = {
                'table': table, 'pk': pk, 'field': field, 'offset': start,
                'name': name, 'particle': particle, 'token': token,
                'boundaryReview': left_hangul, 'ambiguity': None,
                'original': original, 'rendered': rendered,
            }
            if particle in AMBIGUOUS_PARTICLES:
                row['ambiguity'] = 'subject_or_suffix'
            if left_hangul or particle in AMBIGUOUS_PARTICLES:
                review.append(row)
            out.append(token)
            i = after + len(particle)
            continue
        next_ch = rest[0] if rest else None
        if next_ch is None or is_bare_delimiter(next_ch):
            token = token_text(cast_id)
            row = {
                'table': table, 'pk': pk, 'field': field, 'offset': start,
                'name': name, 'particle': '', 'token': token,
                'boundaryReview': left_hangul, 'ambiguity': None,
                'original': name, 'rendered': name,
            }
            if left_hangul:
                review.append(row)
            out.append(token)
            i = after
            continue
        if is_hangul_syllable(next_ch):
            # Unrecognized Hangul suffix: do not convert; list for review.
            suffix = next_ch
            review.append({
                'table': table, 'pk': pk, 'field': field, 'offset': start,
                'name': name, 'particle': suffix, 'token': '',
                'boundaryReview': True, 'ambiguity': 'unrecognized_suffix',
                'original': name + suffix, 'rendered': name + suffix,
            })
            out.append(name)
            i = after
            continue
        # Identifier continuation (ASCII letter/digit/underscore): leave the name.
        out.append(name)
        i = after
    return ''.join(out), review


# Frozen field list of migration 003 (seed format 3 -> 4). Migrations must not change behaviour when
# TOKEN_FIELDS grows later (e.g. line_variant in F20), so 003 uses this list, not TOKEN_FIELDS.
TOKEN_FIELDS_V003 = (
    ('event_line', 'text'),
    ('choice_option', 'text'),
    ('choice', 'prompt'),
    ('event', 'title'),
    ('event', 'purpose'),
    ('event_callback', 'when_true'),
    ('event_callback', 'when_false'),
)


def tokenize_tables(tables, member_names, fields=TOKEN_FIELDS_V003):
    """Apply 003 replacement across `fields` (default: the frozen 003 list). member_names: list of (name, cast_id)."""
    ordered = sorted(member_names, key=lambda x: (-len(x[0]), x[1]))
    review = []
    for table, field in fields:
        rows = tables.get(table) or []
        pk_col = _pk_col(table)
        for row in rows:
            raw = row.get(field)
            if not isinstance(raw, str) or not raw:
                continue
            pk = row.get(pk_col)
            new, rows_rev = tokenize_field(raw, ordered, table, pk, field)
            row[field] = new
            review.extend(rows_rev)
    review.sort(key=lambda r: (r['table'], str(r['pk']), r['field'], r['offset']))
    return review


def _pk_col(table):
    return {
        'event_line': 'line_id',
        'line_variant': 'line_id',  # PK is (line_id, speech_tier); line_id identifies the line for reports
        'choice_option': 'option_id',
        'choice': 'choice_id',
        'event': 'event_id',
        'event_callback': 'callback_id',
    }[table]
