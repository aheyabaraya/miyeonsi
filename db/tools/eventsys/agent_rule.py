"""Production `rule_delta` for the agent queue (INGEST_SPEC section 6), from the single score rule.

agentq calls rule_delta(option_id, cast_id, beat_id, state) -> (delta | None, trap_id | None). This adapter
does not implement scoring: it reads the cells of `score_table.cell`, which calls `rules.score` with the
score-focus plan (`rules.plan`, `scoreFocus`, `shown`) exactly as the score table and seed-scenes do.

Covered: the seed options of the four prototype common events (`p3.common.mNN.bK.choice.X`, written by
`seed-scenes`). Anything else returns (None, None) (`no_rule`), as before this adapter existed.
State: the packet state snapshot is empty (`stateKinds=[]`). A memory-recall option's value depends on the
run's memories, so it returns (None, None) rather than guessing a state (INGEST_SPEC section 6).
"""
import re
from functools import lru_cache
from . import rules, score_table
from .model import cast_data, events

OPTION_RE = re.compile(r'^p3\.common\.(m\d\d)\.(b\d+)\.choice\.([a-z])$')


@lru_cache(None)
def cells():
    """{(seed beat ID, option key, castID): {'delta', 'trap', 'tag'}} for the prototype common events."""
    out = {}
    for event in events():
        prefix = 'm' + event['eventID'].split('.')[1].split('-')[1]
        casts = cast_data(event)
        for beat in event['beats']:
            seed_beat = f'p3.common.{prefix}.{beat["beatID"].split(".")[1]}'
            slots = beat['slots']
            for option in beat['options']:
                for slot in (score_table.SLOTS if slots == ['@focus'] else slots):
                    cid = casts['slots'][slot]
                    amount, result = score_table.cell(beat, option, slot, casts['mbti'][cid])
                    out[(seed_beat, option['key'], cid)] = {
                        'delta': amount if type(amount) is int else None,
                        'trap': result.get('trap') if type(amount) is int else None,
                        'tag': result.get('tag') if type(amount) is int else None,
                    }
    return out


def rule_cell(option_id, cast_id, beat_id):
    """The rule cell for a seed option, or None when the adapter does not cover it."""
    m = OPTION_RE.match(option_id or '')
    if not m or beat_id != f'p3.common.{m.group(1)}.{m.group(2)}':
        return None
    return cells().get((beat_id, m.group(3), cast_id))


def rule_delta(option_id, cast_id, beat_id, state):
    if state:
        # No state producer exists yet (stateKinds is always empty); never guess one.
        return None, None
    found = rule_cell(option_id, cast_id, beat_id)
    if found is None or found['delta'] is None:
        return None, None
    return found['delta'], found['trap']


def rule_tag(option_id, cast_id, beat_id):
    """The emotion tag the rule shows with this score, or None. A type-table tag the score focus made
    incompatible (for example `moved` after a closed beat gives 0) is dropped, as rules.score does for the
    active emotion. Display-only tags (anger, flustered) are not queue emotion tags (F20 V19)."""
    import json
    found = rule_cell(option_id, cast_id, beat_id)
    if not found or found['delta'] is None or not found['tag']:
        return None
    emotion = rules.data()[1].get(found['tag'])
    if emotion is None or found['delta'] not in json.loads(emotion['allowed_deltas'] or '[]'):
        return None
    return found['tag']
