"""Saeyan annual QA witness schedules, planned on the current game (F83 re-plan, 2026-11-27).

Reads the exported game catalog (renpy/phase3-year-runtime/game/data/year.json and
narrative/approved-rules.json) and writes the sibling report MBTI_BUDGET.json. Writes nothing else.

A witness is a player plan: which optional activity is played on which calendar day, for one
initial affection (0/30/40) and one gate comparison (gte: 80, gt: 85). The tests replay it with
real commands (renpy/phase3-year-runtime/tests/phase3/paths.py LegalRun): positive choices in
Saeyan's events, the Saeyan-neutral option in the four merged common events, positive bond choices.

Constraints checked for every witness (the current game, not the 2026-10-11 pilot):
- release dates, notAfter, once per run, the daily activity budget, current-interference after
  archive and recording;
- F16 checkpoints: Saeyan at or above the May keep (20) and July keep (40) when those events end;
- F83 pacing window (db/tools/eventsys/window.py): Saeyan's first 80 is not before her window
  (first met 2024-03-08 + 6 months = 2024-09-08), so no day before the window ends at 80 or more;
- the gate (after the October exam, before route entry and the October activities) is exactly
  80 (gte) or 85 (gt); final affection 100 and bond 100.

The arithmetic counts only authored +5 / +10 effects; the replay in the tests is the runtime proof.
Run from anywhere: python3 renpy/phase3-saeyan-year/qa/MBTI_BUDGET_calc.py
"""
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
GAME = ROOT / 'renpy/phase3-year-runtime/game/data'
sys.path.insert(0, str(ROOT))
from db.tools.eventsys import window  # noqa: E402

YEAR_PATH = GAME / 'year.json'
RULES_PATH = GAME / 'narrative/approved-rules.json'
year = json.loads(YEAR_PATH.read_text())
affinity = json.loads(RULES_PATH.read_text())['affinity']
CAST = 'cast.01'
GATE = '2024-10-25'
events = {event['id']: event for event in year['events']}
milestones = year['routes'][0]['milestones']
calendar = year['calendarEntries']
dates = [day['date'] for day in calendar]
budget = {day['date']: day['activityBudget'] if day.get('allowActivities') else 0 for day in calendar}


def mandatory(day):
    return [milestones[eid.split('.', 1)[1]] if eid.startswith('@selected.') else eid for eid in day['mandatoryEvents']]


def best(event_id, kind):
    """Largest authored Saeyan affection or bond change among an event's options."""
    options = (events[event_id].get('choice') or {}).get('options', [])
    return max((sum(e['amount'] for e in o.get('effects', [])
                    if e['kind'] == kind and (kind == 'bond' or e.get('gameCastID') == CAST)) for o in options), default=0)


def merged(event_id):
    """The four merged common events: the witness takes their Saeyan-neutral option."""
    return bool(events[event_id].get('beatChain'))


main_gain = {d: [eid for eid in mandatory(day) if not merged(eid) and best(eid, 'affection') > 0]
             for d, day in zip(dates, calendar)}
bond_gain = {d: sum(best(eid, 'bond') for eid in mandatory(day) if not merged(eid)) for d, day in zip(dates, calendar)}
checkpoint_after = {}   # date -> (event, keepMin); each judging event comes after Saeyan's own event that day
for d, day in zip(dates, calendar):
    for eid in mandatory(day):
        if (events[eid].get('checkpoint') or {}).get('keepMin') is not None:
            checkpoint_after[d] = (eid, events[eid]['checkpoint']['keepMin'])


def short(event_id):
    if event_id.startswith(('p3.saeyan.a', 'p3.naingi.b')):
        return event_id.rsplit('.', 1)[1]
    return {'p3.investigate.archive': 'archive', 'p3.investigate.recording': 'recording',
            'p3.investigate.current': 'current-interference'}[event_id]


activities = [e for e in year['events'] if e['type'] == 'activity']
release = {short(e['id']): e['availability']['notBefore'] for e in activities}
available_through = {short(e['id']): e['availability']['notAfter'] for e in activities}
saeyan_acts = sorted(k for k in release if k[0] == 'a' and k[1:].isdigit())
buddy_acts = sorted(k for k in release if k[0] == 'b' and k[1:].isdigit())
met = next(d for d, day in zip(dates, calendar) for eid in mandatory(day)
           if any(e['kind'] == 'flag' and e.get('id') == 'introduced' and e.get('gameCastID') == CAST
                  for e in events[eid].get('onComplete', [])))
WINDOW = window.opens(met)
pre_main = [d for d in dates if d < GATE and main_gain[d]]
post_main = [d for d in dates if d >= GATE and main_gain[d]]
n_pre = sum(len(main_gain[d]) for d in pre_main)
n_post = sum(len(main_gain[d]) for d in post_main)

# Buddy and investigation days keep the 2026-10-11 pilot plan. Saeyan activities open on the F83 release
# dates (a01 4/19, a02 6/21, a03-a04 9/20, then two per post-gate day). Before the gate a witness takes, in
# this order: activities that open before the window (only as many as keep her under 80), activities that
# open between the window and the gate, then Saeyan's EV16 +5 options in the merged common events
# (`commonChoices`, replayed by paths.LegalRun through the schedule key '@common').
BASE_PLAN = {'2024-02-23': ['archive', 'b01'], '2024-04-19': ['b02'], '2024-05-24': ['recording'],
             '2024-06-21': ['b03'], '2024-08-23': ['b04', 'b05']}
entry_date = {eid: d for d, day in zip(dates, calendar) for eid in mandatory(day)}
def absent_guard(when):
    """A score-focus fallback (+5 only while other heroines are absent) is not a chance on a full stage."""
    if not isinstance(when, dict):
        return False
    return when.get('kind') == 'not' or any(absent_guard(c) for c in when.get('conditions', []))


EV16 = []   # (date, beat node, option): Saeyan's +5 option in each merged-event beat, calendar order
for d, day in zip(dates, calendar):
    for eid in mandatory(day):
        for beat in events[eid].get('beatChain') or []:
            for option in (beat.get('choice') or {}).get('options', []):
                if any(e['kind'] == 'affection' and e.get('gameCastID') == CAST and e['amount'] == 5
                       and not absent_guard(e.get('when')) for e in option.get('effects', [])):
                    EV16.append((d, beat['id'], option['id']))


def is_saeyan(act):
    return act[0] == 'a' and act[1:].isdigit()


def is_buddy(act):
    return act[0] == 'b' and act[1:].isdigit()


def steps_to(target, initial):
    return max(0, math.ceil((target - initial) / 5))


def place(schedule, act, first_day, last_day, front=False):
    """Put `act` on the earliest day in [first_day, last_day) with a free activity slot."""
    for d in dates:
        if first_day <= d < last_day and len(schedule[d]) < budget[d]:
            schedule[d].insert(0, act) if front else schedule[d].append(act)
            return d
    raise AssertionError('no slot for ' + act)


def pre_gate_plan(initial, comparison):
    """Same for every group of one (initial, comparison): the gate is exact and before all post-gate work."""
    target = 80 if comparison == 'gte' else 85
    needed = max(0, steps_to(target, initial) - n_pre)
    room = max(0, (75 - initial) // 5 - sum(len(main_gain[d]) for d in pre_main if d < WINDOW))
    early = [a for a in saeyan_acts if release[a] < WINDOW][:min(room, needed)]
    late = [a for a in saeyan_acts if WINDOW <= release[a] < GATE][:needed - len(early)]
    commons = EV16[:needed - len(early) - len(late)]
    assert len(commons) == needed - len(early) - len(late), (initial, comparison, 'not enough +5 before the gate')
    assert len(early) + sum(1 for d, _, _ in commons if d < WINDOW) <= room, (initial, comparison, 'window')
    return target, early, late, commons


def witness(initial, comparison, conservative=False, all_buddy=False, full=False):
    target, early, late, commons = pre_gate_plan(initial, comparison)
    schedule = {d: list(BASE_PLAN.get(d, [])) for d in dates}
    for act in reversed(early):   # front inserts in reverse keep release order inside a day
        place(schedule, act, release[act], WINDOW, front=True)
    for act in reversed(late):
        place(schedule, act, release[act], GATE, front=True)
    used = set(early) | set(late)
    post_days = [d for d in dates if d >= GATE and budget[d]]
    if not full:
        schedule[post_days[1]].insert(0, 'current-interference')
    gain_after_gate = 0 if conservative else 5 * n_post
    rest = [a for a in saeyan_acts if a not in used]
    post = rest if full else rest[:steps_to(100 - target - gain_after_gate, 0)]
    for act in post:
        place(schedule, act, max(release[act], GATE), '9999')
    if all_buddy:
        for act in ('b06', 'b07'):
            place(schedule, act, release[act], '9999')
    common_gain = {}
    for d, _, _ in commons:
        common_gain[d] = common_gain.get(d, 0) + 5
    affection, bond, seen, logs, first80, gate_value = initial, 0, set(), [], None, None
    used_pre = used_post = 0
    for d in dates:
        before = affection
        if d == GATE:
            gate_value = before   # after the exam (no Saeyan change), before route entry and activities
        for _ in main_gain[d]:
            if not (conservative and d >= GATE):
                affection = min(100, affection + 5)
        affection = min(100, affection + common_gain.get(d, 0))
        bond = min(100, bond + bond_gain[d])
        if d in checkpoint_after:
            event_id, keep = checkpoint_after[d]
            assert affection >= keep, (initial, comparison, 'checkpoint', event_id, affection)
        assert len(schedule[d]) <= budget[d], (d, schedule[d])
        for act in schedule[d]:
            assert act not in seen and release[act] <= d <= available_through[act], (act, d)
            if act == 'current-interference':
                assert {'archive', 'recording'} <= seen
            if is_saeyan(act):
                affection = min(100, affection + 5)
            elif is_buddy(act):
                bond = min(100, bond + 10)
            seen.add(act)
        if first80 is None and affection >= 80:
            first80 = d
        if d < GATE:
            used_pre += len(schedule[d])
        else:
            used_post += len(schedule[d])
        logs.append({'date': d, 'optionalActions': schedule[d], 'affectionBeforeMandatory': before,
                     'affectionAfterDay': affection, 'bondAfterDay': bond,
                     'gateBeforeRouteEntryAndOptionals': gate_value if d == GATE else None})
    assert gate_value == target, (initial, comparison, conservative, gate_value)
    assert first80 is not None and first80 >= WINDOW, (initial, comparison, first80, WINDOW)
    assert affection == 100 and bond == 100 and (full or 'current-interference' in seen)
    assert used_pre <= sum(budget[d] for d in dates if d < GATE) and used_pre + used_post <= sum(budget.values())
    saeyan = [a for a in seen if is_saeyan(a)]
    return {'initial': initial, 'comparison': comparison,
            'kind': 'conservative_zero_postgate_main_gain' if conservative else 'all_twelve_main_positive',
            'saeyanOptionalCount': len(saeyan), 'preGateSaeyanCount': len(early) + len(late),
            'saeyanBeforeWindow': len(early), 'commonChoices': [option for _, _, option in commons],
            'buddyOptionalCount': len([x for x in seen if is_buddy(x)]),
            'investigationCount': len([x for x in seen if not is_saeyan(x) and not is_buddy(x)]),
            'preGateOptionalUsed': used_pre, 'postGateOptionalUsed': used_post, 'annualOptionalUsed': used_pre + used_post,
            'gateAffection': gate_value, 'first80': first80, 'finalAffection': affection, 'finalBond': bond,
            'happyCondition': None if full else
            'Set identity_revealed true via final decision after three investigations; no extra activity cost assumed.',
            'hiddenCondition': 'Keep identity_revealed false via final decision despite clues; no extra activity cost assumed.',
            'schedule': logs}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


types, values = affinity['types'], affinity['values']
role = next(c['roleMBTI'] for c in year['casts'] if c['gameCastID'] == CAST)
rows = []
for player, row in zip(types, values):
    start = row[types.index(role)]   # player row, heroine column (db/tools/eventsys simulate.starting_bands)
    rows.append({'playerMBTI': player, 'initialAffection': start, 'positiveChoicesTo80': steps_to(80, start),
                 'positiveChoicesToStrictAbove80': steps_to(85, start), 'positiveChoicesTo100': steps_to(100, start),
                 'optionalForGateGte80': max(0, steps_to(80, start) - n_pre),
                 'optionalForGateGt80': max(0, steps_to(85, start) - n_pre)})
primary = [witness(s, c) for s in (0, 30, 40) for c in ('gte', 'gt')]
conservative = [witness(s, c, True) for s in (0, 30, 40) for c in ('gte', 'gt')]
all_buddy = [witness(s, c, False, True) for s in (0, 30, 40) for c in ('gte', 'gt')]
# All 12 Saeyan activities fit one run only without the third investigation and b06/b07: after 9/20 there
# are 10 activity slots and a03-a12 open there (F83 cost). These are hidden-ending runs.
full_saeyan = [witness(0, c, True, False, True) for c in ('gte', 'gt')]
for group in (conservative, all_buddy, full_saeyan):
    for row in group:
        twin = next(w for w in primary if (w['initial'], w['comparison']) == (row['initial'], row['comparison']))
        assert row['commonChoices'] == twin['commonChoices'] and row['gateAffection'] == twin['gateAffection']
report = {
    'status': 'qa_witness_schedules_current_game',
    'replan': 'F83 Founder review 2026-11-27: the 2026-10-11 pilot witnesses (80 on 2024-08-23) are replaced by '
              'plans on the current game; the pilot report stays in git history only.',
    'runtimeReachabilityVerified': 'by tests/phase3/test_year_paths.py, which replays every witness with real commands',
    'sources': {'year': str(YEAR_PATH.relative_to(ROOT)), 'yearSHA256': sha(YEAR_PATH),
                'approvedRules': str(RULES_PATH.relative_to(ROOT)), 'approvedRulesSHA256': sha(RULES_PATH),
                'window': 'db/tools/eventsys/window.py'},
    'calendarDates': dates,
    'window': {'firstMet': met, 'months': window.MONTHS, 'latest': window.LATEST, 'opens': WINDOW,
               'meaning': 'No witness reaches 80 before the window (F83 design check, not a game rule).'},
    'capacity': {'optionalPerDate': max(budget.values()), 'preGateSlots': sum(budget[d] for d in dates if d < GATE),
                 'postGateSlots': sum(budget[d] for d in dates if d >= GATE), 'annualSlots': sum(budget.values()),
                 'gateDate': GATE,
                 'gateOrder': 'Immediately after common exam completion, before route entry and all Oct 25 optionals',
                 'mainSaeyanPositivePreGate': n_pre, 'mainSaeyanPositivePostGate': n_post,
                 'mergedCommonEvents': 'Saeyan-neutral option (0) unless the witness lists the option in commonChoices; '
                                       'per-heroine scores are walked in tests/phase9/test_scene_fill_flow.py',
                 'checkpoints': {d: {'event': e, 'keepMin': k} for d, (e, k) in checkpoint_after.items()}},
    'releaseSchedule': {'saeyan': {k: release[k] for k in saeyan_acts}, 'buddy': {k: release[k] for k in buddy_acts},
                        'investigation': {k: release[k] for k in ('archive', 'recording', 'current-interference')},
                        'investigationPredecessors': {'current-interference': ['archive', 'recording']},
                        'mandatoryBondDates': [d for d in dates if bond_gain[d]],
                        'availableThrough': max(available_through.values()), 'oncePerRun': True, 'costPerOptional': 1},
    'playerCalculations': rows,
    'minimumCombinedWitnesses': primary,
    'conservativeCombinedWitnesses': conservative,
    'allSevenBuddyPrimaryWitnesses': all_buddy,
    'fullTwelveSaeyanConservativeWitnesses': full_saeyan,
    'maxima': {'minimumCombinedAnnual': max(w['annualOptionalUsed'] for w in primary),
               'minimumCombinedPreGate': max(w['preGateOptionalUsed'] for w in primary),
               'conservativeCombinedAnnual': max(w['annualOptionalUsed'] for w in conservative),
               'fullTwelveSaeyanAnnual': max(w['annualOptionalUsed'] for w in full_saeyan)},
    'assumptions': ['Credited +5 and +10 options are chosen; the merged common events take the Saeyan-neutral option.',
                    'Conservative witnesses take neutral (zero) Saeyan options in mandatory events from the gate on.',
                    'Collecting all three investigation results does not force identity disclosure; happy and hidden '
                    'are separate final decisions.',
                    'Before the gate: activities opening before the window (within the window allowance), then those '
                    'opening before the gate, then Saeyan EV16 +5 options in the merged common events (commonChoices).',
                    'One run cannot play all 12 Saeyan activities and the third investigation: 10 activity slots remain '
                    'after 9/20 (F83 release dates).']}
(OUT / 'MBTI_BUDGET.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
print('Validated', len(primary) + len(conservative) + len(all_buddy) + len(full_saeyan), 'witnesses on',
      YEAR_PATH.name, '; window', WINDOW)
for w in primary:
    print(w['initial'], w['comparison'], 'S', w['saeyanOptionalCount'], 'pre', w['preGateOptionalUsed'], 'post',
          w['postGateOptionalUsed'], 'year', w['annualOptionalUsed'], 'gate', w['gateAffection'], 'first80', w['first80'])
print(json.dumps(report['maxima']))
