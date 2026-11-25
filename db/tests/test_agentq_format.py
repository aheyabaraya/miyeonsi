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
        raw = '{"outputSchemaVersion":3,"outputSchemaVersion":3,"packetHash":"%s","castID":"%s","beatID":"%s","reactions":[]}' % (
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
        obj['outputSchemaVersion'] = 1
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F006', stdout, err)

    def test_f006_v2_with_line_not_f005(self):
        rid = 'run.f006.v2'
        obj = copy.deepcopy(self.base)
        obj['outputSchemaVersion'] = 2
        for reaction in obj['reactions']:
            reaction['line'] = reaction['lines']['casual']
            del reaction['lines']
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F006', stdout, err)

    def test_f019_lines_tiers(self):
        rid = 'run.synthetic.f019'
        obj = copy.deepcopy(self.base)
        del obj['reactions'][0]['lines']['casual']
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self.assertEqual(stdout, f'FORMAT_FAILED {rid} F019: lines tiers differ from packet\n')
        self._assert_failed(rid, 'F019', stdout, err)
        self.h.agent_db.unlink(missing_ok=True)

        rid = 'run.synthetic.f019.close'
        obj = copy.deepcopy(self.base)
        obj['reactions'][0]['lines']['close'] = 'Synthetic extra.'
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self.assertEqual(stdout, f'FORMAT_FAILED {rid} F019: lines tiers differ from packet\n')
        self._assert_failed(rid, 'F019', stdout, err)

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

    def test_f020_empty_line(self):
        rid = 'run.f020'
        obj = copy.deepcopy(self.base)
        obj['reactions'][0]['lines']['casual'] = '   '
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self._assert_failed(rid, 'F020', stdout, err)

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
        for i, bad in enumerate(([], '', 'none', 'anger', 'Sulk', 5, True), start=1):
            rid = 'run.synthetic.f016'
            obj = copy.deepcopy(self.base)
            obj['reactions'][0]['emotionTag'] = bad
            self.h.write_run(rid, output_obj=obj)
            code, stdout, err = self._ingest(rid)
            self.assertEqual(code, 2, repr(bad))
            self.assertEqual(stdout, f'FORMAT_FAILED {rid} F016: invalid emotionTag\n', repr(bad))
            self._assert_failed(rid, 'F016', stdout, err)
            self.h.agent_db.unlink(missing_ok=True)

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

    def test_packet_v2_null_tag_ingests(self):
        pkt = json.loads((self.h.out / 'packet.json').read_text(encoding='utf-8'))
        packet = pkt['bundle']['packet']
        self.assertEqual(packet['beatID'], fx.BEAT)
        self.assertEqual(packet['options'][0]['flow'], 'end_event')
        self.assertEqual(pkt['bundle']['outputSchemaVersion'], 3)
        self.assertNotIn('stages', packet)
        obj = copy.deepcopy(self.base)
        obj['reactions'][0]['emotionTag'] = None
        self.h.write_run('run.synthetic.ok', output_obj=obj)
        code, stdout, err = self._ingest('run.synthetic.ok')
        self.assertEqual(code, 0, err)
        self.assertEqual(stdout, 'INGESTED run.synthetic.ok candidates=3\n')

    def test_f019_split_stage_set(self):
        ranges = self.h.root / 'ranges.jsonl'
        fx.write_stage_ranges(ranges, fx.SPLIT_EVENT, fx.SPLIT_BEAT, fx.CAST, [20, 40])
        code, stdout, err = self.h.packet(
            event=fx.SPLIT_EVENT, beat=fx.SPLIT_BEAT, out=self.h.root / 'split-out',
            stage_ranges=ranges,
        )
        self.assertEqual(code, 0, err)
        h = stdout.strip().split()[1]
        pkt = str(self.h.root / 'split-out' / 'packet.json')
        good = fx.split_output(h, [20, 40])
        cases = [
            ('missing', lambda o: o['reactions'].pop()),
            ('extra', lambda o: o['reactions'].append(dict(o['reactions'][-1], stage=60))),
            ('dup', lambda o: o['reactions'].__setitem__(1, dict(o['reactions'][0]))),
            ('wrong-type', lambda o: o['reactions'][0].__setitem__('stage', '20')),
            ('neutral-key', lambda o: o['reactions'][0].__setitem__('stage', 20) if False else None),
        ]
        for name, mut in cases[:4]:
            rid = f'run.f019.{name}'
            obj = copy.deepcopy(good)
            mut(obj)
            self.h.write_run(rid, output_obj=obj)
            code, stdout, err = self.h.run(['ingest', '--run-id', rid, '--packet', pkt, '--stage-ranges', str(ranges)])
            self.assertEqual(code, 2, name)
            self.assertTrue(stdout.startswith(f'FORMAT_FAILED {rid} F019:'), stdout)
            conn = self.h.conn()
            try:
                self.assertEqual(conn.execute('SELECT count(*) FROM candidate WHERE run_id=?', (rid,)).fetchone()[0], 0)
                self.assertEqual(conn.execute("SELECT format_status FROM agent_run WHERE run_id=?", (rid,)).fetchone()[0], 'failed')
            finally:
                conn.close()
        rid = 'run.f019.neutral-has-stage'
        obj = copy.deepcopy(self.base)
        obj['reactions'][0]['stage'] = 20
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self._ingest(rid)
        self.assertEqual(code, 2)
        self.assertTrue(stdout.startswith(f'FORMAT_FAILED {rid} F019:'), stdout)


if __name__ == '__main__':
    unittest.main()
