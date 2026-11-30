"""Convert Supabase inbox rows into local changesets and apply them by batch."""
import copy
import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import uuid

from db.tools.eventsys.model import ROOT
from db.tools.collab import site
from db.tools.collab.supabase_client import Client

DEFAULT_STORAGE = Path('/Users/yuminseog/loom_hq/storage/miyeonsi')


def _id(batch):
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S') + '-' + uuid.UUID(batch).hex[:6]


def _exception_codes(op, candidate, context):
    from db.tools.collab import __main__ as core
    from db.tools.voice import check_line, check_variants, load_profile
    from db.tools.voice import scene_report
    item, key, _ = core.pointer_parent(candidate, op['path'])
    line = item[int(key)] if isinstance(item, list) and key.isdecimal() and int(key) < len(item) else None
    if not core.line_item(line):
        raise core.CheckFailure('VOICE_EXCEPTION', '작가 예외 경로가 대사 줄이 아닙니다.')
    speaker = line['speaker']
    from db.tools.eventsys import scene_seed
    ctx = context['voiceCtx'].get(scene_seed.SPEAKER_CAST.get(speaker,speaker))
    if ctx is None:
        raise core.CheckFailure('VOICE_EXCEPTION', '이 화자의 말투 문맥이 없습니다.')
    profile = load_profile(scene_report.PROFILES_DIR / ctx['profile'])
    base = {'month':ctx['month'],'channel':ctx['channel'],'speakerID':speaker,'addressee':'player'}
    if speaker == 'player':
        issues = check_line(line['text'], profile, base, cast_catalog=scene_report.cast_catalog())['issues']
    else:
        base.update({'roleMBTI':ctx['roleMBTI'],'relation':ctx['relation'],
                     'affectionStage':ctx['stages'],'beforeFirstMeeting':ctx['beforeFirstMeeting']})
        result = check_variants({ctx['register']:line['text']},profile,base,cast_catalog=scene_report.cast_catalog())
        issues = result['issues'] + result['tiers'][ctx['register']]['issues']
    return sorted({i['code'] for i in issues if i['severity'] in ('warn','fail')} & core.switchable_codes())


def convert(rows, *, context=None):
    """Preserve row-id order and collapse writer requests to exact local voiceOff codes."""
    from db.tools.collab import __main__ as core
    if not rows:
        raise ValueError('빈 묶음')
    rows = sorted(rows, key=lambda row: row['id'])
    batch = rows[0]['batch_id']
    if any(row['batch_id'] != batch for row in rows):
        raise ValueError('여러 묶음이 섞였습니다.')
    author, note = rows[0]['author'], rows[0].get('note') or ''
    if any((row['author'],row.get('note') or '') != (author,note) for row in rows):
        raise ValueError('묶음의 작성자 또는 메모가 서로 다릅니다.')
    ops, switched, candidates = [], [], {}
    context = context or site.site_data()['scenes']
    for row in rows:
        op = copy.deepcopy(row['new_value'])
        if op.get('op') != row['op'] or op.get('scene',row['scene_id']) != row['scene_id']:
            raise ValueError('변경 행의 연산 또는 장면이 다릅니다.')
        op.pop('upload_id',None);op.pop('storage_path',None)
        sid = row['scene_id']
        if op['op'].startswith('line.'):
            if sid not in candidates:
                event, _ = core.scene_context(sid)
                document = core.read(core.line_file(event['eventID']))
                candidates[sid] = copy.deepcopy(next(s for s in document['scenes'] if s['sceneID']==sid))
            if op['op'] == 'line.voiceException':
                codes = _exception_codes(op,candidates[sid],context[sid]) if op.get('value') is True else []
                converted = {'op':'line.voiceOff','scene':sid,'path':op['path'],'codes':codes}
                if codes: switched.append({'scene':sid,'path':op['path'],'codes':codes})
                op = converted
            candidates[sid] = core.apply_patch_ops(candidates[sid],[core.line_patch(op)])
        ops.append(op)
    parts = {core.CHANGESET_OPS[op['op']][2] for op in ops}
    changeset = {'schema':'collab.changeset.v1','id':_id(batch),'part':next(iter(parts)) if len(parts)==1 else 'mixed',
                 'author':author,'note':note,'ops':ops}
    return changeset, switched


def _files(changeset, uploads, directory, client, storage_root):
    by_id = {u['id']:u for u in uploads}
    for op in changeset['ops']:
        path = op.get('file')
        if not path:
            continue
        upload_id = Path(path).stem
        if upload_id not in by_id:
            raise ValueError('변경 묶음의 업로드가 없습니다.')
        meta = by_id[upload_id]
        suffix = Path(meta['storage_path']).suffix.lower()
        kind = 'audio' if meta['kind']=='audio' else 'video' if meta['kind']=='video' else 'backgrounds'
        target = storage_root / kind / 'collab' / (upload_id + suffix)
        data = client.download(meta['storage_path'])
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
        local = directory / 'uploads' / (upload_id + suffix)
        local.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(target,local)
        op['file'] = 'uploads/' + local.name
        op['rights'] = meta['rights']


def _git(*args):
    return subprocess.run(['git',*args],cwd=ROOT,check=True,capture_output=True,text=True).stdout.strip()


def agentq_ctx(name, ctx=None):
    """(agentq.<name> module, context with the repository defaults unless `ctx`), loaded the way
    `db/tools/agentq.py` loads the package (one module identity with the context's tools)."""
    import importlib, importlib.util
    spec = importlib.util.spec_from_file_location('agentq_cli', ROOT / 'db' / 'tools' / 'agentq.py')
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    package = cli._package()
    if ctx is None:
        ctx = package._ctx_from_args(package._build_parser().parse_args(['gate', 'list']))
    return importlib.import_module('agentq.' + name), ctx


def agentq_gate():
    """(agentq gate module, context with the repository defaults), loaded the way `db/tools/agentq.py` loads it."""
    return agentq_ctx('gate')


def review_batch(batch_rows, args, client, ctx=None, gate=None):
    """Manuscript review decisions (`review.decision`): listed without --accept-reviews (rows stay new); applied
    with it through agentq gate (decision rows, then promotion into the manuscript with the seed authority)."""
    if any(row['op'] != 'review.decision' for row in batch_rows):
        raise ValueError('검토 결정과 다른 변경이 한 묶음에 섞였습니다.')
    if gate is None:
        gate, default_ctx = agentq_gate()
        ctx = ctx or default_ctx
    accept = bool(getattr(args, 'accept_reviews', False)) and not args.dry_run and not args.no_apply
    outcome = gate.apply_collab(ctx, batch_rows, accept=accept)
    batch = batch_rows[0]['batch_id']
    if accept:
        if all(o['ok'] for o in outcome):
            client.mark('collab_changes', batch, 'delivered', 'gate')
        elif args.reject_failed:
            client.mark('collab_changes', batch, 'rejected', '; '.join(o['message'] for o in outcome if not o['ok'])[:160])
    return {'batch': batch, 'applied': accept and all(o['ok'] for o in outcome), 'review': outcome,
            'author': batch_rows[0]['author'], 'note': batch_rows[0].get('note') or '',
            **({} if accept else {'confirm': 'collab pull --accept-reviews 로 적용합니다(원고 쓰기에는 '
                                             'MIYEONSI_SEED_AUTHORITY=db-seed 필요).'})}


def card_batch(batch_rows, args, client, ctx=None, cards=None, check=None, promote=None):
    """Card edits and decisions (`card.set`, `card.decision`; card_ops): listed without --accept-cards (rows stay
    new); applied with it into the card queue (a revision per edited card, then the decisions) and the approved cards
    promoted into the seed by the card promote job. Never mixed with other changes in one batch."""
    from db.tools.collab import card_ops
    if any(row['op'] not in card_ops.OPS for row in batch_rows):
        raise ValueError('카드 변경과 다른 변경이 한 묶음에 섞였습니다.')
    for row in batch_rows:
        op = row['new_value'] or {}
        if op.get('op') != row['op'] or op.get('scene', row['scene_id']) != row['scene_id']:
            raise ValueError('변경 행의 연산 또는 장면이 다릅니다.')
        try:
            card_ops.validate_op(op, 'row ' + str(row['id']))
        except card_ops.CardOpError as exc:
            raise ValueError(exc.message) from None
    accept = bool(getattr(args, 'accept_cards', False)) and not args.dry_run and not args.no_apply
    outcome, promoted = card_ops.apply_rows(ctx, batch_rows, accept=accept, cards=cards, check=check, promote=promote)
    batch = batch_rows[0]['batch_id']
    if accept:
        if all(o['ok'] for o in outcome):
            client.mark('collab_changes', batch, 'delivered', 'cards')
        elif args.reject_failed:
            client.mark('collab_changes', batch, 'rejected', '; '.join(o['message'] for o in outcome if not o['ok'])[:160])
    return {'batch': batch, 'applied': accept and all(o['ok'] for o in outcome), 'cards': outcome, 'promote': promoted,
            'author': batch_rows[0]['author'], 'note': batch_rows[0].get('note') or '',
            **({} if accept else {'confirm': 'collab pull --accept-cards 로 카드 대기열에 넣고, 승인된 카드는 card promote job이 '
                                             '시드에 씁니다(MIYEONSI_SEED_AUTHORITY=db-seed 필요).'})}


def run(args, *, client=None, apply=None):
    from db.tools.collab import __main__ as core
    client = client or Client()
    apply = apply or core.apply_changeset
    rows = client.changes(args.since,args.chapter,args.batch)
    grouped = {}
    for row in rows:
        grouped.setdefault(row['batch_id'],[]).append(row)
    results=[]
    delivery=[]
    branch = None
    if args.branch or args.pr:
        if _git('status','--porcelain'):
            raise core.CheckFailure('PULL_DIRTY','가지 생성 전에 작업 트리를 정리해 주세요.')
        branch = 'collab/pull-' + datetime.datetime.now().strftime('%Y%m%d-%H%M')
        _git('switch','-c',branch)
    from db.tools.collab import card_ops
    for batch,batch_rows in grouped.items():
        if any(row['op'] in card_ops.OPS for row in batch_rows):
            try:
                results.append(card_batch(batch_rows, args, client))
            except Exception as exc:
                results.append({'batch':batch,'applied':False,'error':str(exc)})
            continue
        if any(row['op'] == 'review.decision' for row in batch_rows):
            try:
                results.append(review_batch(batch_rows, args, client))
            except Exception as exc:
                results.append({'batch':batch,'applied':False,'error':str(exc)})
            continue
        uploads=[]
        directory = ROOT / 'build/collab/pull' / batch
        directory.mkdir(parents=True,exist_ok=True)
        try:
            changeset,switched = convert(batch_rows)
            core.write(directory/'changeset.json',changeset)
            if args.dry_run:
                results.append({'batch':batch,'written':str(directory/'changeset.json'),'applied':False,'switched':switched})
                continue
            uploads = client.uploads(batch)
            _files(changeset,uploads,directory,client,Path(os.environ.get('COLLAB_STORAGE_ROOT',DEFAULT_STORAGE)))
            core.write(directory/'changeset.json',changeset)
            if args.no_apply:
                results.append({'batch':batch,'written':str(directory/'changeset.json'),'applied':False,'switched':switched})
                continue
            outcome=apply(directory)
            if branch:
                delivery.append((batch,bool(uploads)))
            else:
                client.mark('collab_changes',batch,'delivered','local')
                if uploads: client.mark('collab_uploads',batch,'delivered','local')
            results.append({'batch':batch,'applied':True,'result':outcome,'author':changeset['author'],
                            'note':changeset['note'],'switched':switched})
        except Exception as exc:
            if args.reject_failed and not args.dry_run and not args.no_apply:
                client.mark('collab_changes',batch,'rejected',str(exc)[:160])
                if uploads: client.mark('collab_uploads',batch,'rejected',str(exc)[:160])
            results.append({'batch':batch,'applied':False,'error':str(exc)})
    if branch and any(r.get('applied') for r in results):
        _git('add','docs/design/scene-fill','db/seed','renpy/phase3-year-runtime/game/data',
             'renpy/phase3-year-runtime/game/images','renpy/phase3-year-runtime/game/audio',
             'renpy/phase3-year-runtime/game/video','docs/design/voice/reports',
             'docs/design/event-system/data/stage_ranges_prototype.csv')
        _git('commit','-m','Apply collaboration changes from Supabase','-m','Co-Authored-By: Codex <noreply@openai.com>')
        for batch,has_uploads in delivery:
            client.mark('collab_changes',batch,'delivered',branch)
            if has_uploads: client.mark('collab_uploads',batch,'delivered',branch)
    if args.pr and branch and any(r.get('applied') for r in results):
        body='## 가져온 변경\n'+'\n'.join(f"- {r['batch']}: {r.get('author','')} · {r.get('note','')} · {r.get('result',{}).get('applied',0)}개 반영" for r in results)
        with tempfile.NamedTemporaryFile('w',encoding='utf-8',delete=False) as stream:
            stream.write(body);body_file=stream.name
        try:
            _git('push','-u','origin',branch)
            subprocess.run(['gh','pr','create','--title','협업 변경 가져오기','--body-file',body_file],cwd=ROOT,check=True)
        finally: Path(body_file).unlink(missing_ok=True)
    return {'batches':results,'branch':branch,'ok':all('error' not in r for r in results)}
