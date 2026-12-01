"""Card edits and decisions sent from the collab site (generation frame PR 7; design 13.1, 11).

Two change ops, sent as their own batch (never mixed with line, art or sound changes):
  - `card.set`  {scene, cardID, cardHash, path, value}: one model-filled card field (EDITABLE), by JSON pointer into
    the card the site showed. All sets of one card in a batch become ONE new revision row in the card queue
    (`card_candidate.revision_of` = the shown card), checked like any draft. A pending card it revises is superseded,
    so one current draft per card waits for a decision; an approved card stays approved until the revision is.
  - `card.decision` {scene, cardID, cardHash, decision: approve|reject, note?}: decides the shown card, or, when the
    same batch revised it, the revision (the person approves what they edited).

`cardHash` is the stale guard (like the review gate's gateKey): the card the site built from must still be the row's
content and still be pending (or approved, for an edit). The queue is written only with `accept` (`collab pull
--accept-cards`); approved cards then go to the seed through the card promote job (agentq cards.promote, the only
writer of event_card / option_card; it needs MIYEONSI_SEED_AUTHORITY=db-seed). Nothing here writes a lines file: card
strings never enter the manuscript (common.text_rows would make them editable lines).
"""
import contextlib
import copy
import importlib
import io
import re

OPS = ('card.set', 'card.decision')
DECISIONS = ('approve', 'reject')
MAX_TEXT = 1000
MAX_NOTE = 500
# Model-filled fields a person may change (design 5.1 / 5.2 「모델」 rows). Read-only copies (beats, hashes, carryIn
# values, relationByBeat, leadIn, the rule facts) and IDs are not editable. Option card heroines: `asks` and `why` only.
# The rule facts (ruleDelta, closedByFocus, reachableGiven and, option_card.v2 F173, emotion / reachableEmotions) are
# decided by the rules like the score; v1's model-written `feel` (replaced by emotion) is shown read-only, never edited.
EDITABLE = {
    'event_card': (r'/carryIn/summary', r'/purpose', r'/senses/\d+', r'/progression/\d+/(happens|handsOff)',
                   r'/heroines/\d+/(state|wants)', r'/speechPlan/\d+/gist'),
    'option_card': (r'/options/\d+/(playerAct|fit|fitReason)', r'/options/\d+/heroines/cast\.[0-9]{2}/(asks|why)'),
}
ENUMS = {'fit': ('ok', 'tangled', 'off_scene')}
OLD_FIELDS = ('feel',)                   # option_card.v1 only (F173 replaced it by the rules' emotion)
NULLABLE = ('fitReason', 'handsOff')     # an empty value clears them (null), as the contract allows


class CardOpError(Exception):
    def __init__(self, code, message):
        self.code, self.message = code, message
        super().__init__(message)


def card_kind_of(path):
    """'event_card' / 'option_card' for an editable pointer, else None."""
    for kind, patterns in EDITABLE.items():
        if any(re.fullmatch(p, path) for p in patterns):
            return kind
    return None


def read_only_reason(path):
    """Why a card.set path is refused: a rule fact (the rules decide it, like the score), v1's feel, or another field."""
    from db.tools.yeardb.cards import RULE_FACTS
    segments = path.split('/') if isinstance(path, str) else []
    if '/options/' in str(path) and any(seg in RULE_FACTS for seg in segments):
        return '규칙이 정하는 칸이라 읽기 전용입니다(점수처럼): ' + path
    if '/options/' in str(path) and any(seg in OLD_FIELDS for seg in segments):
        return '옛 판(option_card.v1)의 느낌 칸이라 읽기 전용입니다(지금은 규칙이 감정을 정함): ' + path
    return '고칠 수 없는 카드 칸입니다: ' + str(path)


def validate_op(op, where='op'):
    """Static shape of one card op (no queue read). Raises CardOpError('BAD_CHANGESET', ...)."""
    def bad(message):
        return CardOpError('BAD_CHANGESET', where + ' ' + op.get('op', '?') + ': ' + message)
    if type(op.get('cardID')) is not int or op['cardID'] <= 0:
        raise bad('cardID는 카드 번호(양의 정수)여야 합니다.')
    if not isinstance(op.get('cardHash'), str) or not re.fullmatch(r'sha256:[0-9a-f]{64}', op['cardHash']):
        raise bad('cardHash 형식이 다릅니다.')
    if op['op'] == 'card.set':
        path, value = op.get('path'), op.get('value')
        if not isinstance(path, str) or card_kind_of(path) is None:
            raise bad(read_only_reason(path))
        if not isinstance(value, str) or len(value) > MAX_TEXT:
            raise bad(f'value는 {MAX_TEXT}자 이하 글자여야 합니다.')
        field = path.rsplit('/', 1)[-1]
        if field in ENUMS and value not in ENUMS[field]:
            raise bad(field + ' 값은 ' + '·'.join(ENUMS[field]) + ' 중 하나입니다.')
        if not value.strip() and field not in NULLABLE:
            raise bad('빈 글로 바꿀 수 없습니다: ' + path)
    else:
        if op.get('decision') not in DECISIONS:
            raise bad('decision은 approve 또는 reject입니다.')
        if 'note' in op and (not isinstance(op['note'], str) or len(op['note']) > MAX_NOTE):
            raise bad(f'메모는 {MAX_NOTE}자 이하 글자입니다.')


def set_field(card, path, value):
    """Set one existing text field of a card copy by its JSON pointer (never adds a key or an array slot)."""
    parts = path[1:].split('/')
    node = card
    for part in parts[:-1]:
        if isinstance(node, list):
            node = node[int(part)] if part.isdigit() and int(part) < len(node) else None
        else:
            node = node.get(part) if isinstance(node, dict) else None
        if node is None:
            raise CardOpError('CARD_PATH', '카드에 없는 칸입니다: ' + path)
    last = parts[-1]
    if isinstance(node, list):
        index = int(last)
        if index >= len(node) or not isinstance(node[index], str):
            raise CardOpError('CARD_PATH', '카드에 없는 칸입니다: ' + path)
        node[index] = value
        return
    if not isinstance(node, dict) or last not in node or not (isinstance(node[last], str) or
                                                             (node[last] is None and last in NULLABLE)):
        raise CardOpError('CARD_PATH', '카드에 없는 칸입니다: ' + path)
    node[last] = None if last in NULLABLE and not value.strip() else value


def _ref(row):
    return f'{row["batch_id"]}:{row["id"]}'


def apply_rows(ctx, rows, accept=False, cards=None, check=None, promote=None):
    """Collab card rows -> card queue (revisions, decisions) -> card promote job. Returns [{'row', 'batch', 'ok',
    'applied', 'message'}] in row order and the promote outcome.

    Without `accept` nothing is written: every row is checked against the queue and listed (PENDING_CONFIRM). With it,
    each card's sets become one revision, then the decisions run, each card in its own transaction: a refused card
    leaves the others decided. `cards`: the agentq cards module (agentq_ctx gives it); `check(card, event_card)`:
    findings of a card (default: the repository check); `promote(conn, ids)`: the promote job for approved IDs."""
    from db.tools.collab.pull import agentq_ctx
    if cards is None:
        cards, ctx = agentq_ctx('cards', ctx)
    store = _sibling(cards, 'store')
    rows = sorted(rows, key=lambda r: r['id'])
    out, approved = [], []
    conn = store.open_agent_db(ctx.agent_db)
    try:
        if check is None:
            check = _repository_check(cards, ctx)
        sets, order = {}, []
        for row in rows:
            op = row['new_value'] or {}
            if op.get('op') == 'card.set':
                if op['cardID'] not in sets:
                    order.append(op['cardID'])
                sets.setdefault(op['cardID'], []).append(row)
        revised = {}      # shown card ID -> revision card ID (accept) or None (listing)
        failed = {}
        for card_id in order:
            batch_rows = sets[card_id]
            try:
                base = _shown(cards, conn, batch_rows[0]['new_value'], ('pending', 'approved'))
                card = copy.deepcopy(cards.card_of(base))
                kind = base['kind']
                paths = []
                for row in batch_rows:
                    op = row['new_value']
                    if op['cardHash'] != base['card_hash']:
                        raise CardOpError('CARD_STALE', f'card {card_id}: the sets of one card quote different hashes')
                    if card_kind_of(op['path']) != kind:
                        raise CardOpError('CARD_PATH', f'{op["path"]} is not a field of an {kind}')
                    set_field(card, op['path'], op['value'])
                    paths.append(op['path'])
                desc = f'card {card_id} {kind} {base["event_id"]} {base["beat_id"] or "-"}: ' + ', '.join(paths)
                if not accept:
                    revised[card_id] = None
                    out += [_result(r, True, False, 'PENDING_CONFIRM revise ' + desc) for r in batch_rows]
                    continue
                prov = dict(card.get('provenance') or {})
                prov['revisedBy'] = {'author': batch_rows[0]['author'], 'source': 'collab',
                                     'refs': [_ref(r) for r in batch_rows], 'paths': paths, 'from': card_id}
                card['provenance'] = prov
                event_card = None
                if kind == 'option_card':
                    event = cards.approved(conn, 'event_card', base['event_id'])
                    event_card = cards.card_of(event) if event is not None else None
                findings = check(card, event_card)
                with store.transaction(conn):
                    new_id = cards.insert_draft(conn, card, findings, batch_rows[0]['author'], revision_of=card_id)
                    conn.execute("UPDATE card_candidate SET review_status='superseded' WHERE card_id=? AND "
                                 "review_status='pending'", (card_id,))
                revised[card_id] = new_id
                status = cards.contract.status(findings)
                out += [_result(r, True, True, f'REVISED {desc} -> card {new_id} ({status})') for r in batch_rows]
            except Exception as exc:   # noqa: BLE001 - every refusal becomes a row result
                failed[card_id] = _message(exc)
                out += [_result(r, False, False, failed[card_id]) for r in batch_rows]
        for row in rows:
            op = row['new_value'] or {}
            if op.get('op') != 'card.decision':
                continue
            card_id = op['cardID']
            try:
                if card_id in failed:
                    raise CardOpError('CARD_REFUSED', f'card {card_id}: its edits were refused, so is the decision')
                if card_id in revised:
                    target = revised[card_id]
                    base = _shown(cards, conn, op, ('pending', 'approved', 'superseded'))
                else:
                    base = _shown(cards, conn, op, ('pending',))
                    target = card_id
                desc = (f'{op["decision"]} card {card_id}' + (f' (revision {target})' if target and target != card_id
                        else ' (its revision)' if target is None else '') + f' by {row["author"]}' +
                        (f' note={op.get("note")!r}' if op.get('note') else ''))
                if not accept:
                    out.append(_result(row, True, False, 'PENDING_CONFIRM ' + desc))
                    continue
                cards.decide(conn, target, op['decision'], row['author'], (op.get('note') or '')[:MAX_NOTE] or None)
                if op['decision'] == 'approve':
                    approved.append(target)
                out.append(_result(row, True, True, 'DECIDED ' + desc))
            except Exception as exc:   # noqa: BLE001
                out.append(_result(row, False, False, _message(exc)))
        promoted = None
        if accept and approved:
            promoted = (promote or _promote(cards, ctx))(conn, approved)
        return sorted(out, key=lambda o: o['row']), promoted
    finally:
        conn.close()


def _shown(cards, conn, op, statuses):
    """The queue row of the card the site showed, if it is still that content and in one of `statuses`."""
    try:
        row = cards.get(conn, op['cardID'])
    except Exception as exc:   # noqa: BLE001 - AgentqError K002 of the agentq package
        raise CardOpError('CARD_MISSING', _message(exc)) from None
    if row['card_hash'] != op['cardHash']:
        raise CardOpError('CARD_STALE', f'card {op["cardID"]} changed since the site build (stale)')
    if row['review_status'] not in statuses:
        raise CardOpError('CARD_STALE', f'card {op["cardID"]} is {row["review_status"]} now, not '
                                        + ' or '.join(statuses))
    return row


def _result(row, ok, applied, message):
    return {'row': row['id'], 'batch': row['batch_id'], 'ok': ok, 'applied': applied, 'message': message}


def _message(exc):
    code = getattr(exc, 'code', None) or 'CARD_ERROR'
    return f'{code}: {getattr(exc, "message", None) or exc}'


def _sibling(cards, name):
    """A module of the same agentq package the cards module came from (agentq.* or db.tools.agentq.*)."""
    return importlib.import_module(cards.__name__.rsplit('.', 1)[0] + '.' + name)


def _repository_check(cards, ctx):
    """The same checks a card draft gets in the queue: contract + repository facts (C001-C012)."""
    packet = _sibling(cards, 'packet')
    cache = {}

    def check(card, event_card):
        content = packet.open_content(ctx.content_db)
        try:
            event = card.get('gameEventID')
            if event not in cache:
                try:
                    cache[event] = cards.deterministic(event)
                except Exception:   # noqa: BLE001 - check_repository reports it as C012
                    cache[event] = None
            return cards.check_repository(card, event_card, ctx.repo_root, content, cache[event])
        finally:
            content.close()
    return check


def _promote(cards, ctx):
    """The card promote job (agentq cards.promote --write-seed) for the cards this batch approved. A refusal (for example
    R004: seed authority not switched) leaves the cards approved in the queue; `agentq.py card promote --write-seed`
    finishes it later."""
    def run(conn, ids):
        buffer = io.StringIO()
        try:
            with contextlib.redirect_stdout(buffer):
                code = cards.promote(conn, ctx, set(ids), write_seed=True)
        except Exception as exc:   # noqa: BLE001 - reported, the decisions stay
            return {'ok': False, 'message': _message(exc), 'log': buffer.getvalue().splitlines(),
                    'confirm': 'python3 db/tools/agentq.py card promote --write-seed 로 시드에 씁니다'
                               '(MIYEONSI_SEED_AUTHORITY=db-seed 필요).'}
        return {'ok': code == 0, 'log': buffer.getvalue().splitlines()}
    return run
