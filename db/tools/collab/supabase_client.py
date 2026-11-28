"""Small urllib client for the private developer pull command."""
import json
import os
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request

from db.tools.eventsys.model import ROOT


def credentials():
    values = {key: os.environ.get(key, '') for key in ('SUPABASE_URL', 'SUPABASE_SERVICE_ROLE_KEY')}
    if not all(values.values()):
        path = ROOT / '.env.local'
        if path.is_file():
            try:
                for line in path.read_text(encoding='utf-8').splitlines():
                    key, sep, value = line.partition('=')
                    if sep and key.strip() in values and not values[key.strip()]:
                        values[key.strip()] = value.strip().strip('"\'')
            except (OSError, UnicodeError):
                raise ValueError('Supabase 설정을 읽지 못했습니다: ***') from None
    if not all(values.values()):
        raise ValueError('Supabase URL 또는 서비스 키가 없습니다: ***')
    if not values['SUPABASE_URL'].startswith('https://'):
        raise ValueError('Supabase URL이 올바르지 않습니다: ***')
    return values['SUPABASE_URL'].rstrip('/'), values['SUPABASE_SERVICE_ROLE_KEY']


class Client:
    def __init__(self, url=None, key=None, opener=None):
        if url is None or key is None:
            url, key = credentials()
        self.url = url.rstrip('/')
        self.key = key
        self.opener = opener or urllib.request.urlopen

    def request(self, path, *, method='GET', body=None, content_type='application/json', prefer='return=minimal'):
        data = None if body is None else (json.dumps(body).encode('utf-8') if content_type == 'application/json' else body)
        headers = {'apikey': self.key, 'Authorization': 'Bearer ' + self.key,
                   'Content-Type': content_type, 'Prefer': prefer}
        req = urllib.request.Request(self.url + path, data=data, headers=headers, method=method)
        try:
            with self.opener(req) as response:
                raw = response.read()
                return json.loads(raw) if raw and content_type == 'application/json' else raw
        except (urllib.error.HTTPError, urllib.error.URLError, OSError, ValueError) as exc:
            # Never include URL, response body, headers, or the original exception.
            status = getattr(exc, 'code', 'network')
            raise RuntimeError(f'Supabase 요청 실패 ({status}): ***') from None

    def changes(self, since=None, chapter=None, batch=None):
        params = {'status':'eq.new','order':'id.asc','select':'*'}
        if since: params['created_at'] = 'gte.' + since
        if chapter: params['chapter'] = 'eq.' + chapter
        if batch: params['batch_id'] = 'eq.' + batch
        return self.request('/rest/v1/collab_changes?' + urllib.parse.urlencode(params))

    def uploads(self, batch):
        query = urllib.parse.urlencode({'batch_id':'eq.' + batch,'status':'eq.new','select':'*'})
        return self.request('/rest/v1/collab_uploads?' + query)

    def download(self, storage_path):
        if not storage_path.startswith('uploads/') or '..' in storage_path:
            raise ValueError('잘못된 저장 경로')
        return self.request('/storage/v1/object/collab-uploads/' + urllib.parse.quote(storage_path), content_type='application/octet-stream')

    def mark(self, table, batch, status, ref):
        if table not in ('collab_changes','collab_uploads') or status not in ('delivered','rejected'):
            raise ValueError('잘못된 상태 변경')
        query = urllib.parse.urlencode({'batch_id':'eq.' + batch,'status':'eq.new'})
        return self.request('/rest/v1/' + table + '?' + query, method='PATCH',
                            body={'status':status,'delivered_at': __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),
                                  'delivered_ref':ref})
