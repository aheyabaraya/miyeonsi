"""Name tokens in authored text (C2). Pure, standard library only.

Grammar is db-schema's canonical one (`db/tools/yeardb/tokens.py`,
CHANGE_MGMT_SPEC section 4; term dictionary: separator '|'):

  {cast:cast.01}           display name                  -> 새얀 / 루아
  {cast:cast.01|은}        name + particle by batchim    -> 새얀은 / 루아는
  {cast:cast.01.short|야}  another name kind (short/nick), if the catalog has it
  {player}, {player|은}    player name (+ particle)

Either form of a particle pair may be written (은 or 는); the final consonant
of the name picks the form. `|야` is calling someone (아/야), `|이야` is the
copula (이야/야). Fixed particles (의, 에게, 도, 만) attach unchanged.
"""
import re

KINDS = ('full', 'short', 'nick')
PARTICLES = ('에게서', '이야', '이랑', '으로', '에게', '은', '는', '이', '가', '을', '를',
             '과', '와', '아', '야', '랑', '로', '의', '도', '만')
PAIRS = (('은', '는'), ('이', '가'), ('을', '를'), ('과', '와'), ('아', '야'),
         ('이야', '야'), ('이랑', '랑'), ('으로', '로'))
FIXED = ('의', '에게', '에게서', '도', '만')
TOKEN = re.compile(r'\{(player|cast:([A-Za-z0-9_\-]+(?:\.[A-Za-z0-9_\-]+)*))(?:\|([^{}|\[\]]+))?\}')
FORBIDDEN_NAME_CHARS = '{}[]|\n\r'


def _split_cast(body, cast_ids):
    """'cast.01.short' -> ('cast.01', 'short'); longest known cast ID first."""
    for cid in sorted(cast_ids, key=lambda c: (-len(c), c)):
        if body == cid:
            return cid, 'full'
        if body.startswith(cid + '.') and body[len(cid) + 1:] in KINDS:
            return cid, body[len(cid) + 1:]
    return None, None


def _pair(particle):
    for cons, vow in PAIRS:
        if particle == cons:
            return cons, vow
    for cons, vow in PAIRS:
        if particle == vow:
            return cons, vow
    return None


def attach(name, particle):
    """Same rule as yeardb.tokens.select_particle."""
    if not particle:
        return name
    if particle in FIXED:
        return name + particle
    cons, vow = _pair(particle)
    code = ord(name[-1]) - 0xAC00 if name else -1
    jong = code % 28 if 0 <= code < 11172 else None
    if (cons, vow) == ('으로', '로') and jong == 8:
        return name + '로'
    return name + (cons if jong else vow)


def resolve(text, player_name, cast_names):
    """cast_names: {cast ID: {kind: name}} or {cast ID: name}. Unknown tokens stay (compile rejects them)."""
    def name_of(cid, kind):
        entry = cast_names.get(cid)
        return entry.get(kind) if isinstance(entry, dict) else (entry if kind == 'full' else None)

    def sub(match):
        if match.group(1) == 'player':
            name = player_name
        else:
            cid, kind = _split_cast(match.group(2), cast_names)
            name = name_of(cid, kind) if cid else None
            if name is None:
                return match.group(0)
        return attach(name, match.group(3))
    return TOKEN.sub(sub, str(text))


def problems(text, cast_ids, kinds_by_cast=None):
    """Every '{' or '}' in authored display text must belong to a valid token."""
    found = []
    rest = TOKEN.sub('', text)
    if '{' in rest or '}' in rest:
        found.append('Unrecognised brace or token in text: ' + text[:60])
    for match in TOKEN.finditer(text):
        if match.group(2) is not None:
            cid, kind = _split_cast(match.group(2), cast_ids)
            if cid is None:
                found.append('Unknown cast in name token: ' + match.group(0))
            elif kind != 'full' and kind not in (kinds_by_cast or {}).get(cid, ()):
                found.append('Name kind not provided for this cast: ' + match.group(0))
        if match.group(3) is not None and match.group(3) not in PARTICLES:
            found.append('Unknown particle in name token: ' + match.group(0))
    return found


def name_problems(name):
    found = []
    if not isinstance(name, str) or not name.strip():
        return ['Empty cast name']
    if any(ch in name for ch in FORBIDDEN_NAME_CHARS):
        found.append('Cast name contains a reserved character: ' + name)
    code = ord(name[-1]) - 0xAC00
    if not 0 <= code < 11172:
        found.append('Cast name must end with a Hangul syllable for particles: ' + name)
    return found
