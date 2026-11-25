#!/usr/bin/env python3
"""F20 §3 test 3: packet month/relation/speechTiers, F019/F020/F006, voice stubs."""
import copy, json, pathlib, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import agentq_fixture as fx  # noqa: E402
import yeardb  # noqa: E402
from agentq.hashing import input_hash  # noqa: E402
from agentq import contracts  # noqa: E402


def _issue(code, severity):
    return {
        'code': code,
        'severity': severity,
        'sentenceIndex': 0,
        'stage': None,
        'evidence': '',
        'expected': [],
        'found': code,
    }


def voice_pass(variants, profile, ctx):
    return {tier: contracts.voice_result_v1('pass', []) for tier in variants}


def voice_identical(variants, profile, ctx):
    return {
        tier: contracts.voice_result_v1('warn', [_issue('VARIANT_IDENTICAL', 'warn')])
        for tier in variants
    }


def voice_tier_level(variants, profile, ctx):
    return {
        tier: contracts.voice_result_v1('fail', [_issue('VARIANT_TIER_LEVEL', 'fail')])
        for tier in variants
    }


def rule_trap(option_id, cast_id, beat_id, state):
    if option_id == fx.OPTIONS[0]:
        return (-5, 'trap.synthetic')
    return fx.default_rule(option_id, cast_id, beat_id, state)


class F20PacketTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.h = fx.Harness(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.h.restore)

    def _set_relation(self, value):
        data = yeardb.load_seed_dicts(self.h.seed)
        for row in data['cast']:
            if row['cast_id'] == fx.CAST:
                row['relation'] = value
        yeardb.write_seed(data, self.h.seed)
        self.h.rebuild_content()
        # the range artifact is the relation source (event-system ee75af2); keep it consistent with the cast row
        fx.write_stage_ranges(
            self.h.repo / 'build' / 'eventsys' / 'stage_ranges.jsonl',
            fx.EVENT, fx.BEAT, fx.CAST, list(fx.DEFAULT_AFFECTION_STAGES), relation=value,
        )

    def test_relation_mismatch_between_cast_and_range_is_p016(self):
        self._set_relation('senior')
        fx.write_stage_ranges(
            self.h.repo / 'build' / 'eventsys' / 'stage_ranges.jsonl',
            fx.EVENT, fx.BEAT, fx.CAST, list(fx.DEFAULT_AFFECTION_STAGES), relation='peer',
        )
        code, stdout, err = self.h.packet(out=self.h.root / 'p016')
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('ERROR P016: relation differs between cast and stage range'), err)

    def test_packet_month_relation_tiers_and_schema3_hash(self):
        self._set_relation('senior')
        dest = self.h.root / 'pkt'
        code, stdout, err = self.h.packet(out=dest)
        self.assertEqual(code, 0, err)
        h3 = stdout.strip().split()[1]
        doc = json.loads((dest / 'packet.json').read_text(encoding='utf-8'))
        packet = doc['bundle']['packet']
        self.assertEqual(packet['eventID'], fx.EVENT)
        self.assertEqual(packet['beatID'], fx.BEAT)
        self.assertEqual(packet['castID'], fx.CAST)
        self.assertEqual(packet['month'], '2024-07')
        self.assertEqual(packet['relation'], 'senior')
        self.assertEqual(packet['speechTiers'], ['polite', 'casual'])
        self.assertEqual(packet['affectionStage'], [20, 40])
        self.assertEqual(doc['bundle']['outputSchemaVersion'], 3)
        bundle2 = dict(doc['bundle'])
        bundle2['outputSchemaVersion'] = 2
        self.assertNotEqual(input_hash(bundle2), h3)
        self.assertEqual(input_hash(doc['bundle']), h3)

    def test_p015_missing_range_and_missing_speech_tiers(self):
        dest = self.h.root / 'p015'
        dest.mkdir()
        code, stdout, err = self.h.packet(out=dest, stage_ranges=self.h.root / 'missing.jsonl')
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR P015: no speech tiers/month for {fx.BEAT} {fx.CAST}\n')
        self.assertEqual(list(dest.iterdir()), [])

        path = self.h.root / 'no-tiers.jsonl'
        fx.write_stage_ranges(path, fx.EVENT, fx.BEAT, fx.CAST, [20, 40], speech_tiers=False)
        code, stdout, err = self.h.packet(out=dest, stage_ranges=path)
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR P015: no speech tiers/month for {fx.BEAT} {fx.CAST}\n')

        split_dest = self.h.root / 'p013-split'
        split_dest.mkdir()
        code, stdout, err = self.h.packet(
            event=fx.SPLIT_EVENT, beat=fx.SPLIT_BEAT, out=split_dest,
            stage_ranges=self.h.root / 'missing-split.jsonl',
        )
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR P013: no stage range for {fx.SPLIT_BEAT} {fx.CAST}\n')

        split_path = self.h.root / 'split-no-tiers.jsonl'
        fx.write_stage_ranges(
            split_path, fx.SPLIT_EVENT, fx.SPLIT_BEAT, fx.CAST, [20, 40], speech_tiers=False,
        )
        code, stdout, err = self.h.packet(
            event=fx.SPLIT_EVENT, beat=fx.SPLIT_BEAT, out=split_dest, stage_ranges=split_path,
        )
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR P015: no speech tiers/month for {fx.SPLIT_BEAT} {fx.CAST}\n')

    def test_f019_f020_f006(self):
        code, stdout, err = self.h.packet()
        self.assertEqual(code, 0, err)
        hashed = stdout.strip().split()[1]
        pkt = str(self.h.out / 'packet.json')

        rid = 'run.synthetic.f019'
        obj = fx.f20_output(hashed)
        del obj['reactions'][0]['lines']['casual']
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self.h.run(['ingest', '--run-id', rid, '--packet', pkt])
        self.assertEqual(code, 2)
        self.assertEqual(stdout, f'FORMAT_FAILED {rid} F019: lines tiers differ from packet\n')
        conn = self.h.conn()
        try:
            self.assertEqual(conn.execute('SELECT count(*) FROM candidate WHERE run_id=?', (rid,)).fetchone()[0], 0)
            self.assertEqual(
                conn.execute("SELECT format_status FROM agent_run WHERE run_id=?", (rid,)).fetchone()[0],
                'failed',
            )
        finally:
            conn.close()

        rid = 'run.synthetic.f019.close'
        obj = fx.f20_output(hashed)
        obj['reactions'][0]['lines']['close'] = 'Synthetic extra.'
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self.h.run(['ingest', '--run-id', rid, '--packet', pkt])
        self.assertEqual(code, 2)
        self.assertEqual(stdout, f'FORMAT_FAILED {rid} F019: lines tiers differ from packet\n')

        rid = 'run.synthetic.f020'
        obj = fx.f20_output(hashed)
        obj['reactions'][0]['lines']['casual'] = '   '
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self.h.run(['ingest', '--run-id', rid, '--packet', pkt])
        self.assertEqual(code, 2)
        self.assertTrue(stdout.startswith(f'FORMAT_FAILED {rid} F020: empty line for tier casual'), stdout)

        rid = 'run.synthetic.f006'
        obj = fx.f20_output(hashed)
        obj['outputSchemaVersion'] = 2
        self.h.write_run(rid, output_obj=obj)
        code, stdout, err = self.h.run(['ingest', '--run-id', rid, '--packet', pkt])
        self.assertEqual(code, 2)
        self.assertTrue(stdout.startswith(f'FORMAT_FAILED {rid} F006:'), stdout)

    def test_voice_stub_pass_warn_fail_and_rule_delta(self):
        code, stdout, err = self.h.packet()
        self.assertEqual(code, 0, err)
        hashed = stdout.strip().split()[1]
        pkt = str(self.h.out / 'packet.json')
        obj = fx.f20_output(hashed)

        def pkt_for(n):
            # one ok run per (input_hash, sample): later runs use their own sample index (cache rule I001)
            d = self.h.root / f'voice-{n}'
            d.mkdir(parents=True, exist_ok=True)
            c, o, e = self.h.packet(sample=n, out=d)
            self.assertEqual(c, 0, e)
            return str(d / 'packet.json')

        self.h.write_run('run.voice.pass', output_obj=obj)
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.voice.pass', '--packet', pkt],
            voice_fn=voice_pass,
        )
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            statuses = [r[0] for r in conn.execute(
                "SELECT voice_status FROM candidate WHERE run_id='run.voice.pass' ORDER BY candidate_id",
            )]
            self.assertEqual(statuses, ['pass', 'pass', 'pass'])
        finally:
            conn.close()

        self.h.write_run('run.voice.warn', output_obj=copy.deepcopy(obj))
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.voice.warn', '--packet', pkt_for(1)],
            voice_fn=voice_identical,
        )
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            row = conn.execute(
                "SELECT voice_status, voice_findings_json FROM candidate WHERE run_id='run.voice.warn' LIMIT 1",
            ).fetchone()
            self.assertEqual(row['voice_status'], 'warn')
            findings = json.loads(row['voice_findings_json'])
            self.assertEqual(findings['casual'][0]['code'], 'VARIANT_IDENTICAL')
        finally:
            conn.close()

        self.h.write_run('run.voice.fail', output_obj=copy.deepcopy(obj))
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.voice.fail', '--packet', pkt_for(2)],
            voice_fn=voice_tier_level,
        )
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            row = conn.execute(
                "SELECT candidate_id, voice_status FROM candidate WHERE run_id='run.voice.fail' AND option_id=?",
                (fx.OPTIONS[0],),
            ).fetchone()
            self.assertEqual(row['voice_status'], 'fail')
            cid = row['candidate_id']
        finally:
            conn.close()
        code, stdout, err = self.h.run(['review', 'approve', str(cid)], voice_fn=voice_tier_level)
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR R002: approval refused for candidate {cid}: effective voice is fail\n')

        self.h.agent_db.unlink(missing_ok=True)
        self.h.write_run('run.voice.stub', output_obj=copy.deepcopy(obj))
        code, stdout, err = self.h.run(
            ['--voice-stub', 'ingest', '--run-id', 'run.voice.stub', '--packet', pkt_for(3)],
            voice_fn=None,
        )
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            statuses = {r[0] for r in conn.execute(
                "SELECT voice_status FROM candidate WHERE run_id='run.voice.stub'",
            )}
            self.assertEqual(statuses, {'warn'})
            self.assertNotIn('pass', statuses)
        finally:
            conn.close()

        self.h.agent_db.unlink(missing_ok=True)
        self.h.write_run('run.voice.trap', output_obj=copy.deepcopy(obj))
        code, stdout, err = self.h.run(
            ['ingest', '--run-id', 'run.voice.trap', '--packet', pkt],
            voice_fn=voice_pass, rule_fn=rule_trap,
        )
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            row = conn.execute(
                "SELECT candidate_id, agent_delta, rule_delta, rule_trap_id FROM candidate "
                "WHERE run_id='run.voice.trap' AND option_id=?",
                (fx.OPTIONS[0],),
            ).fetchone()
            self.assertEqual(row['agent_delta'], 5)
            self.assertEqual(row['rule_delta'], -5)
            self.assertEqual(row['rule_trap_id'], 'trap.synthetic')
            cid = row['candidate_id']
        finally:
            conn.close()
        code, stdout, err = self.h.run(['review', 'approve', str(cid)], voice_fn=voice_pass, rule_fn=rule_trap)
        self.assertEqual(code, 0, err)
        conn = self.h.conn()
        try:
            approved = conn.execute(
                'SELECT approved_delta FROM candidate WHERE candidate_id=?', (cid,),
            ).fetchone()[0]
            self.assertEqual(approved, -5)
        finally:
            conn.close()


if __name__ == '__main__':
    unittest.main()
