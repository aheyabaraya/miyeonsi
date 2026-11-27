"""Bounded annual legal-play witnesses. Never repairs or injects RunState.

Schedules are input commands, not ending fixtures. Every run begins with
new_run and every later state is the result of execute. Choice selection uses
explicit authored effects/IDs rather than first-option ordering.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DRAFT_ROOT = ROOT.parent / 'phase3-saeyan-year'
if str(ROOT / 'game') not in sys.path:
    sys.path.insert(0, str(ROOT / 'game'))
import p2_core as core

DRAFT = json.loads((DRAFT_ROOT / 'data/saeyan-year.draft.json').read_text())
BUDGET = json.loads((DRAFT_ROOT / 'qa/MBTI_BUDGET.json').read_text())
# Scene-fill adds one mandatory-only day (2024-10-24, the October prototype event) to the draft calendar.
SCENE_FILL_DATES = ['2024-10-24']
CALENDAR_DATES = sorted(BUDGET['calendarDates'] + SCENE_FILL_DATES)
AUTHORED = {event['id']: event for event in DRAFT['events']}
# Seed-authored events added after the draft froze (scene-fill p3.common.opening_gate):
# the oracle reads them from the exported year, which is seed-generated and byte-checked.
YEAR_RAW = json.loads((ROOT / 'game/data/year.json').read_text())
AUTHORED.update({event['id']: event for event in YEAR_RAW['events'] if event['id'] not in AUTHORED})
SCENE_FILL_EVENTS = {event['id'] for event in YEAR_RAW['events'] if event.get('sceneInfo')}
GATE_DATE = '2024-10-25'
LAST_ACTIVITY_DATE = '2025-01-17'
FINAL_DATE = '2025-02-14'
CAST = 'cast.01'
ROUTE = 'route.01'
ALL_RUNS = []
AUDIT_ASSERTIONS = 0
CHOICE_BRANCHES = []
CONDITION_OUTCOMES = {}


def check(condition, message):
    global AUDIT_ASSERTIONS
    AUDIT_ASSERTIONS += 1
    if not condition:
        raise AssertionError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def load_catalog():
    """The annual year catalog for the legal-play witness suite (test_year_paths).

    F83 (2026-11-27): the witness ledgers replay the frozen pre-F83 51-event budget
    (qa/MBTI_BUDGET.json, where the `gt` witnesses reach 80 on 2024-08-23, the F26 early 80).
    The affection cap makes those ledgers unreachable by design, so this suite runs with
    rules.affectionCap off. The cap is covered by tests/phase9/test_affection_cap.py and the
    calculator (R3/R9); other walkers (L.annual(), L.format5()) keep the cap on."""
    raw = json.loads((ROOT / 'game/data/year.json').read_text())
    raw['rules'].pop('affectionCap', None)
    return core.compile_catalog(raw)


def without_departures(raw):
    """Catalog with the F16 departure rules off (no dropout, no checkpoints).

    For tests about something else (memory callbacks, speech tiers, save backfill) whose scripted
    choices would otherwise end the year early by design (two bad conclusions in a row, May/July
    checkpoints). Conclusions (rules.eventOutcome) stay on."""
    raw = copy.deepcopy(raw)
    raw['rules'].pop('dropout', None)
    for event in raw['events']:
        event.pop('checkpoint', None)
    return core.compile_catalog(raw)


def activity_id(action):
    if action.startswith('a') and action[1:].isdigit():
        return 'p3.saeyan.' + action
    if action.startswith('b') and action[1:].isdigit():
        return 'p3.naingi.' + action
    return {'archive': 'p3.investigate.archive', 'recording': 'p3.investigate.recording',
            'current-interference': 'p3.investigate.current'}[action]


def witness(initial=0, comparison='gt', group='minimumCombinedWitnesses'):
    return copy.deepcopy(next(row for row in BUDGET[group]
                              if row['initial'] == initial and row['comparison'] == comparison))


def schedule_for(row):
    return {day['date']: [activity_id(action) for action in day['optionalActions']]
            for day in row['schedule']}


def affection_delta(option, cast=CAST, state=None):
    # The planner drives the Saeyan route; guest-heroine (cast.04) affection is not its target.
    # With a state, guarded effects (scene-fill `when`) count only when the guard holds.
    return sum(effect['amount'] for effect in option.get('effects', [])
               if effect['kind'] == 'affection' and effect.get('gameCastID', cast) == cast
               and (state is None or independent_condition(effect.get('when'), state)))


def bond_delta(option):
    return sum(effect['amount'] for effect in option.get('effects', []) if effect['kind'] == 'bond')


def pick_option(state, catalog, outcome='happy', main_policy='positive', bond_policy='positive', overrides=None):
    node = core.current_node(state, catalog)
    options = [o for o in node['options'] if core.evaluate(o.get('requires'), state, catalog)]
    event_id = node['eventID']
    override = (overrides or {}).get(event_id)
    if override:
        return next(o for o in options if o['id'] == override or o['id'].endswith('.choice.' + override))
    if event_id in SCENE_FILL_EVENTS:
        # Scene-fill events (seed-authored) keep the annual Saeyan QA budget unchanged: take the
        # option that leaves Saeyan's affection alone. Their own paths are walked in
        # tests/phase9/test_scene_fill_flow.py.
        return min(options, key=lambda o: (abs(affection_delta(o)), o.get('displayOrder', 0), o['id']))
    if event_id == 'p3.saeyan.finale':
        suffix = 'identify' if outcome == 'happy' else 'unresolved'
        return next(o for o in options if o['id'].endswith('.' + suffix))
    if any(effect['kind'] == 'affection' for option in options for effect in option.get('effects', [])):
        policy = main_policy
        if policy in ('postneutral', 'postnegative'):
            policy = ('neutral' if policy == 'postneutral' else 'negative') if (
                catalog['events'][event_id]['type'] == 'mandatory' and core.date_for(state, catalog) >= GATE_DATE
            ) else 'positive'
        target = {'positive': max, 'negative': min}.get(policy)
        if target:
            value = target(affection_delta(o) for o in options)
        else:
            value = 0
        return next(o for o in options if affection_delta(o) == value)
    if any(effect['kind'] == 'bond' for option in options for effect in option.get('effects', [])):
        value = max(bond_delta(o) for o in options) if bond_policy == 'positive' else 0
        return next(o for o in options if bond_delta(o) == value)
    return options[0]


def independent_condition(condition, state):
    """Small direct oracle over authored condition vocabulary, separate from reducer."""
    if condition is None:
        return True
    kind = condition['kind']
    if kind == 'all':
        return all(independent_condition(child, state) for child in condition['conditions'])
    if kind == 'any':
        return any(independent_condition(child, state) for child in condition['conditions'])
    if kind == 'not':
        return not independent_condition(condition['condition'], state)
    if kind == 'flag':
        flags = state['flags'] if condition['scope'] == 'world' else state['relationships'][condition['gameCastID']]['flags']
        return flags.get(condition['id'], False) == condition.get('value', True)
    if kind == 'clue':
        return (condition['id'] in state['mystery']['clues']) == condition.get('value', True)
    if kind == 'completedEvent':
        return (condition['id'] in state['completedEvents']) == condition.get('value', True)
    if kind == 'choiceMade':
        # The transcript keeps a recent window only; choicesMade keeps every chosen option ID.
        made = any(row['id'] == condition['id'] for row in state['transcript']) or condition['id'] in state.get('choicesMade', [])
        return made == condition.get('value', True)
    if kind == 'eventOutcome':
        # F16: running total of the live event for that heroine, thresholds from the exported rules
        # (independent of the reducer's helper).
        oid = (state.get('cursor') or {}).get('occurrenceID')
        occurrence = state['occurrences'].get(oid) if oid else None
        row = (occurrence or {}).get('track', {}).get(condition['gameCastID']) if occurrence and not occurrence['completed'] else None
        total = row['deltaSum'] if row else 0
        rule = YEAR_RAW['rules']['eventOutcome']
        outcome = 'good' if total >= rule['goodMinSum'] else 'bad' if total <= rule['badMaxSum'] else 'same'
        return outcome == condition['outcome']
    if kind == 'affectionAtLeast':
        return state['relationships'][condition['gameCastID']]['affection'] >= condition['value']
    if kind == 'bondAtLeast':
        return state['buddy']['bond'] >= condition['value']
    if kind == 'endingReason':
        return (state.get('ending') or {}).get('reason') == condition['value']
    if kind == 'routeLocked':
        return bool(state['route']['chosenRouteID']) == condition.get('value', True)
    raise AssertionError('Uncovered authored condition: ' + kind)


def independently_available(state, event, catalog):
    """Oracle uses immutable authoring availability, not runtime filtering."""
    if state['mode'] != 'agenda' or event['type'] != 'activity':
        return False
    date = core.date_for(state, catalog)
    rule = AUTHORED[event['id']]['availability']
    entry = next(day for day in DRAFT['calendarEntries'] if day['date'] == date)
    if not entry['allowActivities'] or state['calendar']['activitySpent'] + 1 > entry['activityBudget']:
        return False
    if not rule['notBefore'] <= date <= rule['notAfter']:
        return False
    if any(o['eventID'] == event['id'] for o in state['occurrences'].values()):
        return False
    cid = event['gameCastID']
    if rule.get('requiresIntroduction') and not state['relationships'][cid]['flags'].get('introduced'):
        return False
    if rule.get('requiresWorldFlag') and not state['flags'].get(rule['requiresWorldFlag']):
        return False
    if not set(rule.get('prerequisiteEventIDs', [])) <= set(state['completedEvents']):
        return False
    if rule.get('requiresSelectedRouteID') and state['route']['chosenRouteID'] != rule['requiresSelectedRouteID']:
        return False
    if cid is not None and state['route']['chosenGameCastID'] not in (None, cid):
        return False
    return True


class LegalRun:
    def __init__(self, catalog, label, initial=0, comparison='gt', schedule=None,
                 outcome='happy', main_policy='positive', bond_policy='positive', overrides=None,
                 decline=False, retain_choices=False):
        self.catalog = catalog
        self.label = label
        self.initial = initial
        self.comparison = comparison
        self.schedule = copy.deepcopy(schedule or {})
        self.outcome = outcome
        self.main_policy = main_policy
        self.bond_policy = bond_policy
        self.overrides = overrides or {}
        self.decline = decline
        self.state = core.new_run(catalog, '검수', label, mbti='ENTJ',
                                  profile_id='qa.initial.' + str(initial), comparison=comparison)
        self.commands = []
        self.day_states = {}
        self.gate_state = None
        self.finale_state = None
        self.event_start_states = {}
        self.choice_states = {} if retain_choices else None
        self.event_transcripts = {}
        self.entered_dates = []
        self.activities = []
        self.rests = 0
        self._observed_event = None
        self._agenda_seen = set()
        self._terminal_recorded = False
        self._last_observed_revision = None
        check(core.affection(self.state, CAST) == initial, label + ': fresh initial affection')
        check(self.state['buddy']['bond'] == 0, label + ': fresh bond')
        check(self.state['candidateComparison'] == comparison, label + ': explicit comparison')

    def command(self):
        state, catalog = self.state, self.catalog
        mode = state['mode']
        if mode == 'calendar':
            return core.command_for(state, 'begin')
        if mode == 'night':
            return core.command_for(state, 'next_day')
        if mode == 'story':
            node = core.current_node(state, catalog)
            if node['kind'] == 'choice':
                option = pick_option(state, catalog, self.outcome, self.main_policy, self.bond_policy, self.overrides)
                return core.command_for(state, 'choose', option['id'])
            return core.command_for(state, 'advance')
        if mode == 'boundary':
            candidates = core.query_route_candidates(state, catalog)
            if self.decline or not candidates['eligible']:
                return core.command_for(state, 'decline')
            return core.command_for(state, 'lock_route', ROUTE,
                                    boundaryID=candidates['boundaryID'], gameCastID=CAST)
        if mode == 'agenda':
            date = core.date_for(state, catalog)
            position = state['calendar']['activitySpent']
            activities = self.schedule.get(date, [])
            if position < len(activities):
                event_id = activities[position]
                check(event_id in {e['id'] for e in core.available_events(state, catalog)},
                      self.label + ': scheduled activity is unavailable: ' + date + '/' + event_id)
                return core.command_for(state, 'activity', event_id)
            return core.command_for(state, 'rest')
        raise AssertionError('No command for ' + mode)

    def observe(self):
        state, catalog = self.state, self.catalog
        if self._last_observed_revision == state['revision']:
            return
        self._last_observed_revision = state['revision']
        date = core.date_for(state, catalog)
        if not self.entered_dates or self.entered_dates[-1] != date:
            self.entered_dates.append(date)
        if state['mode'] == 'boundary' and self.gate_state is None:
            self.gate_state = state
            check(date == GATE_DATE, self.label + ': gate date')
            check('p3.common.exam' in state['completedEvents'], self.label + ': gate after exam')
            check('p3.saeyan.entry' not in state['completedEvents'], self.label + ': gate before entry')
            check(state['calendar']['activitySpent'] == 0, self.label + ': gate before October activities')
        if state['mode'] == 'agenda':
            self.day_states.setdefault(date, state)
            key = (date, state['calendar']['activitySpent'])
            if key not in self._agenda_seen:
                self._agenda_seen.add(key)
                expected = {e['id'] for e in catalog['events'].values() if independently_available(state, e, catalog)}
                actual = {e['id'] for e in core.available_events(state, catalog)}
                check(actual == expected, self.label + ': independent availability mismatch on ' + date)
                check(date <= LAST_ACTIVITY_DATE, self.label + ': activity deadline')
        if state['mode'] == 'story':
            node = core.current_node(state, catalog)
            event_id = node['eventID']
            if event_id not in self.event_start_states:
                self.event_start_states[event_id] = state
            if node['kind'] == 'choice' and self.choice_states is not None:
                # F16 multi-beat events hold one choice per beat: key those by choice node ID.
                self.choice_states.setdefault(node['id'] if node.get('beat') and node['beat'] != 'b0' else event_id, state)
            if node['kind'] == 'choice' and event_id == 'p3.saeyan.finale':
                self.finale_state = state
            if node['kind'] == 'complete':
                self.verify_conditional_transcript(event_id)
            if node['kind'] == 'dialogue':
                check(independent_condition(node.get('condition'), state), self.label + ': shown false conditional')
                self.event_transcripts.setdefault(event_id, []).append(node['id'])

    def verify_conditional_transcript(self, event_id):
        event = AUTHORED[event_id]
        shown = set(self.event_transcripts.get(event_id, []))
        for reason, lines in event.get('reasonVariantLines', {}).items():
            expected = self.state['ending']['reason'] == reason
            for line in lines:
                check((line['id'] in shown) == expected, self.label + ': ending reason variant ' + line['id'])
                CONDITION_OUTCOMES.setdefault(line['id'], set()).add(expected)
        for section, state in [('lines', self.event_start_states[event_id]), ('after', self.state)]:
            for line in event.get(section, []):
                condition = line.get('condition')
                expected = independent_condition(condition, state)
                check((line['id'] in shown) == expected,
                      self.label + ': conditional transcript mismatch ' + line['id'])
                if condition:
                    CONDITION_OUTCOMES.setdefault(line['id'], set()).add(expected)

    def step(self):
        self.observe()
        before = self.state
        command = self.command()
        after, status = core.execute(before, self.catalog, command)
        check(status == 'Committed', self.label + ': committed transition')
        check(after is not before, self.label + ': immutable reducer result')
        check(after['revision'] == before['revision'] + 1, self.label + ': one revision per command')
        check(0 <= core.affection(after, CAST) <= 100 and 0 <= after['buddy']['bond'] <= 100,
              self.label + ': clamped relationship values')
        check(set(before['completedEvents']) <= set(after['completedEvents']), self.label + ': completion monotonicity')
        if command['kind'] in ('activity', 'rest'):
            check(after['calendar']['activitySpent'] == before['calendar']['activitySpent'] + 1,
                  self.label + ': atomic slot cost')
            if command['kind'] == 'activity':
                self.activities.append((core.date_for(before, self.catalog), command['itemID']))
            else:
                self.rests += 1
        if command['kind'] == 'next_day':
            check(after['calendar']['activitySpent'] == 0, self.label + ': daily budget reset')
            check(not after['calendar']['completedOccurrencesToday'], self.label + ': daily receipts reset')
        self.commands.append(command)
        self.state = after
        return after

    def run_until(self, predicate, max_commands=2000):
        for _ in range(max_commands):
            self.observe()
            if predicate(self.state):
                return self.state
            if self.state['mode'] == 'ending':
                raise AssertionError(self.label + ': ended before requested checkpoint')
            self.step()
        raise AssertionError(self.label + ': bounded driver exceeded ' + str(max_commands) + ' commands')

    def finish(self):
        self.run_until(lambda state: state['mode'] == 'ending')
        self.verify_terminal()
        if not self._terminal_recorded:
            ALL_RUNS.append(self.report())
            self._terminal_recorded = True
        return self.state

    def verify_terminal(self):
        state, catalog = self.state, self.catalog
        check(state['endingSeen'] is True, self.label + ': reached ending completion')
        ending_event = state['ending']['eventID']
        if ending_event == 'p3.common.ending.early_close':
            if state['ending']['reason'] == 'all_departed':
                # F16 runtime (RC12): every route heroine was dropped or cut at an event completion
                # (dropout or the May/July checkpoint), so the year closes before the gate.
                check(core.date_for(state, catalog) <= GATE_DATE, self.label + ': departure close before gate')
                check(all(state['relationships'][r['gameCastID']]['flags'].get('dropped') or
                          state['relationships'][r['gameCastID']]['flags'].get('cut')
                          for r in catalog['routes'].values() if r.get('runtimeEnabled')),
                      self.label + ': departure close needs every route heroine gone')
            else:
                check(core.date_for(state, catalog) == GATE_DATE, self.label + ': early close date')
            check(state['route']['chosenRouteID'] is None, self.label + ': early close no route')
            check('p3.saeyan.finale' not in state['completedEvents'], self.label + ': early close no finale')
        else:
            check(core.date_for(state, catalog) == FINAL_DATE, self.label + ': terminal date')
            check(state['route']['chosenRouteID'] == ROUTE, self.label + ': route retained')
            check(state['calendar']['activitySpent'] == 0, self.label + ': final zero budget')
            check(core.activity_budget(state, catalog) == 0, self.label + ': actual final budget zero')
            check(core.available_events(state, catalog) == [], self.label + ': final no activities')
            check(self.entered_dates == CALENDAR_DATES, self.label + ': all %d dates visited' % len(CALENDAR_DATES))
            # Policy B is an explicit comparison-only test policy, not production approval.
            aff, bond = core.affection(state, CAST), state['buddy']['bond']
            identity = state['flags'].get('identity_revealed', False)
            expected = 'happy' if aff == 100 and identity else ('hidden' if aff == 100 and bond == 100 and not identity else 'bad')
            check(ending_event == 'p3.saeyan.ending.' + expected, self.label + ': B truth table')
        event_ids = [row['eventID'] for row in state['occurrences'].values() if row['eventID']]
        check(len(event_ids) == len(set(event_ids)), self.label + ': all events once per run')
        check(sum(row['cost'] for row in state['occurrences'].values()) == len(self.activities) + self.rests,
              self.label + ': exact cost receipts')
        check(len(self.activities) + self.rests <= 26, self.label + ': annual 26-slot capacity')
        for entry in DRAFT['calendarEntries']:
            cost = sum(o['cost'] for o in state['occurrences'].values() if o['entryID'] == entry['id'])
            check(cost <= entry['activityBudget'], self.label + ': authored per-date budget')

    def report(self):
        state = self.state
        return {'label': self.label, 'freshStart': True, 'stateInjection': False,
                'initial': self.initial, 'comparison': self.comparison,
                'requestedOutcome': self.outcome, 'endingEvent': state['ending']['eventID'],
                'mainPolicy': self.main_policy, 'bondPolicy': self.bond_policy,
                'affection': core.affection(state, CAST), 'bond': state['buddy']['bond'],
                'identity': state['flags'].get('identity_revealed', False),
                'gateAffection': core.affection(self.gate_state, CAST) if self.gate_state else None,
                'commands': len(self.commands), 'activities': self.activities, 'restSlots': self.rests,
                'datesVisited': self.entered_dates, 'completedEvents': len(state['completedEvents']),
                'stateDigest': digest(state)}


def finish_event(state, catalog, option_id=None):
    """Legal suffix from a previously captured legal checkpoint."""
    event_id = state['cursor']['eventID']
    for _ in range(150):
        node = core.current_node(state, catalog)
        if state['mode'] != 'story' or state['cursor']['eventID'] != event_id:
            return state
        if node['kind'] == 'choice':
            option = option_id or pick_option(state, catalog)['id']
            command = core.command_for(state, 'choose', option)
        else:
            command = core.command_for(state, 'advance')
        state, status = core.execute(state, catalog, command)
        check(status == 'Committed', 'legal event suffix commit')
    raise AssertionError('Event suffix exceeded bound: ' + event_id)
