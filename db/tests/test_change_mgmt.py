#!/usr/bin/env python3
"""Change-management tests 3–10 and 13: tokens, names, tombstones, impact, C6 checks."""
import json, pathlib, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import change_fixture as fx  # noqa: E402
import yeardb  # noqa: E402
from yeardb.tokens import resolve_text, tokenize_field  # noqa: E402

PAIRS = (
    ('은', '는'), ('이', '가'), ('을', '를'), ('과', '와'),
    ('아', '야'), ('이야', '야'), ('이랑', '랑'), ('으로', '로'),
)
FIXED = ('의', '에게', '도', '만')
CONS = {p[0] for p in PAIRS}


def names_for(full, short=None, nick=None, cid=fx.CAST):
    d = {(cid): {('full', 'ko'): full}}
    kinds = d[cid]
    if short:
        kinds[('short', 'ko')] = short
    if nick:
        kinds[('nick', 'ko')] = nick
    return d


class TokenNameTests(unittest.TestCase):
    def test_3_particle_table_kinds_and_t001(self):
        cases = {
            '민': [p[0] for p in PAIRS],
            '나나': [p[1] for p in PAIRS],
            '별': ['은', '이', '을', '과', '아', '이야', '이랑', '로'],
        }
        for name, expected in cases.items():
            nm = names_for(name)
            for (cons, vow), exp in zip(PAIRS, expected):
                # '야' alone means the vocative 아/야; the copula must be written '이야' (spec §4 review rule).
                for written in ((cons,) if (cons, vow) == ('이야', '야') else (cons, vow)):
                    tok = '{cast:cast.01|' + written + '}'
                    self.assertEqual(resolve_text(tok, nm), name + exp, f'{name} {written}')
            for particle in FIXED:
                self.assertEqual(resolve_text('{cast:cast.01|' + particle + '}', nm), name + particle)
        nm = names_for('민', short='민민', nick='민아')
        self.assertEqual(resolve_text('{cast:cast.01}', nm), '민')
        self.assertEqual(resolve_text('{cast:cast.01.full}', nm), '민')
        self.assertEqual(resolve_text('{cast:cast.01.short}', nm), '민민')
        self.assertEqual(resolve_text('{cast:cast.01.nick}', nm), '민아')
        nm['cast.01'][('full', 'ko')] = '별'
        self.assertEqual(resolve_text('{cast:cast.01|은}', nm), '별은')
        nm_a = names_for('A')
        self.assertEqual(resolve_text('{cast:cast.01|은}', nm_a), 'A는')
        with self.assertRaises(yeardb.CliError) as cm:
            resolve_text('{cast:cast.missing}', names_for('민'))
        self.assertEqual(cm.exception.code, 'T001')
        with self.assertRaises(yeardb.CliError) as cm:
            resolve_text('{cast:cast.01|zz}', names_for('민'))
        self.assertEqual(cm.exception.code, 'T001')
        with self.assertRaises(yeardb.CliError) as cm:
            resolve_text('{cast:cast.01', names_for('민'))
        self.assertEqual(cm.exception.code, 'T001')

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cat = fx.Catalog(tmp.name)
        year, actors, _w = cat.bundle()
        self.assertNotIn('{cast:', year)
        self.assertNotIn('{cast:', actors['game/data/synthetic_actor.json'])
        self.assertEqual(json.loads(year)['events'][0]['lines'][0]['text'], '민은 간다.')

    def test_4_member_swap_changes_names_and_art(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cat = fx.Catalog(tmp.name)
        fx.write_png(cat.images / 'synthetic_m02.png', fx.PNG_M02)
        cat.rows['member'].append({
            'member_id': 'M02', 'source_version': None, 'canonical_mbti': None,
            'sort_order': 1, 'identity_ref': None, 'idol_member_ref': None,
        })
        cat.rows['member_name'].append({'member_id': 'M02', 'kind': 'full', 'locale': 'ko', 'text': '나나'})
        cat.rows['cast_member_assignment'].append({
            'cast_id': fx.CAST, 'seq': 1, 'member_id': 'M02',
            'status': 'approved', 'reason': 'Synthetic A', 'decided_on': '2026-11-25',
        })
        cat.rewrite()
        with self.assertRaises(yeardb.CliError) as cm:
            cat.bundle()
        self.assertEqual(cm.exception.code, 'N001')

        aid = 'asset.member.M02.actor.neutral'
        cat.rows['asset'].append({
            'asset_id': aid, 'kind': 'standing', 'member_id': 'M02',
            'current_revision': 1, 'contains_text': 0,
        })
        cat.rows['asset_revision'].append({
            'asset_id': aid, 'revision': 1, 'path': 'images/synthetic_m02.png',
            'path_root': 'game', 'sha256': fx.PNG_M02_SHA, 'bytes': len(fx.PNG_M02),
            'width': 1, 'height': 1, 'source_kind': 'generated', 'source_ref': None,
            'creator': None, 'generator_json': {}, 'license_terms': None,
            'rights_status': 'unknown', 'derived_from': None, 'replaced_reason': None,
            'created_at': '2026-11-25',
        })
        cat.rows['cast_asset'] = [{
            'cast_id': fx.CAST, 'use': 'base', 'affection_stage': -1, 'emotion_id': '',
            'asset_id': aid,
        }]
        cat.rows['actor_layout'][0]['member_id'] = 'M02'
        cat.rows['actor_layout'][0]['base_asset_id'] = aid
        cat.rows['actor_layout'][0]['frame_assets_json'] = {'frames': {'neutral': aid}, 'patches': {}}
        cat.rewrite()
        year = cat.year_obj()
        actor = cat.actor_obj()
        self.assertEqual(year['casts'][0]['name'], '나나')
        self.assertEqual(year['casts'][0]['canonicalMemberID'], 'M02')
        self.assertEqual(year['casts'][0]['gameCastID'], fx.CAST)
        self.assertEqual(year['casts'][0]['roleMBTI'], 'ENFP')
        self.assertEqual(year['speakers'][fx.SPEAKER]['name'], '나나')
        self.assertEqual(actor['displayNameKo'], '나나')
        self.assertEqual(year['events'][0]['lines'][0]['text'], '나나는 간다.')
        self.assertEqual(actor['frames']['neutral'], 'images/synthetic_m02.png')
        self.assertEqual(year['members'][0]['canonicalMemberID'], 'M02')

    def test_5_override_beats_member_name(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cat = fx.Catalog(tmp.name)
        fx.write_png(cat.images / 'synthetic_m02.png', fx.PNG_M02)
        cat.rows['member'].append({
            'member_id': 'M02', 'source_version': None, 'canonical_mbti': None,
            'sort_order': 1, 'identity_ref': None, 'idol_member_ref': None,
        })
        cat.rows['member_name'].append({'member_id': 'M02', 'kind': 'full', 'locale': 'ko', 'text': '나나'})
        cat.rows['cast_member_assignment'].append({
            'cast_id': fx.CAST, 'seq': 1, 'member_id': 'M02',
            'status': 'approved', 'reason': 'Synthetic A', 'decided_on': '2026-11-25',
        })
        aid = 'asset.member.M02.actor.neutral'
        cat.rows['asset'].append({
            'asset_id': aid, 'kind': 'standing', 'member_id': 'M02',
            'current_revision': 1, 'contains_text': 0,
        })
        cat.rows['asset_revision'].append({
            'asset_id': aid, 'revision': 1, 'path': 'images/synthetic_m02.png',
            'path_root': 'game', 'sha256': fx.PNG_M02_SHA, 'bytes': len(fx.PNG_M02),
            'width': 1, 'height': 1, 'source_kind': 'generated', 'source_ref': None,
            'creator': None, 'generator_json': {}, 'license_terms': None,
            'rights_status': 'unknown', 'derived_from': None, 'replaced_reason': None,
            'created_at': '2026-11-25',
        })
        cat.rows['cast_asset'][0]['asset_id'] = aid
        cat.rows['actor_layout'][0]['member_id'] = 'M02'
        cat.rows['actor_layout'][0]['base_asset_id'] = aid
        cat.rows['actor_layout'][0]['frame_assets_json'] = {'frames': {'neutral': aid}, 'patches': {}}
        cat.rows['cast_name_override'] = [
            {'cast_id': fx.CAST, 'kind': 'full', 'locale': 'ko', 'text': '별'},
        ]
        cat.rewrite()
        year = cat.year_obj()
        actor = cat.actor_obj()
        self.assertEqual(year['casts'][0]['name'], '별')
        self.assertEqual(year['casts'][0]['canonicalMemberID'], 'M02')
        self.assertEqual(year['speakers'][fx.SPEAKER]['name'], '별')
        self.assertEqual(actor['displayNameKo'], '별')
        self.assertEqual(year['events'][0]['lines'][0]['text'], '별은 간다.')

    def test_6_review_report_offsets_and_boundary(self):
        text = '새얀이, 새얀이야, 새얀이랑.'
        new, review = tokenize_field(text, [('새얀', fx.CAST)], 'event_line', 'p3.synthetic.line.001', 'text')
        self.assertEqual(new, '{cast:cast.01|이}, {cast:cast.01|이야}, {cast:cast.01|이랑}.')
        self.assertEqual([r['offset'] for r in review], [0, 5, 11])
        self.assertEqual([r['particle'] for r in review], ['이', '이야', '이랑'])
        for r in review:
            self.assertEqual(r['ambiguity'], 'subject_or_suffix')
            self.assertEqual(r['rendered'], r['original'])
            self.assertFalse(r['boundaryReview'])
        _new, bound = tokenize_field(
            '가새얀이', [('새얀', fx.CAST)], 'event_line', 'p3.synthetic.line.002', 'text',
        )
        self.assertTrue(bound)
        self.assertTrue(bound[0]['boundaryReview'])
        self.assertEqual(bound[0]['offset'], 1)


class TombstoneImpactCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cat = fx.Catalog(self.tmp.name)

    def test_7_tombstones(self):
        self.cat.rows['retired_id'] = [{
            'id': fx.EVENT, 'id_kind': 'event', 'retired_on': '2026-11-25',
            'reason': 'Synthetic A', 'replaced_by': None,
        }]
        self.cat.rewrite()
        with self.assertRaises(yeardb.CliError) as cm:
            self.cat.bundle()
        self.assertEqual(cm.exception.code, 'C401')
        self.assertEqual(cm.exception.message, f'retired event ID reused: {fx.EVENT}')

        self.cat.rows['retired_id'] = [{
            'id': fx.CLOSE_EVENT, 'id_kind': 'event', 'retired_on': '2026-11-25',
            'reason': 'Synthetic A', 'replaced_by': fx.EVENT,
        }]
        self.cat.rewrite()
        with self.assertRaises(yeardb.CliError) as cm:
            self.cat.bundle()
        self.assertEqual(cm.exception.code, 'C402')
        self.assertEqual(cm.exception.message, f'ending event ID cannot be retired: {fx.CLOSE_EVENT}')

        removed = fx.OPTIONS[2]
        self.cat.rows['retired_id'] = [{
            'id': removed, 'id_kind': 'option', 'retired_on': '2026-11-25',
            'reason': 'Synthetic A', 'replaced_by': None,
        }]
        self.cat.rows['choice_option'] = [r for r in self.cat.rows['choice_option'] if r['option_id'] != removed]
        self.cat.rewrite()
        year, _a, _w = self.cat.bundle()
        self.assertIn('민은 간다.', year)

        self.cat.rows['choice_option'].append({
            'option_id': removed, 'event_id': fx.EVENT, 'beat_id': fx.BEAT, 'display_order': 2,
            'appeal': None, 'intent_id': None, 'favors_slot': None, 'soothe_for_emotion': None, 'flow': 'end_event',
            'text': 'Synthetic option C', 'text_key': None,
            'requires_condition_id': None, 'visible_when_condition_id': None,
            'enabled_when_condition_id': None, 'response_contract': None, 'extra_json': {},
        })
        self.cat.rewrite()
        with self.assertRaises(yeardb.CliError) as cm:
            self.cat.bundle()
        self.assertEqual(cm.exception.code, 'C401')
        self.assertEqual(cm.exception.message, f'retired option ID reused: {removed}')

    def test_8_impact_groups(self):
        code, stdout, err = self.cat.run('impact', fx.CAST)
        self.assertEqual(code, 0, err)
        lines = [ln for ln in stdout.splitlines() if ln]
        self.assertTrue(lines)
        cats = []
        for ln in lines:
            parts = ln.split('\t')
            self.assertEqual(len(parts), 4, ln)
            cat, table, pk, via = parts
            json.loads(pk)
            cats.append(cat)
            if table == 'event_line':
                # spec §7: classify by matched column — token hits are text; ID/FK hits take the column's DB-10
                # class (generation frame PR 6, F153): the speaker column is text, IDs and the reaction cast structure.
                expected = 'text' if via.startswith('token:') or via == 'fk:speaker_id' else 'structure'
                self.assertEqual(cat, expected, ln)
            if table == 'cast_asset':
                self.assertEqual(cat, 'asset')
        self.assertIn('text', cats)
        self.assertTrue(any(l.startswith('text\tevent_line\t') and l.endswith('\ttoken:text') for l in lines), stdout)
        self.assertIn('asset', cats)
        self.assertTrue(any('event_line' in ln and 'text' == ln.split('\t')[0] for ln in lines))
        self.assertTrue(any('cast_asset' in ln for ln in lines))
        self.assertIn('note', cats)
        order = [c for i, c in enumerate(cats) if i == 0 or c != cats[i - 1]]
        allowed = ['text', 'note', 'asset', 'structure', 'rule', 'production-only', 'unclassified']
        self.assertEqual(sorted(order, key=allowed.index), order)

        code, stdout, err = self.cat.run('impact', fx.ASSET_NEUTRAL)
        self.assertEqual(code, 0, err)
        blob = stdout
        self.assertIn('asset_revision', blob)
        self.assertIn('cast_asset', blob)
        self.assertIn('actor_layout', blob)

        code, stdout, err = self.cat.run('impact', fx.EVENT)
        self.assertEqual(code, 0, err)
        self.assertIn('event_line', stdout)
        self.assertIn('choice_option', stdout)
        self.assertIn(f'structure\tevent\t{json.dumps({"event_id": fx.EVENT}, separators=(",", ":"))}\tself', stdout)

        code, js, err = self.cat.run('impact', fx.CAST, '--json')
        self.assertEqual(code, 0, err)
        json_rows = [json.loads(ln) for ln in js.splitlines() if ln]
        tsv_rows = []
        for ln in lines:
            cat, table, pk, via = ln.split('\t')
            tsv_rows.append({'category': cat, 'table': table, 'pk': json.loads(pk), 'via': via})
        self.assertEqual(json_rows, tsv_rows)
        if json_rows:
            self.assertEqual(list(json_rows[0].keys()), ['category', 'table', 'pk', 'via'])

        code, stdout, err = self.cat.run('impact', 'no.such.id')
        self.assertEqual(code, 1)
        self.assertEqual(err, 'ERROR I001: unknown ID no.such.id\n')

    def test_9_c6_checks(self):
        png = self.cat.images / 'synthetic.png'
        png.unlink()
        code, stdout, err = self.cat.run('check')
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('ERROR A001: missing asset file '), err)
        self.assertEqual(stdout, '')

        fx.write_png(png, fx.PNG_M01)
        png.write_bytes(png.read_bytes() + b'x')
        code, stdout, err = self.cat.run('check')
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('ERROR A002: SHA-256 mismatch '), err)

        fx.write_png(png, fx.PNG_M01)
        for r in self.cat.rows['asset_revision']:
            r['rights_status'] = 'private_only'
        self.cat.rewrite()
        code, stdout, err = self.cat.run('export', '--channel', 'release')
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith('ERROR A003: used asset rights not cleared for release '), err)
        code, stdout, err = self.cat.run('check', '--channel', 'development')
        self.assertEqual(code, 0, err)
        code, stdout, err = self.cat.run('check', '--channel', 'test')
        self.assertEqual(code, 0, err)

        unused = 'asset.ui.unused'
        self.cat.rows['asset'].append({
            'asset_id': unused, 'kind': 'ui', 'member_id': None,
            'current_revision': 1, 'contains_text': 0,
        })
        base = dict(self.cat.rows['asset_revision'][0])
        base['asset_id'] = unused
        base['rights_status'] = 'unknown'
        self.cat.rows['asset_revision'].append(base)
        self.cat.rewrite()
        code, stdout, err = self.cat.run('check')
        self.assertEqual(code, 0, err)
        self.assertIn(f'WARN A101: unused asset {unused}\n', err)

        self.cat.rows['event_line'][0]['text'] = '{cast:cast.01|zz} 간다.'
        self.cat.rewrite()
        code, stdout, err = self.cat.run('check')
        self.assertEqual(code, 1)
        self.assertEqual(
            err,
            f'ERROR T001: unresolved token at event_line:{fx.LINE}:text:0: {{cast:cast.01|zz}}\n',
        )

        self.cat.rows['event_line'][0]['text'] = '{cast:cast.01|은} 간다.'
        self.cat.rows['cast_asset'].append({
            'cast_id': fx.CAST, 'use': 'expression_stage', 'affection_stage': 0,
            'emotion_id': '', 'asset_id': fx.ASSET_NEUTRAL,
        })
        self.cat.rewrite()
        code, stdout, err = self.cat.run('check')
        self.assertEqual(code, 0, err)
        self.assertIn(f'WARN A102: expression stage 40 falls back to base for {fx.CAST}\n', err)
        self.assertNotIn(f'WARN A102: expression stage 0 falls back to base for {fx.CAST}\n', err)

    def test_10_layout_revision_warning(self):
        rev1 = dict(self.cat.rows['asset_revision'][0])
        rev2 = dict(rev1)
        rev2['revision'] = 2
        self.cat.rows['asset_revision'].append(rev2)
        for a in self.cat.rows['asset']:
            if a['asset_id'] == fx.ASSET_NEUTRAL:
                a['current_revision'] = 2
        self.cat.rows['actor_layout'][0]['base_revision'] = 1
        self.cat.rewrite()
        code, stdout, err = self.cat.run('check')
        self.assertEqual(code, 0, err)
        self.assertIn(
            f'WARN A103: layout base revision stale {fx.CAST}: layout 1, current 2\n', err,
        )

    def test_13_a004_highlight_used_by_exported_cast(self):
        hid = 'asset.member.M01.portrait'
        self.cat.rows['asset'].append({
            'asset_id': hid, 'kind': 'standing', 'member_id': fx.MEMBER,
            'current_revision': 1, 'contains_text': 0,
        })
        self.cat.rows['asset_revision'].append({
            'asset_id': hid, 'revision': 1, 'path': 'identity/final/M01/M01-portrait.png',
            'path_root': 'highlight_storage', 'sha256': 'a' * 64, 'bytes': 1,
            'width': 1, 'height': 1, 'source_kind': 'generated', 'source_ref': None,
            'creator': None, 'generator_json': {}, 'license_terms': None,
            'rights_status': 'cleared_for_release', 'derived_from': None,
            'replaced_reason': None, 'created_at': '2026-11-25',
        })
        self.cat.rows['emotion'] = [{
            'emotion_id': 'flutter', 'read_shift': 'negativeToNeutral', 'lifetime': 'event',
            'note': None, 'source': None, 'allowed_deltas': '[5]',
        }]
        self.cat.rows['cast_asset'].append({
            'cast_id': fx.CAST, 'use': 'emotion', 'affection_stage': -1,
            'emotion_id': 'flutter', 'asset_id': hid,
        })
        self.cat.rewrite()
        code, stdout, err = self.cat.run('export')
        self.assertEqual(code, 1)
        self.assertEqual(err, f'ERROR A004: used asset outside game root {hid}\n')
        self.assertEqual(stdout, '')


if __name__ == '__main__':
    unittest.main()
