#!/usr/bin/env python3
"""§8 test 2 and packet error codes."""
import json, pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agentq_fixture as fx  # noqa: E402
from agentq.hashing import input_hash  # noqa: E402


class PacketTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.h = fx.Harness(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.h.restore)

    def test_2_cached_ok_and_new_after_failed_run(self):
        (code, stdout, err), h = self.h.ingest_ok()
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, f'INGESTED run.synthetic.1 candidates=3\n')
        code, stdout, err = self.h.packet()
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'CACHED run.synthetic.1\n')
        self.assertEqual(err, '')

        out2 = self.h.root / 'out2'
        code, stdout, err = self.h.packet(sample=1, out=out2)
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, f'NEW {h}\n')
        obj = fx.base_output(h)
        obj['reactions'][0]['affectionDelta'] = 1
        self.h.write_run('run.synthetic.f011', output_obj=obj)
        code, stdout, err = self.h.run(['ingest', '--run-id', 'run.synthetic.f011', '--packet', str(out2 / 'packet.json')])
        self.assertEqual(code, 2, err)
        self.assertTrue(stdout.startswith('FORMAT_FAILED run.synthetic.f011 F011:'), stdout)
        code, stdout, err = self.h.packet(sample=1, out=self.h.root / 'out3')
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, f'NEW {h}\n')

    def test_p003_refuses_before_writing(self):
        # drop one option from the temp seed and rebuild
        opt = self.h.seed / 'choice_option.jsonl'
        lines = [ln for ln in opt.read_text(encoding='utf-8').splitlines() if fx.OPTIONS[2] not in ln]
        opt.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        # the dropped option's response lines and effects must go too, or the FK check rejects the seed
        for name in ('event_line.jsonl', 'effect.jsonl'):
            f = self.h.seed / name
            if f.exists():
                kept = [ln for ln in f.read_text(encoding='utf-8').splitlines() if fx.OPTIONS[2] not in ln]
                f.write_text(''.join(k + '\n' for k in kept), encoding='utf-8')
        import yeardb
        yeardb.build(str(self.h.content_db), self.h.seed).close()
        dest = self.h.root / 'p003-out'
        dest.mkdir()
        code, stdout, err = self.h.packet(out=dest)
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR P003: choice requires exactly 3 options: {fx.EVENT} (found 2)\n')
        self.assertEqual(list(dest.iterdir()), [])

    def test_p007_unregistered_cast(self):
        self.h.registry.write_text('{"persona":[],"voice":[],"execution":{"host":"native-grok","provider":"grok","model":"grok-4.6","effort":"high"}}\n', encoding='utf-8')
        code, stdout, err = self.h.packet()
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR P007: no persona/voice registered for cast {fx.CAST}\n')

    def test_p008_unknown_beat(self):
        code, stdout, err = self.h.run(['packet', '--event', fx.EVENT, '--beat', 'nope', '--cast', fx.CAST, '--out', str(self.h.out)])
        self.assertEqual(code, 1)
        self.assertIn('ERROR P008:', err)

    def test_negative_sample(self):
        code, stdout, err = self.h.run(['packet', '--event', fx.EVENT, '--beat', fx.BEAT, '--cast', fx.CAST, '--sample', '-1', '--out', str(self.h.out)])
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR P009: sample_index must be >= 0\n')

    def test_p013_invalid_and_missing_ranges(self):
        dest = self.h.root / 'p013'
        dest.mkdir()
        code, stdout, err = self.h.packet(
            event=fx.SPLIT_EVENT, beat=fx.SPLIT_BEAT, out=dest,
            stage_ranges=self.h.root / 'missing.jsonl',
        )
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR P013: no stage range for {fx.SPLIT_BEAT} {fx.CAST}\n')
        self.assertEqual(list(dest.iterdir()), [])

        def write_stages(stages):
            path = self.h.root / 'ranges.jsonl'
            fx.write_stage_ranges(path, fx.SPLIT_EVENT, fx.SPLIT_BEAT, fx.CAST, stages)
            return path

        for stages in ([], [40, 20], [20, 20], [10]):
            path = write_stages(stages)
            code, stdout, err = self.h.packet(
                event=fx.SPLIT_EVENT, beat=fx.SPLIT_BEAT, out=dest, stage_ranges=path,
            )
            self.assertEqual(code, 1, stages)
            self.assertEqual(err, f'ERROR P013: invalid stages for beat {fx.SPLIT_BEAT}\n', stages)

        path = self.h.root / 'bool.jsonl'
        path.write_text(json.dumps({
            'event_id': 'ev.design', 'beat_id': 'scene', 'game_event_id': fx.SPLIT_EVENT,
            'game_beat_id': fx.SPLIT_BEAT, 'game_cast_id': fx.CAST,
            'stages': True, 'input_hash': fx.RANGE_HASH, 'calc_version': fx.CALC_VERSION,
        }) + '\n', encoding='utf-8')
        code, stdout, err = self.h.packet(
            event=fx.SPLIT_EVENT, beat=fx.SPLIT_BEAT, out=dest, stage_ranges=path,
        )
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR P013: invalid stages for beat {fx.SPLIT_BEAT}\n')

        path = write_stages([20, 40])
        fx.write_stage_ranges(path, fx.EVENT, fx.BEAT, fx.CAST, [20, 40])
        code, stdout, err = self.h.packet(out=dest, stage_ranges=path)
        self.assertEqual(code, 0, err)
        doc = json.loads((dest / 'packet.json').read_text(encoding='utf-8'))
        packet = doc['bundle']['packet']
        self.assertNotIn('stages', packet)
        self.assertEqual(packet['affectionStage'], [20, 40])
        self.assertEqual(packet['speechTiers'], ['polite', 'casual'])

    def test_split_packet_key_order_and_i008(self):
        ranges = self.h.root / 'ok-ranges.jsonl'
        fx.write_stage_ranges(ranges, fx.SPLIT_EVENT, fx.SPLIT_BEAT, fx.CAST, [20, 40])
        dest = self.h.root / 'split-ok'
        code, stdout, err = self.h.packet(
            event=fx.SPLIT_EVENT, beat=fx.SPLIT_BEAT, out=dest, stage_ranges=ranges,
        )
        self.assertEqual(code, 0, err)
        doc = json.loads((dest / 'packet.json').read_text(encoding='utf-8'))
        packet = doc['bundle']['packet']
        # packet.json is canonical (sorted keys) so the hash/cache bytes are stable; check presence, not order
        self.assertTrue({'packetSchemaVersion', 'eventID', 'beatID', 'stages'} <= set(packet))
        self.assertEqual(packet['beatID'], fx.SPLIT_BEAT)
        self.assertEqual(packet['stages'], [20, 40])
        self.assertEqual(packet['rangeInputHash'], fx.RANGE_HASH)
        self.assertEqual(packet['calcVersion'], fx.CALC_VERSION)
        self.assertEqual(set(packet['options'][0]), {'optionID', 'text', 'pole', 'intentID', 'flow'})
        h = stdout.strip().split()[1]
        obj = fx.split_output(h, [20, 40])
        self.h.write_run('run.split.ok', output_obj=obj)
        code, stdout, err = self.h.run([
            'ingest', '--run-id', 'run.split.ok', '--packet', str(dest / 'packet.json'),
            '--stage-ranges', str(ranges),
        ])
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'INGESTED run.split.ok candidates=6\n')

        forged = json.loads((dest / 'packet.json').read_text(encoding='utf-8'))
        forged['bundle']['packet']['stages'] = [20, 40, 60]
        forged['inputHash'] = input_hash(forged['bundle'])
        fake = self.h.root / 'forged.json'
        fake.write_text(json.dumps(forged), encoding='utf-8')
        before = self.h.conn()
        try:
            n_runs = before.execute('SELECT count(*) FROM agent_run').fetchone()[0]
        finally:
            before.close()
        code, stdout, err = self.h.run([
            'ingest', '--run-id', 'run.split.i008', '--packet', str(fake),
            '--stage-ranges', str(ranges),
        ])
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR I008: packet stages differ from content for beat {fx.SPLIT_BEAT}\n')
        conn = self.h.conn()
        try:
            self.assertEqual(conn.execute('SELECT count(*) FROM agent_run').fetchone()[0], n_runs)
            self.assertIsNone(conn.execute("SELECT 1 FROM agent_run WHERE run_id='run.split.i008'").fetchone())
        finally:
            conn.close()

        flow_forged = json.loads((dest / 'packet.json').read_text(encoding='utf-8'))
        flow_forged['bundle']['packet']['options'][0]['flow'] = 'next_beat'
        flow_forged['inputHash'] = input_hash(flow_forged['bundle'])
        fake2 = self.h.root / 'flow-forged.json'
        fake2.write_text(json.dumps(flow_forged), encoding='utf-8')
        code, stdout, err = self.h.run([
            'ingest', '--run-id', 'run.split.i006', '--packet', str(fake2),
            '--stage-ranges', str(ranges),
        ])
        self.assertEqual(code, 1)
        self.assertEqual(
            err,
            f'ERROR I303: packet context differs from content for beat {fx.SPLIT_BEAT}\n',
        )

    def test_p015_non_split_missing_range_and_tiers(self):
        dest = self.h.root / 'p015'
        dest.mkdir()
        code, stdout, err = self.h.packet(out=dest, stage_ranges=self.h.root / 'missing-p015.jsonl')
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR P015: no speech tiers/month for {fx.BEAT} {fx.CAST}\n')
        self.assertEqual(list(dest.iterdir()), [])

        path = self.h.root / 'p015-no-tiers.jsonl'
        fx.write_stage_ranges(path, fx.EVENT, fx.BEAT, fx.CAST, [20, 40], speech_tiers=False)
        code, stdout, err = self.h.packet(out=dest, stage_ranges=path)
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR P015: no speech tiers/month for {fx.BEAT} {fx.CAST}\n')

    def test_range_rows_keyed_by_game_ids(self):
        # eventsys.ranges.v1 (F44): event_id/beat_id are design IDs; agentq looks up by the seed IDs
        # stored in game_event_id/game_beat_id (followups 2026-11-26).
        dest = self.h.root / 'keys'
        dest.mkdir()
        path = self.h.root / 'keys.jsonl'
        row = {'event_id': 'ev.2024-05.festival', 'beat_id': 'm05.b3', 'game_event_id': fx.EVENT,
               'game_beat_id': fx.BEAT, 'game_cast_id': fx.CAST, 'stages': [20, 40],
               'speech_tiers': ['polite', 'casual'], 'event_month': '2024-05',
               'input_hash': fx.RANGE_HASH, 'calc_version': fx.CALC_VERSION}
        path.write_text(json.dumps(row) + '\n', encoding='utf-8')
        code, stdout, err = self.h.packet(out=dest, stage_ranges=path)
        self.assertEqual(code, 0, err)
        packet = json.loads((dest / 'packet.json').read_text(encoding='utf-8'))['bundle']['packet']
        self.assertEqual(packet['affectionStage'], [20, 40])
        self.assertEqual(packet['speechTiers'], ['polite', 'casual'])
        self.assertEqual(packet['month'], '2024-05')

        old = self.h.root / 'keys-old.jsonl'
        old.write_text(json.dumps(dict({k: v for k, v in row.items() if not k.startswith('game_')},
                                       event_id=fx.EVENT, beat_id=fx.BEAT, game_cast_id=fx.CAST)) + '\n',
                       encoding='utf-8')
        dest2 = self.h.root / 'keys-old'
        dest2.mkdir()
        code, stdout, err = self.h.packet(out=dest2, stage_ranges=old)
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR P015: no speech tiers/month for {fx.BEAT} {fx.CAST}\n')


if __name__ == '__main__':
    unittest.main()
