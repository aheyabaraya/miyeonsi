"""Line context v10: one heroine x one whole event (generation-frame PR 4; F134-F136, F150, F151, F154, F155, F157, F159).

docs/design/generation-frame/README.md 5.3, 5.4, 6, 9. One call writes everything one heroine says in one event: her
relationRead (one line: how she stands toward the player in this event), her body turns (beat_line), her entry line
(entry_line), her reactions with their variants (stage, given) and her conclusions (only when empty). The model reads
two inputs, situation and personality, as the seven blocks of line_context.v1, outermost (shared) first:

  1 contract      the role-play frame, the reaction forms (contract data), the word-choice rule of the model-context
                  pack (wordChoice, Founder 2026-12-01), the output format (template text)
  2 personality   the persona digest (type-document sections) and the voice profile
  3 relation      the F134 table (five rows, the same for everyone) + her relation kind, the month and her stage range
                  in this event: data only, no sentence (F151)
  4 event card    the approved event card, her carryIn first
  5 option cards  per decision beat: leadIn, the player's act, fit, and her part only: what it asks, why, and the
                  rule facts ruleDelta, emotion and reachableEmotions (option_card.v2, F173; the score gives the
                  direction, since an option often lights no emotion)
  6 script        the event in play order: narration, the earlier heroines' lines already written (their checked
                  drafts of this run, else the manuscript), turns not written yet as the plan's gist; her own
                  manuscript lines are left out (shown as the plan's gist)
  7 request       the cells to write, each with its rule score, the score actually given, the relationship name and
                  the speech tiers

contextHash = blocks 1-5 + the prompt ID (what review and reading must match, PR 5); scriptHash = block 6 (in the input
hash, so a changed script makes a new call, but a gate only flags it). Within an event the heroines run in order:
@main, @a, @b, then the other present heroines by binding order; each later heroine's script holds the earlier ones'
drafts. Cells are only the empty ones (F147): no manuscript or promoted line for that heroine in that cell; `all_cells`
(comparison only, on a copy of the queue) also asks for the filled ones. A first-meeting event uses 「처음 보는 사이」 for
every beat and has no stage variants (F151). Options whose card fit is not ok are held (not asked).

A/B (README 6, F154): `unit='beat'` asks per heroine x beat with the same blocks 1-5; `stage='split'` asks each extra
stage of a stage beat in its own call. Nothing here approves or promotes; the candidates go to the queue as pending.
"""
import concurrent.futures, json, pathlib, re, time
from .hashing import AgentqError, FormatError, canonical, input_hash, sha256_bytes, sha256_text, utc_now
from . import cardgen, cards, contracts, output, packet as packetmod, runner, scriptgen, store, variants
from .cards import contract

PROMPT_ID = 'heroine_reaction.v11'          # v10 + the word-choice rule in block 1 (Founder 2026-12-01)
LEGACY_PROMPT_IDS = ('heroine_reaction.v10',)   # earlier line-context prompts: their lines still go to the gates' context
CONTEXT_ID = 'line_context.v1'
OUTPUT_SCHEMA = 5
PACKET_SCHEMA = 10
# Reaction forms v1 (README 5.3): contract data the generation, the review and the reading read by the same IDs.
REACTION_FORMS = [
    {'id': 'silence', 'ko': '「……」', 'source': 'Founder 2026-11-30'},
    {'id': 'mixed_refusal', 'ko': '마음이 섞인 거절', 'source': 'Founder 2026-11-30'},
    {'id': 'alternative', 'ko': '대안 제시', 'source': 'Founder 2026-11-30'},
    {'id': 'comparison', 'ko': '비교', 'source': 'Founder 2026-11-30'},
    {'id': 'hesitation', 'ko': '주저', 'source': 'manuscript_gate.v3 -5 tone'},
    {'id': 'withdrawal', 'ko': '물러남', 'source': 'manuscript_gate.v3 -5 tone'},
    {'id': 'small_rebuttal', 'ko': '작은 반박', 'source': 'manuscript_gate.v3 -5 tone'},
    {'id': 'changed_plan', 'ko': '바뀐 계획', 'source': 'manuscript_gate.v3 -5 tone'},
]
FORM_IDS = {f['id'] for f in REACTION_FORMS}
UNIT_ORDER = ('entry_line', 'beat_line', 'reaction', 'conclusion')
CONCLUSIONS = ('good', 'same', 'bad')
RELATION_READ_MAX = 160
# block 5, her part of an option card (option_card.v2): what the model wrote and the rule facts it explains
HER_KEYS = ('asks', 'ruleDelta', 'emotion', 'reachableEmotions', 'why')
TYPE_RE = re.compile(r'(?<![A-Za-z])[EI][SN][TF][JP](?![A-Za-z])')
SCORE_RE = re.compile(r'[0-9]|점수|호감도')
SLOT_TOKEN = re.compile(r'\{slot:(@[a-z]+)[^}]*\}')


class LineHold(AgentqError):
    """The event cannot be written yet (cards not approved)."""


# ------------------------------------------------------------------------------------------------ the event frame

def _rows(conn, sql, *args):
    return [dict(r) for r in conn.execute(sql, args)]


def event_frame(ctx, game_event):
    """Everything event-wide the calls read: approved cards, the scene and manuscript context, the order of the heroines,
    the manuscript lines in the content DB, the beat packets (speech tiers, rule tags) per heroine."""
    conn = store.open_agent_db(ctx.agent_db)
    try:
        gate = cards.gate(conn, game_event)
        if not gate['ready']:
            raise LineHold('L001', 'cards not approved yet: ' + '; '.join(gate['missing']))
        event_card = cards.card_of(conn.execute('SELECT * FROM card_candidate WHERE card_id=?',
                                                (gate['eventCard']['cardID'],)).fetchone())
        option_cards = {b: cards.card_of(conn.execute('SELECT * FROM card_candidate WHERE card_id=?',
                                                      (v['cardID'],)).fetchone())
                        for b, v in gate['optionCards'].items()}
        old = sorted(b for b, oc in option_cards.items() if oc['contract'] != contract.OPTION_CARD)
        if old:      # F173: the line context reads the emotion facts of option_card.v2
            raise LineHold('L002', f'option cards are not {contract.OPTION_CARD} (redraft with `card gen`): '
                                   + ', '.join(old))
    finally:
        conn.close()
    ec = cardgen.event_context(ctx, game_event)
    content = packetmod.open_content(ctx.content_db)
    try:
        lines = _rows(content, 'SELECT * FROM event_line WHERE event_id=? ORDER BY beat_id, section, option_id, seq',
                      game_event)
        split = {r['beat_id'] for r in content.execute('SELECT beat_id FROM template_beat WHERE event_id=? AND '
                                                       'stage_split=1', (game_event,))}
        binding = [r['cast_id'] for r in content.execute(
            "SELECT cast_id FROM event_cast_binding WHERE event_id=? AND role='active' ORDER BY seq", (game_event,))]
        speakers = {r['speaker_id']: r['name'] for r in content.execute('SELECT speaker_id, name FROM speaker')}
        allowed = contracts.load_emotion_allowed(content)
    finally:
        content.close()
    slot_rank = {cid: contract.SLOT_SPEAKERS.index(s) for cid, s in ec['slotOf'].items() if s in contract.SLOT_SPEAKERS}
    present = sorted(ec['det']['carryIn'], key=lambda c: (slot_rank.get(c, 9),
                                                          binding.index(c) if c in binding else 99, c))
    return {'gameEvent': game_event, 'ec': ec, 'gate': gate,
            'ranges': contracts.eventsys_module('ranges').calculate()['rows'], 'eventCard': event_card, 'optionCards': option_cards,
            'lines': lines, 'stageSplit': split, 'order': present, 'speakers': speakers, 'allowed': allowed,
            'firstMeeting': {cid: cards._before_meeting(cid, game_event) for cid in present}}


def _speaker(frame, cid):
    return frame['ec']['castRows'][cid]['speaker_id']


def _name(frame, cid):
    return frame['speakers'].get(_speaker(frame, cid), cid)


def beat_packet(ctx, frame, beat_id, cid):
    """The scene packet v3 of one decision beat for her (speech tiers in base-tier order, rule tags, relation block)."""
    content = packetmod.open_content(ctx.content_db)
    try:
        rng = packetmod.stage_range_row(ctx, frame['gameEvent'], beat_id, cid)
        pk, _speaker = packetmod.build_packet_object(content, frame['gameEvent'], beat_id, cid, stage_range=rng)
        return pk
    finally:
        content.close()


def _tiers_for_beat(ctx, frame, beat_id, cid):
    """Speech tiers for a body or entry turn: the calculator row's tiers, base tier first (relation source)."""
    rng = packetmod.stage_range_row(ctx, frame['gameEvent'], beat_id, cid) or {}
    rel = cards._before_meeting(cid, frame['gameEvent'])
    spec = packetmod.relation_spec(cid, rng.get('event_month') or frame['ec']['event']['monthKey'], frame['gameEvent'])
    tiers = packetmod.relation_source().order_tiers(list(rng.get('speech_tiers') or ['polite', 'casual']),
                                                    spec['baseTier'])
    return ['polite'] if rel else tiers


def _stage_tiers(ctx, frame, cid, pk, stage, tiers):
    """The speech tier she uses toward the player at one stage of a stage beat, decided as the voice checker decides
    it (profile tier rules, relation, month, first meeting). A stage cell asks only for that tier; the range-wide
    tiers stay when the profile leaves the stage open."""
    profiles = frame.setdefault('voiceProfiles', {})
    if cid not in profiles:
        voice = contracts.tools_module('voice')
        asset = packetmod.load_cast_assets(ctx, cid)['voice']
        profiles[cid] = voice.from_dict(json.loads(asset['text']), profiles_dir=voice.PROFILES_DIR, where=asset['id'])
    rel = (pk.get('sceneContext') or {}).get('relation') or {}
    tier = contracts.tools_module('voice').tier_for(profiles[cid], pk.get('relation'), stage, pk.get('month'),
                                                     before_meeting=bool(rel.get('beforeFirstMeeting')))
    return [tier] if tier in tiers else list(tiers)


# ------------------------------------------------------------------------------------------------ the cells

def _stage_names():
    from db.tools.voice import relations
    return {r['stage']: r['relationKo'] for r in relations.relation_stages()}


def requested_cells(ctx, frame, cid, all_cells=False):
    """(cells, skipped): the cells this heroine's call writes, and why the others are not asked.

    A cell: {'unitKind', 'beatID', 'slot', 'variantKey', 'tiers', ...}. Filled = her manuscript (or promoted) line exists
    for the cell; asked only with all_cells (comparison)."""
    ec = frame['ec']
    me = _speaker(frame, cid)
    slot = ec['slotOf'].get(cid)
    plan = frame['eventCard']['speechPlan']
    sources = (frame['eventCard'].get('provenance') or {}).get('turnSources', {})
    names = _stage_names()
    first = frame['firstMeeting'][cid]
    cells, skipped = [], []
    # body turns: her plan turns; the first one in the entry beat is her entry line
    entry_done = False
    for t in plan:
        if t['speaker'] != slot:
            continue
        filled = sources.get(t['turnID'], 'manuscript') == 'manuscript'
        entry = t['beatID'].endswith('.entry') and not entry_done
        entry_done = entry_done or entry
        cell = {'unitKind': 'entry_line' if entry else 'beat_line', 'beatID': t['beatID'],
                'slot': 'entry' if entry else t['turnID'], 'turnID': t['turnID'], 'variantKey': '', 'gist': t['gist'],
                'tiers': _tiers_for_beat(ctx, frame, t['beatID'], cid), 'filled': filled}
        if filled and not all_cells:
            skipped.append({**_key(cell), 'why': 'manuscript line'})
            continue
        cells.append(cell)
    # reactions with their variant keys
    responded = {(r['option_id'], r['speaker_id']) for r in frame['lines'] if r['section'] == 'response'}
    for beat_id, oc in sorted(frame['optionCards'].items(), key=lambda kv: _beat_order(frame, kv[0])):
        if not any(cid in o['heroines'] for o in oc['options']):
            continue
        pk = beat_packet(ctx, frame, beat_id, cid)
        rng = packetmod.stage_range_row(ctx, frame['gameEvent'], beat_id, cid) or {}
        stages = [0] if first else list(rng.get('stages') or [])
        stage_beat = beat_id in frame['stageSplit'] and not first
        tags = {o['optionID']: o.get('ruleTag') for o in pk['options']}
        for o in oc['options']:
            part = o['heroines'].get(cid)
            if part is None:
                continue
            base = part['ruleDelta']
            base_cell = {'unitKind': 'reaction', 'beatID': beat_id, 'slot': o['optionID']}
            if o['fit'] != 'ok':
                skipped.append({**base_cell, 'variantKey': '', 'why': f'option card fit {o["fit"]}: held'})
                continue
            if type(base) is not int:
                skipped.append({**base_cell, 'variantKey': '', 'why': 'no single rule score (memory option)'})
                continue
            filled = (o['optionID'], me) in responded
            shifted = [g for g in part['reachableGiven'] if g != base]
            stage_keys = [None] + (stages[1:] if stage_beat else [])
            for st in stage_keys:
                rel = [names[0]] if first else ([names[st]] if st is not None else
                                                ([names[stages[0]]] if stage_beat else
                                                 [names[s] for s in stages]))
                tiers = list(pk['speechTiers'])
                if stage_beat:      # one stage's line: only the tier she uses at that stage (the default = lowest)
                    tiers = _stage_tiers(ctx, frame, cid, pk, st if st is not None else stages[0], tiers)
                for given in [None] + shifted:
                    key = variants.key(stage=st, given=given)
                    tag = tags.get(o['optionID'])
                    if given is not None and tag is not None and given not in frame['allowed'].get(tag, ()):
                        tag = None            # the base score's tag does not fit the score this variant gives
                    cell = dict(base_cell, variantKey=key, ruleDelta=base, given=base if given is None else given,
                                relation=rel, tiers=tiers, ruleTag=tag,
                                optionText=frame['ec']['options'][o['optionID']]['text'], playerAct=o['playerAct'],
                                filled=filled and key == '')
                    if given is not None:
                        cell['cause'] = _causes(frame, beat_id, o['optionID'], cid, given)
                    if cell['filled'] and not all_cells:
                        skipped.append({**_key(cell), 'why': 'manuscript line'})
                        continue
                    cells.append(cell)
    # conclusions (나인기's line about her): only when the manuscript has none
    concl = {}
    for s in ec['manuscript']['scenes']:
        concl.update(s.get('conclusions') or {})
    end = next((b['beatID'] for b in frame['eventCard']['beats'] if b['kind'] == 'ending'), None)
    for value in CONCLUSIONS:
        if (concl.get(cid) or {}).get(value):
            skipped.append({'unitKind': 'conclusion', 'beatID': end, 'slot': value, 'variantKey': '',
                            'why': 'manuscript line'})
            continue
        cells.append({'unitKind': 'conclusion', 'beatID': end, 'slot': value, 'variantKey': '', 'tiers': ['casual'],
                      'filled': False})
    return cells, skipped


def _beat_order(frame, beat_id):
    order = [b['beatID'] for b in frame['eventCard']['beats']]
    return order.index(beat_id) if beat_id in order else 99


def _reach(frame, cid):
    """What the calculator says can be active for her at each beat (eventsys reach), once per heroine."""
    cache = frame.setdefault('reach', {})
    if cid not in cache:
        reach, model = contracts.eventsys_module('reach'), contracts.eventsys_module('model')
        event = frame['ec']['event']
        entry = next((r for r in frame['ranges'] if r['event_id'] == event['eventID'] and r['game_cast_id'] == cid
                      and r['scene_kind'] == 'entry'), None)
        starts = (entry['min_affection'], entry['max_affection']) if entry else (50,)
        cache[cid] = reach.event_reach(event, frame['ec']['slotOf'][cid], model.cast_data(event)['mbti'][cid], starts)
    return cache[cid]


def _causes(frame, beat_id, option_id, cid, given):
    """The active emotions she can carry into this beat that make this option give `given` (Korean names, README 7.2)."""
    rules = contracts.eventsys_module('rules')
    event = frame['ec']['event']
    beat = next(b for b in event['beats'] if f'{frame["gameEvent"]}.{b["beatID"].split(".")[1]}' == beat_id)
    option = next(o for o in beat['options'] if o.get('key') == option_id.rsplit('.', 1)[-1])
    slot = frame['ec']['slotOf'][cid]
    scored = '@focus' if beat.get('slots') == ['@focus'] else slot
    mbti = frame['ec']['casts']['mbti'][cid]
    out = []
    for emotion in sorted(e for e in _reach(frame, cid)['beats'].get(beat['beatID'], {}).get('entryEmotions', ()) if e):
        state = {'affection': 50, 'emotion': emotion, 'memories': [], 'driftSlot': slot}
        if rules.score(option, beat, scored, mbti, state)['given'] == given:
            out.append(cardgen.EMOTION_KO.get(emotion, emotion))
    return out


def _key(cell):
    return {k: cell[k] for k in ('unitKind', 'beatID', 'slot', 'variantKey')}


def cell_id(cell):
    return (cell['unitKind'], cell['beatID'], cell['slot'], cell['variantKey'])


# ------------------------------------------------------------------------------------------------ blocks

def block_relation(frame, cid):
    """Block 3: the F134 table and her relation kind, month and stage range in this event. Data only (F151)."""
    from db.tools.voice import relations
    month = frame['ec']['event']['monthKey']
    spec = relations.spec(cid, month, frame['firstMeeting'][cid])
    entry = frame['eventCard']['carryIn']['heroines'][cid]['relationRange']
    hero = next(h for h in frame['eventCard']['heroines'] if h['castID'] == cid)
    return {'table': [{'stage': r['stage'], 'relationKo': r['relationKo']} for r in spec['relationStages']],
            'heroine': {'castID': cid, 'relation': spec['relation'], 'month': month,
                        'stageRange': {'entry': entry['stages'], 'byBeat': hero['relationByBeat']}}}


def block_event_card(frame, cid):
    card = frame['eventCard']
    heroines = card['carryIn']['heroines']
    carry = {'previousEvent': card['carryIn']['previousEvent'], 'summary': card['carryIn']['summary'],
             'heroines': [{'castID': cid, **heroines[cid]}] + [{'castID': c, **v} for c, v in heroines.items() if c != cid]}
    return {'carryIn': carry, 'progression': card['progression'], 'purpose': card['purpose'], 'senses': card['senses'],
            'heroines': card['heroines'], 'speechPlan': card['speechPlan']}


def block_option_cards(frame, cid):
    out = []
    for beat_id, oc in sorted(frame['optionCards'].items(), key=lambda kv: _beat_order(frame, kv[0])):
        if not any(cid in o['heroines'] for o in oc['options']):
            continue
        out.append({'beatID': beat_id, 'leadIn': oc['leadIn'],
                    'options': [{'optionID': o['optionID'], 'text': frame['ec']['options'][o['optionID']]['text'],
                                 'playerAct': o['playerAct'], 'fit': o['fit'], 'fitReason': o['fitReason'],
                                 'her': {k: o['heroines'][cid][k] for k in HER_KEYS}}
                                for o in oc['options'] if cid in o['heroines']]})
    return out


def script_text(ctx, frame, cid, drafts, beats=None):
    """Block 6: the event in play order (the v9 script renderer's labels and scene header, event-wide)."""
    ec = frame['ec']
    me = _name(frame, cid)
    slot_cast = {s: c for c, s in ec['slotOf'].items()}
    scenes = cardgen._scene_by_beat(ec)
    manuscript = {t['turnID']: t for ts in cardgen.manuscript_turns(ec).values() for t in ts}
    order = frame['order']
    mine = order.index(cid)

    def who(speaker):
        if speaker == 'narrator':
            return '지문', None
        c = slot_cast.get(speaker, speaker)
        return _name(frame, c), c

    out = [f'## 대본 · {ec["scenes"].get("title", "")} ({ec["scenes"].get("date", "")}) · 이번 차례: {me}']
    by_beat = {}
    for t in frame['eventCard']['speechPlan']:
        by_beat.setdefault(t['beatID'], []).append(t)
    for b in frame['eventCard']['beats']:
        if b['kind'] == 'ending' or (beats and b['beatID'] not in beats):
            continue
        s = scenes.get(b['beatID'], {})
        loc = s.get('location') or {}
        out += ['', f'### {b["beatID"].split(".")[-1]} · {loc.get("nameKo", "")}'
                + (f' · {loc["spot"]}' if loc.get('spot') else ''),
                f'때: {s.get("clock", "")} · {scriptgen.SEASON_KO.get(s.get("season"), s.get("season"))} · '
                f'{scriptgen.TIME_KO.get(s.get("timeOfDay"), s.get("timeOfDay"))} · '
                f'{scriptgen.WEATHER_KO.get(s.get("weather"), s.get("weather"))}',
                f'분위기: {s.get("moodKo", "")}', f'상황: {s.get("situationKo", "")}']
        for t in by_beat.get(b['beatID'], ()):
            label, c = who(t['speaker'])
            if c == cid:
                out.append(f'({me}의 차례 · 요지: {t["gist"]})')
                continue
            drafted = drafts.get((c, t['turnID'])) if c else None
            if drafted:
                out.append(f'{label}: {drafted}')
            elif t['turnID'] in manuscript:
                out.append(f'{label}: {manuscript[t["turnID"]]["text"]}')
            else:
                out.append(f'({label}의 차례 · 아직 쓰지 않음 · 요지: {t["gist"]})')
        oc = frame['optionCards'].get(b['beatID'])
        if not oc:
            continue
        out.append(f'(선택 질문) {ec["choices"][b["beatID"]]["prompt"]}')
        for n, o in enumerate(oc['options'], 1):
            out += ['', f'#### 갈래 {n} — 플레이어: {ec["options"][o["optionID"]]["text"]} (optionID {o["optionID"]})']
            rows = [r for r in frame['lines'] if r['section'] == 'response' and r['option_id'] == o['optionID']]
            for r in rows:
                if r['speaker_id'] == _speaker(frame, cid):
                    continue                     # her own manuscript line is not shown (README 5.3 block 6)
                other = next((c for c in order if _speaker(frame, c) == r['speaker_id']), None)
                earlier = other is not None and order.index(other) < mine
                text = drafts.get((other, o['optionID'])) if earlier else None
                out.append(f'{scriptgen._label(r["speaker_id"], frame["speakers"])}: {text or r["text"]}')
            for other in order[:mine]:          # an earlier heroine's line for a cell the manuscript left empty
                if (other, o['optionID']) in drafts and not any(r['speaker_id'] == _speaker(frame, other) for r in rows):
                    out.append(f'{_name(frame, other)}: {drafts[(other, o["optionID"])]}')
            out.append(f'({me}의 차례)')
    names = {slot: _name(frame, c) for c, slot in ec['slotOf'].items()}
    return SLOT_TOKEN.sub(lambda m: names.get(m.group(1), m.group(0)), '\n'.join(out))


def request_block(cells):
    out = []
    for c in cells:
        item = {k: c[k] for k in ('unitKind', 'beatID', 'slot', 'variantKey', 'tiers') if k in c}
        if c['unitKind'] in ('beat_line', 'entry_line'):
            item['gist'] = c['gist']
        if c['unitKind'] == 'reaction':
            item.update({'optionText': c['optionText'], 'ruleDelta': c['ruleDelta'], 'given': c['given'],
                         'relation': c['relation'], 'ruleTag': c['ruleTag']})
            if 'cause' in c:
                item['cause'] = c['cause']
        out.append(item)
    return out


def build_blocks(ctx, frame, cid, cells, drafts, assets, beats=None):
    return {
        'contract': {'contextID': CONTEXT_ID, 'reactionForms': REACTION_FORMS, 'outputSchemaVersion': OUTPUT_SCHEMA,
                     'wordChoice': cardgen.word_choice()},
        'personality': {'persona': {'id': assets['persona']['id'], 'version': assets['persona']['version'],
                                    'text': assets['persona']['text']},
                        'voice': {'id': assets['voice']['id'], 'version': assets['voice']['version'],
                                  'text': assets['voice']['text']}},
        'relation': block_relation(frame, cid),
        'eventCard': block_event_card(frame, cid),
        'optionCards': block_option_cards(frame, cid),
        'script': script_text(ctx, frame, cid, drafts, beats),
        'request': {'castID': cid, 'name': _name(frame, cid), 'eventID': frame['gameEvent'],
                    'cells': request_block(cells)},
    }


def context_hash(blocks, prompt_sha, prompt_id=PROMPT_ID):
    """Blocks 1-5 + the prompt (README 5.3): what generation, review and reading must share. `prompt_id`: the
    generation prompt (the aside call, asidegen.py, hashes its blocks the same way under its own prompt)."""
    return sha256_text(canonical({'prompt': {'id': prompt_id, 'sha256': prompt_sha},
                                  **{k: blocks[k] for k in ('contract', 'personality', 'relation', 'eventCard',
                                                             'optionCards')}}))


def script_hash(blocks):
    return sha256_text(blocks['script'])


def render(template, blocks, h):
    dump = lambda v: json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return (template.replace('{{name}}', blocks['request']['name'])
            .replace('{{reactionForms}}', dump(blocks['contract']['reactionForms']))
            .replace('{{wordChoice}}', blocks['contract']['wordChoice']['text'])
            .replace('{{persona}}', blocks['personality']['persona']['text'])
            .replace('{{voice}}', blocks['personality']['voice']['text'])
            .replace('{{relation}}', dump(blocks['relation']))
            .replace('{{eventCard}}', dump(blocks['eventCard']))
            .replace('{{optionCards}}', dump(blocks['optionCards']))
            .replace('{{script}}', blocks['script'])
            .replace('{{request}}', dump(blocks['request']))
            .replace('{{inputHash}}', h))


# ------------------------------------------------------------------------------------------------ reply checks

def check_relation_read(text):
    """relationRead (F151): one non-empty line, no numbers or score words, no personality-type code."""
    if not isinstance(text, str) or not text.strip():
        raise FormatError('L101', 'relationRead must be non-empty text')
    if '\n' in text.strip() or len(text.strip()) > RELATION_READ_MAX:
        raise FormatError('L101', f'relationRead must be one line of at most {RELATION_READ_MAX} characters')
    if TYPE_RE.search(text) or SCORE_RE.search(text):
        raise FormatError('L101', 'relationRead must not name a type, a number or a score')
    return text.strip()


def validate_reply(obj, h, cid, game_event, cells, persona_id, inventory, emotion_ids):
    want_root = {'outputSchemaVersion', 'packetHash', 'castID', 'eventID', 'relationRead', 'beats'}
    if not isinstance(obj, dict) or set(obj) != want_root:
        raise FormatError('F005', 'output shape mismatch: ' + ','.join(sorted(set(obj or {}) ^ want_root)))
    if obj['outputSchemaVersion'] != OUTPUT_SCHEMA:
        raise FormatError('F006', 'unsupported outputSchemaVersion')
    if obj['packetHash'] != h:
        raise FormatError('F007', 'packetHash mismatch')
    if obj['castID'] != cid or obj['eventID'] != game_event:
        raise FormatError('F008', 'castID or eventID mismatch')
    relation_read = check_relation_read(obj['relationRead'])
    want = {cell_id(c): c for c in cells}
    beat_order = list(dict.fromkeys(c['beatID'] for c in cells))
    beats = obj['beats']
    if not isinstance(beats, list) or [b.get('beatID') for b in beats if isinstance(b, dict)] != beat_order:
        raise FormatError('F009', 'beats must be the request beats in order: ' + ','.join(beat_order))
    got = {}
    for b in beats:
        if set(b) != {'beatID', 'cells'} or not isinstance(b['cells'], list):
            raise FormatError('F005', f'{b.get("beatID")}: beat keys')
        for cell in b['cells']:
            if not isinstance(cell, dict):
                raise FormatError('F005', f'{b["beatID"]}: cell must be an object')
            key = (cell.get('unitKind'), b['beatID'], cell.get('slot'), cell.get('variantKey'))
            if key not in want or key in got:
                raise FormatError('F010', f'cell {key} was not asked for or repeats')
            got[key] = cell
    if set(got) != set(want):
        raise FormatError('F010', 'cells missing: ' + ', '.join(map(str, sorted(set(want) - set(got)))))
    out = []
    for key, cell in got.items():
        asked = want[key]
        keys = {'unitKind', 'slot', 'variantKey', 'lines', 'form', 'rationale'}
        if asked['unitKind'] == 'reaction':
            keys |= {'reactionClass', 'affectionDelta', 'emotionTag'}
        if set(cell) != keys:
            raise FormatError('F005', f'{key}: cell keys differ: ' + ','.join(sorted(set(cell) ^ keys)))
        lines = cell['lines']
        if isinstance(lines, list) and len(lines) == len(asked['tiers']):
            lines = cell['lines'] = dict(zip(asked['tiers'], lines))      # one line per tier, in tiers order
        if not isinstance(lines, dict) or list(lines) != asked['tiers'] or \
                not all(isinstance(v, str) and v.strip() for v in lines.values()):
            raise FormatError('F013', f'{key}: lines must hold {asked["tiers"]} in that order')
        if any('{slot:' in v for v in lines.values()):
            raise FormatError('F013', f'{key}: slot tokens are not allowed in lines')
        if cell['form'] is not None and cell['form'] not in FORM_IDS:
            raise FormatError('F020', f'{key}: form {cell["form"]!r} is not a reaction form ID')
        refs = cell['rationale']
        if not isinstance(refs, list) or any(not isinstance(r, str) for r in refs):
            raise FormatError('F014', f'{key}: rationale must be a list of persona refs')
        for ref in refs:
            m = output.RATIONALE_RE.match(ref)
            if not m or m.group(1) != persona_id or m.group(2) not in inventory:
                raise FormatError('F014', f'unknown persona section: {ref}')
        if asked['unitKind'] == 'reaction':
            if cell['affectionDelta'] != asked['given']:
                raise FormatError('F011', f'{key}: affectionDelta must be the score given ({asked["given"]})')
            if cell['reactionClass'] not in output.REACTION_CLASSES:
                raise FormatError('F012', f'{key}: invalid reactionClass')
            tag = cell['emotionTag']
            if tag is not None and tag not in emotion_ids:
                raise FormatError('F016', f'{key}: invalid emotionTag')
        out.append((asked, cell))
    return relation_read, out


# ------------------------------------------------------------------------------------------------ one call

def _run_row(run_id, h, bundle, raw, receipt, status, errors, assets, relation_read=None):
    exe = bundle['execution']
    row = {'run_id': run_id, 'input_hash': h, 'sample_index': 0, 'packet_json': canonical(bundle['blocks']),
           'packet_schema_version': PACKET_SCHEMA, 'prompt_template_id': PROMPT_ID,
           'prompt_template_sha256': bundle['prompt']['sha256'], 'persona_id': assets['persona']['id'],
           'persona_version': assets['persona']['version'], 'persona_sha256': assets['persona']['sha256'],
           'voice_profile_id': assets['voice']['id'], 'voice_profile_version': assets['voice']['version'],
           'voice_profile_sha256': assets['voice']['sha256'], 'host': exe['host'], 'provider': exe['provider'],
           'model': exe['model'], 'effort': exe['effort'], 'exact_model_match': output.exact_model_match_value(receipt),
           'native_session_id': receipt.get('native_session_id') if isinstance(receipt.get('native_session_id'), str) else None,
           'started_at': receipt.get('started_at'), 'ended_at': receipt.get('ended_at'),
           'exit_code': receipt.get('exit_code') if type(receipt.get('exit_code')) is int else None,
           'raw_output_json': raw, 'raw_output_sha256': sha256_text(raw), 'output_schema_version': OUTPUT_SCHEMA,
           'format_status': status, 'format_errors_json': errors, 'ingested_at': utc_now()}
    return row, relation_read


def _insert_run(conn, row, relation_read):
    store.insert_run(conn, row)
    conn.execute('UPDATE agent_run SET relation_read=? WHERE run_id=?', (relation_read, row['run_id']))


def _voice_ctx(ctx, frame, cid, asked, cell, tiers):
    pk = beat_packet(ctx, frame, asked['beatID'], cid) if asked['unitKind'] == 'reaction' else None
    cast_row = {'speaker_id': _speaker(frame, cid), 'role_mbti': frame['ec']['casts']['mbti'][cid]}
    if pk is not None:
        stage = variants.stage(asked['variantKey'])
        line_id = contracts.response_line_id(asked['slot'], cid, stage)
        split = asked['beatID'] in frame['stageSplit'] and not frame['firstMeeting'][cid]
        vctx = contracts.speech_ctx(pk, cast_row, {'emotionTag': cell.get('emotionTag')}, line_id, stage_split=split)
        if split:
            # a stage-beat line is one stage's line: the variant's stage, the default line the lowest reachable one
            reached = sorted(vctx.get('affectionStage') or [])
            vctx['affectionStage'] = [stage if stage is not None else (reached[0] if reached else 0)]
        return vctx
    rng = packetmod.stage_range_row(ctx, frame['gameEvent'], asked['beatID'], cid) or {}
    return {'speakerID': cast_row['speaker_id'], 'roleMBTI': cast_row['role_mbti'], 'addressee': 'player',
            'channel': 'spoken', 'register': 'normal', 'lineKind': 'beat_body',
            'month': rng.get('event_month') or frame['ec']['event']['monthKey'], 'relation': rng.get('relation'),
            'affectionStage': rng.get('stages'), 'emotion': None, 'stageBeat': False, 'voiced': False,
            'lineID': f'{asked["slot"]}.agent.{cid}', 'beforeFirstMeeting': frame['firstMeeting'][cid]}


def insert_cells(ctx, conn, frame, cid, run_id, parsed, assets, hashes=(None, None)):
    voice_fn = contracts.resolve_voice(getattr(ctx, 'voice_fn', None), getattr(ctx, 'voice_stub', False))
    profile = {'id': assets['voice']['id'], 'version': assets['voice']['version'], 'text': assets['voice']['text']}
    content = packetmod.open_content(ctx.content_db)
    try:
        allowed = contracts.load_emotion_allowed(content)
    finally:
        content.close()
    ids = []
    for asked, cell in parsed:
        base = {'run_id': run_id, 'event_id': frame['gameEvent'], 'beat_id': asked['beatID'], 'cast_id': cid,
                'slot_id': asked['slot'], 'variant_key': asked['variantKey'], 'unit_kind': asked['unitKind'],
                'lines_json': canonical(cell['lines']), 'rationale_json': canonical(cell['rationale']),
                'review_status': 'pending', 'other_heroine_json': '[]',
                'context_hash': hashes[0], 'script_hash': hashes[1]}     # what the gates compare with (PR 5)
        if asked['unitKind'] == 'conclusion':
            status, findings, ver = 'pass', {'skipped': '나인기의 결론 줄: 히로인 말투 검사 대상 아님'}, None
        else:
            status, findings, ver = contracts.call_check_variants(voice_fn, cell['lines'], profile,
                                                                  _voice_ctx(ctx, frame, cid, asked, cell, asked['tiers']))
        base.update(voice_status=status, voice_findings_json=canonical(findings), voice_checker_version=ver)
        if asked['unitKind'] == 'reaction':
            tag = cell['emotionTag']
            base.update(option_id=asked['slot'], flow=frame['ec']['options'][asked['slot']]['flow'],
                        reaction_class=cell['reactionClass'], agent_delta=cell['affectionDelta'],
                        rule_delta=asked['given'], rule_trap_id=None,
                        score_status=contracts.score_status(cell['affectionDelta'], asked['given']),
                        emotion_tag=tag, tag_status=contracts.tag_status(tag, asked['given'], allowed))
        store.insert_candidate(conn, base)
        ids.append(conn.execute('SELECT max(candidate_id) FROM candidate').fetchone()[0])
    return ids


def call_heroine(ctx, opts, frame, cid, cells, drafts, beats=None, label_suffix=''):
    """One call for one heroine (and one beat/stage group in an A/B mode). Returns a result dict."""
    assets = packetmod.load_cast_assets(ctx, cid)
    prompt_path = pathlib.Path(ctx.prompt_path).with_name(PROMPT_ID + '.md')
    prompt_bytes = prompt_path.read_bytes()
    blocks = build_blocks(ctx, frame, cid, cells, drafts, assets, beats)
    bundle = {'blocks': blocks, 'prompt': {'templateID': PROMPT_ID, 'sha256': sha256_bytes(prompt_bytes)},
              'outputSchemaVersion': OUTPUT_SCHEMA, 'execution': opts['execution'], 'mode': opts.get('mode')}
    h = input_hash(bundle)
    ch, sh = context_hash(blocks, bundle['prompt']['sha256']), script_hash(blocks)
    label = f'line.{frame["ec"]["row"]["eventID"]}.{cid}{label_suffix}'
    inventory = output.persona_inventory(assets['persona']['text'], str(assets['persona']['path']))
    content = packetmod.open_content(ctx.content_db)
    try:
        emotion_ids = contracts.load_emotion_ids(content)
    finally:
        content.close()
    result = {'castID': cid, 'label': label, 'inputHash': h, 'contextHash': ch, 'scriptHash': sh,
              'cells': len(cells), 'promptChars': len(render(prompt_bytes.decode('utf-8'), blocks, h))}
    if opts.get('dry_run'):
        return dict(result, dry=True)
    conn = store.open_agent_db(ctx.agent_db)
    try:
        # A stored reply of the same input that failed an earlier, stricter check is checked again before a new call.
        if store.cached_ok_run(conn, h, 0) is None:
            for prev in conn.execute("SELECT run_id, raw_output_json FROM agent_run WHERE input_hash=? AND "
                                     "sample_index=0 AND format_status='failed' ORDER BY ingested_at DESC", (h,)).fetchall():
                try:
                    rr, parsed = validate_reply(cardgen.parse_reply(prev['raw_output_json'] or ''), h, cid,
                                                frame['gameEvent'], cells, assets['persona']['id'], inventory, emotion_ids)
                except FormatError:
                    continue
                with store.transaction(conn):
                    conn.execute("UPDATE agent_run SET format_status='ok', format_errors_json='[]', relation_read=? "
                                 'WHERE run_id=?', (rr, prev['run_id']))
                    ids = insert_cells(ctx, conn, frame, cid, prev['run_id'], parsed, assets, (ch, sh))
                print(f'RECHECKED {label} run={prev["run_id"]} (a stored reply passes the current check)')
                return dict(result, runID=prev['run_id'], cached=True, relationRead=rr, candidateIDs=ids,
                            lines={cell_id(a): c['lines'] for a, c in parsed})
        hit = store.cached_ok_run(conn, h, 0)
        if hit is not None:
            row = conn.execute('SELECT raw_output_json, relation_read FROM agent_run WHERE run_id=?',
                               (hit['run_id'],)).fetchone()
            rr, parsed = validate_reply(cardgen.parse_reply(row['raw_output_json']), h, cid, frame['gameEvent'], cells,
                                        assets['persona']['id'], inventory, emotion_ids)
            ids = [r[0] for r in conn.execute('SELECT candidate_id FROM candidate WHERE run_id=? ORDER BY candidate_id',
                                              (hit['run_id'],))]
            print(f'CACHED {label} run={hit["run_id"]}')
            return dict(result, runID=hit['run_id'], cached=True, relationRead=rr, candidateIDs=ids,
                        lines={cell_id(a): c['lines'] for a, c in parsed})
    finally:
        conn.close()
    prompt_text = render(prompt_bytes.decode('utf-8'), blocks, h)
    run_id, receipt = runner.run(prompt_text, h, label, opts['execution'], ctx.repo_root, ctx.runs_dir,
                                 canned=opts.get('canned'), record_dir=opts.get('record'), timeout=opts.get('timeout'),
                                 meta={'kind': PROMPT_ID, 'castID': cid, 'eventID': frame['gameEvent']})
    raw = runner.agent_text(ctx.runs_dir, run_id, receipt.get('provider')) if receipt.get('provider') else ''
    conn = store.open_agent_db(ctx.agent_db)
    try:
        try:
            if not (receipt.get('exit_code') == 0 and receipt.get('status') == 'provider_completed'):
                raise FormatError('F017', f'receipt status {receipt.get("status")} exit {receipt.get("exit_code")}')
            exe = opts['execution']
            if (receipt.get('provider'), receipt.get('model'), receipt.get('effort')) != \
                    (exe['provider'], exe['model'], exe['effort']):
                raise FormatError('F018', 'execution binding mismatch (nothing is substituted)')
            rr, parsed = validate_reply(cardgen.parse_reply(raw), h, cid, frame['gameEvent'], cells,
                                        assets['persona']['id'], inventory, emotion_ids)
        except FormatError as e:
            with store.transaction(conn):
                if not store.run_exists(conn, run_id):
                    _insert_run(conn, *_run_row(run_id, h, bundle, raw, receipt, 'failed',
                                                canonical([{'code': e.code, 'message': e.message}]), assets))
            return dict(result, runID=run_id, cached=False, error=f'{e.code}: {e.message}')
        with store.transaction(conn):
            _insert_run(conn, *_run_row(run_id, h, bundle, raw, receipt, 'ok', '[]', assets, rr))
            ids = insert_cells(ctx, conn, frame, cid, run_id, parsed, assets, (ch, sh))
        return dict(result, runID=run_id, cached=False, relationRead=rr, candidateIDs=ids,
                    lines={cell_id(a): c['lines'] for a, c in parsed})
    finally:
        conn.close()


def reingest(ctx, game_event):
    """Check the stored v10 replies of an event again with the current checks, against the request each one was asked
    (agent_run.packet_json holds the blocks), and replace their candidate rows. Only runs whose candidates are all
    pending and not referenced by a review, reading, decision, graph run or log are touched; no model call. Returns
    [(run_id, candidates before, after)]."""
    frame = event_frame(ctx, game_event)
    conn = store.open_agent_db(ctx.agent_db)
    out = []
    try:
        content = packetmod.open_content(ctx.content_db)
        try:
            emotion_ids = contracts.load_emotion_ids(content)
        finally:
            content.close()
        rows = conn.execute("SELECT * FROM agent_run WHERE prompt_template_id=? AND format_status='ok' AND "
                            "json_extract(packet_json, '$.request.eventID')=? ORDER BY ingested_at",
                            (PROMPT_ID, game_event)).fetchall()
        for run in rows:
            blocks = json.loads(run['packet_json'])
            cid = blocks['request']['castID']
            ids = [r[0] for r in conn.execute('SELECT candidate_id FROM candidate WHERE run_id=?', (run['run_id'],))]
            busy = conn.execute(
                "SELECT 1 FROM candidate c WHERE c.run_id=? AND (c.review_status<>'pending' OR EXISTS (SELECT 1 FROM "
                "review_log l WHERE l.candidate_id=c.candidate_id) OR EXISTS (SELECT 1 FROM graph_candidate g WHERE "
                "g.candidate_id=c.candidate_id))", (run['run_id'],)).fetchone()
            for table in ('gate_review', 'gate_reading', 'gate_decision'):
                if conn.execute(f"SELECT 1 FROM sqlite_master WHERE name='{table}'").fetchone() and ids and \
                        conn.execute(f'SELECT 1 FROM {table} WHERE candidate_id IN ({",".join("?" * len(ids))})',
                                     ids).fetchone():
                    busy = True
            if busy:
                print(f'REINGEST_SKIP {run["run_id"]}: its candidates were reviewed or decided')
                continue
            assets = packetmod.load_cast_assets(ctx, cid)
            inventory = output.persona_inventory(assets['persona']['text'], str(assets['persona']['path']))
            cells = blocks['request']['cells']
            rr, parsed = validate_reply(cardgen.parse_reply(run['raw_output_json']), run['input_hash'], cid, game_event,
                                        cells, run['persona_id'], inventory, emotion_ids)
            with store.transaction(conn):
                conn.execute('DELETE FROM candidate WHERE run_id=?', (run['run_id'],))
                new = insert_cells(ctx, conn, frame, cid, run['run_id'], parsed, assets,
                                   (context_hash(blocks, run['prompt_template_sha256']), script_hash(blocks)))
            out.append((run['run_id'], len(ids), len(new)))
            print(f'REINGESTED {run["run_id"]} {cid} candidates {len(ids)} -> {len(new)}')
    finally:
        conn.close()
    return out


# ------------------------------------------------------------------------------------------------ one event

def _groups(cells, unit, stage):
    """The calls of one heroine as [(beats or None, cells, stage or None)]: one call (unit 'event'), one per beat (unit
    'beat'); with stage 'split' every extra stage of a stage beat gets its own call (F154 A/B)."""
    if unit == 'beat':
        by_beat = {}
        for c in cells:
            by_beat.setdefault(c['beatID'], []).append(c)
        groups = [([b], cs) for b, cs in by_beat.items()]
    else:
        groups = [(None, list(cells))]
    out = []
    for beats, cs in groups:
        if stage != 'split':
            out.append((beats, cs, None))
            continue
        main = [c for c in cs if variants.stage(c['variantKey']) is None]
        by_stage = {}
        for c in cs:
            st = variants.stage(c['variantKey'])
            if st is not None:
                by_stage.setdefault(st, []).append(c)
        if main:
            out.append((beats, main, None))
        for st, group in sorted(by_stage.items()):
            out.append((beats, group, st))      # the same script as the main call: only the cells differ
    return out


def _latest_text(lines, tiers=None):
    return next(iter(lines.values())) if lines else None


def run_event(ctx, opts, game_event):
    """Every present heroine of one event, in order. Returns the event report."""
    t0, mark = time.monotonic(), len(runner.CALLS)
    frame = event_frame(ctx, game_event)
    heroines = [c for c in frame['order'] if not opts.get('heroines') or c in opts['heroines']]
    drafts, results, skipped = {}, [], {}
    for cid in heroines:
        cells, skip = requested_cells(ctx, frame, cid, all_cells=opts.get('all_cells', False) or bool(opts.get('options')))
        if opts.get('options'):    # F175 redo: only the reaction cells of the corrected options, written or not
            cells = [c for c in cells if c['unitKind'] == 'reaction' and c['slot'] in opts['options']]
        if opts.get('beats'):
            cells = [c for c in cells if c['beatID'].split('.')[-1] in opts['beats']]
        skipped[cid] = skip
        if not cells:
            results.append({'castID': cid, 'cells': 0, 'note': 'no empty cell'})
            continue
        jobs = []
        for beats, group, st in _groups(cells, opts.get('unit', 'event'), opts.get('stage', 'same')):
            suffix = (f'.{beats[0].split(".")[-1]}' if beats and opts.get('unit') == 'beat' else '') + \
                (f'.s{st}' if st is not None else '')
            jobs.append((beats, group, suffix))
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(opts.get('workers', 4), len(jobs)))) as pool:
            done = list(pool.map(lambda j: call_heroine(ctx, opts, frame, cid, j[1], dict(drafts), j[0], j[2]), jobs))
        for r in done:
            results.append(r)
            by_cell = r.pop('lines', None) or {}
            r['lines'] = [{'unitKind': u, 'beatID': b, 'slot': sl, 'variantKey': k, 'lines': v}
                          for (u, b, sl, k), v in by_cell.items()]
            for (unit, beat, slot, key), lines in by_cell.items():
                if key == '':
                    text = _latest_text(lines)
                    if unit == 'reaction':
                        drafts[(cid, slot)] = text
                    elif unit in ('beat_line', 'entry_line'):
                        turn = next((c['turnID'] for c in cells if c['unitKind'] == unit and c['slot'] == slot), None)
                        drafts[(cid, turn)] = text
            print(f'LINES {r["label"]} cells={r["cells"]} ' + (f'error={r["error"]}' if r.get('error') else
                  f'run={r.get("runID", "-")} candidates={len(r.get("candidateIDs") or [])} '
                  f'context={r["contextHash"][:12]} script={r["scriptHash"][:12]}'))
    calls = [c for c in runner.CALLS[mark:] if str(c.get('label', '')).startswith(f'line.{frame["ec"]["row"]["eventID"]}.')]
    return {'event': frame['ec']['row']['eventID'], 'gameEvent': game_event, 'order': frame['order'],
            'mode': {k: opts.get(k) for k in ('unit', 'stage', 'all_cells', 'beats')}, 'results': results,
            'skipped': skipped, 'calls': [{k: c.get(k) for k in ('label', 'mode', 'run_id', 'elapsed', 'usage', 'status')}
                                          for c in calls],
            'seconds': round(time.monotonic() - t0, 1)}


def cmd_linegen(ctx, events, unit='event', stage='same', all_cells=False, heroines=None, beats=None, canned=None,
                record=None, timeout=None, workers=4, dry_run=False, report=None, refresh=True, options=None):
    opts = {'execution': cardgen._execution(ctx), 'unit': unit, 'stage': stage, 'all_cells': all_cells,
            'heroines': heroines, 'beats': beats, 'options': options, 'canned': canned, 'record': record, 'timeout': timeout,
            'workers': workers, 'dry_run': dry_run, 'mode': f'{unit}/{stage}' + ('/all' if all_cells else '')}
    from . import driver
    if refresh:
        driver.refresh_inputs(ctx)
    store.open_agent_db(ctx.agent_db).close()
    print(f'LINEGEN events={",".join(events)} mode={opts["mode"]} route={runner.route_label(opts["execution"])}')
    out, errors = {}, {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(workers, len(events)))) as pool:
        futures = {pool.submit(run_event, ctx, opts, e): e for e in events}
        for fut in concurrent.futures.as_completed(futures):
            e = futures[fut]
            try:
                out[e] = fut.result()
            except AgentqError as err:
                errors[e] = f'{err.code}: {err.message}'
                print(f'LINEGEN_HOLD {e} {err.code}: {err.message}')
    for e, rep in out.items():
        for cid, skip in rep['skipped'].items():
            for s in skip:
                print(f'  NOT_GENERATED {e} {cid} {s["unitKind"]} {s["slot"]} {s["variantKey"] or "-"}: {s["why"]}')
    if report:
        pathlib.Path(report).write_text(json.dumps({'results': out, 'errors': errors, 'mode': opts['mode']},
                                                   ensure_ascii=False, indent=1, default=str) + '\n', encoding='utf-8')
        print(f'REPORT {report}')
    failed = errors or any(r.get('error') for rep in out.values() for r in rep['results'])
    return 1 if failed else 0
