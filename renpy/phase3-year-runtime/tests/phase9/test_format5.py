#!/usr/bin/env python3
"""Content format 5 (design 18): loader checks and the same-result gate.

A format-5 catalog made from today's content must play exactly like today's
catalog, and every old-build save must load into it (RC22). The cut-over to
db-schema's real export repeats this test on the exported files.
"""
import copy, json, unittest
import save_lib as L
from save_lib import core, save_contract
import paths as P
import content_loader
import p2_presentation as presentation
from v5_convert import convert

V4 = L.annual()
# The year.json + bundle catalog is no longer a game structure, so its inventory is not shipped.
# Tests that load a save "made on that structure" attach it here.
WITH_V4 = dict(L.INVENTORIES, **{V4['structureFingerprint']: V4['inventory']})
STORY, TEXTS = convert(V4)
V5 = L.with_compat(content_loader.build_catalog(STORY, TEXTS), inventories=WITH_V4)
EXPORTED_STORY = L.load(L.GAME / 'data/story.json')
EXPORTED_TEXTS = L.load(L.GAME / 'data/text.ko.json')
EXPORTED = L.with_compat(content_loader.build_catalog(EXPORTED_STORY, EXPORTED_TEXTS), inventories=WITH_V4)
GAME = L.format5()  # exactly what script.rpy builds (shipped inventories only)
# Game structures on main 50397e6 (before this switch): Saeyan year and the Lua development slice.
MAIN_SAEYAN = 'fc91d2b552f71cdb9f465ba26fbf3b00641fbafa45182b34f7a7af4ee65cd108'
MAIN_LUA = '34438494d92691c5edcb1e6b4f540602a7bd18b098ffe7a912bf995436a2da3c'
NODE_FIELDS = ('eventID', 'kind', 'next', 'condition', 'speaker', 'text', 'prompt', 'cases', 'otherwise',
               'scene', 'activeCastIDs', 'pose', 'stageBinding', 'reactionOf', 'variants')
OPTION_FIELDS = ('id', 'next', 'requires', 'effects', 'displayOrder', 'text', 'emotionShift')
# These are represented by the expanded graph or by format-5 lookup metadata.
# The displayed title and scene are restored by content_loader and are compared.
EVENT_FIELD_IGNORES = frozenset((
    'lines', 'after', 'choice', 'beatChain', 'reasonVariantLines', 'reasonVariants',
    'graphBinding', 'entryNodeID', 'completionNodeID',
    'start', 'nodes', 'beats', 'titleKey',
))


def strip(state):
    result = copy.deepcopy(state)
    for key in ('structureFingerprint', 'textFingerprint'):
        result.pop(key, None)
    return result


def assert_same_event_fields(case, converted):
    case.assertEqual(set(V4['events']), set(converted['events']))
    for eid, original in V4['events'].items():
        other = converted['events'][eid]
        for field in set(original) | set(other):
            if field in EVENT_FIELD_IGNORES:
                continue
            kind = save_contract.classify('events[].' + field)
            if kind in ('S', 'T'):
                case.assertIn(field, original, (eid, field))
                case.assertIn(field, other, (eid, field))
                case.assertEqual(other[field], original[field], (eid, field))
    case.assertTrue(any(all((event.get('sceneInfo') or {}).get(k) for k in ('weather', 'clock', 'place'))
                        for event in converted['events'].values()))


class SameGame(unittest.TestCase):
    def test_same_nodes_and_starts(self):
        assert_same_event_fields(self, V5)
        self.assertEqual(set(V5['nodes']), set(V4['nodes']))
        for nid, node in V4['nodes'].items():
            other = V5['nodes'][nid]
            for field in NODE_FIELDS:
                self.assertEqual(other.get(field), node.get(field), (nid, field))
            for a, b in zip(node.get('options', []), other.get('options', [])):
                self.assertEqual({k: a.get(k) for k in OPTION_FIELDS}, {k: b.get(k) for k in OPTION_FIELDS}, nid)
        self.assertEqual({e: v['start'] for e, v in V5['events'].items()}, {e: v['start'] for e, v in V4['events'].items()})

    def test_same_inventory_ids_and_rules(self):
        a, b = dict(V4['inventory']), dict(V5['inventory'])
        a.pop('structureFingerprint'); b.pop('structureFingerprint')
        self.assertEqual(a, b)
        self.assertNotEqual(V4['structureFingerprint'], V5['structureFingerprint'])  # different file shape
        self.assertTrue(save_contract.additive_compatible(V4['inventory'], V5['inventory']))

    def test_same_legal_paths(self):
        for outcome, schedule, policy in (('happy', P.schedule_for(P.witness(0, 'gt')), 'positive'), ('bad', {}, 'neutral')):
            old = P.LegalRun(V4, 'f5-' + outcome, 0, 'gt', schedule, outcome, policy, policy)
            new = P.LegalRun(V5, 'f5-' + outcome, 0, 'gt', schedule, outcome, policy, policy)
            old.finish(); new.finish()
            self.assertEqual(old.commands, new.commands, outcome)
            self.assertEqual(strip(old.state), strip(new.state), outcome)

    def test_old_build_saves_load_into_format5(self):
        checked = 0
        for folder in L.fixture_sets():
            for row in L.load(folder / 'manifest.json')['saves']:
                data = L.save_json(folder / row['file'])
                if data.get('narrative_route_key', 'saeyan') != 'saeyan':
                    continue  # the Lua slice keeps format 4 until Lua joins the main story (RC23)
                status, state, reason = core.prepare_load(data['year_state_preflight'], V5)
                self.assertEqual(status, save_contract.MIGRATED, row['file'] + ': ' + reason)
                self.assertEqual((state['mode'], state['cursor']['nodeID'], state['revision']), (row['mode'], row['nodeID'], row['revision']))
                checked += 1
        self.assertGreater(checked, 0)

    def test_current_save_moves_to_format5(self):
        run = P.LegalRun(V4, 'f5-mid', 0, 'gt', P.schedule_for(P.witness(0, 'gt')), 'happy')
        state = run.run_until(lambda s: s['mode'] == 'boundary')
        status, loaded, reason = core.prepare_load(json.loads(json.dumps(state)), V5)
        self.assertEqual(status, save_contract.MIGRATED, reason)
        self.assertEqual(strip(loaded), strip(state))

    def test_gallery_replay_reads_format5_graph(self):
        run = P.LegalRun(V4, 'f5-replay', 0, 'gt', P.schedule_for(P.witness(0, 'gt')), 'happy')
        state = run.finish()
        profile = core.profile_unlock(core.new_profile(), state, V4)
        replay = core.get_ending_replay(state['ending']['endingID'], profile, V5)
        self.assertTrue(replay['event']['lines'])


class TextTable(unittest.TestCase):
    def test_no_text_in_structure_file(self):
        def strings(value, path=''):
            if isinstance(value, dict):
                for k, v in value.items(): yield from strings(v, path + '.' + k)
            elif isinstance(value, list):
                for v in value: yield from strings(v, path)
            elif isinstance(value, str): yield path, value
        texts = {e['base'] for e in TEXTS['text'].values() if len(e['base']) > 12}
        leaked = [p for p, v in strings(STORY['events']) if v in texts]
        self.assertEqual(leaked, [])

    def test_missing_and_unused_keys_fail(self):
        texts = copy.deepcopy(TEXTS)
        texts['text'].pop(next(iter(texts['text'])))
        with self.assertRaisesRegex(core.RuleError, 'Missing text key'):
            content_loader.build_catalog(STORY, texts)
        texts = copy.deepcopy(TEXTS)
        texts['text']['orphan.key'] = {'base': '아무도 안 씀'}
        with self.assertRaisesRegex(core.RuleError, 'Unused text keys'):
            content_loader.build_catalog(STORY, texts)

    def test_text_edit_changes_only_text_fingerprint(self):
        texts = copy.deepcopy(TEXTS)
        key = next(k for k in texts['text'] if k.startswith('line.'))
        texts['text'][key]['base'] += ' (고침)'
        patched = content_loader.build_catalog(STORY, texts)
        self.assertEqual(patched['structureFingerprint'], V5['structureFingerprint'])
        self.assertNotEqual(patched['textFingerprint'], V5['textFingerprint'])

    def test_variant_from_table(self):
        node = next(n for n in V5['nodes'].values() if n['kind'] == 'dialogue')
        table = V5['raw']['textTable']
        entry = table[node['textKey']]
        patched = copy.deepcopy(V5)
        patched['raw']['textTable'][node['textKey']] = dict(entry, baseTier='polite', variants={'casual': '반말 변형'})
        self.assertEqual(presentation.line_text(node, 'casual', patched), '반말 변형')
        self.assertEqual(presentation.line_text(node, 'polite', patched), entry['base'])
        self.assertEqual(presentation.line_text(node, 'close', patched), '반말 변형')  # F22

    def test_invalid_variant_tier_fails(self):
        texts = copy.deepcopy(TEXTS)
        key = next(iter(texts['text']))
        texts['text'][key]['variants'] = {'close': '애교 변형'}  # F22: no third wording level
        with self.assertRaises(core.RuleError):
            content_loader.build_catalog(STORY, texts)

    def test_names_come_from_table(self):
        texts = copy.deepcopy(TEXTS)
        texts['text']['cast.cast.01.name']['base'] = '루미'
        self.assertEqual(content_loader.build_catalog(STORY, texts)['casts']['cast.01']['name'], '루미')

    def test_scene_badge_comes_from_table(self):
        story, texts = copy.deepcopy(STORY), copy.deepcopy(TEXTS)
        event = next(e for e in story['events'] if e.get('sceneInfo', {}).get('weatherKey'))
        key = event['sceneInfo']['weatherKey']
        texts['text'][key]['base'] = '비'
        converted = content_loader.build_catalog(story, texts)['events'][event['id']]
        self.assertEqual(converted['sceneInfo']['weather'], '비')
        self.assertNotIn('weatherKey', converted['sceneInfo'])

    def test_audio_caption_comes_from_table(self):
        # events[].audio is classified by the Unity collaboration PR (#37) as T; stand in for it here.
        saved = (save_contract._PATTERNS, dict(save_contract._CLASS_CACHE))
        save_contract._PATTERNS = sorted(save_contract._PATTERNS + [
            (len('events[].audio'), __import__('re').compile(r'^events\[\]\.audio(?=$|\.|\[)'), 'T', 'events[].audio')],
            key=lambda r: -r[0])
        save_contract._CLASS_CACHE.clear()
        try:
            story, texts = copy.deepcopy(STORY), copy.deepcopy(TEXTS)
            event = story['events'][0]
            key = 'event.%s.audio.0.caption' % event['id']
            event['audio'] = {'cues': [{'id': 'opening', 'captionKey': key}]}
            texts['text'][key] = {'base': '문이 열린다'}
            converted = content_loader.build_catalog(story, texts)['events'][event['id']]
            self.assertEqual(converted['audio']['cues'][0], {'id': 'opening', 'captionKo': '문이 열린다'})
        finally:
            save_contract._PATTERNS = saved[0]
            save_contract._CLASS_CACHE.clear()
            save_contract._CLASS_CACHE.update(saved[1])


class ExportedSameGame(unittest.TestCase):
    def test_nodes_starts_and_inventory(self):
        assert_same_event_fields(self, EXPORTED)
        self.assertEqual(set(EXPORTED['nodes']), set(V4['nodes']))
        for nid, node in V4['nodes'].items():
            other = EXPORTED['nodes'][nid]
            for field in NODE_FIELDS:
                self.assertEqual(other.get(field), node.get(field), (nid, field))
            self.assertEqual([{k: o.get(k) for k in OPTION_FIELDS} for o in other.get('options', [])],
                             [{k: o.get(k) for k in OPTION_FIELDS} for o in node.get('options', [])], nid)
        self.assertEqual({e: v['start'] for e, v in EXPORTED['events'].items()},
                         {e: v['start'] for e, v in V4['events'].items()})
        a, b = dict(V4['inventory']), dict(EXPORTED['inventory'])
        a.pop('structureFingerprint'); b.pop('structureFingerprint')
        self.assertEqual(a, b)
        self.assertTrue(save_contract.additive_compatible(V4['inventory'], EXPORTED['inventory']))

    def test_legal_witness_paths(self):
        for outcome, schedule, policy in (('happy', P.schedule_for(P.witness(0, 'gt')), 'positive'), ('bad', {}, 'neutral')):
            old = P.LegalRun(V4, 'export-' + outcome, 0, 'gt', schedule, outcome, policy, policy)
            new = P.LegalRun(EXPORTED, 'export-' + outcome, 0, 'gt', schedule, outcome, policy, policy)
            old.finish(); new.finish()
            self.assertEqual(old.commands, new.commands)
            self.assertEqual(strip(old.state), strip(new.state))

    def test_old_and_current_saves(self):
        checked = 0
        for folder in L.fixture_sets():
            for row in L.load(folder / 'manifest.json')['saves']:
                data = L.save_json(folder / row['file'])
                if data.get('narrative_route_key', 'saeyan') != 'saeyan':
                    continue
                status, state, reason = core.prepare_load(data['year_state_preflight'], EXPORTED)
                self.assertEqual(status, save_contract.MIGRATED, row['file'] + ': ' + reason)
                self.assertEqual((state['mode'], state['cursor']['nodeID'], state['revision']),
                                 (row['mode'], row['nodeID'], row['revision']))
                checked += 1
        self.assertGreater(checked, 0)
        run = P.LegalRun(V4, 'export-mid', 0, 'gt', P.schedule_for(P.witness(0, 'gt')), 'happy')
        old = run.run_until(lambda s: s['mode'] == 'boundary')
        status, loaded, reason = core.prepare_load(json.loads(json.dumps(old)), EXPORTED)
        self.assertEqual(status, save_contract.MIGRATED, reason)
        self.assertEqual(strip(loaded), strip(old))

    def test_main_build_saves_open_in_game(self):
        # A save made by an earlier main build (structure fc91d2..., or older 149614a0... via its reviewed
        # flagBackfill entry) reaches the shipped game catalog. F16 runtime: the last step is the reviewed
        # mapped entry with eventMerge (30 scene events -> 4 events); test_event_merge covers real saves.
        self.assertFalse(save_contract.additive_compatible(L.INVENTORIES[MAIN_SAEYAN], GAME['inventory']))
        merge = [m for m in L.COMPAT['migrations'] if m.get('eventMerge')]
        self.assertEqual(len(merge), 1)
        self.assertEqual((merge[0]['kind'], merge[0]['to']),
                         ('mapped', 'b30882ad780ff8b44cfc5e0f4234af4847dbba7195d745bdb5c989a0e71d246c'))
        # Reviewed steps lead on from the merge to the shipped structure (b30882ad -> b1a290f4 quick endings (#52)
        # -> f24b964a 13 generated casts (#59)): a chain, not one step.
        reach, frontier = {merge[0]['to']}, [merge[0]['to']]
        while frontier:
            here = frontier.pop()
            for step in L.COMPAT['migrations']:
                if step['from'] == here and step['to'] not in reach:
                    reach.add(step['to'])
                    frontier.append(step['to'])
        # The last hop may be automatic: a structure that only adds events, nodes, choices or days to a reviewed one
        # (the event table's first-meeting event) needs no new step (additive_compatible).
        self.assertTrue(GAME['structureFingerprint'] in reach or any(
            fp in L.INVENTORIES and save_contract.additive_compatible(L.INVENTORIES[fp], GAME['inventory']) for fp in reach))
        self.assertEqual(sorted(merge[0]['eventMerge']), ['p3.common.m03', 'p3.common.m05', 'p3.common.m07', 'p3.common.m10'])
        # The Lua catalog gained the 13 generated casts (#59): a new cast is a reviewed `mapped` step (policy `add`),
        # not an automatic additive one.
        self.assertFalse(save_contract.additive_compatible(L.INVENTORIES[MAIN_LUA], L.lua()['inventory']))
        self.assertTrue(any(step['from'] == MAIN_LUA and step['to'] == L.lua()['structureFingerprint']
                            and step['kind'] == 'mapped' and len(step['castChanges']) == 13
                            for step in L.COMPAT['migrations']))
        run = P.LegalRun(V4, 'main-mid', 0, 'gt', P.schedule_for(P.witness(0, 'gt')), 'happy')
        state = run.run_until(lambda s: s['mode'] == 'boundary')
        for fp in (MAIN_SAEYAN, '149614a0bb23d86d7acc199a1972415aac0dc542667ec5a5c51c9e536a687c0d'):
            old = json.loads(json.dumps(state))
            old['structureFingerprint'] = fp
            status, loaded, reason = core.prepare_load(old, GAME)
            self.assertEqual(status, save_contract.MIGRATED, fp + ': ' + reason)
            self.assertEqual(loaded['structureFingerprint'], GAME['structureFingerprint'])
            self.assertEqual((loaded['mode'], loaded['cursor'], loaded['revision'], loaded['relationships']),
                             (state['mode'], state['cursor'], state['revision'], state['relationships']))

    def test_gallery_and_text_table(self):
        run = P.LegalRun(V4, 'export-replay', 0, 'gt', P.schedule_for(P.witness(0, 'gt')), 'happy')
        state = run.finish()
        profile = core.profile_unlock(core.new_profile(), state, V4)
        replay = core.get_ending_replay(state['ending']['endingID'], profile, EXPORTED)
        self.assertTrue(replay['event']['lines'])
        self.assertEqual(content_loader.build_catalog(EXPORTED_STORY, EXPORTED_TEXTS)['structureFingerprint'],
                         EXPORTED['structureFingerprint'])
        self.assertFalse(any(save_contract.classify('events[].' + field) == 'D'
                             for event in EXPORTED_STORY['events'] for field in event
                             if field in ('purpose', 'beatContract', 'presentationContract', 'status', 'callbacks')))


if __name__ == '__main__':
    unittest.main(verbosity=1)
