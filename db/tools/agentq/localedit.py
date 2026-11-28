"""Local-edit check for editor-reading revisions (Founder 2026-11-28).

A revision of a generated line may fix only the flawed word, particle or phrase that the reading names. It keeps the
draft's meaning, action, objects and other words. This module is the one place that decides whether a proposed
revision is such a local edit; `gate.validate_reading` (the one parser of the editor reply) calls it.

Unit of comparison: the eojeol (a whitespace-delimited word with its particle or ending, edge punctuation removed).
A revision is compared with its draft at that level, tier by tier:

  hunk          one maximal run of changed eojeols (replace, insert or delete) in the token diff.
  ending hunk   old and new have the same number of eojeols and each pair shares its stem (first syllable(s));
                only a particle or an ending changed (문구가 -> 문구는, 순서부터 -> 순서대로).
  content hunk  any other hunk: a word was replaced, added or dropped (남네 -> 밀리네, 손이 -> 일이).

A revision is a local edit only when all of these hold (thresholds are module constants, set from the Founder-reviewed
cases and described in docs/design-book/parts/local-edit-revisions.md):

  1. it changes something, and adds no sentence (a sentence may merge into the next: 「어, 응. 장식…」 -> 「그래, 장식…」);
  2. the number of question marks and of exclamation marks is the same, and so is the final mark class
     (a confirming 「…거죠?」 does not become a flat 「…네요.」: that is another speech act);
  3. at most MAX_CONTENT_HUNKS content hunks and at most MAX_HUNKS hunks in all;
  4. no hunk is larger than MAX_SIDE eojeols on either side;
  5. at least MIN_KEPT of the draft's eojeols stay unchanged (a backstop against rewrites; the weakest bound);
  6. no eojeol is moved (deleted in one hunk and added back in another);
  7. when the named spans are given, every changed eojeol lies inside one of them.

All of this is syntactic. The module cannot know that 맞춰 보다 and 줍다 are different actions; it bounds how much of a
line may change so that such a rewrite, which always touches several words at once, does not pass.

What it cannot see, the model must state (Founder 2026-11-28; the editing rules E3 and E7 in
docs/design/model-context/editing-rules.md). Every edit carries `draftVerb` and `editedVerb` (the verb as written in
the span and in the replacement, or null) and `sameAction`. `check_action` drops the revision when `sameAction` is not
true, when the stated verbs are not in the span / replacement, when a verb is added or dropped, and when a span or a
replacement holds a predicate the edit does not state (a suffix heuristic, `predicates`). The model's statement is its
own claim; the module checks that the claim is anchored in the text and consistent, not that it is true.

Anything that fails is reported with a code and the caller keeps the draft."""
import difflib
import re
from collections import Counter

# Thresholds (per speech tier), set from the Founder-reviewed cases (measured in db/tests/test_local_edit.py).
# Accepted local edits: at most 2 content hunks, 2 hunks in all, 4 eojeols on a side, 0.50 of the draft kept.
# Rejected: #3 has 4 content hunks, 4 hunks and keeps 0.44; #5 has a 6-eojeol hunk and moves words; #12 turns a
# question into a statement. The bounds sit just outside the accepted cases.
MAX_CONTENT_HUNKS = 2
MAX_HUNKS = 3
MAX_SIDE = 4
MIN_KEPT = 0.45
MAX_EDITS_PER_TIER = 3        # `edits` entries the reply may give per tier

_EDGE = '.,?!…~"\'“”‘’()[]·'
_TOKEN = re.compile(r'\{[^{}]*\}\S*|\S+')
_BRACE = re.compile(r'\{[^{}]*\}')


def _tokens(text):
    """[(normalized eojeol, start, end)] of the text; a {cast:...} name token is one eojeol."""
    out = []
    for m in _TOKEN.finditer(text):
        word = m.group().strip(_EDGE)
        if word:
            out.append((word, m.start(), m.end()))
    return out


def eojeols(text):
    return [t[0] for t in _tokens(text)]


def sentence_count(text):
    plain = _BRACE.sub('', text).strip()
    n = len(re.findall(r'[.?!…]+(?=\s|$)', plain))
    if plain and not re.search(r'[.?!…]$', plain):
        n += 1
    return max(n, 1)


def speech_acts(text):
    """(question marks, exclamation marks, final mark class q/e/p) outside name tokens."""
    plain = _BRACE.sub('', text).strip()
    final = plain[-1] if plain else ''
    return plain.count('?'), plain.count('!'), 'q' if final == '?' else 'e' if final == '!' else 'p'


def same_stem(x, y):
    """Two eojeols share their stem: a common first part covering at least half of the shorter one."""
    n = 0
    for a, b in zip(x, y):
        if a != b:
            break
        n += 1
    return n >= 1 and n * 2 >= min(len(x), len(y))


def _finding(code, detail):
    return {'code': code, 'detail': detail}


def _hunks(a, b):
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            continue
        da, db = a[i1:i2], b[j1:j2]
        ending = tag == 'replace' and len(da) == len(db) and all(same_stem(x, y) for x, y in zip(da, db))
        out.append({'tag': tag, 'i1': i1, 'i2': i2, 'j1': j1, 'j2': j2, 'draft': da, 'revision': db,
                    'kind': 'ending' if ending else 'content'})
    return out


def span_ranges(draft, spans):
    """Character ranges of the named spans in the draft (first occurrence); a span that is not there is skipped."""
    out = []
    for span in spans or []:
        at = draft.find(span)
        if at >= 0:
            out.append((at, at + len(span)))
    return out


def measure(draft, revision):
    """The numbers the check works from, for one tier (also used by the report and the tests)."""
    a, b = eojeols(draft), eojeols(revision)
    hunks = _hunks(a, b)
    kept = len(a) - sum(h['i2'] - h['i1'] for h in hunks)
    return {'draftEojeols': len(a), 'hunks': len(hunks), 'contentHunks': sum(1 for h in hunks if h['kind'] == 'content'),
            'endingHunks': sum(1 for h in hunks if h['kind'] == 'ending'),
            'largestSide': max([max(len(h['draft']), len(h['revision'])) for h in hunks] or [0]),
            'kept': kept, 'keptShare': round(kept / len(a), 3) if a else 1.0,
            'sentences': (sentence_count(draft), sentence_count(revision)), 'detail': hunks}


def check_tier(draft, revision, spans=None):
    """Findings (list of {code, detail}) for one tier; an empty list means the revision is a local edit of the draft."""
    findings = []
    if revision.strip() == draft.strip():
        return [_finding('no_change', 'the revision equals the draft')]
    if sentence_count(revision) > sentence_count(draft):
        findings.append(_finding('sentence_added', f'{sentence_count(draft)} sentences became {sentence_count(revision)}'))
    if speech_acts(revision) != speech_acts(draft):
        findings.append(_finding('speech_act_changed', 'question/exclamation marks or the final mark changed'))
    m = measure(draft, revision)
    hunks = m['detail']
    if m['contentHunks'] > MAX_CONTENT_HUNKS:
        findings.append(_finding('too_many_content_hunks', f'{m["contentHunks"]} words changed (max {MAX_CONTENT_HUNKS})'))
    if m['hunks'] > MAX_HUNKS:
        findings.append(_finding('too_many_hunks', f'{m["hunks"]} edits (max {MAX_HUNKS})'))
    if m['largestSide'] > MAX_SIDE:
        findings.append(_finding('hunk_too_large', f'one edit spans {m["largestSide"]} words (max {MAX_SIDE})'))
    if m['draftEojeols'] and m['keptShare'] < MIN_KEPT:
        findings.append(_finding('too_little_kept', f'{m["keptShare"]:.2f} of the draft words stay (min {MIN_KEPT})'))
    gone = Counter(w for h in hunks for w in h['draft'])
    added = Counter(w for h in hunks for w in h['revision'])
    moved = sorted((gone & added).elements())
    if moved:
        findings.append(_finding('reordered', 'words moved: ' + ', '.join(moved)))
    if spans:
        ranges = span_ranges(draft, spans)
        toks = _tokens(draft)
        for h in hunks:
            if h['i1'] == h['i2']:    # a pure insertion: its place in the draft must touch a span
                at = toks[h['i1']][1] if h['i1'] < len(toks) else (toks[-1][2] if toks else 0)
                inside = any(s - 1 <= at <= e + 1 for s, e in ranges)
            else:
                inside = all(any(ts < e and te > s for s, e in ranges) for _w, ts, te in toks[h['i1']:h['i2']])
            if not inside:
                findings.append(_finding('outside_span', 'changed words outside the named span: ' +
                                         (' '.join(h['draft']) or '(inserted) ' + ' '.join(h['revision']))))
                break
    return findings


def check_revision(drafts, revision, spans=None):
    """Findings for a whole revision {tier: text} of the draft {tier: text}: every tier of the candidate must carry the
    edit (a tier left as it was while another changed is the drift of the first reading: `tier_missing`), and every
    changed tier must be a local edit. `spans` is {tier: [named spans]} (optional)."""
    findings = []
    changed = [t for t in drafts if t in revision and revision[t].strip() != drafts[t].strip()]
    if not changed:
        return [_finding('no_change', 'the revision equals the draft')]
    for tier in drafts:
        if tier not in revision or tier not in changed:
            findings.append(dict(_finding('tier_missing', f'tier {tier} was left as the draft while another tier changed'),
                                 tier=tier))
    for tier in changed:
        findings += [dict(f, tier=tier) for f in check_tier(drafts[tier], revision[tier], (spans or {}).get(tier))]
    return findings


# ------------------------------------------------------------------ the action statement (editing rules E3, E7)

ACTION_FIELDS = ('draftVerb', 'editedVerb', 'sameAction')
_NOT_PREDICATE = ('마다', '보다', '바다', '까지')     # nouns and particles that end like a predicate
_PREDICATE_TAIL = re.compile(r'(?:요|네|죠|군|구나|거든|잖아|는데|은데|ㄴ데|니까|어서|아서|해서|여서|려고|면서|다|지)$')


def _final(ch):
    """Index of the final consonant (batchim) of a Hangul syllable: 0 none, 4 ㄴ, 8 ㄹ, 16 ㅁ, 17 ㅂ, 20 ㅆ."""
    code = ord(ch) - 0xAC00
    return code % 28 if 0 <= code < 11172 else 0


def looks_like_predicate(word):
    """Suffix heuristic for a verb, adjective or copula in one eojeol: a polite 요, a past 았/었/했 (ㅆ batchim), a
    sentence ending (네, 죠, 군, 거든, 잖아, 는데, 니까, 어서, 다, 지), or ㄹ + 게/까/래/걸 (볼게, 할까). It does not see
    banmal stems such as 봐 or 줘 (they look like nouns and particles); the model's own statement covers those."""
    if not word or word.startswith('{'):
        return False
    if any(_final(c) == 20 for c in word):
        return True
    if len(word) >= 2 and word[-1] in '게까래걸' and _final(word[-2]) == 8:
        return True
    if word.endswith(_NOT_PREDICATE):
        return False
    return len(word) >= 2 and bool(_PREDICATE_TAIL.search(word))   # a lone 네 (yes) or 다 (all) is not a predicate


def predicates(text):
    """The eojeols of the text that look like predicates (see looks_like_predicate)."""
    return [w for w in eojeols(text) if looks_like_predicate(w)]


def _covers(stated, found):
    """The stated verb accounts for every predicate found in the text."""
    return all(p in stated or stated in p for p in found)


def check_action(entry):
    """Findings for the action statement of one edit {span, to, draftVerb, editedVerb, sameAction}; [] when it holds."""
    out = []
    span, to = entry['span'], entry['to']
    dv, ev, same = entry.get('draftVerb'), entry.get('editedVerb'), entry.get('sameAction')
    if same is not True:
        out.append(_finding('action_changed', f'sameAction is {same!r}: 「{span}」 -> 「{to}」 is not the same action'))
    if dv is not None and dv.strip() not in span:
        out.append(_finding('verb_not_in_span', f'draftVerb 「{dv}」 is not in the span 「{span}」'))
    if ev is not None and ev.strip() not in to:
        out.append(_finding('verb_not_in_replacement', f'editedVerb 「{ev}」 is not in the replacement 「{to}」'))
    if dv is None and ev is not None:
        out.append(_finding('verb_added', f'the replacement 「{to}」 brings a verb the span 「{span}」 does not have'))
    if dv is not None and ev is None:
        out.append(_finding('verb_dropped', f'the verb 「{dv}」 of the span is dropped by the replacement'))
    found_span, found_to = predicates(span), predicates(to)
    if found_span and (dv is None or not _covers(dv, found_span)):
        out.append(_finding('verb_unstated', f'the span 「{span}」 holds a verb that draftVerb does not state'))
    if found_to and (ev is None or not _covers(ev, found_to)):
        out.append(_finding('verb_unstated', f'the replacement 「{to}」 holds a verb that editedVerb does not state'))
    if found_to and not found_span and dv is None:
        out.append(_finding('verb_added', f'the replacement 「{to}」 brings a verb the span 「{span}」 does not have'))
    if found_span and not found_to and ev is None:
        out.append(_finding('verb_dropped', f'the verb of the span 「{span}」 is dropped by the replacement'))
    seen, uniq = set(), []
    for f in out:
        if f['code'] + f['detail'] not in seen:
            seen.add(f['code'] + f['detail'])
            uniq.append(f)
    return uniq


# ------------------------------------------------------------------ edits (the reply of editor_reading.v3)

def apply_edits(draft, entries):
    """(revised text, findings, spans). Each entry is {'span': words copied from the draft, 'to': their replacement}.
    A span must occur exactly once in the draft and spans may not overlap."""
    findings, found = [], []
    for e in entries:
        span, to = e['span'], e['to']
        if not span.strip():
            findings.append(_finding('empty_span', 'an edit names no span'))
            continue
        n = draft.count(span)
        if n == 0:
            findings.append(_finding('span_not_found', f'「{span}」 is not in the draft'))
        elif n > 1:
            findings.append(_finding('span_ambiguous', f'「{span}」 occurs {n} times in the draft; name a longer span'))
        else:
            at = draft.find(span)
            found.append((at, at + len(span), to))
    found.sort()
    for (s1, e1, _), (s2, _e2, _t2) in zip(found, found[1:]):
        if s2 < e1:
            findings.append(_finding('span_overlap', 'two spans overlap'))
            break
    if findings:
        return None, findings, [e['span'] for e in entries]
    out, pos = [], 0
    for s, e, to in found:
        out.append(draft[pos:s])
        out.append(to)
        pos = e
    out.append(draft[pos:])
    return ''.join(out), [], [e['span'] for e in entries]


def _agree(to_a, to_b):
    """The replacements of two tiers carry the same word: both empty, or the same stem, or one inside the other."""
    wa, wb = eojeols(to_a), eojeols(to_b)
    if not wa and not wb:
        return True
    if not wa or not wb:
        return False
    return same_stem(wa[0], wb[0]) or to_a.strip() in to_b or to_b.strip() in to_a


def judge(drafts, edits, reading=None, base_tier=None):
    """Decide one revise reply. `drafts` is {tier: text} (every tier of the candidate), `edits` is {tier: [entries]}.
    Returns (revision {tier: text} or None, findings). A revision is returned only when every tier is a local edit,
    every tier is edited and the same number of edits sits in each tier. `reading` (the reply's prose) and `base_tier`
    turn on one more rule: each span of the base tier must be quoted in the reading (the reading names the flaw)."""
    findings = []
    missing = sorted(set(drafts) - set(edits))
    extra = sorted(set(edits) - set(drafts))
    if missing:
        findings.append(_finding('tier_missing', 'no edit for tier ' + ', '.join(missing)))
    if extra:
        findings.append(_finding('tier_unknown', 'edit for a tier the candidate does not have: ' + ', '.join(extra)))
    counts = {len(edits[t]) for t in drafts if t in edits}
    if len(counts) > 1:
        findings.append(_finding('tier_count_differs', 'the tiers carry different numbers of edits'))
    if findings:
        return None, findings
    revision, per_tier, spans = {}, {}, {}
    for tier, draft in drafts.items():
        text, f, named = apply_edits(draft, edits[tier])
        if f:
            findings += [dict(x, tier=tier) for x in f]
            continue
        revision[tier] = text
        spans[tier] = named
        per_tier[tier] = sorted(((draft.find(e['span']), e['to']) for e in edits[tier]))
    if not findings:
        findings += check_revision(drafts, revision, spans)
        for tier in drafts:
            for e in edits[tier]:
                findings += [dict(f, tier=tier) for f in check_action(e)]
    if findings:
        return None, findings
    tiers = list(drafts)
    for other in tiers[1:]:
        for (_p1, to1), (_p2, to2) in zip(per_tier[tiers[0]], per_tier[other]):
            if not _agree(to1, to2):
                findings.append(_finding('tier_drift', f'the {tiers[0]} and {other} replacements say different things: '
                                                       f'「{to1}」 / 「{to2}」'))
        for e1, e2 in zip(sorted(edits[tiers[0]], key=lambda e: drafts[tiers[0]].find(e['span'])),
                          sorted(edits[other], key=lambda e: drafts[other].find(e['span']))):
            v1, v2 = e1.get('editedVerb'), e2.get('editedVerb')
            if (v1 is None) != (v2 is None) or (v1 and not _agree(v1, v2)):
                findings.append(_finding('tier_drift', f'the {tiers[0]} and {other} edits state different verbs: '
                                                       f'「{v1}」 / 「{v2}」'))
    if reading is not None and base_tier in edits:
        norm = lambda s: re.sub(r'\s+', '', s).strip(_EDGE)   # noqa: E731
        said = norm(reading)
        for e in edits[base_tier]:
            if norm(e['span']) not in said:
                findings.append(_finding('span_not_named', f'the reading does not name 「{e["span"]}」'))
    if findings:
        return None, findings
    return revision, []
