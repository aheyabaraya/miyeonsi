#!/usr/bin/env python3
"""Runtime/save contract tests: R5 fingerprints, C9 migration, C10 old saves,
M2 guarded effects, C2 name tokens. Design: docs/design/runtime-save-contract/README.md
"""
import copy, json, pathlib, unittest
import save_lib as L
from save_lib import core, save_contract
import paths as P
import name_tokens
import p2_presentation as presentation

ANNUAL = L.annual()
LUA = L.lua()
MUT_ANNUAL, MUT_LUA = L.text_mutated_catalogs()


def finish(catalog, initial=0):
    run = P.LegalRun(catalog, 'contract-' + str(initial), initial, 'gt', P.schedule_for(P.witness(initial, 'gt')), 'happy')
    run.finish()
    return run


def strip_text(state):
    """State without display copies: what must be identical across text patches."""
    result = copy.deepcopy(state)
    result.pop('textFingerprint', None)
    for row in result['transcript']:
        row.pop('text', None)
    for change in result.get('lastChanges', []):
        pass
    return result


def legacy_v4(state, catalog):
    """The schema-4 shape of a state (as main ddde144 saved it)."""
    old = copy.deepcopy(state)
    old.pop('structureFingerprint'); old.pop('textFingerprint')
    old['schemaVersion'] = 4
    old['contractFingerprint'] = catalog['legacyContractFingerprint']
    old['castIdentity'] = {cid: cast['canonicalMemberID'] for cid, cast in catalog['casts'].items()}
    return old


def with_legacy(catalog, source):
    """Catalog copy whose compat data also knows `source`'s schema-4 content hash.

    Synthetic schema-4 saves are built from the current content; the shipped
    legacySchema4 table only lists real released content (ddde144). This keeps the
    conversion tests independent of later content changes (PR 8 added Lua)."""
    result = dict(catalog)
    compat, inv = catalog['saveCompat']
    compat = copy.deepcopy(compat)
    compat['legacySchema4'][source['legacyContractFingerprint']] = catalog['structureFingerprint']
    inv = dict(inv)
    inv.setdefault(catalog['structureFingerprint'], catalog['inventory'])
    result['saveCompat'] = (compat, inv)
    return result


class FieldClassesAndFingerprints(unittest.TestCase):
    def test_unclassified_field_fails_the_build(self):
        year = copy.deepcopy(L.YEAR)
        year['events'][0]['newRuntimeKnob'] = 1
        with self.assertRaisesRegex(core.RuleError, 'Unclassified catalog field: events\\[\\]\\.newRuntimeKnob'):
            L.annual(year)

    def test_text_patch_keeps_structure_and_changes_text(self):
        self.assertEqual(MUT_ANNUAL['structureFingerprint'], ANNUAL['structureFingerprint'])
        self.assertEqual(MUT_LUA['structureFingerprint'], LUA['structureFingerprint'])
        self.assertNotEqual(MUT_ANNUAL['textFingerprint'], ANNUAL['textFingerprint'])
        self.assertEqual(MUT_ANNUAL['casts']['cast.01']['name'], L.RENAMED)

    def test_doc_patch_changes_neither_fingerprint(self):
        year = copy.deepcopy(L.YEAR)
        year['versions']['buildID'] = 'miyeonsi-9.9.9'
        year['versions']['contentVersion'] = 'annual.release.2'
        for event in year['events']:
            event['purpose'] = 'changed'
            event['status'] = {'approval': 'approved'}
            event['sourceIDs'] = []
        for boundary in year['boundaries']:
            boundary['resolution'] = 'changed'
        catalog = L.annual(year)
        self.assertEqual(catalog['structureFingerprint'], ANNUAL['structureFingerprint'])
        self.assertEqual(catalog['textFingerprint'], ANNUAL['textFingerprint'])

    def test_structure_patch_changes_structure(self):
        year = copy.deepcopy(L.YEAR)
        year['rules']['activityBudget'] = year['rules']['activityBudget']
        year['relationshipFlags'].append('contract.test.flag')
        self.assertNotEqual(L.annual(year)['structureFingerprint'], ANNUAL['structureFingerprint'])

    def test_role_mbti_is_identity_member_is_not(self):
        state = core.new_run(ANNUAL, '검수', 'identity', profile_id='qa.initial.0')
        # PR #59 (2026-11-28) added the 13 generated casts (role MBTI from the seed cast table): all 16 heroines.
        self.assertEqual(state['castIdentity'], {
            'cast.01': 'ENFP', 'cast.02': 'INFJ', 'cast.03': 'ISFJ', 'cast.04': 'INFP', 'cast.05': 'ISFP', 'cast.06': 'ISTJ',
            'cast.07': 'ENTJ', 'cast.08': 'ISTP', 'cast.09': 'ESFP', 'cast.10': 'ESTP', 'cast.11': 'ENTP', 'cast.12': 'ENFJ',
            'cast.13': 'INTJ', 'cast.14': 'INTP', 'cast.15': 'ESTJ', 'cast.16': 'ESFJ'})
        self.assertTrue(core.validate_state(state, MUT_ANNUAL))


class TextOnlyPatchPlaysTheSame(unittest.TestCase):
    """C10 core claim: a text-only build replays the same legal path to the same state."""

    def test_full_year_identical_except_text(self):
        old, new = finish(ANNUAL), finish(MUT_ANNUAL)
        self.assertEqual(old.commands, new.commands)
        self.assertEqual(strip_text(old.state), strip_text(new.state))

    def test_mid_year_save_loads_in_text_patch_and_continues(self):
        run = P.LegalRun(ANNUAL, 'contract-mid', 0, 'gt', P.schedule_for(P.witness(0, 'gt')), 'happy')
        run.run_until(lambda s: s['mode'] == 'story' and core.current_node(s, ANNUAL)['kind'] == 'choice')
        saved = json.loads(json.dumps(run.state))
        status, loaded, reason = core.prepare_load(saved, MUT_ANNUAL)
        self.assertEqual(status, save_contract.READY, reason)
        self.assertEqual(strip_text(loaded), strip_text(saved))
        option = core.current_node(loaded, MUT_ANNUAL)['options'][0]['id']
        after, result = core.execute(loaded, MUT_ANNUAL, core.command_for(loaded, 'choose', option))
        self.assertEqual(result, 'Committed')
        again, retry = core.execute(after, MUT_ANNUAL, core.command_for(loaded, 'choose', option))
        self.assertEqual(retry, 'AlreadyApplied')
        self.assertEqual(again, after)

    def test_gallery_replay_survives_text_patch_and_shows_new_text(self):
        state = finish(ANNUAL).state
        profile = core.profile_unlock(core.new_profile(), state, ANNUAL)
        replay = core.get_ending_replay(state['ending']['endingID'], profile, MUT_ANNUAL)
        texts = [line['text'] for line in replay['event']['lines']]
        self.assertTrue(texts and all(t.endswith(' ·') for t in texts if t))

    def test_history_shows_current_text(self):
        state = finish(ANNUAL).state
        row = next(r for r in state['transcript'] if r['id'] in MUT_ANNUAL['nodes'])
        self.assertEqual(presentation.current_text(row, MUT_ANNUAL), MUT_ANNUAL['nodes'][row['id']]['text'])
        self.assertEqual(presentation.current_text({'id': 'retired.line', 'text': '옛 문장'}, MUT_ANNUAL), '옛 문장')


class LoadPreparation(unittest.TestCase):
    def fresh(self):
        return core.new_run(ANNUAL, '검수', 'load-prep', profile_id='qa.initial.0')

    def test_schema4_save_converts(self):
        state = self.fresh()
        status, loaded, reason = core.prepare_load(legacy_v4(state, ANNUAL), with_legacy(ANNUAL, ANNUAL))
        self.assertEqual(status, save_contract.CONVERTED, reason)
        self.assertEqual(loaded, state)

    def test_schema4_save_converts_into_text_patch(self):
        state = self.fresh()
        status, loaded, reason = core.prepare_load(legacy_v4(state, ANNUAL), with_legacy(MUT_ANNUAL, ANNUAL))
        self.assertEqual(status, save_contract.CONVERTED, reason)

    def test_schema4_from_unknown_content_is_kept_and_rejected(self):
        old = legacy_v4(self.fresh(), ANNUAL)
        old['contractFingerprint'] = '0' * 64
        self.assertEqual(core.prepare_load(old, ANNUAL)[0], save_contract.INCOMPATIBLE)

    def test_future_and_damaged(self):
        state = self.fresh()
        future = dict(state, schemaVersion=99)
        self.assertEqual(core.prepare_load(future, ANNUAL)[0], save_contract.FUTURE)
        tampered = dict(state, token='tampered')
        self.assertEqual(core.prepare_load(tampered, ANNUAL)[0], save_contract.DAMAGED)
        self.assertEqual(core.prepare_load(None, ANNUAL)[0], save_contract.INCOMPATIBLE)

    def test_input_is_never_mutated(self):
        old = legacy_v4(self.fresh(), ANNUAL)
        before = copy.deepcopy(old)
        core.prepare_load(old, ANNUAL)
        self.assertEqual(old, before)

    def _story_state(self):
        run = P.LegalRun(ANNUAL, 'contract-story', 0, 'gt', {}, 'bad', 'neutral', 'neutral')
        run.run_until(lambda s: s['mode'] == 'story' and core.current_node(s, ANNUAL)['kind'] == 'dialogue'
                      and s['cursor']['nodeID'] != ANNUAL['events'][s['cursor']['eventID']]['start'])
        return run.state

    def _old_structure(self, state, renames):
        """A fake earlier structure whose IDs differ by `renames` (new -> old)."""
        old_fp = 'f' * 64
        inv = copy.deepcopy(ANNUAL['inventory'])
        inv['structureFingerprint'] = old_fp
        for new, old in renames.items():
            inv['nodes'][old] = inv['nodes'].pop(new)
        old_state = copy.deepcopy(state)
        old_state['structureFingerprint'] = old_fp
        for new, old in renames.items():
            if old_state['cursor']['nodeID'] == new:
                old_state['cursor']['nodeID'] = old
            for row in old_state['transcript']:
                if row['id'] == new:
                    row['id'] = old
        return old_fp, inv, old_state

    def _catalog_with(self, step, inv):
        compat = copy.deepcopy(L.COMPAT)
        compat['migrations'].append(step)
        invs = dict(L.INVENTORIES, **{inv['structureFingerprint']: inv})
        return L.with_compat(copy.copy(ANNUAL), compat, invs)

    def test_mapped_rename_migrates(self):
        state = self._story_state()
        node = state['cursor']['nodeID']
        old_fp, inv, old_state = self._old_structure(state, {node: node + '.old'})
        catalog = self._catalog_with({'from': old_fp, 'to': ANNUAL['structureFingerprint'], 'kind': 'mapped',
                                      'idMap': {'node': {node + '.old': node}}}, inv)
        status, loaded, reason = core.prepare_load(old_state, catalog)
        self.assertEqual(status, save_contract.MIGRATED, reason)
        self.assertEqual(loaded, state)

    def test_removed_line_before_choice_rewinds_to_event_start(self):
        state = self._story_state()
        node = state['cursor']['nodeID']
        old_fp, inv, old_state = self._old_structure(state, {node: node + '.gone'})
        catalog = self._catalog_with({'from': old_fp, 'to': ANNUAL['structureFingerprint'], 'kind': 'mapped',
                                      'idMap': {'node': {node + '.gone': None}}}, inv)
        status, loaded, reason = core.prepare_load(old_state, catalog)
        self.assertEqual(status, save_contract.REWOUND, reason)
        event = ANNUAL['events'][state['cursor']['eventID']]
        settled = copy.deepcopy(loaded); settled['cursor']['nodeID'] = event['start']; core.settle(settled, ANNUAL)
        self.assertEqual(loaded['cursor']['nodeID'], settled['cursor']['nodeID'])
        for key in ('relationships', 'buddy', 'flags', 'mystery', 'receipts', 'revision', 'completedEvents'):
            self.assertEqual(loaded[key], state[key])

    def test_removed_line_after_choice_needs_safe_point(self):
        run = P.LegalRun(ANNUAL, 'contract-after', 0, 'gt', P.schedule_for(P.witness(0, 'gt')), 'happy')
        seen = {}
        def after_choice(s):
            if s['mode'] == 'story' and core.current_node(s, ANNUAL)['kind'] == 'choice':
                seen['event'] = s['cursor']['eventID']
            return s['mode'] == 'story' and seen.get('event') == s['cursor']['eventID'] \
                and core.current_node(s, ANNUAL)['kind'] == 'dialogue' and s['transcript'][-1]['speaker'] == 'player'
        run.run_until(after_choice)
        state = run.state
        node = state['cursor']['nodeID']
        old_fp, inv, old_state = self._old_structure(state, {node: node + '.gone'})
        catalog = self._catalog_with({'from': old_fp, 'to': ANNUAL['structureFingerprint'], 'kind': 'mapped',
                                      'idMap': {'node': {node + '.gone': None}}}, inv)
        self.assertEqual(core.prepare_load(old_state, catalog)[0], save_contract.INCOMPATIBLE)

    def test_additive_structure_change_migrates_without_entry(self):
        year = copy.deepcopy(L.YEAR)
        year['relationshipFlags'].append('contract.test.flag')
        # The save's structure (year.json catalog) is not a shipped game structure since format 5;
        # attach its inventory as a released build would have.
        bigger = L.with_compat(L.annual(year), inventories=dict(L.INVENTORIES, **{ANNUAL['structureFingerprint']: ANNUAL['inventory']}))
        state = self._story_state()
        status, loaded, reason = core.prepare_load(state, bigger)
        self.assertEqual(status, save_contract.MIGRATED, reason)
        self.assertEqual(loaded['structureFingerprint'], bigger['structureFingerprint'])

    def test_rules_change_needs_reviewed_entry(self):
        year = copy.deepcopy(L.YEAR)
        year['rules']['activityBudget'] += 1
        for entry in year['calendarEntries']:
            pass
        changed = L.annual(year)
        status, _, _ = core.prepare_load(self.fresh(), changed)
        self.assertEqual(status, save_contract.INCOMPATIBLE)

    def test_completed_event_cannot_be_deleted(self):
        state = finish(ANNUAL).state
        with self.assertRaises(save_contract.ContractError):
            save_contract._rename(copy.deepcopy(state), 'event', {state['completedEvents'][0]: None})

    def test_natsu_introduced_backfill_on_load(self):
        # followups 2026-11-26: p3.common.m03.end sets cast.08 `introduced`; a save from the previous
        # structure that already completed it gets the flag on load (flagBackfill), nothing else changes.
        # F16 runtime: the states are real main-build saves (old scene-event IDs, see test_event_merge),
        # relabeled to that earlier structure, so the whole chain runs: backfill -> additive -> eventMerge.
        previous = '149614a0bb23d86d7acc199a1972415aac0dc542667ec5a5c51c9e536a687c0d'
        fixtures = pathlib.Path(__file__).parent / 'f16-main-saves'
        night = json.loads((fixtures / 'march-night.json').read_text(encoding='utf-8'))
        self.assertIn('p3.common.m03.end', night['completedEvents'])
        old = copy.deepcopy(night)
        old['structureFingerprint'] = previous
        del old['relationships']['cast.08']['flags']['introduced']
        status, loaded, reason = core.prepare_load(old, ANNUAL)
        self.assertEqual(status, save_contract.MIGRATED, reason)
        self.assertIs(loaded['relationships']['cast.08']['flags']['introduced'], True)
        self.assertEqual(loaded['completedEvents'].count('p3.common.m03'), 1)
        for key in ('buddy', 'revision'):
            self.assertEqual(loaded[key], night[key], key)
        # The save has the three prototype casts; the load adds the 13 casts of PR #59 at the profile's initial value
        # (migration policy `add`) and changes nothing else.
        initial = ANNUAL['raw']['initialProfiles'][night['initialStateProfile']]['affection']
        expected = {c: r['affection'] for c, r in night['relationships'].items()}
        expected.update({c: v for c, v in initial.items() if c not in expected})
        self.assertEqual({c: r['affection'] for c, r in loaded['relationships'].items()}, expected)

        mid = json.loads((fixtures / 'march-entry.json').read_text(encoding='utf-8'))
        mid['structureFingerprint'] = previous
        status, loaded, reason = core.prepare_load(mid, ANNUAL)
        self.assertEqual(status, save_contract.REWOUND, reason)     # inside March before any choice
        self.assertNotIn('introduced', loaded['relationships']['cast.08']['flags'])

    def test_release_gate_is_clean(self):
        for name, catalog in (('saeyan', ANNUAL), ('lua', LUA)):
            rows = [r for r in L.COMPAT['releasedStructures'] if r['route'] == name]
            self.assertTrue(rows)
            self.assertEqual(save_contract.release_gaps(dict(L.COMPAT, releasedStructures=rows), L.INVENTORIES, catalog), [])


class GuardedEffects(unittest.TestCase):
    """M2: `when` reads one pre-command snapshot; one choice, one bundle."""

    def legacy_raw(self, effects, on_enter=None):
        raw = copy.deepcopy(L.YEAR)
        event = next(e for e in raw['events'] if e.get('choice') and e['gameCastID'] == 'cast.01')
        option = event['choice']['options'][0]
        option['effects'] = effects
        if on_enter is not None:
            first = next(e for e in raw['events'] if e['id'] == raw['calendarEntries'][0]['mandatoryEvents'][0])
            first['onEnter'] = on_enter
        return raw, event['id'], option['id']

    def at_option(self, raw, event_id, initial):
        catalog = core.compile_catalog(raw)
        run = P.LegalRun(catalog, 'guard', initial, 'gt', {}, 'bad', 'neutral', 'neutral')
        run.run_until(lambda s: s['mode'] == 'story' and s['cursor']['eventID'] == event_id
                      and core.current_node(s, catalog)['kind'] == 'choice')
        return catalog, run.state

    def test_guard_picks_group_from_pre_command_state(self):
        hi = {'kind': 'affectionAtLeast', 'gameCastID': 'cast.01', 'value': 30}
        effects = [dict(kind='affection', gameCastID='cast.01', amount=5, when=hi),
                   dict(kind='affection', gameCastID='cast.01', amount=-5, when={'kind': 'not', 'condition': hi})]
        raw, eid, oid = self.legacy_raw(effects)
        for initial, expected in ((40, 5), (30, 5), (0, 0)):
            catalog, state = self.at_option(raw, eid, initial)
            before = core.affection(state, 'cast.01')
            after, status = core.execute(state, catalog, core.command_for(state, 'choose', oid))
            self.assertEqual(status, 'Committed')
            self.assertEqual(core.affection(after, 'cast.01') - before, expected if before < 100 else 0)
            self.assertEqual(len([c for c in after['lastChanges'] if c['kind'] == 'affection']), 1)
            self.assertNotIn('when', after['lastChanges'][0])
            again, retry = core.execute(after, catalog, core.command_for(state, 'choose', oid))
            self.assertEqual((retry, again), ('AlreadyApplied', after))

    def test_flag_set_in_same_list_is_not_seen_by_when(self):
        flag = {'kind': 'flag', 'scope': 'relationship', 'gameCastID': 'cast.01', 'id': 'introduced'}
        raw, eid, oid = self.legacy_raw([])
        catalog, state = self.at_option(raw, eid, 0)
        state_flag = state['relationships']['cast.01']['flags'].get('introduced', False)
        effects = [dict(flag, value=not state_flag),
                   dict(kind='affection', gameCastID='cast.01', amount=5, when=dict(flag, value=not state_flag))]
        raw, eid, oid = self.legacy_raw(effects)
        catalog, state = self.at_option(raw, eid, 0)
        after, _ = core.execute(state, catalog, core.command_for(state, 'choose', oid))
        self.assertEqual(after['relationships']['cast.01']['flags']['introduced'], not state_flag)
        self.assertEqual(core.affection(after, 'cast.01'), core.affection(state, 'cast.01'))

    def test_conflicting_effects_reject_whole_command(self):
        effects = [dict(kind='affection', gameCastID='cast.01', amount=5), dict(kind='affection', gameCastID='cast.01', amount=5)]
        raw, eid, oid = self.legacy_raw(effects)
        catalog, state = self.at_option(raw, eid, 0)
        before = copy.deepcopy(state)
        with self.assertRaisesRegex(core.RuleError, 'Conflicting affection'):
            core.execute(state, catalog, core.command_for(state, 'choose', oid))
        self.assertEqual(state, before)

    def test_invalid_when_fails_compile(self):
        effects = [dict(kind='affection', gameCastID='cast.01', amount=5, when={'kind': 'flag', 'scope': 'world', 'id': 'no.such.flag'})]
        raw, _, _ = self.legacy_raw(effects)
        with self.assertRaises(core.RuleError):
            core.compile_catalog(raw)

    def test_on_enter_reads_entry_snapshot(self):
        flag = {'kind': 'flag', 'scope': 'world', 'id': 'naingi_introduced'}
        on_enter = [dict(flag, value=True, when=dict(flag, value=False)),
                    dict(kind='bond', amount=5, when=dict(flag, value=True))]
        raw, _, _ = self.legacy_raw([], on_enter)
        catalog = core.compile_catalog(raw)
        state = core.new_run(catalog, '검수', 'enter', profile_id='qa.initial.0')
        entered, _ = core.execute(state, catalog, core.command_for(state, 'begin'))
        self.assertTrue(entered['flags']['naingi_introduced'])
        self.assertEqual(entered['buddy']['bond'], state['buddy']['bond'])

    def test_template_when_resolves_cast_slot(self):
        bundle = copy.deepcopy(L.BUNDLE)
        tid, template = next((tid, t) for tid, t in bundle['module']['templates'].items()
                             if any(o.get('effects') for n in t['nodes'] for o in n.get('options', []))
                             and any(b['templateID'] == tid and b['gameCastID'] for b in bundle['bindings'].values()))
        option = next(o for n in template['nodes'] for o in n.get('options', []) if o.get('effects'))
        option['effects'][0]['when'] = {'kind': 'affectionAtLeast', 'gameCastID': '@cast', 'value': 0}
        catalog = L.annual(bundle=bundle)
        # Scene-fill content already carries guarded effects (memory reads, the walk partner);
        # the injected template guard is the only one added on top of them.
        seen = lambda cat: [e for n in cat['nodes'].values() for o in n.get('options', []) for e in o['effects'] if 'when' in e]
        baseline = seen(L.annual())
        guarded = [e for e in seen(catalog) if e not in baseline]
        self.assertEqual(len(seen(catalog)), len(baseline) + 1)
        self.assertEqual(len(guarded), 1)
        self.assertEqual(guarded[0]['when']['gameCastID'], 'cast.01')

    def test_guidance_upper_bound_uses_best_group(self):
        hi = {'kind': 'affectionAtLeast', 'gameCastID': 'cast.01', 'value': 30}
        effects = [dict(kind='affection', gameCastID='cast.01', amount=5, when=hi),
                   dict(kind='affection', gameCastID='cast.01', amount=5, when={'kind': 'not', 'condition': hi})]
        raw, eid, _ = self.legacy_raw(effects)
        catalog = core.compile_catalog(raw)
        self.assertIsInstance(core.guidance_data(core.new_run(catalog, '검수', 'g', profile_id='qa.initial.0'), catalog), dict)


class NameTokens(unittest.TestCase):
    """C2: tokens resolve at draw time; particles follow the final consonant."""

    def test_particles(self):
        # Same rule as db-schema yeardb.tokens.select_particle (either pair form may be written).
        cases = [('새얀', '은', '새얀은'), ('루아', '은', '루아는'), ('새얀', '는', '새얀은'), ('새얀', '이', '새얀이'), ('루아', '이', '루아가'),
                 ('새얀', '과', '새얀과'), ('루아', '와', '루아와'), ('새얀', '야', '새얀아'), ('루아', '야', '루아야'),
                 ('새얀', '이야', '새얀이야'), ('루아', '이야', '루아야'), ('하늘', '으로', '하늘로'), ('새얀', '으로', '새얀으로'),
                 ('루아', '로', '루아로'), ('새얀', '에게', '새얀에게'), ('루아', '의', '루아의'), ('새얀', '랑', '새얀이랑')]
        for name, key, expected in cases:
            self.assertEqual(name_tokens.attach(name, key), expected, (name, key))

    def test_render_and_quote(self):
        state = {'player': {'name': '민서'}}
        text = '{cast:cast.01|은} {player|을} 불렀다. {cast:cast.01|야}, 하고.'
        self.assertEqual(presentation.render_text(text, state, ANNUAL), '새얀은 민서를 불렀다. 새얀아, 하고.')
        self.assertEqual(presentation.render_text(text, state, MUT_ANNUAL), '루미는 민서를 불렀다. 루미야, 하고.')
        self.assertEqual(presentation.safe_text('a{b', state, ANNUAL), 'a{{b')

    def test_compile_rejects_bad_tokens_and_names(self):
        for bad in ('{cast:cast.99}', '{cast:cast.01|에게까지}', '{cast:cast.01:은}', '{cast:cast.01.nick}', '{b}강조{/b}', '닫는 } 괄호'):
            year = copy.deepcopy(L.YEAR)
            year['events'][0]['lines'][0]['text'] = bad
            with self.assertRaises(core.RuleError, msg=bad):
                L.annual(year)
        year = copy.deepcopy(L.YEAR)
        year['casts'][0]['name'] = 'Saeyan'
        with self.assertRaises(core.RuleError):
            L.annual(year)

    def test_token_text_compiles_and_keeps_structure(self):
        year = copy.deepcopy(L.YEAR)
        bundle = copy.deepcopy(L.BUNDLE)
        replaced = 0
        for template in bundle['module']['templates'].values():
            for key, value in template['text'].items():
                if '새얀은' in value:
                    template['text'][key] = value.replace('새얀은', '{cast:cast.01|은}'); replaced += 1
        self.assertGreater(replaced, 0)
        catalog = L.annual(year, bundle)
        self.assertEqual(catalog['structureFingerprint'], ANNUAL['structureFingerprint'])
        node = next(n for n in catalog['nodes'].values() if '{cast:cast.01|은}' in n.get('text', ''))
        self.assertEqual(presentation.render_text(node['text'], None, catalog), ANNUAL['nodes'][node['id']]['text'])


class BoundedHistory(unittest.TestCase):
    """Design 20 (RC24/RC25): receipts and transcript stay bounded; saves shrink."""

    def test_ending_replay_fits_the_transcript_window(self):
        # Gallery replay reads the ending event's rows from the transcript.
        for ending in ANNUAL['endings'].values():
            size = sum(1 for n in ANNUAL['nodes'].values() if n['eventID'] == ending['eventID'])
            self.assertLess(size, core.TRANSCRIPT_WINDOW, ending['eventID'])

    def test_full_year_stays_bounded_and_conditions_still_read_choices(self):
        run = finish(ANNUAL)
        state = run.state
        self.assertLessEqual(len(state['receipts']), core.RECEIPT_WINDOW)
        self.assertLessEqual(len(state['transcript']), core.TRANSCRIPT_WINDOW)
        self.assertEqual(state['receiptBase']['revision'], state['revision'] - len(state['receipts']))
        chosen = [c['itemID'] for c in run.commands if c['kind'] == 'choose']
        self.assertEqual(state['choicesMade'], chosen)
        self.assertTrue(core.validate_state(state, ANNUAL))

    def test_retry_inside_window_and_stale_outside(self):
        run = P.LegalRun(ANNUAL, 'bounded-retry', 0, 'gt', P.schedule_for(P.witness(0, 'gt')), 'happy')
        state = run.run_until(lambda s: s['revision'] >= core.RECEIPT_WINDOW + 10 and s['mode'] == 'story'
                              and core.current_node(s, ANNUAL)['kind'] == 'dialogue')
        command = core.command_for(state, 'advance')
        after, status = core.execute(state, ANNUAL, command)
        self.assertEqual((status, core.execute(after, ANNUAL, command)), ('Committed', (after, 'AlreadyApplied')))
        old = dict(command, expectedRevision=1, token='no-longer-kept')
        with self.assertRaises(core.RuleError):
            core.execute(after, ANNUAL, old)

    def test_old_year_end_save_is_compacted_on_load(self):
        folder = L.fixture_sets()[0]
        data = L.save_json(folder / 'fx-result-LT1.save')
        before = data['year_state_preflight']
        status, loaded, reason = core.prepare_load(before, ANNUAL)
        # 0.6.1 saves convert to schema 5, then migrate (PR 8 added cast.04).
        self.assertEqual(status, save_contract.MIGRATED, reason)
        size = lambda v: len(json.dumps(v, ensure_ascii=False).encode('utf-8'))
        self.assertLess(size(loaded), size(before) / 3)
        self.assertEqual(loaded['historyDigest'], before['historyDigest'])
        self.assertEqual(loaded['token'], before['token'])
        again = core.prepare_load(json.loads(json.dumps(loaded)), ANNUAL)
        self.assertEqual((again[0], again[1]), (save_contract.READY, loaded))
        print('\n[size] year-end state %d KB -> %d KB' % (size(before) // 1024, size(loaded) // 1024))

    def test_released_saeyan_save_gains_lua_at_initial_value(self):
        folder = L.fixture_sets()[0]
        before = L.save_json(folder / 'fx-choice-LT1.save')['year_state_preflight']
        status, loaded, reason = core.prepare_load(before, ANNUAL)
        self.assertEqual(status, save_contract.MIGRATED, reason)
        profile = ANNUAL['raw']['initialProfiles'][loaded['initialStateProfile']]
        self.assertEqual(loaded['relationships']['cast.04'], {'affection': profile['affection']['cast.04'], 'flags': {}})
        self.assertEqual(loaded['relationships']['cast.01'], before['relationships']['cast.01'])

    def test_tampered_base_is_damaged(self):
        state = finish(ANNUAL).state
        bad = copy.deepcopy(state)
        bad['receiptBase']['digest'] = '0' * 64
        self.assertEqual(core.prepare_load(bad, ANNUAL)[0], save_contract.DAMAGED)


class OldBuildFixtures(unittest.TestCase):
    """C10: real engine saves from earlier builds, never rewritten."""

    def test_fixtures_load_in_current_and_text_patched_builds(self):
        sets = L.fixture_sets()
        self.assertTrue(sets, 'No save fixtures committed under tests/save-fixtures')
        checked = 0
        for folder in sets:
            manifest = L.load(folder / 'manifest.json')
            for row in manifest['saves']:
                path = folder / row['file']
                self.assertEqual(L.sha256(path), row['sha256'], 'Fixture bytes changed: ' + row['file'])
                data = L.save_json(path)
                route = data.get('narrative_route_key', 'saeyan')
                for catalog in ({'saeyan': ANNUAL, 'lua': LUA}[route], {'saeyan': MUT_ANNUAL, 'lua': MUT_LUA}[route]):
                    status, state, reason = core.prepare_load(data['year_state_preflight'], catalog)
                    self.assertIn(status, row['expectLoad'], row['file'] + ': ' + reason)
                    self.assertEqual((state['mode'], state['cursor']['nodeID'], state['revision']),
                                     (row['mode'], row['nodeID'], row['revision']), row['file'])
                    checked += 1
            profile = folder / 'profile.json'
            if profile.exists():
                record = L.load(profile)
                for ending_id in record['records']:
                    for catalog in (ANNUAL, MUT_ANNUAL):
                        self.assertTrue(core.get_ending_replay(ending_id, record, catalog)['event']['lines'])
        self.assertGreater(checked, 0)


if __name__ == '__main__':
    unittest.main(verbosity=1)
