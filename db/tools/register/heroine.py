"""Register a heroine: relation-source row (stub) and the seed rows through the canonical writer.

The cast-level rows (cast, member assignment, cast asset, speaker, actor layout, portrait revision, initial affection)
are written by `agentq relgen`'s seed writer (`relgen.seed_casts`), the same code that wrote the 13 generated casts, so
a registered heroine and a generated one are byte-identical in shape. This command adds what that writer reads (the
relation-source row) and the checks around it. The member itself (name, portrait art) is an external input: it must
already be in the seed with its portrait derivation.
"""
import json

from . import ids
from .core import RegisterError

RELATIONS = 'db/voice/relations.json'
RELATION_KO = {'peer': '동기', 'senior': '선배', 'ta': '조교'}
DERIVATION = 'docs/design/actor-portraits/derivation.json'
MONTH = __import__('re').compile(r'^20[0-9]{2}-(0[1-9]|1[0-2])$')


def prerequisites(reg, scratch, member):
    """What the heroine's member must already have (external inputs this command does not invent)."""
    missing = []
    if member not in reg.members:
        missing.append(f'member {member} in db/seed/member.jsonl')
    if member not in reg.member_names:
        missing.append(f'Korean full name of {member} in db/seed/member_name.jsonl')
    asset = f'asset.member.{member}.portrait'
    if asset not in {r['asset_id'] for r in scratch.jsonl('asset')}:
        missing.append(f'portrait asset {asset} in db/seed/asset.jsonl')
    if member not in {p['member'] for p in scratch.read_json(DERIVATION)['portraits']}:
        missing.append(f'portrait derivation of {member} in {DERIVATION}')
    return missing


def register(scratch, args, report):
    reg = ids.Registry(scratch.root)
    free_members = sorted(m for m in reg.members if f'cast.{m[1:]}' not in reg.all_cast_ids())
    member = args.member or (free_members[0] if free_members else None)
    if member is None:
        raise RegisterError('every seed member already has a cast; add the new member (member, member_name, portrait '
                            'asset and derivation) first, then register the heroine with --member')
    if not ids.MEMBER.match(member):
        raise RegisterError(f'--member must look like M17: {member}')
    cast_id = 'cast.' + member[1:]
    if args.cast and args.cast != cast_id:
        raise RegisterError(f'the cast number follows the member number: {member} is {cast_id}, not {args.cast}')
    ids.require_free(reg.heroine_collisions(cast_id, member))
    missing = prerequisites(reg, scratch, member)
    if missing:
        raise RegisterError('missing prerequisites (external inputs, not created here):\n  ' + '\n  '.join(missing))
    mbti = args.type or reg.members[member]['canonical_mbti']
    if not mbti or len(mbti) != 4:
        raise RegisterError(f'--type must be an MBTI type: {mbti}')
    if not scratch.path(f'db/voice/profiles/type.{mbti}.voice.json').is_file():
        raise RegisterError(f'no voice profile for type {mbti} (db/voice/profiles/type.{mbti}.voice.json)')
    if not MONTH.match(args.month or ''):
        raise RegisterError('--month must be the proposed first-meeting month YYYY-MM')
    name = args.name or reg.member_names[member]
    number = member[1:]
    rel = scratch.read_json(RELATIONS)
    rel['casts'].append({
        'castID': cast_id, 'speakerID': 'm' + number, 'nameKo': name, 'mbti': mbti, 'relation': args.relation,
        'relationKo': RELATION_KO[args.relation], 'status': 'generated', 'relationDecisions': [],
        'provenance': {'generatedBy': 'db.tools.register heroine', 'basis': args.basis},
        'reasonKo': '등록 도구가 만든 자리표시다. 관계, 첫 만남, 말투 시간표는 관계 원본 검토에서 채운다.',
        'firstMeeting': {'event': None, 'tier': 'polite', 'placeKo': args.place, 'monthMd': args.month, 'status': 'generated'},
        'timeline': [{'fromMonth': '2024-03', 'baseTier': 'polite', 'casualFrom': '미정: 관계 원본 검토에서 정한다',
                      'decisions': [], 'noteKo': '자리표시. 첫 만남 전까지 해요체다.'}]})
    scratch.write_json(RELATIONS, rel, 1)
    code, out, err = scratch.run([
        '-c', 'import sys; from types import SimpleNamespace; from db.tools.agentq import relgen; '
              'sys.exit(relgen.seed_casts(SimpleNamespace(repo_root="."), only={sys.argv[1]}, reason=sys.argv[2]))',
        cast_id, f'registered heroine ({args.basis})'])
    if code != 0:
        raise RegisterError(f'relgen seed writer failed for {cast_id}: {(out + err).strip()}')
    report.heroine = {'castID': cast_id, 'memberID': member, 'speakerID': 'm' + number, 'actorID': 'actor.m' + number,
                      'mbti': mbti, 'relation': args.relation}
    report.note(f'heroine {cast_id} {name} ({mbti}, {args.relation}) = {member}, speaker m{number}, actor actor.m{number}')
    report.todo(f'review the relation stub of {cast_id} in {RELATIONS} (relation, first-meeting place and month, speech timeline); '
                'it is a placeholder, not a decision')
    report.todo('initial affection of the new cast is the development value 0 in every QA profile, not an approved MBTI lookup')
    report.next_steps += [f'python3 -m db.tools.register event --heroine {cast_id} --template heroine_short --date YYYY-MM-DD']
