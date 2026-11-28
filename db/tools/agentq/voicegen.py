"""Voice profiles for the 13 types without one (Founder 2026-11-28, 「16명 전부 처리」).

One model run reads the voice rules (pinned in the model-context bundle), the 13 type documents and the ENFP voice
document as a style example, and proposes per type: habits, a basis note for each drafted key, forbidden phrasings
and a markdown voice document. `apply` writes `db/voice/profiles/type.<MBTI>.voice.json` (status `draft`, origin
`generated`, provenance) and `docs/design/voice/types/<MBTI>.voice.md`.

Numbers are NOT generated. Endings, punctuation, length and cute limits are copied from the ENFP profile, which is the
approved template, and each such key says so in its basis. Inventing numbers to pass a check is what F43 forbids.
"""
import json, pathlib, re

from .hashing import AgentqError, FormatError, input_hash, sha256_bytes, sha256_text, utc_now
from . import output, runner

PROMPT_ID = 'voice_profile_proposal.v1'
PROPOSAL_KIND = 'voice_profile_proposal'
PENDING_MBTI = ('ENFJ', 'ENTJ', 'ENTP', 'ESFJ', 'ESFP', 'ESTJ', 'ESTP', 'INFJ', 'INTJ', 'INTP', 'ISFJ', 'ISFP', 'ISTJ')
BASIS_KEYS = {'speechLevel', 'speechTiers', 'endings', 'punctuation', 'length', 'cute', 'habits'}
TEMPLATE_MBTI = 'ENFP'
COPIED_KEYS = ('endings', 'punctuation', 'length', 'cute')


def _repo(ctx):
    return pathlib.Path(ctx.repo_root)


def build_packet(repo):
    import sys
    sys.path.insert(0, str(repo))
    from db.tools import modelctx
    rules = modelctx.load({'rules.voice'})
    types = modelctx.load({'personas'})
    return {'voicePacketVersion': 1, 'rules': rules,
            'typeDocs': {m: types[f'mbti.{m}'] for m in PENDING_MBTI},
            'styleExample': {'mbti': TEMPLATE_MBTI,
                             'voiceMd': (repo / 'docs/design/voice/types' / f'{TEMPLATE_MBTI}.voice.md').read_text(encoding='utf-8')}}


def validate_proposal(text, h):
    obj = output.extract_json_object(text) if text.lstrip().startswith('{') else _final(text)
    if set(obj) != {'outputSchemaVersion', 'kind', 'packetHash', 'profiles'}:
        raise FormatError('V002', 'voice proposal shape mismatch')
    if obj['outputSchemaVersion'] != 1 or obj['kind'] != PROPOSAL_KIND:
        raise FormatError('V003', 'unsupported voice proposal version or kind')
    if obj['packetHash'] != h:
        raise FormatError('V004', 'packetHash mismatch')
    profs = obj['profiles']
    if not isinstance(profs, list) or sorted(p.get('mbti') for p in profs if isinstance(p, dict)) != sorted(PENDING_MBTI):
        raise FormatError('V005', 'profiles must cover the 13 pending types exactly once')
    for p in profs:
        if set(p) != {'mbti', 'habits', 'basis', 'forbidden', 'voiceMd'}:
            raise FormatError('V006', f'profile shape mismatch for {p.get("mbti")}')
        if not isinstance(p['habits'], list) or not 3 <= len(p['habits']) <= 8 or not all(
                isinstance(x, str) and x.strip() and len(x) <= 200 for x in p['habits']):
            raise FormatError('V007', f'habits must be 3-8 short strings for {p["mbti"]}')
        if not isinstance(p['basis'], dict) or not set(p['basis']) <= BASIS_KEYS:
            raise FormatError('V008', f'basis keys invalid for {p["mbti"]}')
        if not all(isinstance(v, str) and v.strip() for v in p['basis'].values()):
            raise FormatError('V008', f'basis notes must be nonblank text for {p["mbti"]}')
        if not isinstance(p['forbidden'], list) or not all(isinstance(x, str) for x in p['forbidden']):
            raise FormatError('V009', f'forbidden must be a list of strings for {p["mbti"]}')
        if not isinstance(p['voiceMd'], str) or not re.search(r'^# ', p['voiceMd'], re.M) or len(p['voiceMd']) > 15000:
            raise FormatError('V010', f'voiceMd needs a heading and at most 15000 characters for {p["mbti"]}')
    return obj


def _final(text):
    """The native agent narrates before its answer; the answer is the last `{"outputSchemaVersion"` object."""
    start = text.rfind('{"outputSchemaVersion"')
    if start < 0:
        raise FormatError('V002', 'no voice proposal object in the reply')
    try:
        return json.loads(text[start:].strip())
    except json.JSONDecodeError as e:
        raise FormatError('V002', f'voice proposal is not the final message: {e.msg}') from e


def cmd_propose(ctx, canned=None, record_dir=None, timeout=None):
    execution = {'host': 'native-grok', 'provider': 'grok', 'model': 'grok-4.6', 'effort': 'xhigh'}
    repo = _repo(ctx)
    prompt_bytes = (repo / 'db' / 'prompts' / f'{PROMPT_ID}.md').read_bytes()
    packet = build_packet(repo)
    bundle = {'packet': packet, 'prompt': {'templateID': PROMPT_ID, 'sha256': sha256_bytes(prompt_bytes)},
              'outputSchemaVersion': 1, 'execution': execution}
    h = input_hash(bundle)
    prompt = (prompt_bytes.decode('utf-8')
              .replace('{{packet}}', json.dumps(packet, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
              .replace('{{inputHash}}', h))
    try:
        run_id, receipt = runner.run(prompt, h, 'voicegen', execution, str(repo), ctx.runs_dir, canned=canned,
                                     record_dir=record_dir, timeout=timeout, meta={'kind': PROPOSAL_KIND})
    except AgentqError as e:
        print(f'VOICEGEN not_run {e.code}: {e.message}')
        return 1
    if not (receipt.get('exit_code') == 0 and receipt.get('status') == 'provider_completed'):
        print(f'VOICEGEN route_failed status={receipt.get("status")} run={run_id}')
        return 1
    raw = runner.agent_text(ctx.runs_dir, run_id, receipt.get('provider'))
    try:
        obj = validate_proposal(raw, h)
    except FormatError as e:
        print(f'VOICEGEN format_failed {e.code}: {e.message} run={run_id}')
        return 1
    out = pathlib.Path(ctx.runs_dir) / 'voicegen' / f'{run_id}.proposal.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'runID': run_id, 'inputHash': h, 'outputSha256': sha256_text(raw),
                               'provider': receipt.get('provider'), 'model': receipt.get('model'),
                               'effort': receipt.get('effort'), 'reportedModelIDs': receipt.get('reported_model_ids'),
                               'proposedAt': utc_now(), 'profiles': obj['profiles']}, ensure_ascii=False, indent=1) + '\n',
                   encoding='utf-8')
    print(f'VOICEGEN_PROPOSED run={run_id} profiles=13 file={out}')
    return 0


def apply_proposal(ctx, run_id):
    """Write the reviewed proposal: 13 draft profiles (origin generated) and their voice documents."""
    repo = _repo(ctx)
    path = pathlib.Path(ctx.runs_dir) / 'voicegen' / f'{run_id}.proposal.json'
    if not path.is_file():
        print(f'VOICEGEN_APPLY no proposal file for run {run_id}')
        return 1
    prop = json.loads(path.read_text(encoding='utf-8'))
    template = json.loads((repo / 'db/voice/profiles' / f'type.{TEMPLATE_MBTI}.voice.json').read_text(encoding='utf-8'))
    profiles_dir = repo / 'db/voice/profiles'
    docs_dir = repo / 'docs/design/voice/types'
    for p in sorted(prop['profiles'], key=lambda p: PENDING_MBTI.index(p['mbti'])):
        m = p['mbti']
        doc_rel = f'docs/design/voice/types/{m}.voice.md'
        type_doc = repo / 'docs/research/mbti/types' / f'{m}.md'
        basis = {k: f'generated {prop["proposedAt"][:10]} (run {run_id[:8]}): {v}' for k, v in p['basis'].items()}
        for k in COPIED_KEYS:
            basis[k] = (f'template: {k} copied from the approved ENFP profile (numbers are not generated; F43)')
        prof = {'schema': 'miyeonsi.voice_profile.v1', 'profileID': f'voice.type.{m}', 'version': '0.1.0',
                'status': 'draft', 'origin': 'generated', 'mbti': m, 'extends': 'voice.global', 'voiceDoc': doc_rel,
                'sources': [{'kind': 'mbti_type_doc', 'ref': f'docs/research/mbti/types/{m}.md',
                             'sha256': sha256_bytes(type_doc.read_bytes())}],
                'provenance': {'generatedBy': PROMPT_ID, 'runID': run_id, 'inputHash': prop['inputHash'],
                               'outputSha256': prop['outputSha256'], 'model': prop['model'], 'effort': prop['effort'],
                               'reportedModelIDs': prop['reportedModelIDs'], 'proposedAt': prop['proposedAt']},
                'basis': basis, 'speechTiers': {'rules': {}},
                'endings': template['endings'], 'punctuation': template['punctuation'],
                'length': template['length'], 'cute': template['cute'],
                'habits': p['habits'], 'forbidden': p['forbidden'],
                'changes': [f'0.1.0 ({prop["proposedAt"][:10]}): generated draft from the type document and voice rules; '
                            'numbers copied from the ENFP template; Founder review pending.']}
        (profiles_dir / f'type.{m}.voice.json').write_text(json.dumps(prof, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        (repo / doc_rel).write_text(p['voiceMd'].rstrip() + '\n', encoding='utf-8')
    print(f'VOICEGEN_APPLIED run={run_id} profiles=13 docs=13')
    return 0


REVIEW_PROMPT_ID = 'voice_profile_review.v1'
REVIEW_KIND = 'voice_profile_review'
VERDICTS = ('pass', 'revise', 'reject')


def validate_review(text, h):
    obj = _final(text) if not text.lstrip().startswith('{') else output.extract_json_object(text)
    if set(obj) != {'outputSchemaVersion', 'kind', 'packetHash', 'reviews'}:
        raise FormatError('V002', 'voice review shape mismatch')
    if obj['outputSchemaVersion'] != 1 or obj['kind'] != REVIEW_KIND or obj['packetHash'] != h:
        raise FormatError('V003', 'voice review version, kind or packetHash mismatch')
    rv = obj['reviews']
    if not isinstance(rv, list) or sorted(r.get('mbti') for r in rv if isinstance(r, dict)) != sorted(PENDING_MBTI):
        raise FormatError('V005', 'reviews must cover the 13 types exactly once')
    for r in rv:
        if set(r) != {'mbti', 'verdict', 'note'} or r['verdict'] not in VERDICTS:
            raise FormatError('V006', f'review shape or verdict invalid for {r.get("mbti")}')
        if not isinstance(r['note'], str) or not r['note'].strip() or len(r['note']) > 300:
            raise FormatError('V010', f'review note must be 1-300 characters for {r["mbti"]}')
    return obj


def cmd_review(ctx, canned=None, record_dir=None, timeout=None):
    """Model read-review of the 13 generated profiles and voice documents. Records only; nothing is changed.
    The route is the global --route (a claude route runs with tools disabled: no file writes from a headless run)."""
    execution = dict(ctx.execution) if getattr(ctx, 'execution', None) else {'host': 'native-grok', 'provider': 'grok', 'model': 'grok-4.6', 'effort': 'xhigh'}
    repo = _repo(ctx)
    prompt_bytes = (repo / 'db' / 'prompts' / f'{REVIEW_PROMPT_ID}.md').read_bytes()
    profs = {}
    for m in PENDING_MBTI:
        p = json.loads((repo / 'db/voice/profiles' / f'type.{m}.voice.json').read_text(encoding='utf-8'))
        profs[m] = {'profile': {k: p[k] for k in ('basis', 'habits', 'forbidden', 'status', 'origin')},
                    'voiceMd': (repo / p['voiceDoc']).read_text(encoding='utf-8'),
                    'typeDoc': (repo / 'docs/research/mbti/types' / f'{m}.md').read_text(encoding='utf-8')}
    import sys
    sys.path.insert(0, str(repo))
    from db.tools import modelctx
    packet = {'reviewPacketVersion': 1, 'rules': modelctx.load({'rules.voice'}), 'profiles': profs}
    bundle = {'packet': packet, 'prompt': {'templateID': REVIEW_PROMPT_ID, 'sha256': sha256_bytes(prompt_bytes)},
              'outputSchemaVersion': 1, 'execution': execution}
    h = input_hash(bundle)
    prompt = (prompt_bytes.decode('utf-8')
              .replace('{{packet}}', json.dumps(packet, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
              .replace('{{inputHash}}', h))
    try:
        run_id, receipt = runner.run(prompt, h, 'voicereview', execution, str(repo), ctx.runs_dir, canned=canned,
                                     record_dir=record_dir, timeout=timeout, meta={'kind': REVIEW_KIND})
    except AgentqError as e:
        print(f'VOICEREVIEW not_run {e.code}: {e.message}')
        return 1
    if not (receipt.get('exit_code') == 0 and receipt.get('status') == 'provider_completed'):
        print(f'VOICEREVIEW route_failed status={receipt.get("status")} run={run_id}')
        return 1
    raw = runner.agent_text(ctx.runs_dir, run_id, receipt.get('provider'))
    try:
        obj = validate_review(raw, h)
    except FormatError as e:
        print(f'VOICEREVIEW format_failed {e.code}: {e.message} run={run_id}')
        return 1
    out = pathlib.Path(ctx.runs_dir) / 'voicegen' / f'{run_id}.review.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'runID': run_id, 'inputHash': h, 'outputSha256': sha256_text(raw),
                               'reportedModelIDs': receipt.get('reported_model_ids'), 'reviewedAt': utc_now(),
                               'reviews': obj['reviews']}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    counts = {v: sum(1 for r in obj['reviews'] if r['verdict'] == v) for v in VERDICTS}
    print(f'VOICEREVIEW run={run_id} verdicts={counts} file={out}')
    return 0
