#!/usr/bin/env python3
"""F20 §3 test 4: two-tier seed write, template vs authored preview, verify, rollback."""
import json, pathlib, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agentq_fixture as fx  # noqa: E402
import yeardb  # noqa: E402
from agentq.hashing import canonical  # noqa: E402


LINE_ID = f'{fx.OPTIONS[0]}.agent.{fx.CAST}.001'


def _kind(obj):
    if 'seed_table' in obj:
        return 'content_provenance'
    if 'speech_tier' in obj and 'section' not in obj:
        return 'line_variant'
    if 'line_id' in obj and 'section' in obj:
        return 'event_line'
    return 'effect'


def _previews(stdout):
    rows = []
    for line in stdout.splitlines():
        if line.startswith('SEED_PREVIEW '):
            rows.append(json.loads(line[len('SEED_PREVIEW '):]))
    return rows


class F20SeedTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.h = fx.Harness(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.h.restore)

    def _ingest_option_a(self):
        code, stdout, err = self.h.packet()
        self.assertEqual(code, 0, err)
        hashed = stdout.strip().split()[1]
        self.h.write_run('run.synthetic.1', output_obj=fx.f20_output(hashed))
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.synthetic.1', '--packet', str(self.h.out / 'packet.json')],
        )
        self.assertEqual(code, 0, err)
        return hashed

    def _set_choice_family(self, family):
        data = yeardb.load_seed_dicts(self.h.seed)
        for row in data['choice']:
            if row['choice_id'] == fx.CHOICE_ID:
                row['choice_family'] = family
        yeardb.write_seed(data, self.h.seed)

    def test_personality_family_still_writes_effect_preview_is_dry(self):
        # R4: no template-event marker exists yet, so a personality choice takes the legacy path (effect row written).
        self._ingest_option_a()
        self._set_choice_family('personality')
        before = fx.seed_snapshot(self.h.seed)
        code, stdout, err = self.h.run(['review', 'approve', '1'])
        self.assertEqual(code, 0, err)
        self.assertTrue(stdout.startswith('APPROVED 1\n'), stdout)
        kinds = [_kind(r) for r in _previews(stdout)]
        self.assertEqual(kinds.count('event_line'), 1)
        self.assertEqual(kinds.count('line_variant'), 1)
        self.assertEqual(kinds.count('content_provenance'), 3)
        self.assertEqual(kinds.count('effect'), 1)
        self.assertEqual(len(kinds), 6)
        self.assertEqual(fx.seed_snapshot(self.h.seed), before)

    def test_authored_preview_six_rows_then_write_verify_rollback(self):
        self._ingest_option_a()
        self._set_choice_family('authored')
        before = fx.seed_snapshot(self.h.seed)
        code, stdout, err = self.h.run(['review', 'approve', '1'])
        self.assertEqual(code, 0, err)
        kinds = [_kind(r) for r in _previews(stdout)]
        self.assertEqual(kinds.count('event_line'), 1)
        self.assertEqual(kinds.count('line_variant'), 1)
        self.assertEqual(kinds.count('effect'), 1)
        self.assertEqual(kinds.count('content_provenance'), 3)
        self.assertEqual(len(kinds), 6)
        self.assertEqual(fx.seed_snapshot(self.h.seed), before)

        code, stdout, err = self.h.run(['review', 'approve', '1', '--write-seed'])
        self.assertEqual(code, 0, err)
        self.assertTrue(stdout.startswith('APPROVED 1\n'), stdout)
        self.assertNotEqual(fx.seed_snapshot(self.h.seed), before)

        found_line = None
        for raw in (self.h.seed / 'event_line.jsonl').read_text(encoding='utf-8').splitlines():
            row = json.loads(raw)
            if row['line_id'] == LINE_ID:
                found_line = row
        self.assertIsNotNone(found_line)
        self.assertEqual(found_line['base_tier'], 'polite')
        self.assertEqual(found_line['text'], fx.F20_POLITE[0])

        found_variant = None
        for raw in (self.h.seed / 'line_variant.jsonl').read_text(encoding='utf-8').splitlines():
            row = json.loads(raw)
            if row['line_id'] == LINE_ID and row['speech_tier'] == 'casual':
                found_variant = row
        self.assertIsNotNone(found_variant)
        self.assertEqual(found_variant['text'], fx.F20_CASUAL[0])
        self.assertEqual(found_variant['text_key'], LINE_ID)

        prov_keys = []
        for raw in (self.h.seed / 'content_provenance.jsonl').read_text(encoding='utf-8').splitlines():
            row = json.loads(raw)
            if row['candidate_id'] == 1 and row['seed_table'] in ('event_line', 'line_variant'):
                prov_keys.append((row['seed_table'], row['seed_row_key']))
        self.assertIn(('event_line', canonical({'line_id': LINE_ID})), prov_keys)
        self.assertIn(
            ('line_variant', canonical({'line_id': LINE_ID, 'speech_tier': 'casual'})),
            prov_keys,
        )

        code, stdout, err = self.h.run(['review', 'verify'])
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'OK\n')

        after_write = fx.seed_snapshot(self.h.seed)
        code, stdout, err = self.h.run(['review', 'approve', '1', '--write-seed'])
        self.assertEqual(code, 0, err)
        self.assertEqual(fx.seed_snapshot(self.h.seed), after_write)

        variant_path = self.h.seed / 'line_variant.jsonl'
        rows = [json.loads(raw) for raw in variant_path.read_text(encoding='utf-8').splitlines() if raw.strip()]
        for row in rows:
            if row['line_id'] == LINE_ID and row['speech_tier'] == 'casual':
                row['text'] = 'Synthetic corrupted.'
        variant_path.write_text(
            ''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rows),
            encoding='utf-8',
        )
        code, stdout, err = self.h.run(['review', 'verify'])
        self.assertEqual(code, 1)
        self.assertIn(
            'MISMATCH seed_bytes line_variant ' + canonical({'line_id': LINE_ID, 'speech_tier': 'casual'}),
            stdout,
        )
        variant_path.write_bytes(after_write['line_variant.jsonl'])

    def test_write_seed_after_first_replace_rolls_back(self):
        self._ingest_option_a()
        before = fx.seed_snapshot(self.h.seed)
        code, stdout, err = self.h.run(
            ['review', 'approve', '1', '--write-seed'],
            inject_fail='after_first_replace',
        )
        self.assertEqual(code, 1)
        self.assertEqual(fx.seed_snapshot(self.h.seed), before)
        conn = self.h.conn()
        try:
            self.assertEqual(
                conn.execute('SELECT review_status FROM candidate WHERE candidate_id=1').fetchone()[0],
                'pending',
            )
        finally:
            conn.close()


if __name__ == '__main__':
    unittest.main()
