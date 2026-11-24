"""Name tokens in authored text (C2). Pure, standard library only.

  {cast:cast.01}        cast display name          -> 새얀 / 루아
  {cast:cast.01:은}     name + particle by batchim  -> 새얀은 / 루아는
  {player}, {player:은} player name (+ particle)

The display name has one source (casts[].name). Text keeps tokens; screens
resolve them when drawing, so renaming a heroine needs no dialogue edits and
never touches saves. Particle keys are written in their after-batchim form.
"""
import re

TOKEN = re.compile(r'\{(player|cast:([A-Za-z0-9_.\-]+))(?::([^{}:\[\]]+))?\}')
# key: (after a final consonant, after a vowel)
PARTICLES = {
    '은': ('은', '는'), '이': ('이', '가'), '을': ('을', '를'), '과': ('과', '와'),
    '아': ('아', '야'), '이야': ('이야', '야'), '이에요': ('이에요', '예요'),
    '이랑': ('이랑', '랑'), '이나': ('이나', '나'), '으로': ('으로', '로'),
    '애칭': ('이', ''),
}
FORBIDDEN_NAME_CHARS = '{}[]\n\r'


def _final(name):
    """(is_hangul_syllable, has_batchim, batchim_is_rieul) for the last character."""
    if not name:
        return False, False, False
    code = ord(name[-1]) - 0xAC00
    if not 0 <= code < 11172:
        return False, False, False
    tail = code % 28
    return True, tail != 0, tail == 8


def attach(name, key):
    if key is None:
        return name
    after_consonant, after_vowel = PARTICLES[key]
    hangul, batchim, rieul = _final(name)
    if not hangul:
        # Player names may end in Latin letters or digits: show both forms.
        if key == '애칭':
            return name
        return name + after_consonant + '(' + after_vowel + ')' if after_vowel else name + after_consonant
    if key == '으로' and rieul:
        return name + '로'
    return name + (after_consonant if batchim else after_vowel)


def resolve(text, player_name, cast_names):
    """Replace every token; unknown casts are left as written (compile rejects them)."""
    def sub(match):
        if match.group(1) == 'player':
            name = player_name
        else:
            name = cast_names.get(match.group(2))
            if name is None:
                return match.group(0)
        return attach(name, match.group(3))
    return TOKEN.sub(sub, str(text))


def problems(text, cast_ids):
    """Every '{' or '}' in authored display text must belong to a valid token."""
    found = []
    rest = TOKEN.sub('', text)
    if '{' in rest or '}' in rest:
        found.append('Unrecognised brace or token in text: ' + text[:60])
    for match in TOKEN.finditer(text):
        if match.group(2) is not None and match.group(2) not in cast_ids:
            found.append('Unknown cast in name token: ' + match.group(0))
        if match.group(3) is not None and match.group(3) not in PARTICLES:
            found.append('Unknown particle in name token: ' + match.group(0))
    return found


def name_problems(name):
    found = []
    if not isinstance(name, str) or not name.strip():
        return ['Empty cast name']
    if any(ch in name for ch in FORBIDDEN_NAME_CHARS):
        found.append('Cast name contains a reserved character: ' + name)
    if not _final(name)[0]:
        found.append('Cast name must end with a Hangul syllable for particles: ' + name)
    return found
