"""Model-context pack (Founder 2026-11-28): one index of the rules the generators read, every source hash-pinned.

The pack holds pointers, not copies: each source stays where its owner keeps it, and the index records its path,
sha256 and size. `build` writes docs/design/model-context/index.json; `check` fails when a source changed without a
rebuild (so a generator never reads rules that differ from the pinned ones); `load` returns the text of selected
groups for a packet, after the same check; `block` wraps that for a packet (hash, pins and text).

Usage:
  python3 -m db.tools.modelctx build
  python3 -m db.tools.modelctx check
"""
import hashlib, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
INDEX = ROOT / 'docs' / 'design' / 'model-context' / 'index.json'
SCHEMA = 'miyeonsi.model_context.v1'

# (group, id, path relative to the repo root, note)
SOURCES = [
    ('planning', 'gdd.extracted', 'docs/sources/derived/임유진_창작게임_기획서_두근두근새내기.extracted.txt',
     '기획서 추출문. PAGE 마커로 쪽수를 찾는다(3쪽: 선배·동기·조교 16명).'),
    ('rules.decisions', 'master-plan', 'docs/plans/2026-11-25-event-system-master-plan.md',
     'F표. F33–F43(말투 전환), F42(루아), F72·F91(나츠 동기), F132(16명 미리 지정) 포함.'),
    ('rules.decisions', 'decision-index', 'docs/DECISIONS.md', '현재 결정 정본.'),
    ('rules.events', 'event-system', 'docs/design-book/parts/event-system.md', '사건 틀·비트·등장·이탈·짧은 결말.'),
    ('rules.events', 'scoring', 'docs/design-book/parts/scoring.md', '점수 규칙: 비트마다 ±5·0, 점수는 규칙 값.'),
    ('rules.events', 'no-lose-beats', 'docs/design-book/parts/no-lose-beats.md', '지는 비트 없애기, 열린 히로인 규칙.'),
    ('rules.voice', 'voice-readme', 'docs/design/voice/README.md', '말투 수준 규칙과 검사 기준.'),
    ('rules.voice', 'voice-global', 'db/voice/profiles/voice.global.json', '말투 전역 규칙(첫 만남 전 해요체 등).'),
    ('rules.relations', 'relations', 'db/voice/relations.json', '관계와 말투 시간표 원본(3명 확정, 13명 미정).'),
    ('rules.calendar', 'calendar-slot', 'db/seed/calendar_slot.jsonl', '달력 칸.'),
    ('rules.calendar', 'calendar-entry', 'db/seed/calendar_entry.jsonl', '달력 항목.'),
    ('rules.editing', 'editing-rules', 'docs/design/model-context/editing-rules.md',
     '고치는 규칙: 국소 수정, 행동 유지(같은 행동의 낱말만), 모든 판에 같은 수정, 초안 우선, 낱말 고르기, −5 서운함. '
     '편집자 읽기와 반응 생성이 같은 글을 읽는다. 낱말 고르기(E6)는 word-choice를 가리킨다.'),
    ('rules.wording', 'word-choice', 'docs/design/model-context/word-choice.md',
     '낱말 고르기 하나의 규칙(2026-12-01 Founder): 사람들이 그 순간 실제로 부르는 명사, 흔한 외래어, 동사, 높임. '
     '생성 틀의 카드·본문 계획·선택지 카드·카드 검토·대사·검토가 모두 이 글을 읽는다.'),
    ('personas', 'mbti-readme', 'docs/research/mbti/types/README.md', '유형 문서 틀과 근거 표시.'),
] + [('personas', f'mbti.{t}', f'docs/research/mbti/types/{t}.md', '유형 문서(성격·말버릇 근거).')
     for t in ('ENFJ', 'ENFP', 'ENTJ', 'ENTP', 'ESFJ', 'ESFP', 'ESTJ', 'ESTP',
               'INFJ', 'INFP', 'INTJ', 'INTP', 'ISFJ', 'ISFP', 'ISTJ', 'ISTP')]


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    entries = []
    for group, sid, rel, note in SOURCES:
        path = ROOT / rel
        if not path.is_file():
            raise SystemExit(f'MISSING_SOURCE {rel}')
        entries.append({'id': sid, 'group': group, 'path': rel, 'sha256': _sha(path),
                        'bytes': path.stat().st_size, 'note': note})
    pack = hashlib.sha256('\n'.join(f'{e["id"]} {e["path"]} {e["sha256"]}' for e in entries).encode()).hexdigest()
    doc = {'schema': SCHEMA, 'packHash': pack, 'sources': entries}
    INDEX.parent.mkdir(parents=True, exist_ok=True)
    INDEX.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'MODELCTX_BUILT {len(entries)} sources packHash={pack[:16]}')
    return doc


def check():
    """Problems list: a pinned source that changed, is missing, or is not in the index."""
    if not INDEX.is_file():
        return ['index.json is missing; run `python3 -m db.tools.modelctx build`']
    doc = json.loads(INDEX.read_text(encoding='utf-8'))
    problems = []
    if doc.get('schema') != SCHEMA:
        problems.append('schema mismatch')
    pinned = {e['id']: e for e in doc.get('sources', [])}
    for group, sid, rel, _note in SOURCES:
        e = pinned.get(sid)
        if e is None:
            problems.append(f'{sid}: not pinned; rebuild')
            continue
        path = ROOT / rel
        if not path.is_file():
            problems.append(f'{sid}: missing {rel}')
        elif _sha(path) != e['sha256']:
            problems.append(f'{sid}: changed since pinned; rebuild and review the change')
    return problems


def load(groups):
    """Text of every pinned source in the given groups, as {id: text}. Refuses to load a drifted pack."""
    problems = check()
    if problems:
        raise SystemExit('MODELCTX_DRIFT ' + '; '.join(problems))
    doc = json.loads(INDEX.read_text(encoding='utf-8'))
    return {e['id']: (ROOT / e['path']).read_text(encoding='utf-8') for e in doc['sources'] if e['group'] in groups}


def block(groups):
    """The packet block for a model run: {packHash, groups, pinned, rules}. `rules` is the text of the pinned sources
    of the given groups ({id: text}); `pinned` lists those sources with their sha256 (so the input hash of the run
    changes when a rule changes). Refuses a drifted pack, like `load`."""
    groups = set(groups)
    rules = load(groups)
    doc = json.loads(INDEX.read_text(encoding='utf-8'))
    return {'packHash': doc['packHash'], 'groups': sorted(groups),
            'pinned': [{'id': e['id'], 'sha256': e['sha256']} for e in doc['sources'] if e['group'] in groups],
            'rules': rules}


def rule(source_id):
    """One pinned source as a packet value: {id, sha256, text}. A prompt that carries one rule (the word-choice rule
    of the generation frame) puts this in what its input hash covers, so a changed rule makes a new call. Refuses a
    drifted pack, like `load`."""
    problems = check()
    if problems:
        raise SystemExit('MODELCTX_DRIFT ' + '; '.join(problems))
    doc = json.loads(INDEX.read_text(encoding='utf-8'))
    entry = next((e for e in doc['sources'] if e['id'] == source_id), None)
    if entry is None:
        raise SystemExit(f'MODELCTX_UNKNOWN {source_id}')
    return {'id': entry['id'], 'sha256': entry['sha256'], 'text': (ROOT / entry['path']).read_text(encoding='utf-8')}


WORD_CHOICE = 'word-choice'      # the source every generation-frame prompt that writes or checks Korean text carries


def main(argv):
    cmd = argv[1] if len(argv) > 1 else 'check'
    if cmd == 'build':
        build()
        return 0
    if cmd == 'check':
        problems = check()
        if problems:
            for p in problems:
                print('MODELCTX_PROBLEM', p)
            return 1
        print('MODELCTX_OK')
        return 0
    print('usage: modelctx.py build|check')
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
