"""Voice checker: one line, speech-tier variants, and batch checks (voice README §3–§4, §6).

Production-time tool only (README §6.1): standard library, no network, no file writes, no
randomness. Same text + ctx + profile sha256 + CHECKER_VERSION → same result.

Threshold convention: every numeric limit in a profile triggers when the count is greater than the
value (`> warn` → warn, `> fail` → fail).
"""
import re, unicodedata
from collections import Counter
from . import korean as ko
from .profile import apply_overlay

CHECKER_VERSION = '0.1.0'
RESULT_SCHEMA = 'miyeonsi.voice_check_result.v1'
VARIANTS_SCHEMA = 'miyeonsi.voice_variants_result.v1'
BATCH_SCHEMA = 'miyeonsi.voice_batch_result.v1'
STAGES = (0, 20, 40, 60, 80)
RANK = {'pass': 0, 'author_exception': 0, 'warn': 1, 'fail': 2}
AUTHOR_EXCEPTION = 'author_exception'
# Codes a writer may not switch off per line: they describe broken text or context, not voice.
NOT_SWITCHABLE = frozenset(('TEXT_EMPTY', 'TEXT_NOT_NFC', 'TOKEN_MALFORMED', 'TOKEN_UNKNOWN_CAST',
                            'TOKEN_JOSA_LITERAL', 'CTX_PROFILE_MISMATCH', 'CTX_STAGE_INVALID', 'CTX_STAGE_BEAT',
                            'CTX_SHIFT_MISMATCH', 'CTX_TIER_INVALID', 'EMOTION_UNKNOWN',
                            'VARIANT_MISSING', 'VARIANT_EXTRA'))
EMOTIONS = ('sulk', 'jealousy', 'hurt', 'disappointment', 'wariness', 'flutter', 'moved', 'flustered', 'anger')
SHIFT_OF = {'sulk': 'capPositive', 'hurt': 'capPositive', 'disappointment': 'capPositive',
            'jealousy': 'neutralToNegative', 'flutter': 'negativeToNeutral', 'moved': 'negativeToNeutral'}
DOWN_EMOTIONS = ('sulk', 'hurt', 'disappointment', 'jealousy')
TIERS = ('polite', 'casual')
TOKEN_RE = re.compile(r'\{([^{}]*)\}')
PLAYER_TOKEN_RE = re.compile(r'\{player(\|[^{}]*)?\}')
EMOJI_RE = re.compile('[\U0001F300-\U0001FAFF☀-➿]')
KO_EMOTICON_RE = re.compile(r'ㅋㅋ+|ㅎㅎ+|ㅠㅠ+|ㅜㅜ+|\^\^')
LATIN_RE = re.compile(r'[A-Za-z]{2,}')
SCORE_TALK_RE = re.compile(r'점수|올려 ?줄|깎|감점|가산')


# ------------------------------------------------------------------ helpers

def _issue(code, severity, *, sentence=None, stage=None, evidence='', expected=None, found=None):
    return {'code': code, 'severity': severity, 'sentenceIndex': sentence, 'stage': stage,
            'evidence': evidence, 'expected': expected if expected is not None else [], 'found': found}


def _worst(verdicts):
    best = 'pass'
    for v in verdicts:
        if RANK[v] > RANK[best]:
            best = v
    return best


def _verdict(issues):
    return _worst(i['severity'] for i in issues) if issues else 'pass'


def off_codes_of(ctx, off_codes=None):
    """Per-line author exceptions: ctx `voiceOff` plus the off_codes argument (lines file `voiceOff`)."""
    codes = set((ctx or {}).get('voiceOff') or ()) | set(off_codes or ())
    return frozenset(c for c in codes if isinstance(c, str) and c not in NOT_SWITCHABLE)


def mark_author_exceptions(issues, off):
    """Issues whose code the writer switched off on this line stay reported as `author_exception`."""
    for issue in issues:
        if issue['code'] in off and issue['severity'] != AUTHOR_EXCEPTION:
            issue['offSeverity'] = issue['severity']
            issue['severity'] = AUTHOR_EXCEPTION
    return issues


def _limit(code, count, lim, *, evidence='', sentence=None):
    """Return an issue when count exceeds lim['fail'|'perLineFail'] or lim['warn'|'perLineWarn']."""
    if not lim:
        return None
    fail = lim.get('fail', lim.get('perLineFail'))
    warn = lim.get('warn', lim.get('perLineWarn'))
    if fail is not None and count > fail:
        return _issue(code, 'fail', sentence=sentence, evidence=evidence, expected=[f'<= {fail}'], found=count)
    if warn is not None and count > warn:
        return _issue(code, 'warn', sentence=sentence, evidence=evidence, expected=[f'<= {warn}'], found=count)
    return None


def tier_for(profile, relation, stage, month, *, class_scene=False, before_meeting=False):
    """Speech tier toward the player (README §3.7). None when month/relation are missing.

    before_meeting: the line is shown before the cast's first-meeting event has ended (ctx
    `beforeFirstMeeting`, F39). Profile `speechTiers.firstMeeting.tier` then decides alone.
    """
    first = (profile.get('speechTiers') or {}).get('firstMeeting') or {}
    if before_meeting and first.get('tier'):
        return first['tier']
    if not relation or not month:
        return None
    rule = ((profile.get('speechTiers') or {}).get('rules') or {}).get(relation)
    if rule is None:
        return None
    casual = rule.get('casual') or {}
    if casual.get('never'):
        return 'polite'
    if stage < casual.get('minStage', 0):
        return 'polite'
    if casual.get('minMonth') and month < casual['minMonth']:
        return 'polite'
    if casual.get('outsideClass') and class_scene:
        return 'polite'
    return 'casual'


# ------------------------------------------------------------------ tokens (README §9.1)

def resolve_tokens(text, profile, cast_catalog):
    """Return (analysis_text, issues, info). Tokens become the stand-in noun of nameChars syllables."""
    issues = []
    info = {'player': [], 'otherNames': 0, 'tokens': 0}
    n = max(2, int(((profile.get('length') or {}).get('nameChars')) or 4))
    stand_in = '이' * (n - 1) + '름'
    out = []
    pos = 0
    for m in TOKEN_RE.finditer(text):
        out.append(text[pos:m.start()])
        body = m.group(1)
        info['tokens'] += 1
        particle = None
        kind_ok = False
        if body.startswith('cast:'):
            ref = body[5:]
            if '|' in ref:
                ref, particle = ref.split('|', 1)
            cid = ref.split('.')[0] + '.' + ref.split('.')[1] if ref.count('.') >= 1 else ref
            kind = ref[len(cid) + 1:] if len(ref) > len(cid) else 'full'
            kind_ok = bool(re.fullmatch(r'cast\.\d\d', cid)) and kind in ('full', 'short', 'nick')
            if kind_ok and cast_catalog is not None and cid not in cast_catalog:
                issues.append(_issue('TOKEN_UNKNOWN_CAST', 'fail', evidence=m.group(0)))
            info['otherNames'] += 1
        elif body.split('|')[0] in ('player', 'self', 'name', 'addr:player'):
            head = body.split('|')[0]
            particle = body.split('|', 1)[1] if '|' in body else None
            kind_ok = head != 'addr:player' or particle is None
            if head == 'player':
                info['player'].append(m.group(0))
            if head == 'name':
                info['otherNames'] += 1
        if particle is not None and particle not in ko.TOKEN_PARTICLES:
            kind_ok = False
        if not kind_ok:
            issues.append(_issue('TOKEN_MALFORMED', 'fail', evidence=m.group(0)))
        # literal variable particle glued after the token
        after = text[m.end():]
        for lit in ko.VARIABLE_LITERALS:
            if after.startswith(lit) and (len(after) == len(lit) or not ko.is_syllable(after[len(lit)])):
                issues.append(_issue('TOKEN_JOSA_LITERAL', 'fail', evidence=m.group(0) + lit,
                                     expected=[m.group(0)[:-1] + '|' + lit + '}']))
                break
        word = stand_in
        if body == 'addr:player':
            word = '너'
        out.append(word + (ko.select_particle(word, particle) if particle else ''))
        pos = m.end()
    out.append(text[pos:])
    analysed = ''.join(out)
    if '{' in analysed or '}' in analysed:
        issues.append(_issue('TOKEN_MALFORMED', 'fail', evidence=text))
    for cid, meta in (cast_catalog or {}).items():
        name = (meta or {}).get('name')
        if name and name in TOKEN_RE.sub('', text):
            issues.append(_issue('NAME_LITERAL', 'warn', evidence=name, expected=['{cast:' + cid + '}']))
    return analysed, issues, info


# ------------------------------------------------------------------ analysis

def analyse(analysed, profile):
    lists = ((profile.get('cute') or {}).get('lists')) or {}
    interj = tuple(profile.get('interjections') or ())
    sentences = []
    masked_all = ko.mask_quotes(analysed)
    for idx, (s, e) in enumerate(ko.split_sentences(analysed)):
        word = ko.last_word(masked_all[s:e])
        eid = ko.classify(word, interjections=interj, cute_ng=tuple(lists.get('ng', ())),
                          cute_stretch=tuple(lists.get('stretch', ())), cute_resp=tuple(lists.get('resp', ())))
        sentences.append({'index': idx, 'text': analysed[s:e], 'endingID': eid, 'level': ko.level_of(eid),
                          'chars': e - s, 'terminal': analysed[s:e][-1] if analysed[s:e][-1] in '.!?…' else ''})
    plain = ko.mask_quotes(analysed)
    metrics = {
        'chars': len(analysed),
        'sentences': len(sentences),
        'exclaim': plain.count('!'),
        'question': plain.count('?'),
        'ellipsis': len(re.findall('…+', plain)),
        'asciiEllipsis': len(re.findall(r'\.\.\.+', analysed)),
        'tilde': analysed.count('~') + analysed.count('～'),
        'multi': len(re.findall(r'[!?]{2,}', analysed)),
        'emoticon': len(EMOJI_RE.findall(analysed)) + len(KO_EMOTICON_RE.findall(analysed)),
    }
    return sentences, metrics


def find_cute(analysed, profile):
    lists = ((profile.get('cute') or {}).get('lists')) or {}
    words = [w.strip('.,!?…~「」『』()"\'') for w in analysed.split()]
    found = []
    for kind in ('resp', 'ng', 'stretch'):
        for w in words:
            if w in lists.get(kind, ()):
                found.append((kind, w))
    for emo in lists.get('emoticon', ()):
        if emo in analysed:
            found.append(('emoticon', emo))
    return found


def _allowed_levels(profile, ctx, tier):
    addressee = (ctx.get('addressee') or 'player')
    if addressee.startswith('otherHeroine'):
        addressee = 'otherHeroine'
    kind = profile.get('kind', 'heroine')
    if kind == 'player':
        lvl = ctx.get('playerLevels')
        return set(lvl) if lvl else {'banmal', 'haeyo'}
    if addressee == 'player':
        if tier == 'polite':
            return {'haeyo'}
        if tier == 'casual':
            return {'banmal'}
        return None
    val = ((profile.get('speechLevel') or {}).get('byAddressee') or {}).get(addressee, 'any')
    if val in ('any', 'pending'):
        return None
    return {val}


# ------------------------------------------------------------------ one stage

def _stage_issues(prof, ctx, tier, sentences, metrics, analysed, info, stage):
    out = []
    kind = prof.get('kind', 'heroine')
    register = ctx.get('register')
    emotion = ctx.get('emotion')
    addressee = ctx.get('addressee') or 'player'
    play = register == 'play' or addressee in ('object', 'group')
    play_cfg = ((prof.get('speechLevel') or {}).get('playRegister')) or {}
    play_blocked = play_cfg == 'forbidden'   # an emotion overlay turned play off (README §3.3)
    if play_blocked:
        play_cfg = {'allowedLevels': ['haeyo', 'hapsho']}
    play_levels = set(play_cfg.get('allowedLevels') or ())
    play_blocked = play_blocked or emotion in (play_cfg.get('forbiddenEmotions') or ())
    action = kind == 'player' and analysed.strip().startswith('(') and analysed.strip().endswith(')')

    # 4. honorific level
    allowed = None if action else _allowed_levels(prof, ctx, tier)
    base_allowed = allowed
    if allowed is not None and play:
        allowed = allowed | play_levels
    levels = set()
    for s in sentences:
        lvl = s['level']
        if lvl == 'neutral' or action:
            continue
        levels.add(lvl)
        if lvl in ('hao', 'hage'):
            continue
        if play and lvl in play_levels and play_blocked and not (base_allowed and lvl in base_allowed):
            out.append(_issue('HON_PLAY_FORBIDDEN_EMOTION', 'fail', sentence=s['index'], evidence=s['text'], found=emotion))
            continue
        if allowed is not None and lvl not in allowed:
            if register is None and kind == 'heroine' and lvl == 'hapsho':
                out.append(_issue('HON_PLAY_UNTAGGED', 'warn', sentence=s['index'], evidence=s['text'], found=lvl))
            else:
                out.append(_issue('HON_LEVEL_MISMATCH', 'fail', sentence=s['index'], evidence=s['text'],
                                  expected=sorted(allowed), found=lvl))
    if not play and 'banmal' in levels and levels & {'haeyo', 'hapsho'}:
        out.append(_issue('HON_MIXED', 'warn', evidence=analysed, found=sorted(levels)))

    # 3. forbidden endings
    forbidden_end = set(((prof.get('endings') or {}).get('forbidden')) or ())
    for s in sentences:
        if s['endingID'] in forbidden_end or s['level'] in forbidden_end:
            out.append(_issue('END_FORBIDDEN', 'fail', sentence=s['index'], evidence=s['text'], found=s['endingID']))

    # 5. punctuation, emoticons
    p = prof.get('punctuation') or {}
    channel = ctx.get('channel') or 'spoken'
    if channel == 'choice':
        p = {**p, **((prof.get('choice') or {}).get('punctuation') or {})}
    for code, key, metric in (('PUNCT_EXCL_OVER', 'exclaim', 'exclaim'), ('PUNCT_QUESTION_OVER', 'question', 'question'),
                              ('PUNCT_ELLIPSIS_OVER', 'ellipsis', 'ellipsis')):
        hit = _limit(code, metrics[metric], p.get(key), evidence=analysed)
        if hit:
            out.append(hit)
    if metrics['asciiEllipsis']:
        out.append(_issue('PUNCT_ASCII_ELLIPSIS', 'fail', evidence='...', expected=['…']))
    tilde_fail = (p.get('tilde') or {}).get('perLineFail', 0)
    if metrics['tilde'] > tilde_fail:
        out.append(_issue('PUNCT_TILDE', 'fail', evidence='~', expected=[f'<= {tilde_fail}'], found=metrics['tilde']))
    if not p.get('multiMark', False) and metrics['multi']:
        out.append(_issue('PUNCT_MULTI', 'fail', evidence=analysed))
    emax = (((prof.get('emoticon') or {}).get('message' if channel == 'message' else 'spoken')) or {}).get('max', 0)
    cute = find_cute(analysed, prof)
    cute_emo = sum(1 for k, _ in cute if k == 'emoticon')
    if metrics['emoticon'] - (cute_emo if channel == 'message' else 0) > emax:
        out.append(_issue('EMOTICON_NOT_ALLOWED', 'fail', evidence=analysed, expected=[f'<= {emax}'], found=metrics['emoticon']))

    # 6. length
    length = prof.get('length') or {}
    line_kind = ctx.get('lineKind') or 'response'
    if line_kind == 'aside':
        aside = ((prof.get('aside') or {}).get(ctx.get('asideKind') or 'emotion')) or {}
        length = {**length, **aside}
    if channel == 'choice':
        length = {**length, **((prof.get('choice') or {}).get('length') or {})}
    for s in sentences:
        hit = _limit('LEN_SENTENCE_LONG', s['chars'], length.get('sentenceChars'), evidence=s['text'], sentence=s['index'])
        if hit:
            out.append(hit)
    for code, count, key in (('LEN_LINE_LONG', metrics['chars'], 'lineChars'),
                             ('LEN_TOO_MANY_SENTENCES', metrics['sentences'], 'sentencesPerLine')):
        hit = _limit(code, count, length.get(key), evidence=analysed if code == 'LEN_LINE_LONG' else '')
        if hit:
            out.append(hit)

    # 7. reference
    ref = prof.get('reference') or {}
    words = [w.strip('.,!?…~') for w in ko.mask_quotes(analysed).split()]
    if kind == 'heroine' and tier == 'casual' and not play and addressee == 'player':
        for w in words:
            if w in (ref.get('selfHumble') or ()):
                out.append(_issue('REF_SELF_MISMATCH', 'fail', evidence=w, expected=list(ref.get('self') or [])))
    for w in words:
        for bad in ref.get('addressForbidden') or ():
            if w.startswith(bad):
                out.append(_issue('REF_ADDRESS_FORBIDDEN', 'fail', evidence=w))
    player_forms = ((ref.get('addressByRelation') or {}).get('player')) or []
    for tok in info['player']:
        if kind == 'heroine' and tok not in player_forms:
            out.append(_issue('REF_STAGE_MISMATCH', 'fail', evidence=tok, expected=list(player_forms)))
        if ctx.get('voiced'):
            out.append(_issue('VOICE_PLAYER_TOKEN', 'warn', evidence=tok))

    # 3.4 intimacy
    intim = prof.get('intimacy') or {}
    max_level = 0 if emotion == 'wariness' else intim.get('maxLevel', 3)
    top = 0
    top_ev = ''
    for item in intim.get('lexicon') or ():
        m = re.search(item['pattern'], analysed)
        if m and item['level'] > top:
            top, top_ev = item['level'], m.group(0)
    if top > max_level:
        out.append(_issue('STAGE_TOO_INTIMATE', 'warn', evidence=top_ev, expected=[f'<= {max_level}'], found=top))

    # 3.9 cute decoration
    if cute:
        c = prof.get('cute') or {}
        reasons = []
        if tier != 'casual' and kind == 'heroine':
            reasons.append('polite line')
        if stage is None or stage < c.get('minStage', 80):
            reasons.append(f'stage {stage} < {c.get("minStage", 80)}')
        if emotion in (c.get('forbiddenEmotions') or ()):
            reasons.append(f'emotion {emotion}')
        if ctx.get('relation') == 'ta' and ctx.get('classScene'):
            reasons.append('TA in class')
        bad_kind = [w for k, w in cute if k not in (c.get('allowedKinds') or ())]
        if bad_kind:
            reasons.append('kind not allowed for type: ' + ','.join(bad_kind))
        if channel != 'message' and any(k == 'emoticon' for k, _ in cute):
            reasons.append('emoticon outside message channel')
        if len(cute) > c.get('perLineMax', 1):
            reasons.append(f'{len(cute)} decorations')
        if kind == 'player':
            reasons = ['player lines take no decoration']
        if reasons:
            out.append(_issue('CUTE_FORBIDDEN', 'fail', evidence=','.join(w for _, w in cute), found='; '.join(reasons)))

    # 8. forbidden expressions and style
    exceptions = [x for x in prof.get('forbiddenExceptions') or () if channel in (x.get('channels') or ())]
    for item in prof.get('forbidden') or ():
        allowed_here = [x['pattern'] for x in exceptions if x.get('code') == item['code']]
        for m in re.finditer(item['pattern'], analysed):
            if any(re.fullmatch(pat, m.group(0)) for pat in allowed_here):
                continue   # type allows this form on this screen (e.g. ISTP chat 「ㅇㅋ」, F40)
            out.append(_issue(item['code'], item.get('severity', 'fail'), evidence=m.group(0)))
            break
    style = prof.get('style') or {}
    for pat in style.get('written') or ():
        m = re.search(pat, analysed)
        if m:
            out.append(_issue('STYLE_WRITTEN', 'warn', evidence=m.group(0)))
            break
    if style.get('latinWarn', True):
        m = LATIN_RE.search(analysed)
        if m:
            out.append(_issue('STYLE_LATIN', 'warn', evidence=m.group(0)))

    # player choice end mark (player.md 3.1)
    if channel == 'choice' and not action:
        stripped = analysed.rstrip()
        if not stripped.endswith(('?', '.', '…')):
            out.append(_issue('CHOICE_END_MARK', 'warn', evidence=stripped[-3:], expected=['?', '.']))

    # 3.6 emotion-shift aside
    if line_kind == 'aside' and ctx.get('asideKind') == 'emotionShift':
        if info['otherNames']:
            out.append(_issue('SHIFT_NAMES_OTHER', 'fail', evidence=analysed))
        m = SCORE_TALK_RE.search(analysed)
        if m:
            out.append(_issue('SHIFT_SCORE_TALK', 'fail', evidence=m.group(0)))
        if emotion in DOWN_EMOTIONS:
            if metrics['exclaim']:
                out.append(_issue('PUNCT_EXCL_OVER', 'fail', evidence=analysed, expected=['<= 0'], found=metrics['exclaim']))
            if play:
                out.append(_issue('HON_PLAY_FORBIDDEN_EMOTION', 'fail', evidence=analysed, found=emotion))
        paired = ctx.get('pairedText')
        if paired:
            lim = ((length.get('lineChars') or {}).get('warn') or 72) + 30
            if len(analysed) + 1 + len(paired) > lim:
                out.append(_issue('SHIFT_PAIR_TOO_LONG', 'warn', expected=[f'<= {lim}'], found=len(analysed) + 1 + len(paired)))
        if emotion in DOWN_EMOTIONS and ctx.get('pairedEmotion') in ('flutter', 'moved'):
            out.append(_issue('SHIFT_PAIR_TONE', 'warn', found=ctx.get('pairedEmotion')))
    return out


# ------------------------------------------------------------------ public API

def _ctx_issues(profile, ctx):
    out = []
    kind = profile.get('kind', 'heroine')
    if kind == 'heroine' and ctx.get('roleMBTI') and ctx.get('roleMBTI') != profile.get('mbti'):
        out.append(_issue('CTX_PROFILE_MISMATCH', 'fail', expected=[profile.get('mbti')], found=ctx.get('roleMBTI')))
    emo = ctx.get('emotion')
    if emo is not None and emo not in EMOTIONS:
        out.append(_issue('EMOTION_UNKNOWN', 'warn', found=emo))
    stages = ctx.get('affectionStage')
    if kind == 'heroine' and (not isinstance(stages, list) or not stages or any(s not in STAGES for s in stages)):
        out.append(_issue('CTX_STAGE_INVALID', 'fail', expected=list(STAGES), found=stages))
    elif ctx.get('stageBeat') and len(stages) != 1:
        out.append(_issue('CTX_STAGE_BEAT', 'fail', found=stages))
    if ctx.get('lineKind') == 'aside' and ctx.get('asideKind') == 'emotionShift':
        if SHIFT_OF.get(emo) is None or ctx.get('shift') != SHIFT_OF.get(emo):
            out.append(_issue('CTX_SHIFT_MISMATCH', 'fail', expected=[SHIFT_OF.get(emo)], found=ctx.get('shift')))
    return out


def _stages_of(profile, ctx):
    stages = ctx.get('affectionStage')
    if isinstance(stages, list) and stages and all(s in STAGES for s in stages):
        return sorted(set(stages))
    return [None] if profile.get('kind') == 'player' else []


def check_line(text, profile, ctx, *, cast_catalog=None, off_codes=None):
    """One line (README §4.1). Never raises for content problems; returns result JSON (README §6.3).

    off_codes (or ctx `voiceOff`): codes the writer switched off on this line. Matching issues are
    returned with severity `author_exception` and do not count toward the verdict.
    """
    ctx = dict(ctx or {})
    off = off_codes_of(ctx, off_codes)
    base = {
        'schema': RESULT_SCHEMA, 'lineID': ctx.get('lineID'), 'speakerID': ctx.get('speakerID'),
        'roleMBTI': ctx.get('roleMBTI'), 'profileID': profile.get('profileID'),
        'profileVersion': profile.get('version'), 'profileSHA256': profile.get('_sha256'),
        'checkerVersion': CHECKER_VERSION,
        'ctx': {k: ctx.get(k) for k in ('addressee', 'channel', 'register', 'emotion', 'affectionStage',
                                         'speechTier', 'month', 'relation', 'lineKind', 'beforeFirstMeeting')},
    }
    if not isinstance(text, str) or not text.strip():
        issues = [_issue('TEXT_EMPTY', 'fail')]
        return {**base, 'verdict': 'fail', 'verdictByStage': {}, 'issues': issues, 'sentences': [], 'metrics': {}}
    if unicodedata.normalize('NFC', text) != text:
        issues = [_issue('TEXT_NOT_NFC', 'fail')]
        return {**base, 'verdict': 'fail', 'verdictByStage': {}, 'issues': issues, 'sentences': [], 'metrics': {}}
    common = _ctx_issues(profile, ctx)
    analysed, tok_issues, info = resolve_tokens(text, profile, cast_catalog)
    common += tok_issues
    mark_author_exceptions(common, off)
    sentences, metrics = analyse(analysed, profile)
    by_stage = {}
    merged = {}
    for stage in _stages_of(profile, ctx):
        prof = profile
        if stage is not None:
            prof = apply_overlay(prof, (profile.get('stages') or {}).get(str(stage)))
        if ctx.get('emotion'):
            prof = apply_overlay(prof, (profile.get('emotions') or {}).get(ctx['emotion']))
        tier = ctx.get('speechTier')
        stage_issues = []
        if tier is None and profile.get('kind', 'heroine') == 'heroine' and (ctx.get('addressee') or 'player') == 'player':
            tier = tier_for(profile, ctx.get('relation'), stage, ctx.get('month'), class_scene=bool(ctx.get('classScene')),
                           before_meeting=bool(ctx.get('beforeFirstMeeting')))
            if tier is None:
                stage_issues.append(_issue('CTX_TIER_INVALID', 'fail', stage=stage,
                                           found={'month': ctx.get('month'), 'relation': ctx.get('relation')}))
        stage_issues += _stage_issues(prof, ctx, tier, sentences, metrics, analysed, info, stage)
        mark_author_exceptions(stage_issues, off)
        by_stage['-' if stage is None else str(stage)] = _verdict(common + stage_issues)
        for i in stage_issues:
            key = (i['code'], i['severity'], i['sentenceIndex'], str(i['evidence']), str(i['found']))
            if key in merged:
                merged[key]['stages'].append(stage)
            else:
                i['stage'] = stage
                i['stages'] = [stage]
                merged[key] = i
    issues = common + list(merged.values())
    verdict = _worst([_verdict(common)] + list(by_stage.values()))
    return {**base, 'verdict': verdict, 'verdictByStage': by_stage, 'issues': issues,
            'sentences': sentences, 'metrics': metrics}


def _content_words(text):
    words = ko.mask_quotes(text).split()[:-1]
    out = []
    for w in words:
        w = w.strip('.,!?…~「」『』()')
        for p in sorted(ko.VARIABLE_LITERALS + ('도', '만', '의', '에', '에서', '한테', '에게', '까지', '부터'), key=len, reverse=True):
            if w.endswith(p) and len(w) > len(p):
                w = w[:-len(p)]
                break
        if w:
            out.append(w)
    return out


def check_variants(variants, profile, ctx, *, cast_catalog=None, off_codes=None):
    """Speech-tier variant set (README §3.8). variants = {"polite": text, "casual": text}.

    off_codes (or ctx `voiceOff`): per-line author exceptions, as in check_line.
    """
    ctx = dict(ctx or {})
    off = off_codes_of(ctx, off_codes)
    if off:
        ctx['voiceOff'] = sorted(off)
    issues = []
    stages = ctx.get('affectionStage') if isinstance(ctx.get('affectionStage'), list) else []
    tier_of = {}
    for s in stages:
        tier_of[s] = tier_for(profile, ctx.get('relation'), s, ctx.get('month'), class_scene=bool(ctx.get('classScene')),
                              before_meeting=bool(ctx.get('beforeFirstMeeting')))
    reachable = [t for t in TIERS if t in tier_of.values()]
    tiers_result = {}
    for tier, text in variants.items():
        if tier not in TIERS:
            issues.append(_issue('VARIANT_EXTRA', 'warn', found=tier))
            continue
        own = [s for s, t in tier_of.items() if t == tier]
        if not own:
            if None not in tier_of.values():
                issues.append(_issue('VARIANT_EXTRA', 'warn', found=tier, expected=reachable))
            own = stages
        res = check_line(text, profile, {**ctx, 'speechTier': tier, 'affectionStage': own}, cast_catalog=cast_catalog)
        for s in res['sentences']:
            bad = (tier == 'polite' and s['level'] == 'banmal') or (tier == 'casual' and s['level'] in ('haeyo', 'hapsho'))
            if bad:
                res['issues'].append(_issue('VARIANT_TIER_LEVEL', 'fail', sentence=s['index'], evidence=s['text'],
                                            expected=['haeyo' if tier == 'polite' else 'banmal'], found=s['level']))
        mark_author_exceptions(res['issues'], off)
        res['verdict'] = _worst([res['verdict'], _verdict(res['issues'])])
        tiers_result[tier] = res
    for t in reachable:
        if t not in variants:
            stages_missing = sorted(s for s, x in tier_of.items() if x == t)
            issues.append(_issue('VARIANT_MISSING', 'fail', expected=[t], found=sorted(variants), stage=stages_missing[0]
                                 if stages_missing else None))
            issues[-1]['stages'] = stages_missing
    if 'polite' in variants and 'casual' in variants:
        a, b = variants['polite'], variants['casual']
        if a == b:
            issues.append(_issue('VARIANT_IDENTICAL', 'warn', evidence=a))
        else:
            wa, wb = _content_words(a), _content_words(b)
            if wa or wb:
                overlap = len(set(wa) & set(wb)) / max(len(set(wa)), len(set(wb)), 1)
                if overlap < 0.5:
                    issues.append(_issue('VARIANT_CONTENT_DRIFT', 'fail', found=round(overlap, 2), expected=['>= 0.7']))
                elif overlap < 0.7:
                    issues.append(_issue('VARIANT_CONTENT_DRIFT', 'warn', found=round(overlap, 2), expected=['>= 0.7']))
    mark_author_exceptions(issues, off)
    verdict = _worst([_verdict(issues)] + [r['verdict'] for r in tiers_result.values()])
    return {'schema': VARIANTS_SCHEMA, 'lineID': ctx.get('lineID'), 'profileID': profile.get('profileID'),
            'profileSHA256': profile.get('_sha256'), 'checkerVersion': CHECKER_VERSION,
            'reachableTiers': reachable, 'verdict': verdict, 'issues': issues, 'tiers': tiers_result}


def check_batch(results, profile):
    """Batch distribution checks (README §4.4). Warnings only; line results are not changed."""
    sentences = [s for r in results for s in r.get('sentences', []) if s['level'] != 'neutral']
    endings = profile.get('endings') or {}
    ref = endings.get('reference') or {}
    issues = []
    share = {}
    lines = [r for r in results if r.get('metrics')]
    if sentences:
        c = Counter(s['endingID'] for s in sentences)
        share = {k: round(v / len(sentences), 3) for k, v in sorted(c.items())}
    if len(sentences) >= endings.get('minBatchSentences', 30):
        factor = endings.get('driftFactor', 2.0)
        for eid, v in share.items():
            if v > ref.get(eid, 0) * factor + 0.10:
                issues.append(_issue('BATCH_END_DRIFT', 'warn', evidence=eid, expected=[ref.get(eid, 0)], found=v))
        rare = sum(v for eid, v in share.items() if ref.get(eid, 0) < 0.01)
        if rare > 0.10:
            issues.append(_issue('BATCH_END_RARE', 'warn', found=round(rare, 3),
                                 evidence=','.join(e for e in share if ref.get(e, 0) < 0.01)))
        firsts = Counter(r['sentences'][0]['text'].split()[0] for r in lines if r.get('sentences'))
        if firsts and lines:
            word, n = firsts.most_common(1)[0]
            if n / len(lines) > 0.30:
                issues.append(_issue('BATCH_REPEAT_OPENING', 'warn', evidence=word, found=round(n / len(lines), 3)))
    if lines:
        excl = sum(1 for r in lines if r['metrics'].get('exclaim'))
        cap = ((profile.get('punctuation') or {}).get('exclaim') or {}).get('batchLineShareMax')
        if cap is not None and excl / len(lines) > cap:
            issues.append(_issue('BATCH_EXCL_RATE', 'warn', expected=[cap], found=round(excl / len(lines), 3)))
        play = sum(1 for r in lines if any(i['code'] == 'HON_PLAY_UNTAGGED' and i['severity'] != AUTHOR_EXCEPTION
                                           for i in r.get('issues', [])))
        pcap = ((profile.get('speechLevel') or {}).get('playRegister') or {})
        pcap = pcap.get('batchShareMax') if isinstance(pcap, dict) else None
        if pcap is not None and play / len(lines) > pcap:
            issues.append(_issue('BATCH_PLAY_RATE', 'warn', expected=[pcap], found=round(play / len(lines), 3)))
    return {'schema': BATCH_SCHEMA, 'profileID': profile.get('profileID'), 'profileSHA256': profile.get('_sha256'),
            'checkerVersion': CHECKER_VERSION, 'lineCount': len(lines), 'sentenceCount': len(sentences),
            'verdict': _verdict(issues), 'issues': issues, 'endingShare': share}


def choice_skew(option_texts):
    """player.md 3.1 CHOICE_LENGTH_SKEW over one choice's options."""
    lens = [len(t) for t in option_texts if t]
    if len(lens) >= 2 and min(lens) and max(lens) > 2 * min(lens):
        return _issue('CHOICE_LENGTH_SKEW', 'warn', expected=[f'<= {2 * min(lens)}'], found=max(lens))
    return None
