"""Scene-fill lines -> seed rows (Founder 2026-11-26: every line of the 4 prototype events in the game).

The runtime plays one decision per game event, so each scene of a prototype event becomes one
mandatory game event on the same calendar day: entry (no choice), one event per beat (one choice),
and the wrap-up (no choice, 나인기 conclusions). Beat events of one month form an outcome group;
wrap-up lines read the F16 conclusion of that group (condition `groupOutcome`, seed 13).

Scores are the rule values from the calculator fixtures (pole letters, authored values, type traps).
Memory reads and "the heroine you walked with" use effect `when` guards (seed 13) on
`choiceMade` / `completedEvent`. Stage beats (`stageBeat` in the calculator fixture, EV30/EV31; an event may have
several, generation frame 17 row 6) get `template_beat.stage_split = 1`. A heroine present in a prototype event who
is not yet `introduced` by an earlier seed event (p3.saeyan.meet introduces cast.01 and cast.04 on 3/8) gets the
relationship flag `introduced` when that event's wrap-up scene completes (F39: the first meeting ends
with the event; 나츠 cast.08 on 3/29). Known simplification (scene-fill README §10): all three heroines present in
every scene listed with them (no ladder presence).

Generation frame PR 6 (docs/design/generation-frame/README.md 7-9, seed 18):
- EV35: each heroine's reaction item becomes her reaction line (`event_line.reaction_cast_id`, exported as
  `reactionOf`). Every present heroine may react; the runtime picks at most rules.reactionSpeakers speakers. The rule
  here is the runtime's: one reaction line per option and heroine (the old third-speaker refusal is gone).
- F149: each option carries `extra_json.emotionShift` = per heroine, the rules.score rows (score_table.shift_rows) the
  game looks up with her active emotion; a March b6 (@focus) cell applies only with the heroine walked with.
- F157: a reaction item's `variants: [{key, text, generated?}]` become keyed lines (`variant_key`, folded into the
  base line by the export). Keys come from the registry; `stage` only on a stage beat and never in her first-meeting
  event (F151), `given` only a score an active emotion she can carry there gives her (F150).

Rerunnable: rows it owns are removed first (event IDs `p3.common.m03|m05|m07|m10.*`, the earlier
`p3.common.opening_gate`, condition/effect IDs >= 10000, and the `line_variant` / `content_provenance` rows of
those events' lines).

Approved agent lines (generation pipeline DB-03, 2026-11-27): `review approve --write-seed` never writes these
rows itself. It writes the approved-override source OVERRIDES (one row per event x beat x option x cast, written
only by agentq), and this builder applies it while it builds the response lines, so a rebuild keeps the
approved lines. Per option and heroine: the heroine's first authored reaction line is replaced (same seq,
presence condition, beat_id and line ID: the authored sibling), else the line is added after the authored
reactions with the same presence guard an authored heroine line gets. Lines only: no score rows (the score stays
the rule value already in `effect`). The override carries every speech tier: the first packet tier is the
line's `base_tier`, the others become `line_variant` rows, and each written row gets a `content_provenance` row
(candidate, run, input hash). An override that no longer fits (option gone, a stage-split row: keyed lines come
from the manuscript `variants`, a textByFocus option) fails the build.

Promoted lines (manuscript review gate, 2026-11-28): a reaction item in the lines file may carry
`generated` (written only by `agentq gate promote`): {tiers, emotionTag, candidateID, runID, inputHash,
approvedAt, ...provenance}. Its `text` is the line in the event's register for that heroine (the relation
base tier), `generated.tiers` holds the other speech tiers. It is built exactly like an override row (base
tier, line_variant, emotion tag, content_provenance), from the manuscript alone. A slot that is both promoted
in the manuscript and still in the override source fails the build (one writer per slot).
Usage (repo root): python3 -m db.tools.eventsys seed-scenes
"""
import json
import pathlib
from . import event_table, rules, score_table
from .model import ROOT, cast_data

SEED = ROOT / 'db/seed'
SCENE_DIR = ROOT / 'docs/design/scene-fill'
OVERRIDES = SCENE_DIR / 'lines/agent-approved.jsonl'
OWNED_PREFIXES = event_table.owned_prefixes()   # event table: db/tools/eventsys/event_table.py
ID_BASE = 10000
RUNTIME_FLAGS = ('present', 'dropped', 'trend.down1', 'reached20', 'cut', 'contender')
SLOT_CAST = {'@main': 'cast.01', '@a': 'cast.04', '@b': 'cast.08'}
SPEAKER_CAST = event_table.speaker_casts()   # speaker ID -> cast ID (every seed cast)
WEATHER_KO = {'clear': '맑음', 'cloudy': '흐림', 'windy': '바람', 'rain': '비', 'after_rain': '비 갠 뒤', 'snow': '눈'}
MONTH = event_table.month_table()   # design event ID -> (prefix, calendar entry ID, where)
# October gets its own calendar day (the day before the midterm), so saves taken on 10/25 keep
# their mandatory-event positions (inserting before the exam would shift them).
OWNED_ENTRY = {'entry_id': 'p3.cal.2024-10-24', 'date': '2024-10-24', 'title': '2024-10-24 · 연간 개발 검증',
               'scene_id': 'bg.library.study_room.autumn_afternoon', 'allow_activities': 0, 'activity_budget': 0,
               'time_meaning': 'mandatory sequence (scene-fill October, 10/24 afternoon to 10/25 morning) then dorm-night',
               'gap_text_draft': '가을 수업이 이어졌다. 다음 장면은 중간고사 전날 오후다.',
               'gap_must_not_imply': 'no unvisited specific shared activity, romantic decision, evidence acquisition or numeric reward occurs offscreen'}
# act.since.<month>: Saeyan activities that open after that common event and before the next one
# (approximation, README §10). F83 release re-plan (2026-11-27): a01 opens 4/19, a02 6/21.
ACT_SINCE = {'act.since.m03': {'cast.01': ['p3.saeyan.a01']},
             'act.since.m05': {'cast.01': ['p3.saeyan.a02']}}


def _load(name, missing_ok=False):
    path = SEED / (name + '.jsonl')
    if missing_ok and not path.exists():
        return []
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def load_overrides(path=None):
    """Approved agent lines {(optionID, castID): row} from the override source (agentq is its only writer)."""
    path = pathlib.Path(path or OVERRIDES)
    if not path.exists():
        return {}
    out = {}
    for n, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not raw.strip():
            continue
        row = json.loads(raw)
        key = (row['optionID'], row['castID'])
        if key in out:
            raise ValueError(f'{path.name}:{n}: two approved lines for {key}')
        out[key] = row
    return out


def _owned_line(line_id):
    return isinstance(line_id, str) and line_id.startswith(OWNED_PREFIXES)


def _schema_columns(name):
    """Column order of `name` in db/schema.sql, so rewritten seed rows match yeardb.write_seed."""
    import sqlite3
    conn = sqlite3.connect(':memory:')
    try:
        conn.executescript((ROOT / 'db/schema.sql').read_text(encoding='utf-8'))
        return [r[1] for r in conn.execute(f'PRAGMA table_info("{name}")')]
    finally:
        conn.close()


def _save(name, rows, key, keep_absent=False):
    if keep_absent and not rows and not (SEED / (name + '.jsonl')).exists():
        return   # do not create an empty seed file for a table nobody uses yet
    rows = sorted(rows, key=key)
    cols = _schema_columns(name)
    for r in rows:
        if set(r) != set(cols):
            raise ValueError(f'{name}: seed row columns differ from schema: {sorted(set(r) ^ set(cols))}')
    (SEED / (name + '.jsonl')).write_text(''.join(
        json.dumps({c: r[c] for c in cols}, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rows))


def _cast_tokens(text, slots=SLOT_CAST):
    for slot, cid in slots.items():
        text = text.replace('{slot:' + slot, '{cast:' + cid)
    return text


def _owned_event(eid):
    return eid is not None and eid.startswith(OWNED_PREFIXES)


owned_event = _owned_event   # public: simulate.py skips these year.json copies (fixture plays them)


class Builder:
    def __init__(self):
        self.t = {n: _load(n) for n in ('event', 'template_beat', 'calendar_slot', 'event_cast_binding', 'event_line',
                                         'choice', 'choice_option', 'effect', 'condition', 'calendar_entry',
                                         'event_presence_rule', 'event_slot_candidate', 'relationship_checkpoint',
                                         'relationship_flag')}
        self.t['line_variant'] = [r for r in _load('line_variant', missing_ok=True) if not _owned_line(r['line_id'])]
        self.t['content_provenance'] = [r for r in _load('content_provenance', missing_ok=True)
                                        if not _owned_line(json.loads(r['seed_row_key']).get('line_id'))]
        self.applied = []   # (override row, line ID) written this build
        self.t['calendar_entry'] = [r for r in self.t['calendar_entry'] if r['entry_id'] != OWNED_ENTRY['entry_id']] + [dict(OWNED_ENTRY)]
        # Keep the display position the owned events already had, so a rebuild is byte-stable even when another
        # generator (seed-quick-endings) appended events after them.
        self.prior_display = {r['event_id']: r['display_order'] for r in self.t['event'] if _owned_event(r['event_id'])}
        max_display = max(r['display_order'] for r in self.t['event'])
        opts = {r['option_id'] for r in self.t['choice_option'] if _owned_event(r['event_id'])}
        for name in ('event', 'template_beat', 'event_cast_binding', 'event_line', 'choice', 'choice_option',
                     'event_presence_rule', 'event_slot_candidate', 'relationship_checkpoint'):
            self.t[name] = [r for r in self.t[name] if not _owned_event(r['event_id'])]
        self.t['calendar_slot'] = [r for r in self.t['calendar_slot'] if not _owned_event(r['event_id'])]
        by_entry = {}
        for r in sorted(self.t['calendar_slot'], key=lambda r: (r['entry_id'], r['seq'])):
            by_entry.setdefault(r['entry_id'], []).append(r)
        for rows in by_entry.values():      # compact positions after removing owned rows
            for i, r in enumerate(rows):
                r['seq'] = i
        self.t['effect'] = [r for r in self.t['effect'] if r['effect_id'] < ID_BASE and r['option_id'] not in opts]
        self.t['condition'] = [r for r in self.t['condition'] if r['condition_id'] < ID_BASE]
        self.t['relationship_flag'] = [r for r in self.t['relationship_flag']
                                       if not any(r['flag_id'].startswith('concl.' + p) for p in OWNED_PREFIXES)]
        # The merged events use the runtime-owned F16 flags, so they become exported (runtime_ready).
        for r in self.t['relationship_flag']:
            if r['flag_id'] in RUNTIME_FLAGS:
                r['runtime_ready'] = 1
        for row in self.t['template_beat']:
            row.setdefault('scene_id', None)
            row.setdefault('extra_json', {})
        for row in self.t['event_line']:
            row.setdefault('beat_id', None)
        self.gates = {'effects': 0, 'lines': 0, 'options': 0}
        self.next_cond = ID_BASE
        self.next_effect = ID_BASE
        self.next_new_display = max_display + 1   # a new owned event goes after every existing event
        self.row = None                  # event table row of the event being built
        self.slots = dict(SLOT_CAST)     # slot -> cast of the event being built
        self.present_always = set()      # casts present in every scene of the event (heroine_short): no presence guard
        self.template_extra = next(r['extra_json'] for r in self.t['event'] if r['event_id'] == 'p3.common.orientation')

    # conditions -----------------------------------------------------------------------------------
    def _cond_row(self, kind, parent=None, seq=0, **kw):
        row = {'condition_id': self.next_cond, 'parent_id': parent, 'seq': seq, 'kind': kind, 'scope': None,
               'cast_id': None, 'world_flag_id': None, 'relationship_flag_id': None, 'clue_id': None,
               'event_id': None, 'option_id': None, 'int_value': None, 'bool_value': None, 'text_value': None,
               'config_id': None, 'parameter': None}
        row.update(kw)
        self.next_cond += 1
        self.t['condition'].append(row)
        return row['condition_id']

    def cond(self, spec):
        """Build an ordinary runtime predicate tree."""
        if spec is None:
            return None
        return self._cond(spec, None, 0)

    def _cond(self, spec, parent, seq):
        kind = spec[0]
        if kind == 'choice':
            return self._cond_row('choiceMade', parent, seq, option_id=spec[1], bool_value=1)
        if kind == 'done':
            return self._cond_row('completedEvent', parent, seq, event_id=spec[1], bool_value=1)
        if kind == 'outcome':
            return self._cond_row('eventOutcome', parent, seq, cast_id=spec[1], text_value=spec[2])
        if kind == 'present':
            return self._cond_row('flag', parent, seq, scope='relationship', cast_id=spec[1],
                                  relationship_flag_id='present', bool_value=1)
        if kind == 'flag':
            return self._cond_row('flag', parent, seq, scope='relationship', cast_id=spec[1],
                                  relationship_flag_id=spec[2], bool_value=1)
        if kind == 'aff':
            return self._cond_row('affectionAtLeast', parent, seq, cast_id=spec[1], int_value=spec[2])
        if kind == 'not':
            cid = self._cond_row('not', parent, seq)
            self._cond(spec[1], cid, 0)
            return cid
        if kind in ('any', 'all'):
            kids = spec[1]
            if len(kids) == 1:
                return self._cond(kids[0], parent, seq)
            cid = self._cond_row(kind, parent, seq)
            for i, kid in enumerate(kids):
                self._cond(kid, cid, i)
            return cid
        raise ValueError(spec)

    # rows -----------------------------------------------------------------------------------------
    def effect(self, option_id, cast, amount, when=None):
        if cast not in self.present_always:
            when = ('all', [when, ('present', cast)]) if when else ('present', cast)
        self.gates['effects'] += 1
        self.t['effect'].append({'effect_id': self.next_effect, 'option_id': option_id, 'on_complete_event_id': None,
                                 'seq': len([e for e in self.t['effect'] if e['option_id'] == option_id]),
                                 'kind': 'affection', 'scope': None, 'cast_id': cast, 'amount': amount,
                                 'world_flag_id': None, 'relationship_flag_id': None, 'clue_id': None, 'value': None,
                                 'when_condition_id': self.cond(when)})
        self.next_effect += 1

    def line(self, eid, beat_id, section, option_id, seq, speaker, text, when=None, about=None, override=None,
             reaction=None):
        base = option_id if option_id else beat_id or eid
        lid = f'{base}.line.{seq + 1:03d}'
        casts = [about or SPEAKER_CAST[speaker]] if about or speaker in SPEAKER_CAST else []
        if speaker in ('narrator', 'player'):
            casts.extend(cid for cid in self.slots.values() if '{cast:' + cid in _cast_tokens(text, self.slots))
        casts = [cid for cid in dict.fromkeys(casts) if cid not in self.present_always]
        if casts:
            guards = [('present', cast) for cast in casts]
            when = ('all', ([when] if when else []) + guards) if when or len(guards) > 1 else guards[0]
            self.gates['lines'] += 1
        base_tier = emotion_tag = None
        if override is not None:   # approved agent line (DB-03): text, tiers and tag from the override source
            base_tier, emotion_tag = override['baseTier'], override['emotionTag']
            text = override['lines'][base_tier]
            for tier, variant in sorted(override['lines'].items()):
                if tier != base_tier:
                    self.t['line_variant'].append({'line_id': lid, 'speech_tier': tier, 'text': variant, 'text_key': lid})
            self.applied.append((override, lid))
        self.t['event_line'].append({'line_id': lid, 'event_id': eid, 'section': section, 'option_id': option_id,
                                     'beat_id': beat_id if section != 'response' else None,
                                     'reason_variant': None, 'seq': seq, 'speaker_id': speaker, 'text': text,
                                     'base_tier': base_tier, 'emotion_tag': emotion_tag, 'stage': None, 'text_key': lid,
                                     'condition_id': self.cond(when), 'variant_key': '', 'reaction_cast_id': reaction})
        return lid

    def variant_line(self, base_lid, key, axes, text, override=None):
        """A keyed line of a reaction line (F157): same option, heroine and position; export folds it into the base
        line's `variants` (no node of its own, no condition). A promoted one carries its tiers and provenance."""
        base = next(r for r in self.t['event_line'] if r['line_id'] == base_lid)
        lid = base_lid + '.v.' + key.replace('=', '').replace('|', '.')
        base_tier = emotion_tag = None
        if override is not None:
            base_tier, emotion_tag = override['baseTier'], override['emotionTag']
            text = override['lines'][base_tier]
            for tier, variant in sorted(override['lines'].items()):
                if tier != base_tier:
                    self.t['line_variant'].append({'line_id': lid, 'speech_tier': tier, 'text': variant, 'text_key': lid})
            self.applied.append((override, lid))
        self.t['event_line'].append(dict(base, line_id=lid, text=text, base_tier=base_tier, emotion_tag=emotion_tag,
                                         stage=axes.get('stage'), text_key=lid, condition_id=None, variant_key=key))
        return lid

    def introduce(self, event_id, cast):
        """Relationship flag `introduced` when `event_id` completes (first meeting, F39)."""
        self.t['effect'].append({'effect_id': self.next_effect, 'option_id': None, 'on_complete_event_id': event_id,
                                 'seq': len([e for e in self.t['effect'] if e['on_complete_event_id'] == event_id]),
                                 'kind': 'flag', 'scope': 'relationship', 'cast_id': cast, 'amount': None,
                                 'world_flag_id': None, 'relationship_flag_id': 'introduced', 'clue_id': None,
                                 'value': 1, 'when_condition_id': None})
        self.next_effect += 1

    def introduced_before(self, date):
        """Casts made `introduced` by a seed event (not owned here) on a calendar day before `date`."""
        dates = {r['entry_id']: r['date'] for r in self.t['calendar_entry']}
        day = {r['event_id']: dates[r['entry_id']] for r in self.t['calendar_slot'] if r['event_id']}
        return {r['cast_id'] for r in self.t['effect']
                if r['kind'] == 'flag' and r['relationship_flag_id'] == 'introduced' and r['value'] == 1
                and r['on_complete_event_id'] and not _owned_event(r['on_complete_event_id'])
                and day.get(r['on_complete_event_id'], '9999') < date}

    def _display(self, eid):
        """An owned event keeps the display position it had; a new one goes after every existing event."""
        if eid in self.prior_display:
            return self.prior_display[eid]
        self.next_new_display += 1
        return self.next_new_display - 1

    def event(self, eid, title, scene, month_event, active, targets):
        extra = json.loads(json.dumps(self.template_extra))
        extra['beatContract'] = ['scene-fill ' + scene['sceneID'] + ' (situation text: purpose)']
        extra['status']['authored'] = 'draft_lines_voice_check_pending'
        extra['sourceIDs'] = ['source.original.design', self.row['sceneFile'] + '#' + scene['sceneID'],
                              self.row['linesFile']]
        extra['presentationContract'] = {'reuseExistingScene': None, 'lightingIsClock': True, 'clockLabel': scene['clock'],
                                         'doNotWrite': '선택·점수·기억을 본문에서 사실로 단정', 'portraits': 'final portraits, static'}
        place = scene['location']['nameKo'] + (' 앞' if scene['location']['nameKo'] == '정문' else '')
        extra['sceneInfo'] = {'sceneID': scene['sceneID'], 'date': scene.get('date', month_event['date']),
                              'weather': WEATHER_KO[scene['weather']], 'clock': scene['clock'], 'place': place}
        date = MONTH[month_event['eventID']][1][-10:]
        self.t['event'].append({'event_id': eid, 'title': title, 'type': 'mandatory', 'cast_id': None,
                                'repeat_policy': 'mandatory-once', 'scene_id': scene['background'],
                                'purpose': _cast_tokens(scene['situationKo'], self.slots), 'display_order': self._display(eid),
                                'not_before': date, 'not_after': date, 'requires_introduction': 0,
                                'requires_world_flag_id': None, 'requires_selected_route_id': None, 'open_condition_id': None,
                                'resolved_ending_id': None, 'activity_cost': None, 'extra_json': extra})
        for seq, cid in enumerate(active):
            self.t['event_cast_binding'].append({'event_id': eid, 'cast_id': cid, 'role': 'active', 'seq': seq})
        for seq, cid in enumerate(targets):
            self.t['event_cast_binding'].append({'event_id': eid, 'cast_id': cid, 'role': 'effect_target', 'seq': seq})

    def beat(self, eid, bid, order, scene, kind, stage_split, extra, focus_from=None):
        self.t['template_beat'].append({'beat_id': bid, 'event_id': eid, 'order_key': order,
                                        'title': scene['location']['spot'], 'scene_id': scene['background'],
                                        'extra_json': extra, 'stage_split': stage_split,
                                        'location_id': None, 'season': scene['season'], 'weather': scene['weather'],
                                        'time_of_day': scene['timeOfDay'], 'situation_tag_id': None,
                                        'focus_from_beat_id': focus_from, 'note': 'scene-fill ' + kind + ' ' + scene['sceneID'] + (
                                            ' trap ' + (scene.get('choiceAxis') or {}).get('situationTag') + ' baked into effects (type_trap)'
                                            if (scene.get('choiceAxis') or {}).get('situationTag') else ''),
                                        'source': self.row['sceneFile']})


def memory_spec(recall, cast, month_choice):
    specs = []
    for key in recall:
        if key == 'mem.m03_walk':
            specs.append(('choice', month_choice['m03.b5'][cast]))
        elif key == 'mem.m05_concert':
            specs.append(('choice', month_choice['m05.b5'][cast]))
        elif key in ACT_SINCE:
            specs.extend(('done', e) for e in ACT_SINCE[key].get(cast, []))
    return ('any', specs) if specs else None


def _eligible(cid, floor):
    return ('all', [('aff', cid, floor), ('not', ('flag', cid, 'dropped')),
                    ('not', ('flag', cid, 'cut'))])


def _at_least_as_much(left, right):
    return ('all', [('any', [('not', ('aff', right, value)), ('aff', left, value)])
                    for value in range(5, 101, 5)])


def _presence(builder, eid, prefix):
    from .open import checkpoint
    floor = checkpoint(str(int(prefix[1:])) + '월')['presenceFloor'] or 0
    builder.t['event_presence_rule'].append({'event_id': eid, 'min_affection': floor,
        'max_present': 5, 'rank_by': 'affection', 'note': 'F16 no-ladder presence',
        'source': 'docs/design/event-system/data/checkpoints.csv'})
    a, b = SLOT_CAST['@a'], SLOT_CAST['@b']
    eligible_a, eligible_b = _eligible(a, floor), _eligible(b, floor)
    both_high = ('all', [('aff', a, 40), ('aff', b, 40)])
    for priority, (slot, cid) in enumerate(SLOT_CAST.items()):
        spec = None
        if floor:
            spec = ('aff', cid, floor)
            if cid == a:
                spec = ('all', [eligible_a, ('any', [('not', eligible_b), both_high,
                                                    _at_least_as_much(a, b)])])
            elif cid == b:
                spec = ('all', [eligible_b, ('any', [('not', eligible_a), both_high,
                                                    ('not', _at_least_as_much(a, b))])])
        builder.t['event_slot_candidate'].append({'event_id': eid, 'slot': slot,
            'priority': priority, 'cast_id': cid, 'condition_id': builder.cond(spec)})
    if prefix in ('m05', 'm07'):
        limits = {'m05': (20, None), 'm07': (40, 60)}[prefix]
        builder.t['relationship_checkpoint'].append({'event_id': eid, 'keep_min': limits[0],
            'contender_min': limits[1], 'note': 'F16 checkpoint',
            'source': 'docs/design/event-system/data/checkpoints.csv'})


def _conclusion_flags(builder, eid):
    for outcome in ('good', 'bad'):
        builder.t['relationship_flag'].append({'flag_id': 'concl.' + eid + '.' + outcome,
            'sort_order': max(r['sort_order'] for r in builder.t['relationship_flag']) + 1,
            'runtime_ready': 1})


def build(seed_dir=None, overrides_path=None, scenes_path=None, lines_dir=None, scenes_staged=None):
    """Rebuild the owned seed rows in `seed_dir` (default db/seed) with the approved-override source.

    scenes_path: a staged scenes.json (agentq scene approval validates a draft before it replaces the source).
    scenes_staged: the same for any registered scene file ({repository-relative file: path or document}).
    lines_dir: a staged lines folder (agentq gate promotion validates the manuscript before it replaces it)."""
    global SEED
    saved = SEED
    SEED = pathlib.Path(seed_dir) if seed_dir else saved
    try:
        staged = dict(scenes_staged or {})
        if scenes_path:
            staged.setdefault('docs/design/scene-fill/scenes.json', pathlib.Path(scenes_path))
        return _build(load_overrides(overrides_path), staged, pathlib.Path(lines_dir or SCENE_DIR / 'lines'))
    finally:
        SEED = saved


def promoted_override(item, cast_id, register):
    """An override-shaped row for a promoted manuscript reaction (`generated` block, agentq gate promote)."""
    gen = item['generated']
    tiers = dict(gen.get('tiers') or {})
    if register in tiers or not isinstance(item.get('text'), str):
        raise ValueError(f'promoted line for {cast_id}: text must be the {register} line and tiers the others')
    lines = dict(tiers, **{register: item['text']})
    return {'castID': cast_id, 'stage': None, 'baseTier': register, 'lines': lines,
            'emotionTag': gen.get('emotionTag'), 'candidateID': gen['candidateID'], 'runID': gen['runID'],
            'inputHash': gen['inputHash'], 'approvedAt': gen['approvedAt']}


def _variant_registry():
    try:
        from ..agentq import variants      # imported as db.tools.eventsys
    except ImportError:
        import agentq.variants as variants  # imported with db/tools on sys.path
    return variants


def _carried(shift_by_cast, fixture_event, cid, scene_id):
    """Active emotions she can carry into this beat (from the shift rows of the beats before it)."""
    return score_table.reachable_emotions(fixture_event['beats'], shift_by_cast.get(cid, {})).get(scene_id, {None})


def _shifted_given(rows, carried):
    """Scores only an active emotion she can carry here makes her be given (the `given` axis values, F150)."""
    return {row['given'] for row in rows if row.get('from') in carried and row['given'] != row['base']}


def _variant_lines(b, base_lid, items, cid, oid, register, stage_beat, first_meeting, given):
    """Keyed lines of a heroine's reaction item (`variants: [{key, text, generated?}]`, design 9.2).

    The key comes from the registry (db/tools/agentq/variants.py). `stage` only on a stage beat and never in her
    first-meeting event (F151: 「처음 보는 사이」 for the whole event); `given` only a score an active emotion she
    can carry here really gives her (F150). A promoted one (`generated`) is built like a promoted base line."""
    registry = _variant_registry()
    keys = set()
    for item in items:
        if not isinstance(item, dict) or set(item) - {'key', 'text', 'generated'} or not isinstance(item.get('text'), str) \
                or not item['text'].strip():
            raise ValueError(f'variant line {oid} {cid}: an item is {{key, text, generated?}} with text')
        declared = (('stage',) if stage_beat and not first_meeting else ()) + (('given',) if given else ())
        try:
            axes = registry.validate(item.get('key'), declared)
        except Exception as exc:
            why = 'her first meeting (F151)' if first_meeting and stage_beat else 'not a stage beat' \
                if not stage_beat else 'no active emotion shifts this cell'
            raise ValueError(f'variant line {oid} {cid} {item.get("key")!r}: {getattr(exc, "message", exc)} '
                             f'({why})') from None
        if not axes or item['key'] in keys:
            raise ValueError(f'variant line {oid} {cid}: key {item["key"]!r} is empty or repeated')
        if 'given' in axes and axes['given'] not in given:
            raise ValueError(f'variant line {oid} {cid} {item["key"]!r}: given={axes["given"]} is not a score an '
                             f'active emotion gives here (reachable {sorted(given)})')
        keys.add(item['key'])
        override = promoted_override(item, cid, register) if 'generated' in item else None
        b.variant_line(base_lid, item['key'], axes, item['text'], override=override)


def _build(overrides, staged_scenes, lines_dir=None):
    lines_dir = pathlib.Path(lines_dir or SCENE_DIR / 'lines')
    pending = dict(overrides)
    scenes = event_table.load_scenes(staged_scenes)
    art = json.loads((SCENE_DIR / 'art.json').read_text())['scenes']
    audio = json.loads((SCENE_DIR / 'audio.json').read_text())['scenes']
    audio_paths = {r['asset_id']: r['path'] for r in _load('asset_revision') if r['asset_id'].startswith('asset.audio.')}
    table = json.loads((SCENE_DIR / 'lines/score-table.json').read_text())
    b = Builder()
    favor = {}          # 'm03.b5' -> {cast: option_id}
    first_meetings = []  # (date, wrap-up event, present heroines) per prototype event
    gated_options = []
    for ev in scenes['events']:
        table_row = event_table.entry(ev['eventID'])
        prefix, entry_id, where = MONTH[ev['eventID']]
        lines_doc = json.loads(event_table.lines_path(table_row, lines_dir).read_text())
        lines = {s['sceneID']: s for s in lines_doc['scenes']}
        registers = lines_doc['registers']
        beats = {r['beatID']: r for r in table[ev['eventID']]}
        group = table_row['gameEventID']
        date = MONTH[ev['eventID']][1][-10:]
        introduced_before = b.introduced_before(date)
        for prior_date, _, prior_casts in first_meetings:
            if prior_date < date:
                introduced_before.update(prior_casts)
        entry_scene = ev['scenes'][0]
        entry_scene['background'] = art[entry_scene['sceneID']]['background']
        slots = event_table.slot_cast(table_row)
        common = table_row['kind'] == 'common_slots'
        b.row, b.slots = table_row, slots
        b.present_always = set() if common else set(slots.values())   # a heroine_short heroine is always on stage
        union = list(dict.fromkeys(slots[slot] for scene in ev['scenes'] for slot in scene['present'] if slot in slots))
        b.event(group, ev['title'], entry_scene, ev, union, list(slots.values()))
        fixture_event = _fixture_event(ev['eventID'])
        fixture_casts = cast_data(fixture_event)
        shift_by_cast = {}    # heroine -> {scene ID: shift rows of every option there} (reachable emotions)
        option_given = {}     # (option, heroine) -> shift rows (allowed `given` variants)
        if common:
            b.t['event'][-1]['extra_json']['conclusion'] = True
            if fixture_event.get('pacing'):
                # EV16 count of @main chances in this event (design input of the score-focus rule; not exported).
                b.t['event'][-1]['extra_json']['pacing'] = {'mainChances': fixture_event['pacing']['mainChances']}
            _presence(b, group, prefix)
            _conclusion_flags(b, group)
        meets = set()       # heroines present in any scene of this event
        for scene_order, scene in enumerate(ev['scenes']):
            sid = scene['sceneID']
            scene['background'] = art[sid]['background']
            kind = scene['kind']
            bid = event_table.game_beat_id(table_row, sid, kind)
            eid = group
            src = lines[sid]
            present = [slots[s] for s in scene['present'] if s in slots]
            title = ev['title'] + ' · ' + scene['location']['spot']
            active, targets = present, list(slots.values())
            fixture_beat = next(x for x in _fixture_beats(ev['eventID']) if x['beatID'] == sid) if kind == 'beat' else None
            place = scene['location']['nameKo'] + (' 앞' if scene['location']['nameKo'] == '정문' else '')
            beat_extra = {'sceneInfo': {'sceneID': sid, 'date': scene.get('date', ev['date']),
                          'weather': WEATHER_KO[scene['weather']], 'clock': scene['clock'], 'place': place},
                          'activeCastIDs': active}
            # Authored `present` roles travel with the beat. yeardb resolves the ones that are not a fixed
            # slot (`@focus`: the heroine chosen at the focus beat) and fails export on a role it cannot
            # resolve, unless db/pending_rule_exceptions.json lists it with a reason.
            if any(role not in slots for role in scene['present']):
                beat_extra['presentRoles'] = list(scene['present'])
            if fixture_beat:
                # Template contract (PR #50 review): the beat carries its score-focus policy, never slot lists.
                beat_extra['scoreFocus'] = rules.focus_mode(fixture_beat)
                show = rules.show_slots(fixture_beat)
                if show is not None:
                    # Rule step 5: the beat plays only while a heroine it opens to is present.
                    beat_extra['showWhenConditionID'] = b.cond(('any', [('present', slots[slot]) for slot in show]))
            focus_from = None
            if '@focus' in scene['present']:
                source = (FOCUS_FROM.get(ev['eventID']) or {}).get('fromBeat')
                focus_from = f"{group}." + source.split('.')[1] if source else None
            if sid in audio:
                sound = json.loads(json.dumps(audio[sid]))
                for channel in ('bgm', 'ambience'):
                    if isinstance(sound.get(channel), dict):
                        sound[channel]['path'] = audio_paths[sound[channel]['audioID']]
                beat_extra['audio'] = sound
            video = art[sid].get('video')
            if video:   # collab art.video: background loop or one-time cut-in (game/video/...)
                beat_extra['video'] = {'path': video['path'], 'mode': video['mode']}
            if kind == 'entry':
                b.t['event'][-1]['extra_json'].update({k: beat_extra[k] for k in ('audio', 'video') if k in beat_extra})
            b.beat(eid, bid, scene_order * 100, scene, kind,
                   1 if fixture_beat and fixture_beat.get('stageBeat') else 0, beat_extra, focus_from)
            meets.update(present)
            seq = 0
            focus_when = {}
            if 'linesByFocus' in src:
                focus_when = {c: ('choice', favor['m03.b5'][c]) for c in src['linesByFocus']}
                for cid, rows in src['linesByFocus'].items():
                    for r in rows:
                        b.line(eid, bid, 'body', None, seq, r['speaker'], r['text'], when=focus_when[cid]); seq += 1
            for r in src.get('lines', []):
                # A promoted beat_line (`generated`, filled at its `turn`) carries tiers and provenance like a reaction.
                cid = SPEAKER_CAST.get(r['speaker'])
                row = promoted_override(r, cid, registers[cid]) if cid and 'generated' in r else None
                b.line(eid, bid, 'body', None, seq, r['speaker'], r['text'], override=row); seq += 1
            if kind == 'ending':
                for cid, outcomes in (src.get('conclusions') or {}).items():
                    for outcome in ('good', 'same', 'bad'):
                        b.line(eid, bid, 'body', None, seq, 'naingi', outcomes[outcome],
                               when=('outcome', cid, outcome), about=cid); seq += 1
                continue
            if kind != 'beat':
                continue
            beat = beats[sid]
            b.t['choice'].append({'event_id': eid, 'beat_id': bid, 'choice_id': bid + '.decision',
                                  'prompt': src['prompt'], 'choice_family': fixture_beat['options'][0].get('family', 'personality')
                                  if fixture_beat['options'][0].get('family') in ('personality', 'authored', 'memory') else 'authored'})
            favor[sid] = {}
            for i, (opt, score, fopt) in enumerate(zip(src['options'], beat['options'], fixture_beat['options'])):
                oid = f'{bid}.choice.{opt["key"]}'
                label = opt['text'] if 'textByFocus' not in opt else B6_LABEL[opt['key']]
                intent = fopt.get('intent')
                if intent and fixture_beat.get('situation') and (fixture_beat['situation'] + '.' + intent) not in KNOWN_INTENTS:
                    intent = None   # not in the imported intent registry (mbti-criteria owns it); no trap row either
                favored = slots.get(fopt.get('favors'))
                requires_presence = favored is not None and favored in introduced_before
                b.t['choice_option'].append({
                    'option_id': oid, 'event_id': eid, 'beat_id': bid, 'display_order': i,
                    'appeal': fopt.get('appeal'), 'intent_id': None,  # trap values are baked into effects; see template_beat.note
                    'favors_slot': fopt.get('favors') if fopt.get('favors') in ('@main', '@a', '@b') else None,
                    'soothe_for_emotion': None, 'flow': (fixture_beat.get('flow') or
                        ('end_event' if scene_order == len(ev['scenes']) - 2 else 'next_beat')),
                    'text': label, 'text_key': oid + '.label',
                    'requires_condition_id': b.cond(('present', favored)) if requires_presence else None,
                    'visible_when_condition_id': None, 'enabled_when_condition_id': None,
                    'response_contract': None,
                    'extra_json': {'nextContract': 'next beat or event wrap-up',
                                   'effectApplication': 'choose transaction exactly once; re-render/load/replay do not apply',
                                   'authoredDialogueStatus': 'draft_lines_voice_check_pending'}})
                if requires_presence:
                    b.gates['options'] += 1
                    gated_options.append(oid)
                for slot_name, slot_cast in slots.items():
                    if fopt.get('favors') == slot_name or (fopt.get('favors') == '@d' and slot_name in ('@a', '@b')):
                        favor[sid][slot_cast] = oid
                # F149: the rule's result per heroine x incoming emotion, looked up by the game (7.2)
                shift = {}
                for slot_name in (score_table.SLOTS if fixture_beat['slots'] == ['@focus'] else fixture_beat['slots']):
                    slot_cast = fixture_casts['slots'].get(slot_name)
                    if slot_cast not in score['deltas'] or slot_cast not in targets:
                        continue
                    rows = score_table.shift_rows(fixture_beat, fopt, slot_name, fixture_casts['mbti'][slot_cast])
                    shift_by_cast.setdefault(slot_cast, {}).setdefault(sid, []).extend(rows)
                    if rows:
                        cell = {'rows': rows}
                        if 'textByFocus' in opt:   # the @focus beat reacts only with the heroine walked with in b5
                            cell = {'when': {'kind': 'choiceMade', 'id': favor['m03.b5'][slot_cast], 'value': True},
                                    'rows': rows}
                        shift[slot_cast] = cell
                    option_given[(oid, slot_cast)] = rows
                if shift:
                    b.t['choice_option'][-1]['extra_json']['emotionShift'] = dict(sorted(shift.items()))
                # effects
                for cid, amount in score['deltas'].items():
                    if cid not in targets:
                        continue
                    if 'textByFocus' in opt:          # March b6: the invitee is whoever was walked with in b5
                        pole = fopt.get('appeal')
                        mbti = {'cast.01': 'ENFP', 'cast.04': 'INFP', 'cast.08': 'ISTP'}[cid]
                        value = 0 if pole is None else (5 if pole in mbti else -5)
                        if value:
                            b.effect(oid, cid, value, when=('choice', favor['m03.b5'][cid]))
                    elif isinstance(amount, str):    # memory recall: +5 only with the memory
                        spec = memory_spec(fopt.get('recall') or [], cid, favor)
                        if spec:
                            b.effect(oid, cid, 5, when=spec)
                    elif amount:
                        b.effect(oid, cid, amount)
                # response lines
                rseq = 0
                ovr = {cid: pending.pop((oid, cid)) for cid in slots.values() if (oid, cid) in pending}
                for row in ovr.values():
                    if row.get('stage') is not None or row.get('beatID') != bid or row.get('eventID') != eid:
                        raise ValueError(f'approved line {oid} {row["castID"]}: stage-split or slot moved (DB-03)')
                if ovr and 'textByFocus' in opt:
                    raise ValueError(f'approved line {oid}: textByFocus options take no agent line (DB-03)')
                if 'textByFocus' in opt:
                    for cid, text in opt['textByFocus'].items():
                        b.line(eid, None, 'response', oid, rseq, 'player', text, when=focus_when[cid], about=cid); rseq += 1
                    for cid, rows in opt['reactionsByFocus'].items():
                        for r in rows:
                            b.line(eid, None, 'response', oid, rseq, r['speaker'], r['text'], when=focus_when[cid]); rseq += 1
                    continue
                mem = opt.get('memoryLines') or {}
                used = set()
                reacted = set()
                for r in opt.get('reactions', []):
                    cid = SPEAKER_CAST.get(r['speaker'])
                    if cid in reacted:
                        # Every present heroine may react; who speaks is the runtime's EV35 choice (design 8). The
                        # runtime keeps one reaction line per option and heroine, and so does the seed.
                        raise ValueError(f'reaction lines {oid} {cid}: one reaction line per option and heroine')
                    if r.get('variants') and not cid:
                        raise ValueError(f'variant lines {oid}: only a heroine\'s reaction line has variants')
                    if cid in mem and cid not in used:
                        spec = memory_spec(fopt.get('recall') or [], cid, favor)
                        if spec:
                            b.line(eid, None, 'response', oid, rseq, r['speaker'], mem[cid], when=spec); rseq += 1
                        used.add(cid)
                    if cid and 'generated' in r:
                        if cid in ovr:
                            raise ValueError(f'approved line {oid} {cid}: promoted in the manuscript and still in '
                                             'the override source (one writer per slot)')
                        row = promoted_override(r, cid, registers[cid])
                        lid = b.line(eid, None, 'response', oid, rseq, r['speaker'], r['text'], override=row,
                                     reaction=cid); rseq += 1
                    else:
                        lid = b.line(eid, None, 'response', oid, rseq, r['speaker'], r['text'],
                                     override=ovr.pop(cid, None) if cid else None, reaction=cid); rseq += 1
                    if cid:
                        reacted.add(cid)
                        _variant_lines(b, lid, r.get('variants') or [], cid, oid, registers[cid],
                                       stage_beat=bool(fixture_beat.get('stageBeat')),
                                       first_meeting=cid not in introduced_before,
                                       given=_shifted_given(option_given.get((oid, cid), []),
                                                            _carried(shift_by_cast, fixture_event, cid, sid)))
                for cid, row in sorted(ovr.items()):    # add: no authored reaction by this heroine
                    speaker = {v: k for k, v in SPEAKER_CAST.items()}[cid]
                    b.line(eid, None, 'response', oid, rseq, speaker, '', override=row, reaction=cid); rseq += 1
                for cid, text in mem.items():
                    spec = memory_spec(fopt.get('recall') or [], cid, favor)
                    if cid not in used and spec:
                        speaker = {v: k for k, v in SPEAKER_CAST.items()}[cid]
                        b.line(eid, None, 'response', oid, rseq, speaker, text, when=spec); rseq += 1
        first_meetings.append((date, group, meets))
        # calendar placement (a new day of the event table is created here)
        new_day = table_row['calendar'].get('newEntry')
        if new_day:
            b.t['calendar_entry'] = [r for r in b.t['calendar_entry'] if r['entry_id'] != new_day['entry_id']] + [dict(new_day)]
        slots_today = [r for r in b.t['calendar_slot'] if r['entry_id'] == entry_id]
        others = [r for r in b.t['calendar_slot'] if r['entry_id'] != entry_id]
        existing = [r for r in sorted(slots_today, key=lambda r: r['seq'])]
        new = [{'entry_id': entry_id, 'seq': 0, 'event_id': group, 'milestone_key': None}]
        merged = (existing + new) if where == 'after' else (new + existing)
        for i, r in enumerate(merged):
            r['seq'] = i
        b.t['calendar_slot'] = others + merged
    if pending:
        raise ValueError('approved lines for unknown options (DB-03): ' + ', '.join(sorted(f'{o} {c}' for o, c in pending)))
    for row, lid in b.applied:
        tiers = [t for t in sorted(row['lines']) if t != row['baseTier']]
        for table, key in [('event_line', canonical_key(lid))] + [('line_variant', canonical_key(lid, t)) for t in tiers]:
            b.t['content_provenance'].append({'seed_table': table, 'seed_row_key': key,
                                              'candidate_id': row['candidateID'], 'run_id': row['runID'],
                                              'input_hash': row['inputHash'], 'approved_at': row['approvedAt']})
    # First meetings last, so the earlier generated effect IDs keep their numbers.
    met = set()
    for date, end_event, present in sorted(first_meetings):
        for cid in sorted(present - met - b.introduced_before(date)):
            b.introduce(end_event, cid)
        met |= present
    for choice in b.t['choice']:
        if not _owned_event(choice['event_id']):
            continue
        options = [r for r in b.t['choice_option'] if r['event_id'] == choice['event_id']
                   and r['beat_id'] == choice['beat_id']]
        if options and all(r['requires_condition_id'] is not None for r in options):
            raise ValueError('No unconditional option: ' + choice['choice_id'])
    keys = {'calendar_entry': lambda r: r['entry_id'], 'event': lambda r: r['event_id'], 'template_beat': lambda r: r['beat_id'],
            'calendar_slot': lambda r: (r['entry_id'], r['seq']), 'event_cast_binding': lambda r: (r['event_id'], r['role'], r['cast_id']),
            'event_line': lambda r: r['line_id'], 'choice': lambda r: (r['event_id'], r['beat_id']),
            'choice_option': lambda r: r['option_id'], 'effect': lambda r: r['effect_id'], 'condition': lambda r: r['condition_id']}
    keys.update({'event_presence_rule': lambda r: r['event_id'],
                 'event_slot_candidate': lambda r: (r['event_id'], r['slot'], r['priority']),
                 'relationship_checkpoint': lambda r: r['event_id'],
                 'relationship_flag': lambda r: r['flag_id']})
    for name, key in keys.items():
        _save(name, b.t[name], key)
    _save('line_variant', b.t['line_variant'], lambda r: (r['line_id'], r['speech_tier']), keep_absent=True)
    _save('content_provenance', b.t['content_provenance'], lambda r: (r['seed_table'], r['seed_row_key']),
          keep_absent=True)
    return {'events': sum(1 for r in b.t['event'] if _owned_event(r['event_id'])),
            'lines': sum(1 for r in b.t['event_line'] if _owned_event(r['event_id'])),
            'options': sum(1 for r in b.t['choice_option'] if _owned_event(r['event_id'])),
            'effects': b.next_effect - ID_BASE, 'conditions': b.next_cond - ID_BASE,
            'gates': b.gates, 'gatedOptions': gated_options, 'approvedLines': len(b.applied)}


def canonical_key(line_id, tier=None):
    """content_provenance.seed_row_key (canonical JSON of the primary key, INGEST_SPEC section 7)."""
    obj = {'line_id': line_id} if tier is None else {'line_id': line_id, 'speech_tier': tier}
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


KNOWN_INTENTS = {json.loads(l)['intent_id'] for l in (SEED / 'option_intent.jsonl').read_text().splitlines() if l.strip()}
B6_LABEL = {'a': '(학교 호수 산책을 권한다.)', 'b': '(도서관에서 같이 책 읽자고 한다.)', 'c': '(잘 가, 다음에 보자고 한다.)'}


def _focus_sources():
    """eventID -> the calculator template's @focus rule ({'fromBeat': 'm03.b5', 'byOption': ...})."""
    from .model import DESIGN
    template = json.loads((DESIGN / 'first-month.event.json').read_text())
    focus = template['template'].get('derivedSlots', {}).get('@focus')
    return {template['event']['eventID']: focus} if focus else {}


FOCUS_FROM = _focus_sources()


def _fixture_event(event_id):
    from .model import registered_events
    return next(e for e in registered_events() if e['eventID'] == event_id)


def _fixture_beats(event_id):
    return _fixture_event(event_id)['beats']
