"""Scene-fill lines -> seed rows (Founder 2026-11-26: every line of the 4 prototype events in the game).

The runtime plays one decision per game event, so each scene of a prototype event becomes one
mandatory game event on the same calendar day: entry (no choice), one event per beat (one choice),
and the wrap-up (no choice, 나인기 conclusions). Beat events of one month form an outcome group;
wrap-up lines read the F16 conclusion of that group (condition `groupOutcome`, seed 13).

Scores are the rule values from the calculator fixtures (pole letters, authored values, type traps).
Memory reads and "the heroine you walked with" use effect `when` guards (seed 13) on
`choiceMade` / `completedEvent`. Stage beats (`stageBeat` in the calculator fixture, EV30/EV31: one per
event) get `template_beat.stage_split = 1`. A heroine present in a prototype event who is not yet
`introduced` by an earlier seed event (p3.saeyan.meet introduces cast.01 and cast.04 on 3/8) gets the
relationship flag `introduced` when that event's wrap-up scene completes (F39: the first meeting ends
with the event; 나츠 cast.08 on 3/29). Known simplifications (documented in the scene-fill README §10):
all three heroines present in every scene listed with them (no ladder presence), no emotion shifts.

Rerunnable: rows it owns are removed first (event IDs `p3.common.m03|m05|m07|m10.*`, the earlier
`p3.common.opening_gate`, condition/effect IDs >= 10000).
Usage (repo root): python3 -m db.tools.eventsys seed-scenes
"""
import json
from .model import ROOT

SEED = ROOT / 'db/seed'
SCENE_DIR = ROOT / 'docs/design/scene-fill'
OWNED_PREFIXES = ('p3.common.m03.', 'p3.common.m05.', 'p3.common.m07.', 'p3.common.m10.', 'p3.common.opening_gate')
ID_BASE = 10000
SLOT_CAST = {'@main': 'cast.01', '@a': 'cast.04', '@b': 'cast.08'}
SPEAKER_CAST = {'saeyan': 'cast.01', 'lua': 'cast.04', 'natsu': 'cast.08'}
WEATHER_KO = {'clear': '맑음', 'cloudy': '흐림', 'windy': '바람', 'rain': '비', 'after_rain': '비 갠 뒤', 'snow': '눈'}
MONTH = {'ev.2024-03.opening': ('m03', 'p3.cal.2024-03-29', 'after'), 'ev.2024-05.festival': ('m05', 'p3.cal.2024-05-24', 'after'),
         'ev.2024-07.summer': ('m07', 'p3.cal.2024-07-19', 'after'), 'ev.2024-10.exam': ('m10', 'p3.cal.2024-10-24', 'after')}
# October gets its own calendar day (the day before the midterm), so saves taken on 10/25 keep
# their mandatory-event positions (inserting before the exam would shift them).
OWNED_ENTRY = {'entry_id': 'p3.cal.2024-10-24', 'date': '2024-10-24', 'title': '2024-10-24 · 연간 개발 검증',
               'scene_id': 'bg.library.study_room.autumn_afternoon', 'allow_activities': 0, 'activity_budget': 0,
               'time_meaning': 'mandatory sequence (scene-fill October, 10/24 afternoon to 10/25 morning) then dorm-night',
               'gap_text_draft': '가을 수업이 이어졌다. 다음 장면은 중간고사 전날 오후다.',
               'gap_must_not_imply': 'no unvisited specific shared activity, romantic decision, evidence acquisition or numeric reward occurs offscreen'}
# act.since.<month>: Saeyan activities that open on or after that common event (approximation, README §10).
ACT_SINCE = {'act.since.m03': {'cast.01': ['p3.saeyan.a03', 'p3.saeyan.a04', 'p3.saeyan.a05']},
             'act.since.m05': {'cast.01': ['p3.saeyan.a06', 'p3.saeyan.a07']}}


def _load(name):
    return [json.loads(l) for l in (SEED / (name + '.jsonl')).read_text().splitlines() if l.strip()]


def _save(name, rows, key):
    rows = sorted(rows, key=key)
    (SEED / (name + '.jsonl')).write_text(''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rows))


def _cast_tokens(text):
    for slot, cid in SLOT_CAST.items():
        text = text.replace('{slot:' + slot, '{cast:' + cid)
    return text


def _owned_event(eid):
    return eid is not None and eid.startswith(OWNED_PREFIXES)


owned_event = _owned_event   # public: simulate.py skips these year.json copies (fixture plays them)


class Builder:
    def __init__(self):
        self.t = {n: _load(n) for n in ('event', 'template_beat', 'calendar_slot', 'event_cast_binding', 'event_line',
                                         'choice', 'choice_option', 'effect', 'condition', 'calendar_entry')}
        self.t['calendar_entry'] = [r for r in self.t['calendar_entry'] if r['entry_id'] != OWNED_ENTRY['entry_id']] + [dict(OWNED_ENTRY)]
        opts = {r['option_id'] for r in self.t['choice_option'] if _owned_event(r['event_id'])}
        for name in ('event', 'template_beat', 'event_cast_binding', 'event_line', 'choice', 'choice_option'):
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
        self.next_cond = ID_BASE
        self.next_effect = ID_BASE
        self.display = max(r['display_order'] for r in self.t['event']) + 1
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
        """spec: ('choice', option) | ('done', event) | ('any', [specs]) | ('group', cast, group, outcome)."""
        if spec is None:
            return None
        return self._cond(spec, None, 0)

    def _cond(self, spec, parent, seq):
        kind = spec[0]
        if kind == 'choice':
            return self._cond_row('choiceMade', parent, seq, option_id=spec[1], bool_value=1)
        if kind == 'done':
            return self._cond_row('completedEvent', parent, seq, event_id=spec[1], bool_value=1)
        if kind == 'group':
            return self._cond_row('groupOutcome', parent, seq, cast_id=spec[1], parameter=spec[2], text_value=spec[3])
        if kind == 'any':
            kids = spec[1]
            if len(kids) == 1:
                return self._cond(kids[0], parent, seq)
            cid = self._cond_row('any', parent, seq)
            for i, kid in enumerate(kids):
                self._cond(kid, cid, i)
            return cid
        raise ValueError(spec)

    # rows -----------------------------------------------------------------------------------------
    def effect(self, option_id, cast, amount, when=None):
        self.t['effect'].append({'effect_id': self.next_effect, 'option_id': option_id, 'on_complete_event_id': None,
                                 'seq': len([e for e in self.t['effect'] if e['option_id'] == option_id]),
                                 'kind': 'affection', 'scope': None, 'cast_id': cast, 'amount': amount,
                                 'world_flag_id': None, 'relationship_flag_id': None, 'clue_id': None, 'value': None,
                                 'when_condition_id': self.cond(when)})
        self.next_effect += 1

    def line(self, eid, section, option_id, seq, speaker, text, when=None, suffix=None):
        base = option_id if option_id else eid
        lid = f'{base}.line.{seq + 1:03d}'
        self.t['event_line'].append({'line_id': lid, 'event_id': eid, 'section': section, 'option_id': option_id,
                                     'reason_variant': None, 'seq': seq, 'speaker_id': speaker, 'text': text,
                                     'base_tier': None, 'emotion_tag': None, 'stage': None, 'text_key': lid,
                                     'condition_id': self.cond(when)})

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

    def event(self, eid, title, scene, month_event, active, targets, group, kind, stage_split=0):
        extra = json.loads(json.dumps(self.template_extra))
        extra['beatContract'] = ['scene-fill ' + scene['sceneID'] + ' (situation text: purpose)']
        extra['status']['authored'] = 'draft_lines_voice_check_pending'
        extra['sourceIDs'] = ['source.original.design', 'docs/design/scene-fill/scenes.json#' + scene['sceneID'],
                              'docs/design/scene-fill/lines/' + month_event['eventID'] + '.json']
        extra['presentationContract'] = {'reuseExistingScene': None, 'lightingIsClock': True, 'clockLabel': scene['clock'],
                                         'doNotWrite': '선택·점수·기억을 본문에서 사실로 단정', 'portraits': 'final portraits, static'}
        place = scene['location']['nameKo'] + (' 앞' if scene['location']['nameKo'] == '정문' else '')
        extra['sceneInfo'] = {'sceneID': scene['sceneID'], 'date': scene.get('date', month_event['date']),
                              'weather': WEATHER_KO[scene['weather']], 'clock': scene['clock'], 'place': place}
        if group:
            extra['outcomeGroup'] = group
        date = MONTH[month_event['eventID']][1][-10:]
        self.t['event'].append({'event_id': eid, 'title': title, 'type': 'mandatory', 'cast_id': None,
                                'repeat_policy': 'mandatory-once', 'scene_id': scene['background'],
                                'purpose': _cast_tokens(scene['situationKo']), 'display_order': self.display,
                                'not_before': date, 'not_after': date, 'requires_introduction': 0,
                                'requires_world_flag_id': None, 'requires_selected_route_id': None, 'open_condition_id': None,
                                'resolved_ending_id': None, 'activity_cost': None, 'extra_json': extra})
        self.display += 1
        self.t['template_beat'].append({'beat_id': eid + '.b0', 'event_id': eid, 'order_key': 0, 'title': scene['location']['spot'],
                                        'stage_split': stage_split,  # fixture stageBeat (EV30/EV31)
                                        'location_id': None, 'season': scene['season'], 'weather': scene['weather'],
                                        'time_of_day': scene['timeOfDay'], 'situation_tag_id': None,
                                        'focus_from_beat_id': None, 'note': 'scene-fill ' + kind + ' ' + scene['sceneID'] + (
                                            ' trap ' + (scene.get('choiceAxis') or {}).get('situationTag') + ' baked into effects (type_trap)'
                                            if (scene.get('choiceAxis') or {}).get('situationTag') else ''),
                                        'source': 'docs/design/scene-fill/scenes.json'})
        seq = 0
        for cid in active:
            self.t['event_cast_binding'].append({'event_id': eid, 'cast_id': cid, 'role': 'active', 'seq': seq}); seq += 1
        for i, cid in enumerate(targets):
            self.t['event_cast_binding'].append({'event_id': eid, 'cast_id': cid, 'role': 'effect_target', 'seq': i})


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


def build():
    scenes = json.loads((SCENE_DIR / 'scenes.json').read_text())
    art = json.loads((SCENE_DIR / 'art.json').read_text())['scenes']
    audio = json.loads((SCENE_DIR / 'audio.json').read_text())['scenes']
    audio_paths = {r['asset_id']: r['path'] for r in _load('asset_revision') if r['asset_id'].startswith('asset.audio.')}
    table = json.loads((SCENE_DIR / 'lines/score-table.json').read_text())
    b = Builder()
    slots = {}
    favor = {}          # 'm03.b5' -> {cast: option_id}
    first_meetings = []  # (date, wrap-up event, present heroines) per prototype event
    for ev in scenes['events']:
        prefix, entry_id, where = MONTH[ev['eventID']]
        lines = {s['sceneID']: s for s in json.loads((SCENE_DIR / 'lines' / (ev['eventID'] + '.json')).read_text())['scenes']}
        beats = {r['beatID']: r for r in table[ev['eventID']]}
        group = 'p3.common.' + prefix
        order = []
        meets = set()       # heroines present in any scene of this event
        for scene in ev['scenes']:
            sid = scene['sceneID']
            scene['background'] = art[sid]['background']
            kind = scene['kind']
            eid = f'p3.common.{prefix}.' + ('entry' if kind == 'entry' else 'end' if kind == 'ending' else sid.split('.')[1])
            order.append(eid)
            src = lines[sid]
            present = [SLOT_CAST[s] for s in scene['present'] if s in SLOT_CAST]
            title = ev['title'] + ' · ' + scene['location']['spot']
            if kind == 'beat' and scene['present'] == ['@focus']:
                active, targets = [], ['cast.01', 'cast.04', 'cast.08']
            elif kind == 'ending':
                active, targets = [], ['cast.01', 'cast.04', 'cast.08']
            else:
                active, targets = present, (present if kind == 'beat' else [])
            fixture_beat = next(x for x in _fixture_beats(ev['eventID']) if x['beatID'] == sid) if kind == 'beat' else None
            b.event(eid, title, scene, ev, active, targets, group if kind == 'beat' else None, kind,
                    stage_split=1 if fixture_beat and fixture_beat.get('stageBeat') else 0)
            if sid in audio:
                sound = json.loads(json.dumps(audio[sid]))
                for channel in ('bgm', 'ambience'):
                    if isinstance(sound.get(channel), dict):
                        sound[channel]['path'] = audio_paths[sound[channel]['audioID']]
                b.t['event'][-1]['extra_json']['audio'] = sound
            video = art[sid].get('video')
            if video:   # collab art.video: background loop or one-time cut-in (game/video/...)
                b.t['event'][-1]['extra_json']['video'] = {'path': video['path'], 'mode': video['mode']}
            meets.update(present)
            seq = 0
            focus_when = {}
            if 'linesByFocus' in src:
                focus_when = {c: ('choice', favor['m03.b5'][c]) for c in src['linesByFocus']}
                for cid, rows in src['linesByFocus'].items():
                    for r in rows:
                        b.line(eid, 'body', None, seq, r['speaker'], r['text'], when=focus_when[cid]); seq += 1
            for r in src.get('lines', []):
                b.line(eid, 'body', None, seq, r['speaker'], r['text']); seq += 1
            if kind == 'ending':
                for cid, outcomes in src['conclusions'].items():
                    for outcome in ('good', 'same', 'bad'):
                        b.line(eid, 'body', None, seq, 'naingi', outcomes[outcome], when=('group', cid, group, outcome)); seq += 1
                continue
            if kind != 'beat':
                continue
            beat = beats[sid]
            b.t['choice'].append({'event_id': eid, 'beat_id': eid + '.b0', 'choice_id': eid + '.decision',
                                  'prompt': src['prompt'], 'choice_family': fixture_beat['options'][0].get('family', 'personality')
                                  if fixture_beat['options'][0].get('family') in ('personality', 'authored', 'memory') else 'authored'})
            favor[sid] = {}
            for i, (opt, score, fopt) in enumerate(zip(src['options'], beat['options'], fixture_beat['options'])):
                oid = f'{eid}.choice.{opt["key"]}'
                label = opt['text'] if 'textByFocus' not in opt else B6_LABEL[opt['key']]
                intent = fopt.get('intent')
                if intent and fixture_beat.get('situation') and (fixture_beat['situation'] + '.' + intent) not in KNOWN_INTENTS:
                    intent = None   # not in the imported intent registry (mbti-criteria owns it); no trap row either
                b.t['choice_option'].append({
                    'option_id': oid, 'event_id': eid, 'beat_id': eid + '.b0', 'display_order': i,
                    'appeal': fopt.get('appeal'), 'intent_id': None,  # trap values are baked into effects; see template_beat.note
                    'favors_slot': fopt.get('favors') if fopt.get('favors') in ('@main', '@a', '@b') else None,
                    'soothe_for_emotion': None, 'flow': 'end_event', 'text': label, 'text_key': oid + '.label',
                    'requires_condition_id': None, 'visible_when_condition_id': None, 'enabled_when_condition_id': None,
                    'response_contract': None,
                    'extra_json': {'nextContract': 'event.after then event.complete',
                                   'effectApplication': 'choose transaction exactly once; re-render/load/replay do not apply',
                                   'authoredDialogueStatus': 'draft_lines_voice_check_pending'}})
                for slot_name, slot_cast in SLOT_CAST.items():
                    if fopt.get('favors') == slot_name or (fopt.get('favors') == '@d' and slot_name in ('@a', '@b')):
                        favor[sid][slot_cast] = oid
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
                if 'textByFocus' in opt:
                    for cid, text in opt['textByFocus'].items():
                        b.line(eid, 'response', oid, rseq, 'player', text, when=focus_when[cid]); rseq += 1
                    for cid, rows in opt['reactionsByFocus'].items():
                        for r in rows:
                            b.line(eid, 'response', oid, rseq, r['speaker'], r['text'], when=focus_when[cid]); rseq += 1
                    continue
                mem = opt.get('memoryLines') or {}
                used = set()
                for r in opt.get('reactions', []):
                    cid = SPEAKER_CAST.get(r['speaker'])
                    if cid in mem and cid not in used:
                        spec = memory_spec(fopt.get('recall') or [], cid, favor)
                        if spec:
                            b.line(eid, 'response', oid, rseq, r['speaker'], mem[cid], when=spec); rseq += 1
                        used.add(cid)
                    b.line(eid, 'response', oid, rseq, r['speaker'], r['text']); rseq += 1
                for cid, text in mem.items():
                    spec = memory_spec(fopt.get('recall') or [], cid, favor)
                    if cid not in used and spec:
                        speaker = {v: k for k, v in SPEAKER_CAST.items()}[cid]
                        b.line(eid, 'response', oid, rseq, speaker, text, when=spec); rseq += 1
        end_event = next(e for e in order if e.endswith('.end'))
        first_meetings.append((MONTH[ev['eventID']][1][-10:], end_event, meets))
        # calendar placement
        slots_today = [r for r in b.t['calendar_slot'] if r['entry_id'] == entry_id]
        others = [r for r in b.t['calendar_slot'] if r['entry_id'] != entry_id]
        existing = [r for r in sorted(slots_today, key=lambda r: r['seq'])]
        new = [{'entry_id': entry_id, 'seq': 0, 'event_id': e, 'milestone_key': None} for e in order]
        merged = (existing + new) if where == 'after' else (new + existing)
        for i, r in enumerate(merged):
            r['seq'] = i
        b.t['calendar_slot'] = others + merged
    # First meetings last, so the earlier generated effect IDs keep their numbers.
    met = set()
    for date, end_event, present in sorted(first_meetings):
        for cid in sorted(present - met - b.introduced_before(date)):
            b.introduce(end_event, cid)
        met |= present
    keys = {'calendar_entry': lambda r: r['entry_id'], 'event': lambda r: r['event_id'], 'template_beat': lambda r: r['beat_id'],
            'calendar_slot': lambda r: (r['entry_id'], r['seq']), 'event_cast_binding': lambda r: (r['event_id'], r['role'], r['cast_id']),
            'event_line': lambda r: r['line_id'], 'choice': lambda r: (r['event_id'], r['beat_id']),
            'choice_option': lambda r: r['option_id'], 'effect': lambda r: r['effect_id'], 'condition': lambda r: r['condition_id']}
    for name, key in keys.items():
        _save(name, b.t[name], key)
    return {'events': sum(1 for r in b.t['event'] if _owned_event(r['event_id'])),
            'lines': sum(1 for r in b.t['event_line'] if _owned_event(r['event_id'])),
            'options': sum(1 for r in b.t['choice_option'] if _owned_event(r['event_id'])),
            'effects': b.next_effect - ID_BASE, 'conditions': b.next_cond - ID_BASE}


KNOWN_INTENTS = {json.loads(l)['intent_id'] for l in (SEED / 'option_intent.jsonl').read_text().splitlines() if l.strip()}
B6_LABEL = {'a': '(학교 호수 산책을 권한다.)', 'b': '(도서관에서 같이 책 읽자고 한다.)', 'c': '(잘 가, 다음에 보자고 한다.)'}


def _fixture_beats(event_id):
    from .model import events
    return next(e for e in events() if e['eventID'] == event_id)['beats']
