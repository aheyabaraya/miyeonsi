#!/usr/bin/env python3
"""§8 test 4: one mutation per F001–F018."""
import copy, json, pathlib, sys, tempfile, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agentq_fixture as fx  # noqa: E402


class FormatTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.h = fx.Harness(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.h.restore)
        code, stdout, err = self.h.packet()
        self.assertEqual(code, 0, err)
        self.hsh = stdout.strip().split()[1]
        self.base = fx.base_output(self.hsh)
        self.pkt = str(self.h.out / 'packet.json')

    def _ingest(self, run_id, **kwargs):
        return self.h.run(['ingest', '--run-id', run_id, '--packet', self.pkt])

    def _assert_failed(self, run_id, code_name, stdout, err, exit_code=2):
        self.assertEqual(exit_code, 2 if exit_code == 2 else exit_code)
        self.assertEqual(err, '')
        self.assertTrue(stdout.startswith(f'FORMAT_FAILED {run_id} {code_name}:'), stdout)
        conn = self.h.conn()
        try:
            runs = conn.execute('SELECT * FROM agent_run WHERE run_id=?', (run_id,)).fetchall()
            cands = conn.execute('SELECT count(*) FROM candidate WHERE run_id=?', (run_id,)).fetchone()[0]
            self.assertEqual(len(runs), 1)
            self.assertEqual(runs[0]['format_status'], 'failed')
            self.assertEqual(cands, 0)
            errors = json.loads(runs[0]['format_errors_json'])
            self.assertEqual(len(errors), 1)
            self.assertEqual(errors[0]['code'], code_name)
        finally:
            conn.close()
        # failed run is not a cache hit
        code, out, e = self.h.packet()
        self.assertEqual(code, 0, e)
        self.assertTrue(out.startswith('NEW '), out)

    def test_f001_no_agent_text(self):
        rid = 'run.f001'
        self.h.write_run(rid, extra_events=[])
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F001', stdout, err)

    def test_f002_not_one_object(self):
        rid = 'run.f002'
        payload = json.dumps(self.base)
        self.h.write_run(rid, text=payload + '\n' + payload)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F002', stdout, err)

    def test_f003_invalid_json(self):
        rid = 'run.f003'
        self.h.write_run(rid, text='{not json')
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F003', stdout, err)

    def test_f004_duplicate_key(self):
        rid = 'run.f004'
        raw = '{"outputSchemaVersion":1,"outputSchemaVersion":1,"packetHash":"%s","castID":"%s","beatID":"%s","reactions":[]}' % (
            self.hsh, fx.CAST, fx.BEAT)
        self.h.write_run(rid, text=raw)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F004', stdout, err)

    def test_f005_shape(self):
        rid = 'run.f005'
        obj = copy.deepcopy(self.base)
        obj['extra'] = 1
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F005', stdout, err)

    def test_f006_version(self):
        rid = 'run.f006'
        obj = copy.deepcopy(self.base)
        obj['outputSchemaVersion'] = 2
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F006', stdout, err)

    def test_f007_hash(self):
        rid = 'run.f007'
        obj = copy.deepcopy(self.base)
        obj['packetHash'] = '0' * 64
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F007', stdout, err)

    def test_f008_cast(self):
        rid = 'run.f008'
        obj = copy.deepcopy(self.base)
        obj['castID'] = 'cast.other'
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F008', stdout, err)

    def test_f009_beat(self):
        rid = 'run.f009'
        obj = copy.deepcopy(self.base)
        obj['beatID'] = 'other.choice'
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F009', stdout, err)

    def test_f010_options(self):
        rid = 'run.f010'
        obj = copy.deepcopy(self.base)
        obj['reactions'][2]['optionID'] = fx.OPTIONS[0]
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F010', stdout, err)

    def test_f011_delta(self):
        rid = 'run.f011'
        obj = copy.deepcopy(self.base)
        obj['reactions'][0]['affectionDelta'] = 1
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F011', stdout, err)

    def test_f012_class(self):
        rid = 'run.f012'
        obj = copy.deepcopy(self.base)
        obj['reactions'][0]['reactionClass'] = 'nope'
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F012', stdout, err)

    def test_f013_empty_line(self):
        rid = 'run.f013'
        obj = copy.deepcopy(self.base)
        obj['reactions'][0]['line'] = '   '
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F013', stdout, err)

    def test_f014_persona_section(self):
        rid = 'run.f014'
        obj = copy.deepcopy(self.base)
        obj['reactions'][0]['rationale'] = ['persona:persona.synthetic#missing']
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F014', stdout, err)

    def test_f015_other_heroines(self):
        rid = 'run.f015'
        obj = copy.deepcopy(self.base)
        obj['reactions'][0]['otherHeroines'] = 'nope'
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F015', stdout, err)

    def test_f016_emotion(self):
        rid = 'run.f016'
        obj = copy.deepcopy(self.base)
        obj['reactions'][0]['emotion'] = 'nope'
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F016', stdout, err)

    def test_f017_receipt(self):
        rid = 'run.f017'
        self.h.write_run(rid, output_obj=self.base, receipt={'exit_code': 1})
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F017', stdout, err)

    def test_f018_execution(self):
        rid = 'run.f018'
        self.h.write_run(rid, output_obj=self.base, receipt={'model': 'grok-4.7'})
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F018', stdout, err)


if __name__ == '__main__':
    unittest.main()
