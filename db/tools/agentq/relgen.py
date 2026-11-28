"""Relation proposals for the 13 heroines without a relation (Founder 2026-11-28).

One model run reads the pinned model-context bundle (db/tools/modelctx.py) and proposes, for each of the 13 types, a
relation to the player, a first-meeting time and place, and a speech timeline, each with reasons that cite bundle
ids. `apply` writes the validated proposals into db/voice/relations.json as `generated` (provenance included) and adds
the prototype cast rows to the seed (cast, cast_member_assignment, cast_asset, speaker). Nothing is placed in the
calendar, and no event is created: a generated cast has `firstMeeting.event` null until an event is placed.

Usage:
  python3 -m db.tools.agentq relgen [--canned DIR] [--record DIR] [--timeout N]        # propose (model run)
  python3 -m db.tools.agentq relgen --apply RUN_ID                                       # write after review
"""
import json, pathlib

from .hashing import AgentqError, FormatError, canonical, input_hash, sha256_bytes, sha256_text, utc_now
from . import output, runner

PROMPT_ID = 'relation_proposal.v1'
PROPOSAL_KIND = 'relation_proposal'
PENDING_MBTI = ('ENFJ', 'ENTJ', 'ENTP', 'ESFJ', 'ESFP', 'ESTJ', 'ESTP', 'INFJ', 'INTJ', 'INTP', 'ISFJ', 'ISFP', 'ISTJ')
RELATION_KO = {'peer': '동기', 'senior': '선배', 'ta': '조교'}
TIERS = ('polite', 'casual')
RULE_GROUPS = ('planning', 'rules.decisions', 'rules.voice', 'rules.relations', 'rules.events')


def _repo(ctx):
    return pathlib.Path(ctx.repo_root)


def build_packet(repo):
    """The packet the model reads: the rules groups, the 13 people (member art and name, MBTI), and each type's
    persona document. Member names come from the seed; persona and voice come only from the type documents."""
    import sys
    sys.path.insert(0, str(repo))
    from db.tools import modelctx
    rules = modelctx.load(set(RULE_GROUPS))
    personas = modelctx.load({'personas'})
    seed = repo / 'db' / 'seed'
    names = {json.loads(l)['member_id']: json.loads(l)['text']
             for l in (seed / 'member_name.jsonl').read_text(encoding='utf-8').splitlines()
             if l.strip() and json.loads(l)['kind'] == 'full' and json.loads(l)['locale'] == 'ko'}
    members = {json.loads(l)['canonical_mbti']: json.loads(l)['member_id']
               for l in (seed / 'member.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()}
    people = [{'mbti': m, 'memberID': members[m], 'nameKo': names[members[m]]} for m in PENDING_MBTI]
    return {'proposalPacketVersion': 1, 'people': people, 'rules': rules,
            'personas': {k: v for k, v in personas.items() if k.startswith('mbti.')}}


def final_object(text):
    """The reply's final message. The native agent narrates its file reads before the answer, so the answer is the
    last `{"outputSchemaVersion"` object, and nothing may follow it."""
    start = text.rfind('{"outputSchemaVersion"')
    if start < 0:
        raise FormatError('F002', 'no proposal object in the reply')
    try:
        return json.loads(text[start:].strip())
    except json.JSONDecodeError as e:
        raise FormatError('F002', f'proposal object is not the final message: {e.msg}') from e


def validate_proposal(text, h):
    obj = final_object(text)
    if set(obj) != {'outputSchemaVersion', 'kind', 'packetHash', 'casts'}:
        raise FormatError('R002', 'proposal shape mismatch')
    if obj['outputSchemaVersion'] != 1 or obj['kind'] != PROPOSAL_KIND:
        raise FormatError('R003', 'unsupported proposal version or kind')
    if obj['packetHash'] != h:
        raise FormatError('R004', 'packetHash mismatch')
    casts = obj['casts']
    if not isinstance(casts, list) or sorted(c.get('mbti') for c in casts if isinstance(c, dict)) != sorted(PENDING_MBTI):
        raise FormatError('R005', 'casts must cover the 13 pending types exactly once')
    import re
    for c in casts:
        if set(c) != {'mbti', 'relation', 'relationKo', 'firstMeeting', 'timeline', 'reason'}:
            raise FormatError('R006', f'cast shape mismatch for {c.get("mbti")}')
        if c['relation'] not in RELATION_KO or c['relationKo'] != RELATION_KO[c['relation']]:
            raise FormatError('R007', f'relation/relationKo invalid for {c["mbti"]}')
        fm = c['firstMeeting']
        if not isinstance(fm, dict) or set(fm) != {'tier', 'placeKo', 'monthMd'} or fm['tier'] != 'polite':
            raise FormatError('R008', f'firstMeeting invalid for {c["mbti"]} (tier must be polite before the meeting)')
        if not isinstance(fm['placeKo'], str) or not fm['placeKo'].strip() or not re.fullmatch(r'20[0-9]{2}-(0[1-9]|1[0-2])', fm['monthMd']):
            raise FormatError('R008', f'firstMeeting place/month invalid for {c["mbti"]}')
        tl = c['timeline']
        if not isinstance(tl, list) or not tl or tl[0].get('fromMonth') != '2024-03' or tl[0].get('baseTier') != 'polite':
            raise FormatError('R009', f'timeline must start 2024-03 polite for {c["mbti"]}')
        months = [t.get('fromMonth') for t in tl]
        if months != sorted(months) or len(set(months)) != len(months) or not all(
                isinstance(m, str) and re.fullmatch(r'20[0-9]{2}-(0[1-9]|1[0-2])', m) for m in months):
            raise FormatError('R009', f'timeline months must be unique, ordered YYYY-MM for {c["mbti"]}')
        for t in tl:
            if set(t) != {'fromMonth', 'baseTier', 'casualFrom', 'noteKo'} or t['baseTier'] not in TIERS:
                raise FormatError('R010', f'timeline entry invalid for {c["mbti"]}')
            if not isinstance(t['noteKo'], str) or not t['noteKo'].strip():
                raise FormatError('R010', f'timeline note empty for {c["mbti"]}')
        if not isinstance(c['reason'], str) or not c['reason'].strip() or len(c['reason']) > 300:
            raise FormatError('R011', f'reason must be 1-300 characters for {c["mbti"]}')
    return obj


def cmd_propose(ctx, canned=None, record_dir=None, timeout=None):
    """One model run over the 13 types; the validated reply is stored as a proposal file under the runs folder."""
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
        run_id, receipt = runner.run(prompt, h, 'relgen', execution, str(repo), ctx.runs_dir, canned=canned,
                                     record_dir=record_dir, timeout=timeout, meta={'kind': PROPOSAL_KIND})
    except AgentqError as e:
        print(f'RELGEN not_run {e.code}: {e.message}')
        return 1
    if not (receipt.get('exit_code') == 0 and receipt.get('status') == 'provider_completed'):
        print(f'RELGEN route_failed status={receipt.get("status")} run={run_id}')
        return 1
    raw = runner.agent_text(ctx.runs_dir, run_id, receipt.get('provider'))
    try:
        obj = validate_proposal(raw, h)
    except FormatError as e:
        print(f'RELGEN format_failed {e.code}: {e.message} run={run_id}')
        return 1
    out = pathlib.Path(ctx.runs_dir) / 'relgen' / f'{run_id}.proposal.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'runID': run_id, 'inputHash': h, 'outputSha256': sha256_text(raw),
                               'provider': receipt.get('provider'), 'model': receipt.get('model'),
                               'effort': receipt.get('effort'), 'reportedModelIDs': receipt.get('reported_model_ids'),
                               'proposedAt': utc_now(), 'casts': obj['casts']}, ensure_ascii=False, indent=1) + '\n',
                   encoding='utf-8')
    print(f'RELGEN_PROPOSED run={run_id} casts=13 file={out}')
    return 0


def _jl(path, row):
    return json.dumps(row, ensure_ascii=False, separators=(',', ':'))


def apply_proposal(ctx, run_id):
    """Write one reviewed proposal: relations.json (status generated, provenance) and the seed prototype casts."""
    repo = _repo(ctx)
    path = pathlib.Path(ctx.runs_dir) / 'relgen' / f'{run_id}.proposal.json'
    if not path.is_file():
        print(f'RELGEN_APPLY no proposal file for run {run_id}')
        return 1
    prop = json.loads(path.read_text(encoding='utf-8'))
    seed = repo / 'db' / 'seed'
    members = {}
    for l in (seed / 'member.jsonl').read_text(encoding='utf-8').splitlines():
        if l.strip():
            r = json.loads(l)
            members[r['member_id']] = r
    names = {json.loads(l)['member_id']: json.loads(l)['text']
             for l in (seed / 'member_name.jsonl').read_text(encoding='utf-8').splitlines()
             if l.strip() and json.loads(l)['kind'] == 'full' and json.loads(l)['locale'] == 'ko'}
    by_mbti = {r['canonical_mbti']: r['member_id'] for r in members.values() if r.get('canonical_mbti')}
    rel_path = repo / 'db' / 'voice' / 'relations.json'
    rel = json.loads(rel_path.read_text(encoding='utf-8'))
    known = {c['castID'] for c in rel['casts']}
    prov = {'generatedBy': PROMPT_ID, 'runID': run_id, 'inputHash': prop['inputHash'],
            'outputSha256': prop['outputSha256'], 'provider': prop['provider'], 'model': prop['model'],
            'effort': prop['effort'], 'reportedModelIDs': prop['reportedModelIDs'], 'proposedAt': prop['proposedAt']}
    new_rel, new_cast, new_assign, new_asset, new_speaker = [], [], [], [], []
    for n, c in enumerate(sorted(prop['casts'], key=lambda c: PENDING_MBTI.index(c['mbti'])), start=1):
        mid = by_mbti[c['mbti']]
        cast_id = 'cast.' + mid[1:]
        if cast_id in known:
            print(f'RELGEN_APPLY {cast_id} already in relations.json; stop')
            return 1
        speaker = 'm' + mid[1:]
        new_rel.append({'castID': cast_id, 'speakerID': speaker, 'nameKo': names[mid], 'mbti': c['mbti'],
                        'relation': c['relation'], 'relationKo': c['relationKo'], 'status': 'generated',
                        'relationDecisions': ['F132'], 'provenance': prov, 'reasonKo': c['reason'],
                        'firstMeeting': {'event': None, 'tier': 'polite', 'placeKo': c['firstMeeting']['placeKo'],
                                         'monthMd': c['firstMeeting']['monthMd'], 'status': 'generated'},
                        'timeline': [{'fromMonth': t['fromMonth'], 'baseTier': t['baseTier'],
                                      'casualFrom': t['casualFrom'], 'decisions': ['F132'], 'noteKo': t['noteKo']}
                                     for t in c['timeline']]})
        new_cast.append({'cast_id': cast_id, 'role_mbti': c['mbti'], 'relation': c['relation'], 'speaker_id': speaker,
                         'actor_id': None, 'assignment_kind': None, 'assignment_status': 'pilot_provisional',
                         'display_order': 100 + int(mid[1:])})
        new_assign.append({'cast_id': cast_id, 'seq': 0, 'member_id': mid, 'status': 'approved',
                           'reason': 'generated prototype heroine (Founder 2026-11-28 「13명 지금 3명처럼 만들어오세요」)',
                           'decided_on': '2026-11-28'})
        new_asset.append({'cast_id': cast_id, 'use': 'base', 'affection_stage': -1, 'emotion_id': '',
                          'asset_id': f'asset.member.{mid}.portrait'})
        new_speaker.append({'speaker_id': speaker, 'name': names[mid], 'actor_id': None,
                            'sort_order': 100 + int(mid[1:]), 'name_color': members[mid].get('name_color')})
    rel['casts'].extend(new_rel)
    rel['openQuestions'] = [q for q in rel.get('openQuestions', []) if not q.startswith('pendingCasts')]
    rel.pop('pendingCasts', None)
    rel_path.write_text(json.dumps(rel, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    # Seed rows (cast, assignment, asset, speaker) are not written here: each actor needs a layout (actor_layout)
    # with its expression assets first. The generated casts live in relations.json until then.
    print(f'RELGEN_APPLIED run={run_id} casts={len(new_rel)} relations.json (seed rows not written)')
    return 0


def seed_casts(ctx, only=None, reason=None):
    """Write the seed rows for the generated casts in relations.json (Founder 2026-11-28, 「16명 전부 처리」):
    cast, cast_member_assignment, cast_asset, speaker, actor_layout, and the derived portrait revisions (game root,
    rights private_only: drafting use under AGENTS.md 2026-10-10). Only casts without a seed row are written (a cast
    that has rows is left alone), so the same writer registers one new heroine later (`db.tools.register heroine`);
    `only` limits the casts; `reason` replaces the assignment reason text. Stops with exit 1 when there is nothing to write."""
    repo = _repo(ctx)
    seed = repo / 'db' / 'seed'
    rel = json.loads((repo / 'db' / 'voice' / 'relations.json').read_text(encoding='utf-8'))
    existing = {json.loads(l)['cast_id'] for l in (seed / 'cast.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()}
    gen = [c for c in rel['casts'] if c.get('status') == 'generated' and c['castID'] not in existing
           and (only is None or c['castID'] in only)]
    if not gen:
        print('SEED_CASTS rows already present; stop')
        return 1
    layout_index = [json.loads(l)['optional_json'].get('_manifestIndex', 0)
                    for l in (seed / 'actor_layout.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    manifest_base = max(layout_index, default=-1) + 1   # the next free actors.json position
    deriv = json.loads((repo / 'docs/design/actor-portraits/derivation.json').read_text(encoding='utf-8'))
    dmap = {p['member']: p for p in deriv['portraits']}
    members = {}
    for l in (seed / 'member.jsonl').read_text(encoding='utf-8').splitlines():
        if l.strip():
            r = json.loads(l); members[r['member_id']] = r
    layout_keys = ['actorID', 'speakerID', 'gameCastID', 'canonicalMemberID', 'canvas', 'displaySize', 'anchor', 'status',
                   'motionMode', 'frames', 'patches']
    rows = {'cast.jsonl': [], 'cast_member_assignment.jsonl': [], 'cast_asset.jsonl': [], 'speaker.jsonl': [],
            'actor_layout.jsonl': [], 'asset_revision.jsonl': [], 'initial_profile_affection.jsonl': []}
    upd = {}
    for n, c in enumerate(sorted(gen, key=lambda c: c['castID']), start=0):
        mid = 'M' + c['castID'].split('.')[1].zfill(2)
        spk = 'm' + mid[1:]
        actor = 'actor.' + spk
        asset = f'asset.member.{mid}.portrait'
        if mid not in dmap or mid not in members:
            print(f'SEED_CASTS {c["castID"]}: member {mid} or its portrait derivation '
                  f'(docs/design/actor-portraits/derivation.json) is missing; stop')
            return 1
        d = dmap[mid]
        rows['cast.jsonl'].append({'cast_id': c['castID'], 'role_mbti': c['mbti'], 'relation': c['relation'],
                                   'speaker_id': spk, 'actor_id': actor, 'assignment_kind': None,
                                   'assignment_status': 'pilot_provisional', 'display_order': 100 + int(mid[1:])})
        rows['cast_member_assignment.jsonl'].append({'cast_id': c['castID'], 'seq': 0, 'member_id': mid,
                                                     'status': 'approved',
                                                     'reason': reason or 'generated prototype heroine (Founder 2026-11-28, 16명 전부 처리)',
                                                     'decided_on': '2026-11-28'})
        rows['cast_asset.jsonl'].append({'cast_id': c['castID'], 'use': 'base', 'affection_stage': -1, 'emotion_id': '',
                                         'asset_id': asset})
        # A speaker follows her member's name color and keeps none of her own (a second copy gave two identical colors,
        # PR #61 fixed the 13 rows; tests/phase8/test_name_colors.py). The export and the site read the member color.
        rows['speaker.jsonl'].append({'speaker_id': spk, 'name': c['nameKo'], 'actor_id': actor,
                                      'sort_order': 100 + int(mid[1:]), 'name_color': None})
        rows['actor_layout.jsonl'].append({
            'actor_id': actor, 'cast_id': c['castID'], 'legacy_cast_id': c['castID'], 'member_id': mid, 'speaker_id': spk,
            'base_asset_id': asset, 'base_revision': 2, 'canvas_json': [816, 1088], 'display_size_json': [540, 720],
            'anchor_json': [0.5, 1.0], 'patches_json': {}, 'animation_json': None,
            'geometry_notes': 'generated prototype: member portrait (derived WebP, white backdrop kept) as the only neutral frame; expressions deferred (F70)',
            'frame_order_json': ['neutral'], 'frame_assets_json': {'frames': {'neutral': asset}, 'patches': {}},
            'key_order_json': ['actorID', 'speakerID', 'gameCastID', 'canonicalMemberID', 'canvas', 'displaySize', 'anchor',
                               'status', 'motionMode', 'frames', 'patches'],
            'optional_json': {'status': 'generated portrait (member art), static', 'motionMode': 'portrait',
                              '_manifestIndex': manifest_base + n, '_manifestKey': actor, '_manifestPath': f'data/{spk}_actor.json'}})
        rows['asset_revision.jsonl'].append({
            'asset_id': asset, 'revision': 2, 'path': f'images/portraits/{mid}-portrait.webp', 'path_root': 'game',
            'sha256': d['derivedSha256'], 'bytes': d['derivedBytes'], 'width': 816, 'height': 1088,
            'source_kind': 'generated', 'source_ref': d['sourcePath'],
            'creator': 'Loom member art (highlight identity/final), derived by cwebp (docs/design/actor-portraits/derivation.json)',
            'license_terms': 'AGENTS.md 2026-10-10 exception: existing member images for drafting this game; not cleared for release',
            'rights_status': 'private_only', 'derived_from': None,
            'replaced_reason': 'game copy: 816x1088 WebP derived from the highlight source (sha256 in derivation.json)',
            'created_at': '2026-11-28',
            'generator_json': {'derivedFromRevision': 1, 'sourceSha256': d['sourceSha256'], 'transform': d['transform']}})
        upd[asset] = 2
        for qp in ('qa.initial.0', 'qa.initial.30', 'qa.initial.40'):
            # Development-only QA value 0, as cast.04 and cast.08 (initial_profile.jsonl: not an approved MBTI lookup).
            rows['initial_profile_affection.jsonl'].append({'profile_id': qp, 'cast_id': c['castID'], 'affection': 0})
    for name, add in rows.items():
        with (seed / name).open('a', encoding='utf-8') as f:
            for r in add:
                f.write(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n')
    # asset.jsonl: current_revision 1 -> 2 for the 13 portraits (only those lines change)
    path = seed / 'asset.jsonl'
    lines = path.read_text(encoding='utf-8').splitlines(keepends=True)
    out = []
    for l in lines:
        s = l.strip()
        if s:
            r = json.loads(s)
            if r.get('asset_id') in upd:
                r['current_revision'] = upd[r['asset_id']]
                l = json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n'
        out.append(l)
    path.write_text(''.join(out), encoding='utf-8')
    print(f'SEED_CASTS_WRITTEN casts={len(gen)} actors={len(gen)} portrait_revisions={len(gen)}')
    return 0
