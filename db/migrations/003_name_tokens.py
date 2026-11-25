"""C2: replace literal full names with tokens (version 3 -> 4)."""
import copy, sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
from yeardb.names import current_member_id  # noqa: E402
from yeardb.tokens import tokenize_tables  # noqa: E402

FROM_VERSION = 3
TO_VERSION = 4


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    assignments = out.get('cast_member_assignment') or []
    member_names = out.get('member_name') or []
    pairs = []
    for c in out.get('cast') or []:
        cid = c['cast_id']
        mid = current_member_id(assignments, cid)
        if mid is None:
            continue
        for n in member_names:
            if n.get('member_id') == mid and n.get('kind') == 'full' and n.get('locale') == 'ko':
                pairs.append((n['text'], cid))
    review = tokenize_tables(out, pairs)
    ctx.emit_review('003_review.jsonl', review)
    return out
