"""Voice checker (docs/design/voice/README.md): endings, honorific tiers, tokens, variants, ingest adapter."""
import json, pathlib, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from db.tools.voice import check_line, check_variants, check_batch, check_variants_ingest, load_profile, tier_for  # noqa: E402
from db.tools.voice import korean as ko  # noqa: E402
from db.tools.voice.profile import PROFILES_DIR  # noqa: E402

ENFP = load_profile(PROFILES_DIR / 'type.ENFP.voice.json')
INFP = load_profile(PROFILES_DIR / 'type.INFP.voice.json')
ISTP = load_profile(PROFILES_DIR / 'type.ISTP.voice.json')
PLAYER = load_profile(PROFILES_DIR / 'player.voice.json')
CATALOG = {'cast.01': {'name': '새얀'}, 'cast.04': {'name': '루아'}, 'cast.08': {'name': '나츠'}}


def ctx(mbti='ENFP', **kw):
    base = {'roleMBTI': mbti, 'addressee': 'player', 'month': '2024-05', 'relation': 'peer', 'affectionStage': [20, 40]}
    base.update(kw)
    return base


def codes(res):
    return {i['code'] for i in res['issues']}


class Endings(unittest.TestCase):
    def test_table(self):
        cases = {'좋아': 'hae.eo', '좋아요': 'haeyo.yo', '합니다': 'hapsho.decl', '합니까': 'hapsho.q', '두': 'frag.noun',
                 '하자': 'haera.ja', '찾았다': 'haera.da', '그렇구나': 'hae.guna', '줄일게': 'hae.lge', '할래': 'hae.llae',
                 '갈까': 'hae.lkka', '했잖아': 'hae.jana', '좋겠는데': 'hae.neunde', '새얀이야': 'hae.ya', '되냐': 'haera.nya',
                 '해라': 'haera.imp', '하오': 'hao', '혼자': 'frag.noun', '필요': 'frag.noun', '진짜': 'frag.noun',
                 '그때': 'frag.noun', '이거부터': 'frag.noun', '하얘': 'hae.eo', '그치': 'hae.ji', '네': 'interj.polite'}
        for word, eid in cases.items():
            self.assertEqual(ko.classify(word, interjections=('응',)), eid, word)

    def test_quotes_do_not_split_or_count(self):
        spans = ko.split_sentences('「잘 가!」 하고 웃었어. 응.')
        self.assertEqual(len(spans), 2)
        res = check_line('제목은 「어서 오세요」야.', ENFP, ctx())
        self.assertNotIn('HON_LEVEL_MISMATCH', codes(res))


class Honorific(unittest.TestCase):
    def test_casual_tier_rejects_haeyo(self):
        res = check_line('오늘은 밖에서 걷고 싶어요.', ENFP, ctx())
        self.assertEqual(res['verdict'], 'fail')
        self.assertIn('HON_LEVEL_MISMATCH', codes(res))

    def test_polite_tier_rejects_banmal(self):
        res = check_line('그거 좋아.', INFP, ctx('INFP', month='2024-03', affectionStage=[0], speechTier='polite'))
        self.assertIn('HON_LEVEL_MISMATCH', codes(res))

    def test_self_humble_in_casual(self):
        res = check_line('저는 괜찮아.', ENFP, ctx())
        self.assertIn('REF_SELF_MISMATCH', codes(res))
        self.assertIn('HON_LEVEL_MISMATCH', codes(check_line('저는 괜찮아요.', ENFP, ctx())))

    def test_legacy_hapsho_is_play_warning(self):
        res = check_line('지금부터 회의를 시작하겠습니다!', ENFP, ctx())
        self.assertIn('HON_PLAY_UNTAGGED', codes(res))
        self.assertEqual(res['verdict'], 'warn')
        tagged = check_line('지금부터 회의를 시작하겠습니다!', ENFP, ctx(register='play'))
        self.assertEqual(tagged['verdict'], 'pass')
        sulky = check_line('지금부터 회의를 시작하겠습니다.', ENFP, ctx(register='play', emotion='sulk'))
        self.assertIn('HON_PLAY_FORBIDDEN_EMOTION', codes(sulky))

    def test_forbidden_ending(self):
        self.assertIn('END_FORBIDDEN', codes(check_line('그게 되냐?', ENFP, ctx())))

    def test_tier_rules(self):
        self.assertEqual(tier_for(ENFP, 'peer', 0, '2024-03'), 'casual')
        self.assertEqual(tier_for(INFP, 'peer', 0, '2024-03'), 'polite')
        self.assertEqual(tier_for(INFP, 'peer', 20, '2024-03'), 'casual')
        self.assertEqual(tier_for(ISTP, 'senior', 40, '2024-05'), 'polite')
        self.assertEqual(tier_for(ISTP, 'senior', 40, '2024-07'), 'casual')
        self.assertIsNone(tier_for(ISTP, None, 40, '2024-07'))
        self.assertIn('CTX_TIER_INVALID', codes(check_line('응.', ISTP, ctx('ISTP', relation=None))))


class Tokens(unittest.TestCase):
    def test_token_particle_ok(self):
        res = check_line('{cast:cast.04|은} 벌써 갔어.', ENFP, ctx(), cast_catalog=CATALOG)
        self.assertEqual(res['verdict'], 'pass', res['issues'])

    def test_literal_particle_after_token(self):
        res = check_line('{cast:cast.04}은 벌써 갔어.', ENFP, ctx(), cast_catalog=CATALOG)
        self.assertIn('TOKEN_JOSA_LITERAL', codes(res))

    def test_fixed_particle_may_be_literal(self):
        res = check_line('{cast:cast.04}도 왔어.', ENFP, ctx(), cast_catalog=CATALOG)
        self.assertNotIn('TOKEN_JOSA_LITERAL', codes(res))

    def test_unknown_malformed_and_literal_name(self):
        self.assertIn('TOKEN_UNKNOWN_CAST', codes(check_line('{cast:cast.99} 왔어.', ENFP, ctx(), cast_catalog=CATALOG)))
        self.assertIn('TOKEN_MALFORMED', codes(check_line('{cast:cast.04|에서} 왔어.', ENFP, ctx(), cast_catalog=CATALOG)))
        self.assertIn('NAME_LITERAL', codes(check_line('루아도 왔어.', ENFP, ctx(), cast_catalog=CATALOG)))

    def test_player_name_by_stage(self):
        res = check_line('{player|아}, 같이 가자.', ENFP, ctx(affectionStage=[40, 60]))
        self.assertEqual(res['verdictByStage'], {'40': 'fail', '60': 'pass'})
        self.assertIn('REF_STAGE_MISMATCH', codes(res))


class StageAndCute(unittest.TestCase):
    def test_intimacy_needs_stage(self):
        res = check_line('나 너 좋아해.', ENFP, ctx(affectionStage=[20, 80]))
        self.assertEqual(res['verdictByStage'], {'20': 'warn', '80': 'pass'})
        self.assertNotIn('STAGE_TOO_INTIMATE', codes(check_line('그냥 해 보고 싶었어.', ENFP, ctx(affectionStage=[0]))))

    def test_cute_only_casual_80(self):
        self.assertEqual(check_line('같이 갈랭?', ENFP, ctx(affectionStage=[80]))['verdict'], 'pass')
        self.assertIn('CUTE_FORBIDDEN', codes(check_line('같이 갈랭?', ENFP, ctx(affectionStage=[60, 80]))))
        self.assertIn('CUTE_FORBIDDEN', codes(check_line('같이 갈랭?', ISTP, ctx('ISTP', affectionStage=[80]))))
        self.assertIn('CUTE_FORBIDDEN', codes(check_line('같이 갈랭?', ENFP, ctx(affectionStage=[80], emotion='anger'))))

    def test_istp_chat_abbreviation_only_on_message_screen(self):
        self.assertEqual(check_line('ㅇㅋ', ISTP, ctx('ISTP', channel='message'))['verdict'], 'pass')
        self.assertIn('FORBID_SLANG', codes(check_line('ㅇㅋ', ISTP, ctx('ISTP'))))
        self.assertIn('FORBID_SLANG', codes(check_line('ㅇㅋ', ENFP, ctx(channel='message'))))
        self.assertIn('FORBID_SLANG', codes(check_line('킹받네.', ISTP, ctx('ISTP', channel='message'))))

    def test_aegyo_and_meta_forbidden(self):
        self.assertIn('FORBID_AEGYO', codes(check_line('좋아용.', ENFP, ctx())))
        self.assertNotIn('FORBID_AEGYO', codes(check_line('학생식당.', ENFP, ctx())))
        self.assertIn('FORBID_META', codes(check_line('호감도 올랐어.', ENFP, ctx())))


class PunctLength(unittest.TestCase):
    def test_punctuation(self):
        self.assertIn('PUNCT_ASCII_ELLIPSIS', codes(check_line('그게... 응.', ENFP, ctx())))
        self.assertIn('PUNCT_MULTI', codes(check_line('진짜?!', ENFP, ctx())))
        self.assertIn('PUNCT_TILDE', codes(check_line('좋아~', ENFP, ctx())))
        self.assertIn('EMOTICON_NOT_ALLOWED', codes(check_line('좋아 ㅋㅋ', ENFP, ctx())))
        self.assertEqual(check_line('좋아!', ISTP, ctx('ISTP'))['verdict'], 'warn')

    def test_istp_is_short(self):
        long = '그건 나사 하나가 빠져서 그래. 아까 바닥에 떨어진 거 내가 주워 뒀으니까 이따 같이 끼우자.'
        self.assertIn('LEN_SENTENCE_LONG', codes(check_line(long, ISTP, ctx('ISTP'))))
        self.assertNotIn('LEN_SENTENCE_LONG', codes(check_line(long, ENFP, ctx())))

    def test_choice_rules(self):
        res = check_line('저요. 일단 하면서 맞춰 볼게요.', PLAYER, {'channel': 'choice'})
        self.assertIn('LEN_TOO_MANY_SENTENCES', codes(res))
        self.assertEqual(check_line('(말없이 옆자리에 앉는다.)', PLAYER, {'channel': 'choice'})['verdict'], 'pass')


class Variants(unittest.TestCase):
    def test_missing_and_tier_level(self):
        c = ctx('INFP', month='2024-03', affectionStage=[0, 20])
        res = check_variants({'polite': '같이 가요.'}, INFP, c)
        self.assertEqual(res['reachableTiers'], ['polite', 'casual'])
        self.assertIn('VARIANT_MISSING', {i['code'] for i in res['issues']})
        res = check_variants({'polite': '같이 가.', 'casual': '같이 가.'}, INFP, c)
        self.assertIn('VARIANT_TIER_LEVEL', codes(res['tiers']['polite']))
        self.assertIn('VARIANT_IDENTICAL', {i['code'] for i in res['issues']})
        ok = check_variants({'polite': '영화 보러 같이 갈래요?', 'casual': '영화 보러 같이 갈래?'}, INFP, c)
        self.assertEqual(ok['verdict'], 'pass', ok)

    def test_first_meeting_is_polite_only(self):
        # F39: before the first-meeting event ends only 해요체 is reachable, whatever the stage.
        c = ctx('ISTP', month='2024-03', affectionStage=[0, 20, 40, 60, 80], beforeFirstMeeting=True)
        res = check_variants({'polite': '뒤에 줄 길어요.'}, ISTP, c)
        self.assertEqual(res['reachableTiers'], ['polite'])
        self.assertEqual(res['verdict'], 'pass', res)
        self.assertEqual(tier_for(ENFP, 'peer', 80, '2024-03', before_meeting=True), 'polite')
        after = check_variants({'polite': '뒤에 줄 길어요.'}, ISTP, dict(c, beforeFirstMeeting=False))
        self.assertIn('VARIANT_MISSING', {i['code'] for i in after['issues']})
        self.assertIn('HON_LEVEL_MISMATCH', codes(check_line('줄 길어.', ISTP, dict(c, affectionStage=[40]))))

    def test_cast_override_layer(self):
        lua = load_profile(PROFILES_DIR / 'cast.cast.04.voice.json')
        self.assertEqual(lua['extendsChain'], ['voice.type.INFP', 'voice.global'])
        self.assertEqual(tier_for(lua, 'senior', 40, '2024-05'), 'casual')   # F42
        self.assertEqual(tier_for(lua, 'senior', 20, '2024-05'), 'polite')   # >= 40 stays
        self.assertEqual(tier_for(INFP, 'senior', 40, '2024-05'), 'polite')  # type default unchanged

    def test_extra_and_drift(self):
        c = ctx('ENFP', month='2024-05', affectionStage=[20])
        res = check_variants({'polite': '도서관 갈래요?', 'casual': '오늘 호수까지 걸을래?'}, ENFP, c)
        found = {i['code'] for i in res['issues']}
        self.assertIn('VARIANT_EXTRA', found)
        self.assertIn('VARIANT_CONTENT_DRIFT', found)

    def test_ingest_adapter_shape(self):
        text = (PROFILES_DIR / 'type.INFP.voice.json').read_text(encoding='utf-8')
        bundle = {'id': 'voice.type.INFP', 'version': '0.1.0', 'text': text}
        out = check_variants_ingest({'polite': '같이 가요.'}, bundle, ctx('INFP', month='2024-03', affectionStage=[0, 20]))
        self.assertEqual(set(out), {'polite'})
        self.assertEqual(out['polite']['schema'], 'miyeonsi.voice_check_result.v1')
        self.assertEqual(out['polite']['verdict'], 'fail')
        self.assertIn('VARIANT_MISSING', codes(out['polite']))

    def test_deterministic(self):
        a = check_line('응. 됐어.', ISTP, ctx('ISTP'))
        b = check_line('응. 됐어.', ISTP, ctx('ISTP'))
        self.assertEqual(json.dumps(a, sort_keys=True, ensure_ascii=False), json.dumps(b, sort_keys=True, ensure_ascii=False))


class IngestWiring(unittest.TestCase):
    def test_agentq_defaults_to_repo_checker(self):
        import importlib.util, os
        spec = importlib.util.spec_from_file_location('agentq_cli_for_voice', ROOT / 'db' / 'tools' / 'agentq.py')
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        contracts = cli._package().contracts
        saved = os.environ.pop('MIYEONSI_VOICE_VALIDATOR', None)
        try:
            fn = contracts.resolve_voice()
        finally:
            if saved is not None:
                os.environ['MIYEONSI_VOICE_VALIDATOR'] = saved
        text = (PROFILES_DIR / 'type.ENFP.voice.json').read_text(encoding='utf-8')
        status, findings, version = contracts.call_check_variants(
            fn, {'casual': '같이 가자.'}, {'id': 'voice.type.ENFP', 'version': '0.1.0', 'text': text},
            ctx(lineKind='response', speakerID='saeyan'))
        self.assertEqual((status, findings, version), ('pass', {'casual': []}, '0.1.0'))
        status, findings, _ = contracts.call_check_variants(
            fn, {'casual': '같이 가요.'}, {'id': 'voice.type.ENFP', 'version': '0.1.0', 'text': text}, ctx())
        self.assertEqual(status, 'fail')
        self.assertIn('HON_LEVEL_MISMATCH', {i['code'] for i in findings['casual']})


class SceneReportF43(unittest.TestCase):
    def test_stage_ranges_file_read_and_absent(self):
        import tempfile
        from db.tools.voice import scene_report as sr
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / 'stage_ranges.jsonl'
            self.assertEqual(sr.load_stage_ranges(path), {})
            path.write_text(json.dumps({'event_id': 'ev.2024-05.festival', 'beat_id': 'm05.b3', 'game_cast_id': 'cast.04',
                                        'stages': [40, 60]}) + '\n', encoding='utf-8')
            self.assertEqual(sr.load_stage_ranges(path), {('ev.2024-05.festival', 'm05.b3', 'cast.04'): [40, 60]})

    def test_stage_ranges_default_is_in_process_not_build_file(self):
        from unittest import mock
        from db.tools.voice import scene_report as sr
        fake = [{'event_id': 'ev.2024-05.festival', 'beat_id': 'm05.b3', 'game_cast_id': 'cast.04', 'stages': [20, 40]}]
        with mock.patch('db.tools.eventsys.ranges.rows', return_value=fake) as rows, \
             mock.patch.object(sr, 'STAGE_RANGES_FILE', pathlib.Path('/nonexistent/stage_ranges.jsonl')):
            self.assertEqual(sr.load_stage_ranges(), {('ev.2024-05.festival', 'm05.b3', 'cast.04'): [20, 40]})
        rows.assert_called_once_with()

    def test_variant_todo_is_not_a_voice_failure(self):
        from db.tools.voice import scene_report as sr
        issues = [{'code': 'VARIANT_MISSING', 'severity': 'fail'}, {'code': 'PUNCT_EXCL_OVER', 'severity': 'warn'}]
        real, todo, verdict = sr._split_todo(issues)
        self.assertEqual(([i['code'] for i in real], [i['code'] for i in todo], verdict),
                         (['PUNCT_EXCL_OVER'], ['VARIANT_MISSING'], 'warn'))
        self.assertEqual(sr._split_todo([{'code': 'HON_LEVEL_MISMATCH', 'severity': 'fail'}])[2], 'fail')

    def test_lua_override_moves_only_the_month(self):
        lua = load_profile(PROFILES_DIR / 'cast.cast.04.voice.json')
        self.assertEqual(lua['speechTiers']['rules']['senior']['casual'], {'minStage': 40, 'minMonth': '2024-05'})


class Batch(unittest.TestCase):
    def test_drift_warns(self):
        results = [check_line('알았어요.', ENFP, ctx(register='play')) for _ in range(31)]
        b = check_batch(results, ENFP)
        self.assertIn('BATCH_END_DRIFT', {i['code'] for i in b['issues']})
        self.assertEqual(b['verdict'], 'warn')


if __name__ == '__main__':
    unittest.main()
