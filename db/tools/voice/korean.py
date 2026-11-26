"""Rule-based Korean helpers for the voice checker (voice README §2).

Standard library only. No morphological analyser (README §4.5, V8): endings are read from the
last eojeol of each sentence with the longest-first table of README §2.2.
"""
import re

# ---------------------------------------------------------------- Hangul

def jong(ch):
    """Final-consonant index of a Hangul syllable (0 = none), or None for other characters."""
    o = ord(ch)
    if 0xAC00 <= o <= 0xD7A3:
        return (o - 0xAC00) % 28
    return None


def jung(ch):
    """Medial-vowel index of a Hangul syllable, or None."""
    o = ord(ch)
    if 0xAC00 <= o <= 0xD7A3:
        return ((o - 0xAC00) // 28) % 21
    return None


def is_syllable(ch):
    return jong(ch) is not None


J_NIEUN, J_RIEUL, J_BIEUP = 4, 8, 17
# ㅏ ㅐ ㅑ ㅒ ㅓ ㅕ ㅘ ㅙ ㅝ  (README §2.2 hae.eo: no batchim + these vowels; ㅒ for 하얘)
EO_VOWELS = {0, 1, 2, 3, 4, 6, 9, 10, 14}

# Particles whose form follows the final consonant (README §9.1). Copied from yeardb/tokens.py
# PAIRS so this package also loads by path from agentq (no package-relative yeardb import).
PARTICLE_PAIRS = (('은', '는'), ('이', '가'), ('을', '를'), ('과', '와'), ('아', '야'),
                  ('이야', '야'), ('이랑', '랑'), ('으로', '로'))
FIXED_PARTICLES = ('의', '에게', '도', '만')
TOKEN_PARTICLES = tuple(sorted({p for pair in PARTICLE_PAIRS for p in pair} | set(FIXED_PARTICLES),
                               key=lambda p: (-len(p), p)))
# Literal particles that must live inside the token (TOKEN_JOSA_LITERAL), longest first.
VARIABLE_LITERALS = ('이에요', '이라도', '이랑', '이야', '으로', '이나', '이다', '예요', '라도',
                     '은', '는', '이', '가', '을', '를', '과', '와', '아', '야', '랑', '로', '나', '다')


def select_particle(name, particle):
    if particle in FIXED_PARTICLES:
        return particle
    for cons, vow in PARTICLE_PAIRS:
        if particle in (cons, vow):
            last = name[-1]
            has = (jong(last) or 0) != 0
            if cons == '으로' and jong(last) == J_RIEUL:
                return vow
            return cons if has else vow
    return particle

# ---------------------------------------------------------------- sentences

QUOTE_PAIRS = {'「': '」', '『': '』'}
MASK = ''
TERMINAL = re.compile(r'[.!?…]+[」』)"\'’”]*')
CLOSERS = '」』)"\'’”'


def mask_quotes(text):
    """Replace the inside of 「…」 / 『…』 with MASK (same length). README §2.3."""
    out = list(text)
    i = 0
    while i < len(text):
        close = QUOTE_PAIRS.get(text[i])
        if close:
            j = text.find(close, i + 1)
            if j < 0:
                break
            for k in range(i + 1, j):
                out[k] = MASK
            i = j + 1
            continue
        i += 1
    return ''.join(out)


def split_sentences(text):
    """Return [(start, end)] spans over text. Terminal punctuation inside quotes does not split."""
    masked = mask_quotes(text)
    spans = []
    start = 0
    for m in TERMINAL.finditer(masked):
        end = m.end()
        if end < len(masked) and not masked[end].isspace():
            continue  # e.g. "…근데" mid-word ellipsis: not a boundary
        if masked[start:end].strip():
            spans.append((start, end))
        start = end
    if masked[start:].strip():
        spans.append((start, len(masked)))
    # trim whitespace
    out = []
    for s, e in spans:
        while s < e and text[s].isspace():
            s += 1
        while e > s and text[e - 1].isspace():
            e -= 1
        if s < e:
            out.append((s, e))
    return out

# ---------------------------------------------------------------- endings

LEVEL_OF = {
    'hapsho.decl': 'hapsho', 'hapsho.q': 'hapsho', 'hapsho.imp': 'hapsho',
    'haeyo.yo': 'haeyo', 'interj.polite': 'haeyo',
    'hao': 'hao', 'hage': 'hage',
    'interj': 'neutral', 'frag.noun': 'neutral', 'frag.quote': 'neutral',
}

NOUN_YO = ('필요', '중요', '주요', '수요', '요요')
NOUN_JA = ('의자', '남자', '여자', '과자', '액자', '모자', '상자', '숫자', '글자', '혼자', '부자', '자자', '사자', '감자')
NOUN_DA = ('바다', '사다리', '다다')
NOUN_NI = ('언니', '어머니', '할머니', '바구니', '하니', '치아니', '다니')
NOUN_GO = ('최고', '창고', '광고', '원고', '사고', '학고', '보고', '신고')
NOUN_SEO = ('에서', '에게서', '부터서', '도서', '순서', '문서', '교과서', '계산서', '영수증서')
NOUN_MYEON = ('라면', '앞면', '뒷면', '화면', '장면', '측면', '정면', '표면')
NOUN_EO = ('나', '너', '거', '저거', '이거', '그거', '하나', '진짜', '아까', '이따', '아마', '마다', '뭐',
           '사과', '카메라', '노래', '대해', '위해', '처럼', '정도', '조금', '다', '또', '좀', '그냥',
           '여기', '거기', '저기', '어디', '아래', '사이', '모래', '내일', '미래', '차', '파',
           '네가', '내가', '제가', '우리', '오래', '가끔', '때', '새', '배', '개', '더', '코코아', '그때', '이때')
NOUN_EO_SUFFIX = ('부터', '그때', '이때')
INTERJ_POLITE = ('네', '예')

# Forbidden registers for current university speech (README §2.1).
HAO_RE = re.compile(r'(했소|있소|없소|겠소|었소|았소|하오|이오|시오|구려)$')
HAGE_RE = re.compile(r'(하게나|하시게|는가|던가)$')


def _prev_jong(word, n):
    """Final consonant of the syllable n characters from the end (n=2 → second to last)."""
    if len(word) < n:
        return None
    return jong(word[-n])


def last_word(masked_sentence):
    """Last eojeol of a sentence with trailing punctuation removed; '' if only masks/symbols."""
    s = masked_sentence.rstrip()
    s = s.rstrip('.!?…~' + CLOSERS + ' ')
    if not s:
        return ''
    word = s.split()[-1]
    # strip leading openers and trailing non-Hangul (emoticons, tildes, latin)
    word = word.lstrip('「『("\'‘“(')
    while word and not is_syllable(word[-1]):
        if word[-1] == MASK:
            return MASK
        word = word[:-1]
    return word


def classify(word, *, interjections=(), cute_ng=(), cute_stretch=(), cute_resp=()):
    """endingID of a sentence's last word (README §2.2). Longest/most specific first."""
    if not word:
        return 'frag.noun'
    if word == MASK:
        return 'frag.quote'
    if word in INTERJ_POLITE:
        return 'interj.polite'
    if word in cute_resp:
        return 'interj'
    if word in cute_ng:
        return 'cute.ng'
    if word in cute_stretch:
        return 'cute.stretch'
    if word in interjections:
        return 'interj'
    w = word
    if w.endswith('습니다') or (w.endswith('니다') and _prev_jong(w, 3) == J_BIEUP):
        return 'hapsho.decl'
    if w.endswith('습니까') or (w.endswith('니까') and _prev_jong(w, 3) == J_BIEUP):
        return 'hapsho.q'
    if w.endswith('십시오'):
        return 'hapsho.imp'
    if (w.endswith('요') and not w.endswith(NOUN_YO)) or w.endswith('죠'):
        return 'haeyo.yo'
    if HAO_RE.search(w):
        return 'hao'
    if HAGE_RE.search(w):
        return 'hage'
    if (w.endswith(('어라', '아라', '거라', '여라')) and len(w) >= 3) or w.endswith(('해라', '봐라', '와라', '가라', '줘라', '둬라')):
        return 'haera.imp'
    if w.endswith('잖아'):
        return 'hae.jana'
    if w.endswith('거든'):
        return 'hae.geodeun'
    if w.endswith(('는데', '은데', '던데', '텐데')) or (w.endswith('데') and _prev_jong(w, 2) == J_NIEUN):
        return 'hae.neunde'
    if w.endswith(('구나', '군')) and len(w) >= 2:
        return 'hae.guna'
    if w.endswith('네') and len(w) >= 2:
        return 'hae.ne'
    if w.endswith('걸') and (w.endswith('을걸') or _prev_jong(w, 2) == J_RIEUL):
        return 'hae.geol'
    if w.endswith('게') and (w.endswith('을게') or _prev_jong(w, 2) == J_RIEUL):
        return 'hae.lge'
    if w.endswith('래') and (w.endswith('을래') or _prev_jong(w, 2) == J_RIEUL):
        return 'hae.llae'
    if w.endswith('까') and (w.endswith('을까') or _prev_jong(w, 2) == J_RIEUL):
        return 'hae.lkka'
    if w.endswith('야') and len(w) >= 2:
        return 'hae.ya'
    if w.endswith('자') and len(w) >= 2 and not w.endswith(NOUN_JA):
        return 'haera.ja'
    if w.endswith('다니'):
        return 'hae.conn'
    if w.endswith('다') and len(w) >= 2 and not w.endswith(NOUN_DA):
        return 'haera.da'
    if w.endswith('냐') or (w.endswith('니') and len(w) >= 2 and not w.endswith(NOUN_NI)):
        return 'haera.nya'
    if (w.endswith(('니까', '지만', '려고', '더라고', '더라')) or
            (w.endswith('고') and len(w) >= 2 and not w.endswith(NOUN_GO)) or
            (w.endswith('서') and len(w) >= 2 and not w.endswith(NOUN_SEO)) or
            (w.endswith('면') and len(w) >= 2 and not w.endswith(NOUN_MYEON))):
        return 'hae.conn'
    if (w.endswith('지') and len(w) >= 2) or w == '그치':
        return 'hae.ji'
    if w.endswith('려나'):
        return 'hae.conn'
    last = w[-1]
    if jong(last) == 0 and jung(last) in EO_VOWELS and w not in NOUN_EO and not w.endswith(NOUN_EO[:8] + NOUN_EO_SUFFIX + NOUN_JA + NOUN_DA):
        return 'hae.eo'
    return 'frag.noun'


def level_of(ending_id):
    return LEVEL_OF.get(ending_id, 'banmal')
