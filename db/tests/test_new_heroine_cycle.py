#!/usr/bin/env python3
"""New-heroine cycle (2026-11-28): replay of the recorded model runs for ev.2024-04.m16.meet (모아, cast.16).

Offline. The cycle ran live once (portfolio: docs/portfolio/2026-11-28-new-heroine-cycle.md) and recorded every model
run under db/tests/fixtures/agentq_canned/<input hash>/. This test replays the two recordings that depend only on
repository inputs (the scene draft and the heroine reactions) through the same checks, and checks the recordings of
the reviews and the editor readings against the manuscript. A recording whose inputs changed since is stale: the test
skips with the hash to re-record, like the other recorded-run tests."""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
CANNED = REPO / 'db/tests/fixtures/agentq_canned'
EVENT = 'ev.2024-04.m16.meet'
GAME_EVENT = 'p3.m16.meet'
CAST = 'cast.16'


def cli(tmp, *args):
    run = subprocess.run(
        [sys.executable, str(REPO / 'db/tools/agentq.py'), '--agent-db', str(pathlib.Path(tmp) / 'agent.db'),
         '--runs-dir', str(pathlib.Path(tmp) / 'runs'), *args],
        cwd=REPO, capture_output=True, text=True)
    return run.returncode, run.stdout, run.stderr


def recordings():
    for meta in sorted(CANNED.glob('*/meta.json')):
        yield meta.parent, json.loads(meta.read_text(encoding='utf-8'))


def receipts_for(kind):
    """[(recording folder, receipt)] of the recordings whose meta.json `kind` is `kind`."""
    out = []
    for folder, meta in recordings():
        if meta.get('kind') == kind and (folder / 'receipt.json').is_file():
            out.append((folder, json.loads((folder / 'receipt.json').read_text(encoding='utf-8'))))
    return out


class Replay(unittest.TestCase):
    def test_scene_draft_replays_and_passes(self):
        """The recorded scene draft passes the format and scene checks against the packet it was made from.

        The packet pins the repository rules (model-context pack hash, calendar), so it changes whenever those
        sources do; the recording keeps its own packet, and the checks replay against that."""
        from db.tools.agentq import scenegen
        found = [(f, m) for f, m in recordings() if m.get('kind') == 'scene_draft' and m.get('eventID') == EVENT]
        if not found:
            self.skipTest('no recorded scene draft for the event')
        folder, _meta = found[0]
        packet = json.loads((folder / 'packet.json').read_text(encoding='utf-8'))['packet']
        events = [json.loads(l) for l in (folder / 'events.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
        text = ''.join(e.get('data', '') for e in events)
        obj = scenegen.validate_draft(text, packet, folder.name)
        event = scenegen.draft_to_event(obj, packet, None)
        from db.tools.eventsys import event_table
        problems, calc = scenegen.check_draft(event, event_table.load_scenes())
        self.assertEqual(problems, [])
        self.assertTrue(all(v == 'PASS' for v in calc.values()), calc)
        # The approved source is this draft (generatedBy names the run).
        approved = next(e for e in event_table.load_scenes()['events'] if e['eventID'] == EVENT)
        self.assertEqual(approved['generatedBy']['inputHash'], folder.name)
        self.assertEqual([s['sceneID'] for s in approved['scenes']], [s['sceneID'] for s in obj['scenes']])

    def test_heroine_reactions_replay_through_ingest(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = cli(tmp, 'generate', '--event', GAME_EVENT, '--cast', CAST, '--dry-run')
            self.assertEqual(code, 0, err + out)
            hashes = [line.split('hash=')[1].split()[0] for line in out.splitlines() if line.startswith('PACKET ')]
            self.assertEqual(len(hashes), 2, out)
            missing = [h for h in hashes if not (CANNED / h).is_dir()]
            if missing:
                self.skipTest(f'recording is stale for the current inputs ({missing[0][:12]}); re-record with generate --record')
            code, out, err = cli(tmp, 'generate', '--event', GAME_EVENT, '--cast', CAST, '--canned', str(CANNED))
        self.assertEqual(code, 0, err + out)
        self.assertEqual(out.count('INGESTED'), 2, out)
        # The recorded run of the line graph PR (heroine_reaction.v8, one call per beat): five of the six lines pass the
        # voice check; the b2 -5 line was recorded as it came back and failed it (the graph then wrote it again once).
        self.assertEqual(out.count('voice=pass'), 5, out)
        self.assertEqual(out.count('voice=fail'), 1, out)
        self.assertEqual(out.count('score=match'), 6, out)


class Recordings(unittest.TestCase):
    def manuscript(self):
        doc = json.loads((REPO / f'docs/design/scene-fill/lines/{EVENT}.json').read_text(encoding='utf-8'))
        return [item for scene in doc['scenes'] for opt in scene.get('options', []) for item in opt.get('reactions', [])
                if 'generated' in item]

    def test_promoted_lines_point_at_recorded_runs(self):
        promoted = self.manuscript()
        if not promoted:
            self.skipTest('no line has been promoted into the manuscript yet')
        known = {f.name: json.loads((f / 'receipt.json').read_text(encoding='utf-8')) for f, _m in recordings()
                 if (f / 'receipt.json').is_file()}
        for item in promoted:
            gen = item['generated']
            self.assertIn(gen['inputHash'], known, f"no recording for candidate {gen['candidateID']}")
            receipt = known[gen['inputHash']]
            self.assertEqual(receipt['status'], 'provider_completed')
            self.assertEqual(receipt['exit_code'], 0)
            self.assertEqual((receipt['provider'], receipt['model'], receipt['effort']), ('grok', 'grok-4.6', 'xhigh'))
            self.assertIn(gen['decisionSource'], ('collab', 'cli'))   # collab = decided on the site and pulled

    def test_recorded_editor_readings_parse(self):
        readings = receipts_for('editor_reading')
        if not readings:
            self.skipTest('no recorded editor reading')
        from db.tools.agentq import output
        for folder, receipt in readings:
            events = [json.loads(l) for l in (folder / 'events.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
            text = ''.join(e.get('data', '') for e in events if isinstance(e, dict))
            obj = output.extract_json_object(text)
            self.assertEqual(obj['kind'], 'editor_reading')
            self.assertIn(obj['verdict'], ('pass', 'revise', 'reject'))
            if obj['outputSchemaVersion'] == 1:     # first prompt (editor_reading.v1): one proposed line, base tier only
                self.assertEqual(obj['verdict'] == 'revise', isinstance(obj['revision'], str))
            elif obj['outputSchemaVersion'] == 5:   # editor_reading.v5 (line graph PR): the full revised line of every tier
                self.assertEqual(obj['verdict'] == 'revise', isinstance(obj['revision'], dict))
                if obj['revision']:
                    self.assertTrue(all(isinstance(t, str) and t.strip() for t in obj['revision'].values()))
            else:                                   # editor_reading.v2/v3: span edits for every tier
                self.assertIn(obj['outputSchemaVersion'], (2, 3))
                self.assertEqual(obj['verdict'] == 'revise', isinstance(obj['edits'], dict))
                if obj['outputSchemaVersion'] == 3 and obj['edits']:     # v3: each edit states its action
                    for entries in obj['edits'].values():
                        for e in entries:
                            self.assertEqual(set(e), {'span', 'to', 'draftVerb', 'editedVerb', 'sameAction'})
                            self.assertIsInstance(e['sameAction'], bool)

    def test_gate_reviews_cover_both_routes_for_minus_five(self):
        reviews = receipts_for('manuscript_gate')
        if not reviews:
            self.skipTest('no recorded gate review')
        providers = {r.get('provider') for _f, r in reviews}
        self.assertEqual(providers, {'grok', 'claude'})   # F127: the -5 reactions got both routes


class SiteList(unittest.TestCase):
    def test_collab_decision_for_an_already_promoted_candidate_is_refused(self):
        """Found in the new-heroine cycle: the site keeps pending decisions across reloads, so a pull carried decisions
        for candidates promoted since. Recording them left the queue and the manuscript apart (R003)."""
        from types import SimpleNamespace
        from db.tools.agentq import gate
        doc = json.loads((REPO / f'docs/design/scene-fill/lines/{EVENT}.json').read_text(encoding='utf-8'))
        promoted = [item['generated']['candidateID'] for scene in doc['scenes'] for opt in scene.get('options', [])
                    for item in opt.get('reactions', []) if 'generated' in item]
        if not promoted:
            self.skipTest('no promoted line in the manuscript')
        with tempfile.TemporaryDirectory() as tmp:
            ctx = SimpleNamespace(agent_db=pathlib.Path(tmp) / 'agent.db', lines_dir=REPO / 'docs/design/scene-fill/lines')
            rows = [{'id': n, 'batch_id': 'b', 'author': '검토자',
                     'new_value': {'candidateID': cid, 'gateKey': 'old', 'decision': 'pass'}}
                    for n, cid in enumerate(promoted, 1)]
            for accept in (False, True):
                result = gate.apply_collab(ctx, rows, accept=accept)
                self.assertEqual([r['ok'] for r in result], [False] * len(rows))
                self.assertTrue(all(r['message'].startswith('G063') for r in result), result)


if __name__ == '__main__':
    unittest.main()
