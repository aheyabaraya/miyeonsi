"""Isolated tests for the collaboration transport; no network or engine run."""
import argparse
import base64
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from db.tools.collab import pull, site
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
            payload=base64.urlsafe_b64encode(b'{"role":"service_role"}').decode().rstrip('=')
            (root/'config.js').write_text('const key="eyJh.'+payload+'.signature";')
            self.assertFalse(guard(root)['ok'])


if __name__ == '__main__': unittest.main()
