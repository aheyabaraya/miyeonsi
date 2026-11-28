"""Test helper: write a synthetic canned run (receipt.json + events.jsonl) for `agentq --canned`.

Synthetic runs are test fixtures, never model output: the receipt says `model_identity: synthetic_fixture` and the
line text is chosen by the test. They replay through the same ingest path as a recorded live run.
"""
import json, pathlib, uuid


def write_run(canned_dir, key, text, execution, run_id=None):
    run_id = run_id or 'synthetic-' + str(uuid.uuid5(uuid.NAMESPACE_URL, key))
    dest = pathlib.Path(canned_dir) / key
    dest.mkdir(parents=True, exist_ok=True)
    receipt = {'run_id': run_id, 'provider': execution['provider'], 'profile': execution['provider'],
               'model': execution['model'], 'requested_model': execution['model'], 'effort': execution['effort'],
               'reported_model_ids': [], 'exact_model_match': None, 'model_identity': 'synthetic_fixture',
               'execution_status': 'synthetic_fixture', 'status': 'provider_completed', 'exit_code': 0,
               'provider_completion': True, 'stop_reason': 'end_turn', 'native_session_id': None,
               'started_at': '2026-11-27T00:00:00Z', 'ended_at': '2026-11-27T00:00:01Z', 'elapsed_seconds': 1.0,
               'prompt_sha256': None}
    (dest / 'receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    (dest / 'events.jsonl').write_text(json.dumps({'type': 'text', 'data': text}, ensure_ascii=False) + '\n',
                                       encoding='utf-8')
    return run_id


def reaction_output(packet_doc, lines_by_option, tag_by_option=None, rationale='s1'):
    """Valid outputSchemaVersion 3 text for a packet v3 doc, lines_by_option {optionID: {tier: text}}."""
    bundle = packet_doc['bundle']
    pkt = bundle['packet']
    reactions = []
    for o in pkt['options']:
        reactions.append({
            'optionID': o['optionID'], 'reactionClass': 'neutral', 'affectionDelta': o.get('ruleDelta') or 0,
            'lines': lines_by_option[o['optionID']], 'otherHeroines': [],
            'emotionTag': (tag_by_option or {}).get(o['optionID'], o.get('ruleTag')),
            'rationale': [f'persona:{bundle["persona"]["id"]}#{rationale}'],
        })
    return json.dumps({'outputSchemaVersion': 3, 'packetHash': packet_doc['inputHash'], 'castID': pkt['castID'],
                       'beatID': pkt['beatID'], 'reactions': reactions}, ensure_ascii=False)
