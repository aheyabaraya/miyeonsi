#!/usr/bin/env python3
"""§8 test 2 and packet error codes."""
import pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agentq_fixture as fx  # noqa: E402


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


if __name__ == '__main__':
    unittest.main()
