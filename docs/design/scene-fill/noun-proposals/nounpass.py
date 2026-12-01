"""One-off noun proposal pass (2026-12-01): one Grok call per event over its stage directions, option texts and
manuscript body lines, judged by the word-choice rule. Proposals only; nothing is applied.

usage: python3 nounpass.py <worktree> <out_dir> [--dry]
"""
import concurrent.futures, hashlib, json, pathlib, sys

WT = pathlib.Path(sys.argv[1]).resolve()
OUT = pathlib.Path(sys.argv[2]).resolve()
DRY = '--dry' in sys.argv
sys.path.insert(0, str(WT))
from db.tools import modelctx  # noqa: E402
from db.tools.agentq import runner, store  # noqa: E402

EVENTS = {'ev.2024-07.summer': 'p3.common.m07', 'ev.2024-04.m16.meet': 'p3.m16.meet'}
EXECUTION = json.loads((WT / 'db/agent_registry.json').read_text())['execution']

PROMPT = """# Everyday-noun proposals for one event (noun_proposal.v1)

You check the Korean text of one event of a Korean campus visual novel against the word-choice rule below and propose
rewrites. You only propose; a person decides. Do not use tools. Do not read or write files.

The packet gives the event's scenes in order. Each scene has its stage directions (situationKo: the situation;
slotRoles: what each heroine slot is doing; moodKo: the mood), the option texts of its choice (what the player says or
does), and the manuscript lines already written (speaker, text; narrator = narration).

Stage directions describe what can be seen, but every later step (event card, option cards, heroine lines) copies
their nouns. So judge every text, directions included, by the rule: where a noun names a prop, a container or a sign
where people would name the thing itself, or a rare or formal word where people say an everyday word or a common
loanword, propose the smallest rewrite of that phrase. Keep a verb that is natural. Keep meaning, speaker, speech level
and everything that already reads naturally. Do not propose a change only because another wording is also fine.
Proper nouns and place names of the setting stay.

Return exactly one JSON object and nothing else:
{"kind":"noun_proposals","eventID":<packet eventID>,"packetHash":<inputHash below>,"proposals":[{"where":<scene ID and field: "<sceneID>.situationKo", "<sceneID>.slotRoles.@a", "<sceneID>.moodKo", "<optionID>" or "<sceneID>.lines[<index>]">,"source":"stage"|"option"|"manuscript","original":<the exact phrase as written>,"proposed":<its replacement>,"before":<the whole text as written>,"after":<the whole text with the replacement>,"rule":"W1"|"W2"|"W3","reason":<Korean, one sentence>}]}
proposals is [] when nothing breaks the rule. original must appear verbatim in before.

wordChoice={{wordChoice}}

packet={{packet}}
inputHash={{inputHash}}
"""


def packet(event_id, game_event):
    from db.tools.eventsys import event_table
    doc = next(e for e in event_table.load_scenes()['events'] if e['eventID'] == event_id)
    row = event_table.by_game(game_event)
    lines = json.loads((WT / row['linesFile']).read_text())
    by_scene = {s['sceneID']: s['lines'] for s in lines['scenes']}
    options = [json.loads(x) for x in (WT / 'db/seed/choice_option.jsonl').read_text().splitlines() if x.strip()]
    out = []
    for s in doc['scenes']:
        beat = s['sceneID'].split('.')[-1] if s['kind'] == 'beat' else None
        opts = [{'optionID': o['option_id'], 'text': o['text']} for o in options
                if beat and o['beat_id'] == f'{game_event}.{beat}'] if beat else []
        out.append({'sceneID': s['sceneID'], 'kind': s['kind'], 'place': (s.get('location') or {}).get('nameKo'),
                    'spot': (s.get('location') or {}).get('spot'), 'situationKo': s.get('situationKo'),
                    'slotRoles': s.get('slotRoles'), 'moodKo': s.get('moodKo'), 'options': opts,
                    'lines': [{'index': i, 'speaker': l['speaker'], 'text': l['text']}
                              for i, l in enumerate(by_scene.get(s['sceneID'], []))]})
    return {'eventID': event_id, 'gameEventID': game_event, 'title': doc.get('title'), 'scenes': out}


def one(event_id, game_event):
    rule = modelctx.rule(modelctx.WORD_CHOICE)
    pk = packet(event_id, game_event)
    bundle = {'packet': pk, 'prompt': hashlib.sha256(PROMPT.encode()).hexdigest(), 'wordChoice': rule['sha256'],
              'execution': EXECUTION}
    h = hashlib.sha256(json.dumps(bundle, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    text = (PROMPT.replace('{{wordChoice}}', rule['text'])
            .replace('{{packet}}', json.dumps(pk, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
            .replace('{{inputHash}}', h))
    d = OUT / event_id
    d.mkdir(parents=True, exist_ok=True)
    (d / 'prompt.txt').write_text(text)
    (d / 'packet.json').write_text(json.dumps(pk, ensure_ascii=False, indent=1) + '\n')
    if DRY:
        return event_id, {'dry': True, 'chars': len(text), 'inputHash': h}
    run_id, receipt = runner.run(text, h, f'nounpass.{event_id}', EXECUTION, str(WT), store.DEFAULT_RUNS_DIR)
    raw = runner.agent_text(store.DEFAULT_RUNS_DIR, run_id, receipt.get('provider')) if receipt.get('provider') else ''
    (d / 'raw.txt').write_text(raw or '')
    meta = {'runID': run_id, 'inputHash': h, 'status': receipt.get('status'), 'exit': receipt.get('exit_code'),
            'model': receipt.get('model'), 'effort': receipt.get('effort'),
            'reported': receipt.get('reported_model_ids'), 'elapsed': receipt.get('elapsed_seconds'),
            'wordChoiceSha256': rule['sha256']}
    try:
        start = raw.find('{')
        obj, _ = json.JSONDecoder().raw_decode(raw[start:])
        texts = {}
        for s in pk['scenes']:
            texts[f"{s['sceneID']}.situationKo"] = s['situationKo']
            texts[f"{s['sceneID']}.moodKo"] = s['moodKo']
            for k, v in (s['slotRoles'] or {}).items():
                texts[f"{s['sceneID']}.slotRoles.{k}"] = v
            for o in s['options']:
                texts[o['optionID']] = o['text']
            for l in s['lines']:
                texts[f"{s['sceneID']}.lines[{l['index']}]"] = l['text']
        for p in obj.get('proposals', []):
            p['check'] = ('ok' if texts.get(p.get('where')) == p.get('before') and p.get('original', '') in (p.get('before') or '')
                          else 'where/before mismatch')
        meta['proposals'] = len(obj.get('proposals', []))
        (d / 'proposals.json').write_text(json.dumps({'meta': meta, **obj}, ensure_ascii=False, indent=1) + '\n')
    except Exception as e:  # noqa: BLE001
        meta['parseError'] = str(e)
    (d / 'meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1) + '\n')
    return event_id, meta


with concurrent.futures.ThreadPoolExecutor(2) as pool:
    for event_id, meta in pool.map(lambda kv: one(*kv), EVENTS.items()):
        print(event_id, json.dumps(meta, ensure_ascii=False))
