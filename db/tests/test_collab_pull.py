"""Isolated tests for the collaboration transport; no network or engine run."""
import argparse
import base64
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from db.tools.collab import __main__ as collab_cli, pull, site
from db.tools.collab.common import CheckFailure
from db.tools.collab.site_guard import guard
from db.tools.collab.supabase_client import Client


def row(index, op, batch='00000000-0000-4000-8000-000000000001'):
    return {'id':index,'batch_id':batch,'chapter':'ev.2024-03.opening','scene_id':'ev.2024-03.opening.entry',
            'op':op['op'],'new_value':op,'author':'작가','note':'한 줄'}


class FakeClient:
    def __init__(self, rows, uploads=None):
        self.rows=rows;self.upload_rows=uploads or [];self.calls=[]
    def changes(self,*args): self.calls.append('changes');return self.rows
    def uploads(self,batch): self.calls.append('uploads');return self.upload_rows
    def download(self,path): self.calls.append('download');return b'fake-image'
    def mark(self,table,batch,status,ref): self.calls.append((table,status))


class PullTest(unittest.TestCase):
    def test_convert_orders_rows(self):
        a=row(2,{'op':'scene.set','scene':'ev.2024-03.opening.entry','field':'moodKo','value':'둘'})
        b=row(1,{'op':'scene.set','scene':'ev.2024-03.opening.entry','field':'moodKo','value':'하나'})
        result,_=pull.convert([a,b],context={})
        self.assertEqual([op['value'] for op in result['ops']],['하나','둘'])

    def test_voice_exception_uses_exact_codes(self):
        sid='ev.2024-03.opening.entry'
        op={'op':'line.voiceException','scene':sid,'path':'/intro/0','value':True}
        with patch.object(pull,'_exception_codes',return_value=['TONE_A']):
            with patch('db.tools.collab.__main__.apply_patch_ops',side_effect=lambda c,o:c):
                with patch('db.tools.collab.__main__.scene_context',return_value=({'eventID':'ev.2024-03.opening'},{})):
                    with patch('db.tools.collab.__main__.read',return_value={'scenes':[{'sceneID':sid}]}):
                        result,switched=pull.convert([row(1,op)],context={sid:{}})
        self.assertEqual(result['ops'][0]['op'],'line.voiceOff')
        self.assertEqual(switched[0]['codes'],['TONE_A'])

    def test_delivery_only_after_apply(self):
        op={'op':'scene.set','scene':'ev.2024-03.opening.entry','field':'moodKo','value':'새 분위기'}
        fake=FakeClient([row(1,op)])
        args=argparse.Namespace(since=None,chapter=None,batch=None,dry_run=False,no_apply=False,branch=False,pr=False,reject_failed=False)
        with patch.object(pull,'_files'):
            result=pull.run(args,client=fake,apply=lambda directory:{'author':'작가','applied':1})
        self.assertTrue(result['batches'][0]['applied'])
        self.assertIn(('collab_changes','delivered'),fake.calls)
        fake=FakeClient([row(1,op)])
        with patch.object(pull,'_files'):
            result=pull.run(args,client=fake,apply=lambda directory: (_ for _ in ()).throw(ValueError('fail')))
        self.assertFalse(result['batches'][0]['applied'])
        self.assertNotIn(('collab_changes','delivered'),fake.calls)

    def test_dry_run_does_not_write_remote(self):
        op={'op':'scene.set','scene':'ev.2024-03.opening.entry','field':'moodKo','value':'새 분위기'}
        fake=FakeClient([row(1,op)])
        args=argparse.Namespace(since=None,chapter=None,batch=None,dry_run=True,no_apply=False,branch=False,pr=False,reject_failed=False)
        pull.run(args,client=fake,apply=lambda directory:self.fail('apply called'))
        self.assertEqual(fake.calls,['changes'])

    def test_upload_file_and_rights(self):
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp);rights={'rightsStatus':'unknown'}
            changeset={'ops':[{'file':'uploads/aaaa.jpg','rights':{}}]}
            meta=[{'id':'aaaa','storage_path':'uploads/2026-11-26/aaaa.jpg','kind':'image','rights':rights}]
            fake=FakeClient([],meta)
            pull._files(changeset,meta,d,fake,d/'storage')
            self.assertEqual((d/'uploads/aaaa.jpg').read_bytes(),b'fake-image')
            self.assertEqual(changeset['ops'][0]['rights'],rights)

    def test_key_error_redacted(self):
        key='private-secret-value'
        def fail(req): raise OSError('leaked '+key)
        client=Client('https://example.invalid',key,opener=fail)
        with self.assertRaises(RuntimeError) as found: client.request('/rest/v1/collab_changes')
        self.assertNotIn(key,str(found.exception))

    def test_site_rejects_service_jwt(self):
        payload=base64.urlsafe_b64encode(b'{"role":"service_role"}').decode().rstrip('=')
        token='eyJh'+'.'+payload+'.signature'
        with patch.dict('os.environ',{'COLLAB_SUPABASE_URL':'https://example.invalid','COLLAB_SUPABASE_ANON_KEY':token}):
            with self.assertRaises(Exception): site.public_config()

    def test_guard_forbidden_files_and_schema(self):
        minimal={'schema':'collab.site.v2','commit':'abc','chapters':[],'speakers':[],'casts':[],'backgrounds':[],'audio':[],'allowed':{}}
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'data').mkdir();(root/'data/site.json').write_text(json.dumps(minimal))
            self.assertTrue(guard(root)['ok'])
            for name in ('x.py','x.pyc','x.rpy','x.rpyc','x.rpa','x.rpyb','x.map','x.jsonl','x.sql','x.zip','x.wasm','x.sh',
                         'secret.env','seed.txt','rule.txt','profile.txt','voice.txt','.env.local','py/a.txt','game/a.txt','api/a.txt','dev/a.txt'):
                path=root/name;path.parent.mkdir(exist_ok=True);path.write_text('x')
                self.assertFalse(guard(root)['ok'],name)
                path.unlink()
            minimal['voiceCtx']={};(root/'data/site.json').write_text(json.dumps(minimal))
            self.assertFalse(guard(root)['ok'])
            minimal.pop('voiceCtx');(root/'data/site.json').write_text(json.dumps(minimal))
            node={'id':'m03.b1.decision.a','kind':'option','title':'x','sub':'a','parent':None,'chapter':'ev','scene':'m03.b1'}
            minimal['nodeMap']={'nodes':[node],'edges':[{'from':'a','to':'b','kind':'flow','label':'a'}]};(root/'data/site.json').write_text(json.dumps(minimal))
            self.assertTrue(guard(root)['ok'])
            for leak in ({'data':{'effects':[]}},{'effects':[]},{'kind':'rule'}):
                minimal['nodeMap']['nodes']=[{**node,**leak}];(root/'data/site.json').write_text(json.dumps(minimal))
                self.assertFalse(guard(root)['ok'],leak)
            minimal['nodeMap']={'nodes':[],'edges':[{'from':'a','to':'b','kind':'contains','label':''}]};(root/'data/site.json').write_text(json.dumps(minimal))
            self.assertFalse(guard(root)['ok'])
            minimal.pop('nodeMap');(root/'data/site.json').write_text(json.dumps(minimal))
            payload=base64.urlsafe_b64encode(b'{"role":"service_role"}').decode().rstrip('=')
            (root/'config.js').write_text('const key="eyJh.'+payload+'.signature";')
            self.assertFalse(guard(root)['ok'])


FAKE_URL = 'https://fake-project.example.invalid'
FAKE_KEY = 'fake-anon-key-for-tests'
EMPTY_ENV = {'COLLAB_SUPABASE_URL': '', 'COLLAB_SUPABASE_ANON_KEY': ''}
GOOD_JS = 'window.COLLAB_CONFIG = ' + json.dumps({'SUPABASE_URL': FAKE_URL, 'SUPABASE_ANON_KEY': FAKE_KEY}) + ';\n'
EMPTY_JS = 'window.COLLAB_CONFIG = {"SUPABASE_URL": "", "SUPABASE_ANON_KEY": ""};\n'


class SiteConfigGuardTest(unittest.TestCase):
    """A deploy build with no public Supabase config must fail (a redeploy from a fresh working folder without
    .env.local once shipped a site that could not submit changes). Values here are fake; the tests never read a
    real .env file."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'repo'
        self.root.mkdir()

    def config(self, env, **kwargs):
        with patch.dict(os.environ, env), patch.object(site, 'ROOT', self.root):
            return site.public_config(**kwargs)

    def test_empty_config_fails_with_code_and_location(self):
        with self.assertRaises(CheckFailure) as found:
            self.config(EMPTY_ENV)
        self.assertEqual(found.exception.code, 'SITE_CONFIG_EMPTY')
        message = found.exception.message
        for expected in ('SUPABASE_URL', 'SUPABASE_ANON_KEY', 'COLLAB_SUPABASE_URL', '.env.local', '--allow-empty-config'):
            self.assertIn(expected, message)

    def test_half_empty_names_only_the_missing_one_and_never_a_value(self):
        env = {'COLLAB_SUPABASE_URL': FAKE_URL, 'COLLAB_SUPABASE_ANON_KEY': '  '}
        with self.assertRaises(CheckFailure) as found:
            self.config(env)
        self.assertEqual(found.exception.code, 'SITE_CONFIG_EMPTY')
        self.assertIn('(SUPABASE_ANON_KEY)', found.exception.message)
        self.assertNotIn(FAKE_URL, found.exception.message)

    def test_allow_empty_is_the_explicit_preview_opt_out(self):
        text = self.config(EMPTY_ENV, allow_empty=True)
        self.assertEqual(text, EMPTY_JS)
        self.assertTrue(site.config_js_problems(text))

    def test_env_and_env_local_fallback_give_a_non_empty_config(self):
        env = {'COLLAB_SUPABASE_URL': FAKE_URL, 'COLLAB_SUPABASE_ANON_KEY': FAKE_KEY}
        self.assertEqual(site.config_js_problems(self.config(env)), [])
        (self.root / '.env.local').write_text('SUPABASE_URL="%s"\nSUPABASE_ANON_KEY=%s\n' % (FAKE_URL, FAKE_KEY),
                                              encoding='utf-8')
        text = self.config(EMPTY_ENV)
        self.assertEqual(site.config_js_problems(text), [])
        self.assertIn(FAKE_URL, text)

    def test_build_stops_before_touching_the_output_folder(self):
        out = Path(self.temp.name) / 'site'
        with patch.dict(os.environ, EMPTY_ENV), patch.object(site, 'ROOT', self.root):
            with self.assertRaises(CheckFailure) as found:
                site.build(out)
        self.assertEqual(found.exception.code, 'SITE_CONFIG_EMPTY')
        self.assertFalse(out.exists())

    def test_cli_site_fails_without_config_and_flag_allows_a_preview(self):
        out = Path(self.temp.name) / 'site'
        stdout = io.StringIO()
        with patch.dict(os.environ, EMPTY_ENV), patch.object(site, 'ROOT', self.root), contextlib.redirect_stdout(stdout):
            code = collab_cli.main(['site', '--out', str(out)])
        result = json.loads(stdout.getvalue())
        self.assertEqual((code, result['ok'], result['codes']), (1, False, ['SITE_CONFIG_EMPTY']))
        self.assertFalse(out.exists())
        with patch.object(site, 'build', return_value={'messages': ['ok']}) as build, \
                contextlib.redirect_stdout(io.StringIO()):
            code = collab_cli.main(['site', '--out', str(out), '--allow-empty-config'])
        self.assertEqual(code, 0)
        self.assertIs(build.call_args.kwargs['allow_empty_config'], True)

    def test_full_build_writes_the_public_config_and_marks_an_empty_preview(self):
        out = Path(self.temp.name) / 'site'
        with patch.dict(os.environ, {'COLLAB_SUPABASE_URL': FAKE_URL, 'COLLAB_SUPABASE_ANON_KEY': FAKE_KEY}):
            result = site.build(out)
        self.assertTrue(result['guard']['ok'])
        written = (out / 'config.js').read_text(encoding='utf-8')
        self.assertEqual(site.config_js_problems(written), [])
        self.assertIn(FAKE_URL, written)
        with patch.object(site, 'public_config', return_value=EMPTY_JS) as config:
            preview = site.build(out, allow_empty_config=True)
        config.assert_called_once_with(True)
        self.assertTrue(any('미리보기' in m for m in preview['messages']))
        self.assertEqual((out / 'config.js').read_text(encoding='utf-8'), EMPTY_JS)

    def test_config_js_problems_name_the_problem_without_the_value(self):
        self.assertEqual(site.config_js_problems(GOOD_JS), [])
        self.assertEqual(site.config_js_problems(EMPTY_JS),
                         ['SUPABASE_URL이 비어 있습니다', 'SUPABASE_ANON_KEY가 비어 있습니다'])
        self.assertEqual(site.config_js_problems(GOOD_JS.replace('https://', 'http://')),
                         ['SUPABASE_URL이 https 주소가 아닙니다'])
        for bad in ('', 'not a config', 'window.COLLAB_CONFIG = {oops};'):
            self.assertEqual(site.config_js_problems(bad), ['config.js 형식을 읽지 못했습니다'])
        for text in (GOOD_JS.replace('https://', 'http://'), GOOD_JS.replace(FAKE_URL, '')):
            self.assertNotIn(FAKE_KEY, ' '.join(site.config_js_problems(text)))

    def test_config_check_command_is_what_deploy_runs_on_the_live_file(self):
        def check(text):
            stdout = io.StringIO()
            with patch('sys.stdin', io.StringIO(text)), contextlib.redirect_stdout(stdout):
                code = collab_cli.main(['config-check'])
            return code, stdout.getvalue()

        code, out = check(GOOD_JS)
        self.assertEqual((code, json.loads(out)['ok']), (0, True))
        code, out = check(GOOD_JS.replace(FAKE_KEY, ''))
        self.assertEqual((code, json.loads(out)['codes']), (1, ['SITE_CONFIG_EMPTY']))
        self.assertNotIn(FAKE_URL, out)
        script = collab_cli.ROOT / 'tools/collab-site/deploy.sh'
        text = script.read_text(encoding='utf-8')
        self.assertIn('collab config-check', text)
        self.assertEqual([l for l in text.splitlines() if 'collab site' in l and '--allow-empty-config' in l], [])
        self.assertEqual(subprocess.run(['bash', '-n', str(script)], capture_output=True).returncode, 0)


if __name__ == '__main__': unittest.main()
