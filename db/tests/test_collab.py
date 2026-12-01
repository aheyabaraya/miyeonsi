"""Focused tests for the collaboration command boundary (run by reviewer)."""
import io
import json
import re
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

from db.tools.collab import __main__ as collab


class CollabTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.lines = self.root / 'lines'
        self.lines.mkdir()
        self.scene = {'sceneID': 'm03.b1', 'lines': [{'speaker': 'saeyan', 'text': '안녕.'}],
                      'prompt': '갈까?', 'options': [{'key': 'a', 'text': '응.', 'reactions': [{'speaker': 'saeyan', 'text': '좋아.'}]}]}
        self.document = {'eventID': 'ev.2024-03.opening', 'scenes': [self.scene]}
        self.path = self.lines / 'ev.2024-03.opening.json'
        self.original = json.dumps(self.document, ensure_ascii=False, indent=1).encode() + b'\n'
        self.path.write_bytes(self.original)

    def context(self):
        return {'eventID': 'ev.2024-03.opening'}, {'sceneID': 'm03.b1', 'present': ['@main']}

    def test_lines_round_trip_bytes(self):
        actual = collab.DIR / 'lines/ev.2024-03.opening.json'
        self.path.write_bytes(actual.read_bytes())
        before = self.path.read_bytes()
        collab.write_like(self.path, collab.read(self.path))
        self.assertEqual(self.path.read_bytes(), before)

    def test_patch_real_memory_scene_preserves_other_bytes(self):
        real = collab.DIR / 'lines/ev.2024-05.festival.json'
        target = self.lines / real.name
        target.write_bytes(real.read_bytes())
        before = target.read_bytes()
        source = json.loads(before)
        scene = next(s for s in source['scenes'] if s['sceneID'] == 'm05.b2')
        old_text = scene['options'][0]['memoryLines']['cast.04']
        path = '/options/0/memoryLines/cast.04'
        self.assertIn(path, {r['path'] for r in collab.text_rows(scene)})
        patch = self.root / 'patch.json'
        collab.write(patch, {'sceneID': 'm05.b2', 'ops': [{'op': 'set', 'path': path, 'value': '검토용 한 줄.'}]})
        context = ({'eventID': 'ev.2024-05.festival'}, {'sceneID': 'm05.b2', 'present': ['@main', '@a', '@b']})
        with mock.patch.object(collab, 'DIR', self.root), mock.patch.object(collab, 'scene_context', return_value=context):
            collab.writing_patch('m05.b2', patch)
        old_json = json.dumps(old_text, ensure_ascii=False).encode()
        new_json = json.dumps('검토용 한 줄.', ensure_ascii=False).encode()
        self.assertEqual(before.count(old_json), 1)
        self.assertEqual(target.read_bytes(), before.replace(old_json, new_json, 1))

    def test_patch_focus_rows_and_line_insert_delete(self):
        real = collab.DIR / 'lines/ev.2024-03.opening.json'
        focus = next(s for s in json.loads(real.read_text())['scenes'] if s['sceneID'] == 'm03.b6')
        paths = {r['path'] for r in collab.text_rows(focus)}
        self.assertIn('/options/0/reactionsByFocus/cast.01/0/text', paths)
        self.assertIn('/options/0/textByFocus/cast.04', paths)
        self.path.write_bytes(real.read_bytes())
        before = self.path.read_bytes()
        old_text = focus['options'][0]['textByFocus']['cast.04']
        patch = self.root / 'focus-patch.json'
        collab.write(patch, {'sceneID': 'm03.b6', 'ops': [{'op': 'set', 'path': '/options/0/textByFocus/cast.04', 'value': '검토용 선택지.'}]})
        context = ({'eventID': 'ev.2024-03.opening'}, {'sceneID': 'm03.b6', 'present': ['@focus']})
        with mock.patch.object(collab, 'DIR', self.root), mock.patch.object(collab, 'scene_context', return_value=context):
            collab.writing_patch('m03.b6', patch)
        # The same choice text can appear in several scenes, so compare structurally:
        # only the patched field changes, and exactly one line of the file differs.
        expected = json.loads(before)
        scene = next(s for s in expected['scenes'] if s['sceneID'] == 'm03.b6')
        self.assertEqual(scene['options'][0]['textByFocus']['cast.04'], old_text)
        scene['options'][0]['textByFocus']['cast.04'] = '검토용 선택지.'
        after = self.path.read_bytes()
        self.assertEqual(json.loads(after), expected)
        changed = [(a, b) for a, b in zip(before.splitlines(), after.splitlines()) if a != b]
        self.assertEqual(len(before.splitlines()), len(after.splitlines()))
        self.assertEqual(len(changed), 1)
        self.assertIn(json.dumps('검토용 선택지.', ensure_ascii=False).encode(), changed[0][1])
        inserted = collab.apply_patch_ops(self.scene, [{'op': 'insert', 'path': '/lines/1', 'speaker': 'saeyan', 'text': '추가 줄.'}])
        self.assertEqual(len(inserted['lines']), 2)
        deleted = collab.apply_patch_ops(inserted, [{'op': 'delete', 'path': '/lines/1'}])
        self.assertEqual(deleted, self.scene)
        with self.assertRaisesRegex(collab.CheckFailure, '대사 줄 배열'):
            collab.apply_patch_ops(self.scene, [{'op': 'delete', 'path': '/options/0'}])

    def test_full_scene_apply_rejects_nested_field_loss(self):
        old = json.loads(json.dumps(self.scene))
        old['options'][0]['memoryLines'] = {'cast.04': '기억.'}
        self.document['scenes'][0] = old
        collab.write(self.path, self.document, indent=1)
        before = self.path.read_bytes()
        candidate = json.loads(json.dumps(old))
        del candidate['options'][0]['memoryLines']
        source = self.root / 'candidate.json'
        collab.write(source, candidate)
        with mock.patch.object(collab, 'DIR', self.root), mock.patch.object(collab, 'scene_context', return_value=self.context()):
            with self.assertRaisesRegex(collab.CheckFailure, '칸 구성'):
                collab.writing_apply('m03.b1', source)
        self.assertEqual(self.path.read_bytes(), before)

    def test_rejects_option_keys_heroine_and_token_without_write(self):
        for mutate in (
            lambda d: d['options'][0].update(key='b'),
            lambda d: (d['lines'][0].update(speaker='narrator'), d['options'][0]['reactions'][0].update(speaker='narrator')),
            lambda d: d['lines'][0].update(text='안녕 {cast:bad}'),
        ):
            candidate = json.loads(json.dumps(self.scene))
            mutate(candidate)
            source = self.root / 'candidate.json'
            source.write_text(json.dumps(candidate, ensure_ascii=False))
            with mock.patch.object(collab, 'DIR', self.root), mock.patch.object(collab, 'scene_context', return_value=self.context()):
                with self.assertRaises(collab.CheckFailure):
                    collab.writing_apply('m03.b1', source)
            self.assertEqual(self.path.read_bytes(), self.original)

    def test_art_set_and_unknown_background(self):
        art = self.root / 'art.json'
        collab.write(art, {'schema': 'scenefill.art.v1', 'scenes': {'m03.b1': {'background': 'bg.old'}}})
        registry = {'backgrounds': [{'backgroundID': 'bg.new'}]}
        with mock.patch.object(collab, 'DIR', self.root), mock.patch.object(collab, 'scene_context', return_value=self.context()), mock.patch.object(collab.scenes, 'load', return_value=({}, registry)):
            collab.art_set('m03.b1', 'bg.new')
            self.assertEqual(collab.read(art)['scenes']['m03.b1']['background'], 'bg.new')
            before = art.read_bytes()
            with self.assertRaises(collab.CheckFailure): collab.art_set('m03.b1', 'missing')
            self.assertEqual(art.read_bytes(), before)

    def test_sound_set_scene(self):
        collab.write(self.root / 'audio.json', {'schema': 'scenefill.audio.v1', 'scenes': {}})
        with mock.patch.object(collab, 'DIR', self.root), mock.patch.object(collab, 'scene_context', return_value=self.context()), mock.patch.object(collab, 'audio_assets', return_value=[{'audioID': 'asset.audio.quiet_pages'}]):
            collab.sound_set('m03.b1', 'asset.audio.quiet_pages', 'none', .6)
            row = collab.read(self.root / 'audio.json')['scenes']['m03.b1']
            self.assertEqual(row['bgm'], {'audioID': 'asset.audio.quiet_pages', 'volume': .6})
            self.assertIsNone(row['ambience'])

    def test_guard_rejects_other_part_path(self):
        subprocess.run(['git', 'init', '-q'], cwd=self.root, check=True)
        (self.root / 'docs/design/scene-fill').mkdir(parents=True)
        (self.root / 'docs/design/scene-fill/audio.json').write_text('{}')
        with mock.patch.object(collab, 'ROOT', self.root):
            with self.assertRaisesRegex(collab.CheckFailure, 'audio.json'):
                collab.guard('writing')

    def test_sync_failure_restores_every_generated_file(self):
        year = self.root / 'renpy/phase3-year-runtime/game/data/year.json'
        year.parent.mkdir(parents=True)
        year.write_bytes(b'old year')
        seed = self.root / 'db/seed/event.jsonl'
        seed.parent.mkdir(parents=True)
        seed.write_bytes(b'old seed')
        report = self.root / 'docs/design/voice/reports/scene-fill-draft.md'
        report.parent.mkdir(parents=True)
        report.write_bytes(b'old report')
        ranges = self.root / 'docs/design/event-system/data/stage_ranges_prototype.csv'
        ranges.parent.mkdir(parents=True)
        ranges.write_bytes(b'old ranges')
        new_game_file = year.parent / 'narrative/annual-bundle.json'
        def fail(name, args):
            if name == 'seed-scenes': seed.write_bytes(b'new seed')
            if name == 'scene-report': report.write_bytes(b'new report')
            if name == 'ranges': ranges.write_bytes(b'new ranges')
            if name == 'export':
                year.write_bytes(b'new year')
                new_game_file.parent.mkdir(parents=True)
                new_game_file.write_bytes(b'new file')
            if name == 'save-check': raise collab.CheckFailure('SYNC', '실패')
        with mock.patch.object(collab, 'ROOT', self.root):
            with self.assertRaises(collab.CheckFailure): collab.sync(step_runner=fail)
        self.assertEqual(year.read_bytes(), b'old year')
        self.assertEqual(seed.read_bytes(), b'old seed')
        self.assertEqual(report.read_bytes(), b'old report')
        self.assertEqual(ranges.read_bytes(), b'old ranges')
        self.assertFalse(new_game_file.exists())


    # ------------------------------------------------------------------ web collaboration tool

    RIGHTS = {'creator': '시험', 'sourceKind': 'generated', 'licenseTerms': '시험용', 'licenseProof': '', 'attribution': '',
              'rightsStatus': 'private_only'}

    def changeset(self, ops, part='mixed'):
        return {'schema': 'collab.changeset.v1', 'id': '20261126T120000-abc123', 'part': part, 'author': '시험',
                'note': '', 'ops': ops}

    def test_changeset_validation_refuses_unknown_op_bad_path_and_release_rights(self):
        (self.root / 'uploads').mkdir()
        (self.root / 'uploads/a.ogg').write_bytes(b'OggS' + b'\0' * 32)
        good = {'op': 'sound.upload', 'id': 'asset.audio.test', 'kind': 'bgm', 'labelKo': '시험', 'file': 'uploads/a.ogg',
                'rights': dict(self.RIGHTS)}
        self.assertEqual(len(collab.validate_changeset(self.changeset([good]), self.root)), 1)
        with self.assertRaises(collab.CheckFailure) as caught:
            collab.validate_changeset(self.changeset([{'op': 'line.rewrite', 'scene': 'm03.b1'}]), self.root)
        self.assertEqual(caught.exception.code, 'BAD_CHANGESET')
        for bad_path in ('../a.ogg', 'uploads/../a.ogg', '/tmp/a.ogg', 'a.ogg'):
            with self.assertRaises(collab.CheckFailure) as caught:
                collab.validate_changeset(self.changeset([dict(good, file=bad_path)]), self.root)
            self.assertEqual(caught.exception.code, 'BAD_CHANGESET')
        with self.assertRaises(collab.CheckFailure) as caught:
            collab.validate_changeset(self.changeset([dict(good, rights=dict(self.RIGHTS, rightsStatus='cleared_for_release'))]), self.root)
        self.assertEqual(caught.exception.code, 'RIGHTS')
        with self.assertRaises(collab.CheckFailure):   # a writing change set cannot carry sound ops
            collab.validate_changeset(self.changeset([good], part='writing'), self.root)
        removal = {'op': 'art.video', 'scene': 'm03.b1', 'file': None, 'mode': 'background', 'rights': None}
        self.assertEqual(len(collab.validate_changeset(self.changeset([removal]), self.root)), 1)
        with self.assertRaises(collab.CheckFailure):   # extra key on an op
            collab.validate_changeset(self.changeset([dict(good, extra=1)]), self.root)

    def scene_fill_root(self):
        """Minimal scene-fill tree under a temporary ROOT for change-set writes."""
        base = self.root / 'docs/design/scene-fill'
        (base / 'lines').mkdir(parents=True)
        (base / 'lines/ev.2024-03.opening.json').write_bytes(self.original)
        scenes_doc = {'enums': {'weather': ['clear', 'cloudy'], 'timeOfDay': ['sunset', 'night']},
                      'events': [{'eventID': 'ev.2024-03.opening', 'scenes': [
                          {'sceneID': 'm03.b1', 'present': ['@main'], 'clock': '18:50', 'weather': 'clear',
                           'timeOfDay': 'sunset', 'location': {'spot': '정문'}, 'situationKo': '상황', 'moodKo': '분위기',
                           'slotRoles': {'@main': '손을 흔든다'}}]}]}
        collab.write(base / 'scenes.json', scenes_doc, indent=1)
        return base

    def test_scene_set_validates_enums_time_and_slots(self):
        base = self.scene_fill_root()
        before = (base / 'scenes.json').read_bytes()
        with mock.patch.object(collab, 'DIR', base), mock.patch.object(collab, 'scene_context', return_value=self.context()):
            for field, value in (('clock', '25:00'), ('clock', '7:05'), ('weather', 'sunny'), ('timeOfDay', 'dawn'),
                                 ('slotRoles.@b', '없는 자리'), ('situationKo', '   ')):
                with self.assertRaises(collab.CheckFailure) as caught:
                    collab.scene_set('m03.b1', field, value)
                self.assertEqual(caught.exception.code, 'SCENE_FIELD')
                self.assertEqual((base / 'scenes.json').read_bytes(), before)
            collab.scene_set('m03.b1', 'clock', '07:05')
            collab.scene_set('m03.b1', 'slotRoles.@main', '먼저 다가온다')
            collab.scene_set('m03.b1', 'spot', '정문 앞 광장')
        scene = collab.read(base / 'scenes.json')['events'][0]['scenes'][0]
        self.assertEqual((scene['clock'], scene['slotRoles']['@main'], scene['location']['spot']), ('07:05', '먼저 다가온다', '정문 앞 광장'))

    def test_changeset_all_or_nothing_restores_when_third_op_fails(self):
        base = self.scene_fill_root()
        lines_before = (base / 'lines/ev.2024-03.opening.json').read_bytes()
        scenes_before = (base / 'scenes.json').read_bytes()
        directory = self.root / 'inbox'
        directory.mkdir()
        collab.write(directory / 'changeset.json', self.changeset([
            {'op': 'line.set', 'scene': 'm03.b1', 'path': '/lines/0/text', 'value': '바뀐 줄.'},
            {'op': 'scene.set', 'scene': 'm03.b1', 'field': 'clock', 'value': '18:55'},
            {'op': 'scene.set', 'scene': 'm03.b1', 'field': 'weather', 'value': 'sunny'}]))
        sync = mock.Mock()
        with mock.patch.object(collab, 'ROOT', self.root), mock.patch.object(collab, 'DIR', base), \
                mock.patch.object(collab, 'scene_context', return_value=self.context()), mock.patch.object(collab, 'sync', sync):
            with self.assertRaises(collab.CheckFailure) as caught:
                collab.apply_changeset(directory)
        self.assertEqual(caught.exception.code, 'SCENE_FIELD')
        self.assertIn('ops[2]', caught.exception.message)
        self.assertEqual((base / 'lines/ev.2024-03.opening.json').read_bytes(), lines_before)
        self.assertEqual((base / 'scenes.json').read_bytes(), scenes_before)
        sync.assert_not_called()

    def test_changeset_ops_apply_in_array_order(self):
        """Each pointer refers to the state after the earlier ops: an insert shifts later line indexes."""
        base = self.scene_fill_root()
        ops = [{'op': 'line.insert', 'scene': 'm03.b1', 'path': '/lines/0', 'speaker': 'narrator', 'text': '먼저 온 줄.'},
               {'op': 'scene.set', 'scene': 'm03.b1', 'field': 'clock', 'value': '19:00'},
               {'op': 'line.set', 'scene': 'm03.b1', 'path': '/lines/1/text', 'value': '밀려난 원래 줄.'},
               {'op': 'line.insert', 'scene': 'm03.b1', 'path': '/lines/2', 'speaker': 'saeyan', 'text': '끝 줄.'},
               {'op': 'line.delete', 'scene': 'm03.b1', 'path': '/lines/0'}]
        with mock.patch.object(collab, 'DIR', base), mock.patch.object(collab, 'scene_context', return_value=self.context()):
            touched = collab.apply_changeset_ops(self.changeset(ops), ops, self.root)
        self.assertEqual(touched, ['m03.b1'])
        lines = collab.read(base / 'lines/ev.2024-03.opening.json')['scenes'][0]['lines']
        self.assertEqual(lines, [{'speaker': 'saeyan', 'text': '밀려난 원래 줄.'}, {'speaker': 'saeyan', 'text': '끝 줄.'}])
        self.assertEqual(collab.read(base / 'scenes.json')['events'][0]['scenes'][0]['clock'], '19:00')

    def test_voice_off_allowed_only_on_line_items(self):
        with mock.patch.object(collab, 'switchable_codes', return_value={'PUNCT_TILDE', 'EMOTICON_NOT_ALLOWED'}):
            candidate = json.loads(json.dumps(self.scene))
            candidate['lines'][0]['voiceOff'] = ['PUNCT_TILDE']
            candidate['options'][0]['reactions'][0]['voiceOff'] = ['EMOTICON_NOT_ALLOWED']
            collab.validate_lines(candidate, self.scene, ['@main'])
            rows = {r['path']: r for r in collab.text_rows(candidate)}
            self.assertEqual(rows['/lines/0/text']['voiceOff'], ['PUNCT_TILDE'])
            self.assertEqual(rows['/lines/0/text']['lineArray'], '/lines')
            self.assertIsNone(rows['/prompt']['lineArray'])
            self.assertNotIn('/lines/0/voiceOff/0', rows)
            for mutate, code in ((lambda d: d['options'][0].update(voiceOff=['PUNCT_TILDE']), 'LINE_SHAPE'),
                                 (lambda d: d.update(voiceOff=['PUNCT_TILDE']), 'LINE_SHAPE'),
                                 (lambda d: d['lines'][0].update(voiceOff=['TOKEN_MALFORMED']), 'VOICE_OFF'),
                                 (lambda d: d['lines'][0].update(voiceOff=[]), 'VOICE_OFF')):
                bad = json.loads(json.dumps(self.scene))
                mutate(bad)
                with self.assertRaises(collab.CheckFailure) as caught:
                    collab.validate_lines(bad, self.scene, ['@main'])
                self.assertEqual(caught.exception.code, code)
            patched = collab.apply_patch_ops(self.scene, [{'op': 'voiceOff', 'path': '/lines/0', 'codes': ['PUNCT_TILDE']}])
            self.assertEqual(patched['lines'][0]['voiceOff'], ['PUNCT_TILDE'])
            cleared = collab.apply_patch_ops(patched, [{'op': 'voiceOff', 'path': '/lines/0', 'codes': []}])
            self.assertEqual(cleared, self.scene)
            with self.assertRaises(collab.CheckFailure):
                collab.apply_patch_ops(self.scene, [{'op': 'voiceOff', 'path': '/options/0', 'codes': ['PUNCT_TILDE']}])

    def test_voice_author_exception_severity(self):
        from db.tools.voice import check_variants, load_profile
        from db.tools.voice.profile import PROFILES_DIR
        profile = load_profile(PROFILES_DIR / 'type.ENFP.voice.json')
        ctx = {'month': '2024-03', 'relation': 'peer', 'affectionStage': [80], 'roleMBTI': 'ENFP', 'addressee': 'player'}
        text = '난 너가 너무 죠아 ~~! ♡'
        plain = check_variants({'casual': text}, profile, ctx)
        codes = {i['code'] for i in plain['tiers']['casual']['issues'] if i['severity'] == 'fail'}
        self.assertTrue({'PUNCT_TILDE', 'EMOTICON_NOT_ALLOWED'} <= codes)
        self.assertEqual(plain['verdict'], 'fail')
        off = check_variants({'casual': text}, profile, dict(ctx, voiceOff=sorted(codes)))
        issues = {i['code']: i for i in off['tiers']['casual']['issues']}
        self.assertEqual(issues['PUNCT_TILDE']['severity'], 'author_exception')
        self.assertEqual(issues['PUNCT_TILDE']['offSeverity'], 'fail')
        self.assertEqual(off['verdict'], 'pass')
        broken = check_variants({'casual': '안녕 {cast:bad'}, profile, dict(ctx, voiceOff=['TOKEN_MALFORMED']))
        self.assertIn('fail', {i['severity'] for i in broken['tiers']['casual']['issues'] if i['code'] == 'TOKEN_MALFORMED'})

    def test_rule_labels_cover_every_checker_code(self):
        labels = {r['code']: r for r in collab.read(collab.ROOT / 'db/voice/rule_labels.json')['rules']}
        families = set(collab.read(collab.ROOT / 'db/voice/rule_labels.json')['families'])
        emitted = set()
        for source in (collab.ROOT / 'db/tools/voice').glob('*.py'):
            emitted |= set(re.findall(r"_issue\('([A-Z_]+)'", source.read_text(encoding='utf-8')))
        for profile in (collab.ROOT / 'db/voice/profiles').glob('*.json'):
            emitted |= {item['code'] for item in collab.read(profile).get('forbidden') or []}
        self.assertEqual(emitted - set(labels), set())
        self.assertTrue(all(r['family'] in families and r['labelKo'] for r in labels.values()))
        self.assertFalse(labels['TOKEN_MALFORMED']['switchable'])
        self.assertTrue(labels['PUNCT_TILDE']['switchable'])

    def test_site_builder_schema_and_never_opens_game_data(self):
        from db.tools.collab import site
        game_data = (collab.ROOT / 'renpy/phase3-year-runtime/game/data').resolve()
        opened = []
        real_open, real_read_text, real_read_bytes, real_path_open = io.open, Path.read_text, Path.read_bytes, Path.open
        def record(path):
            opened.append(Path(path).resolve() if isinstance(path, (str, Path)) else None)
        def guarded_open(file, *args, **kwargs):
            record(file)
            return real_open(file, *args, **kwargs)
        def read_text(self, *args, **kwargs):
            record(self)
            return real_read_text(self, *args, **kwargs)
        def read_bytes(self):
            record(self)
            return real_read_bytes(self)
        def path_open(self, *args, **kwargs):
            record(self)
            return real_path_open(self, *args, **kwargs)
        with mock.patch('builtins.open', guarded_open), mock.patch.object(Path, 'read_text', read_text), \
                mock.patch.object(Path, 'read_bytes', read_bytes), mock.patch.object(Path, 'open', path_open):
            data = site.public_data()
        self.assertTrue(opened)
        self.assertEqual([p for p in opened if p and (p == game_data or game_data in p.parents)], [])
        # collab.site.v2: display data only (no rules, voice context, stage ranges or scores).
        self.assertEqual(set(data), {'schema', 'commit', 'chapters', 'speakers', 'casts', 'backgrounds', 'audio', 'allowed',
                                     'review', 'nodeMap'})
        self.assertEqual(data['review'], [])   # review gate queue only with --review-queue
        self.assertEqual(data['schema'], 'collab.site.v2')
        self.assertEqual(len(data['chapters']), len(__import__('db.tools.eventsys.event_table', fromlist=['x']).drafted_entries()))   # a registered skeleton has no scene draft yet
        self.assertEqual(sum(len(c['scenes']) for c in data['chapters']), sum(len(e['scenes']) for e in __import__('db.tools.eventsys.event_table', fromlist=['x']).load_scenes()['events']))
        forbidden = {'voiceRules', 'voiceRuleFamilies', 'voiceCtx', 'stageRanges', 'choiceAxis', 'score', 'scores', 'graph'}
        def walk(value):
            if isinstance(value, dict):
                self.assertFalse(forbidden & set(value), forbidden & set(value))
                for item in value.values():
                    walk(item)
            elif isinstance(value, list):
                for item in value:
                    walk(item)
        walk(data)
        for chapter in data['chapters']:
            for scene in chapter['scenes']:
                self.assertTrue({'id', 'kind', 'present', 'background', 'rows', 'planning'} <= set(scene))
                for row in scene['rows']:
                    self.assertTrue({'path', 'text'} <= set(row))
        self.assertTrue(all(r['path'].startswith('assets/') for r in data['backgrounds'] + data['audio']))
        self.assertEqual(data['allowed']['rightsStatus'], ['unknown', 'private_only'])
        # Node graph view: structure only; every chapter and scene is a node that opens itself in the editor.
        nodes = {n['id']: n for n in data['nodeMap']['nodes']}
        self.assertTrue(all(set(n) <= {'id', 'kind', 'title', 'sub', 'parent', 'chapter', 'scene'} for n in nodes.values()))
        self.assertTrue(all(n['parent'] is None or n['parent'] in nodes for n in nodes.values()))
        self.assertTrue(all(e['kind'] in {'flow', 'next', 'opens'} and e['from'] in nodes and e['to'] in nodes
                            for e in data['nodeMap']['edges']))
        for chapter in data['chapters']:
            self.assertEqual(nodes[chapter['id']].get('chapter'), chapter['id'])
            for scene in chapter['scenes']:
                self.assertEqual((nodes[scene['id']]['chapter'], nodes[scene['id']]['scene']), (chapter['id'], scene['id']))
        self.assertFalse(any('활동 ' in (n['sub'] or '') and '번' in (n['sub'] or '') for n in nodes.values()))   # no activity budget


if __name__ == '__main__':
    unittest.main()
