"""Scene-script context for the heroine reaction (EXPERIMENT behind a flag, 2026-11-30; template heroine_reaction.v9).

Why: every generated line and every editor proposal read stiff next to the manuscript's own lines, with the input
(prompt text, persona, voice, model) byte-identical to the v5 round. So the method is what is tested: the model is given
the beat as a SCRIPT in play order and asked, in Korean, for this heroine's next line, instead of a JSON packet and a
list of rules. What stays: one heroine x beat per call, the scene packet v3 (the stored packet, the reply format, the
format and voice checks, the candidate rows), the persona and voice profile as background (F14), the rule score as the
tone direction, the instruction sentences of v5 (translated, not extended). What changes is only the context text:

  - the packet is rendered as: earlier scenes, this scene (place, time, weather, mood, situation), who is present and
    what each is doing, then the beat in order (narration and lines, the choice question) and, per option, a branch:
    the player's line or action, the lines the manuscript already has for that option in play order, this heroine's turn;
  - the option's `pole` (J/P/E/I) is not shown; nothing else of the packet is added or removed from the facts;
  - a heroine with an authored response line for an option is not asked for that option (`skip_authored`).

Order used (the runtime's real order): after a choice the compiled chain plays the manuscript's `response` lines in
`seq` order (a narrator stage direction first, then the speakers, annual-bundle `option.next`); a new line is written
into the first unused `seq` (`seedwrite`), so it comes after the authored lines, while a replacement keeps the seq of the
line it replaces. So the heroine's turn is last when she has no authored line, and at her own line's seq when she has
one (only with `skip_authored` off); the lines after her turn are not shown (they have not been said yet).

Nothing here runs unless asked: `packet.prepare_packet(script=True)` / `beatgen.prepare(script=True)` / this module's
command line. The default generation path is untouched.
"""
import argparse, json, pathlib, sys, time
from concurrent.futures import ThreadPoolExecutor
from .hashing import AgentqError

CONTEXT_ID = 'script.v1'
TIME_KO = {'morning': '아침', 'noon': '한낮', 'afternoon': '오후', 'evening': '저녁', 'sunset': '해 질 녘', 'night': '밤'}
SEASON_KO = {'spring': '봄', 'summer': '여름', 'autumn': '가을', 'winter': '겨울'}
WEATHER_KO = {'clear': '맑음', 'cloudy': '흐림', 'windy': '바람', 'rain': '비', 'after_rain': '비 갠 뒤', 'snow': '눈'}


def josa(word, pair):
    """The Korean particle that follows `word`: pair '은/는', '이/가', '을/를'."""
    first, second = pair.split('/')
    last = word.rstrip()[-1:] if word else ''
    if '가' <= last <= '힣' and (ord(last) - 0xAC00) % 28 != 0:
        return first
    return second


def _delta(d):
    return '0' if d == 0 else f'{d:+d}'.replace('-', '−')


def speaker_names(conn):
    return {r['speaker_id']: r['name'] for r in conn.execute('SELECT speaker_id, name FROM speaker')}


def _label(speaker_id, names):
    if speaker_id == 'narrator':
        return '지문'
    if speaker_id == 'player':
        return '플레이어'
    return names.get(speaker_id) or speaker_id


def own_turn_index(conn, packet, option_id, cast_speaker):
    """How many of the option's other-speaker lines are played before this heroine's own authored line (None: she has
    none, so her turn comes after all of them)."""
    rows = [r['speaker_id'] for r in conn.execute(
        "SELECT speaker_id FROM event_line WHERE event_id=? AND section='response' AND option_id=? ORDER BY seq",
        (packet['eventID'], option_id))]
    if cast_speaker not in rows:
        return None
    return rows.index(cast_speaker)      # her own rows are not in the packet list, and no other row precedes her first


def build_script(conn, packet):
    """The script of one scene packet v3. Returns {'text', 'name', 'branches': [{optionID, ruleDelta, ruleTag, player,
    before: [(label, text)], turn: 'end' | 'at own line'}]}."""
    sc = packet['sceneContext']
    names = speaker_names(conn)
    cast_row = conn.execute('SELECT speaker_id FROM "cast" WHERE cast_id=?', (packet['castID'],)).fetchone()
    cast_speaker = cast_row['speaker_id']
    me = names.get(cast_speaker) or packet['castID']
    loc = sc['location']
    lines = []
    add = lines.append
    add('## 대본')
    add('')
    add(f'사건: {sc.get("eventTitle", "")} · 이 비트: {packet["beatID"]} · 이 히로인: {me} (castID {packet["castID"]})')
    add('')
    add('### 앞선 장면')
    for s in sc.get('earlierInEvent') or []:
        add(f'- ({s["sceneID"]}) {s["situationKo"]}')
    if not sc.get('earlierInEvent'):
        add('- 없음(이 사건의 첫 장면들이다)')
    add('')
    add('### 이번 장면')
    add(f'장소: {loc["nameKo"]}' + (f' · {loc["spot"]}' if loc.get('spot') else ''))
    add(f'때: {sc["date"]}({sc["weekday"]}) {sc["clock"]} · {SEASON_KO.get(sc["season"], sc["season"])} · '
        f'{TIME_KO.get(sc["timeOfDay"], sc["timeOfDay"])} · {WEATHER_KO.get(sc["weather"], sc["weather"])}')
    add(f'분위기: {sc["moodKo"]}')
    add(f'상황: {sc["situationKo"]}')
    for a in sc.get('adaptation') or []:
        add(f'설정: {a}')
    add('')
    add('### 등장(무대 지시)')
    for p in sc['present']:
        nm = p.get('name') or p['castID']
        add(f'- {nm}{josa(nm, "은/는")} {p["role"]}. (castID {p["castID"]})')
    add('')
    rel = sc['relation']
    add('### 관계와 말투')
    add(f'관계: {rel["relationKo"]}({rel["relation"]}) · 이번 달 기본 말투 단계(baseTier): {rel["baseTier"]} · '
        f'beforeFirstMeeting: {str(rel["beforeFirstMeeting"]).lower()} · 말투 단계(speechTiers): {", ".join(packet["speechTiers"])}')
    if rel.get('noteKo'):
        add(f'메모: {rel["noteKo"]}')
    add('')
    add('### 작성 규칙(sceneContext.writerRules)')
    for r in sc.get('writerRules') or []:
        add(f'- {r}')
    add('')
    add('### 장면 대본')
    for b in sc['beatBody']:
        add(f'{_label(b["speaker"], names)}: {b["text"]}')
    if sc.get('choicePrompt'):
        add(f'(선택 질문) {sc["choicePrompt"]}')
    branches = []
    for n, o in enumerate(packet['options'], 1):
        oid = o['optionID']
        tag = o.get('ruleTag') or '없음'
        add('')
        add(f'### 갈래 {n} — optionID {oid} · 기준 점수 {_delta(o["ruleDelta"])} · 꼬리표 {tag}')
        add(f'플레이어: {o["text"]}')
        others = list(sc['otherSpeakersByOption'].get(oid) or [])
        at = own_turn_index(conn, packet, oid, cast_speaker)
        shown = others if at is None else others[:at]
        for l in shown:
            add(f'{_label(l["speaker"], names)}: {l["text"]}')
        add(f'({me}의 차례)')
        branches.append({'optionID': oid, 'ruleDelta': o['ruleDelta'], 'ruleTag': o.get('ruleTag'), 'player': o['text'],
                         'before': [(_label(l['speaker'], names), l['text']) for l in shown],
                         'turn': 'end' if at is None else 'at own line'})
    return {'text': '\n'.join(lines), 'name': me, 'branches': branches}


def render_script(conn, packet):
    return build_script(conn, packet)['text']


# ------------------------------------------------------------------ command line (the experiment run)

def _ctx(args):
    from . import _build_parser, _ctx_from_args
    base = []
    # The model runs always go to the shared agent-runs folder (loom-agent writes there and the runner reads the receipt
    # from it); only the queue (agent.db) is the copy.
    if args.agent_db:
        base += ['--agent-db', args.agent_db]
    return _ctx_from_args(_build_parser().parse_args(base + ['gate', 'list']))


def plan(ctx, event_id, casts, beats, skip_authored):
    """Every (heroine, beat) call of the run with the options it asks for and the options it leaves out."""
    from . import beatgen
    jobs = []
    for cast_id in casts:
        for beat_id in beats:
            prep = beatgen.prepare(ctx, event_id, beat_id, cast_id, script=True, skip_authored=skip_authored)
            jobs.append({'castID': cast_id, 'beatID': beat_id, 'prep': prep})
    return jobs


def authored_skipped(packet):
    return list((packet.get('sceneContext') or {}).get('authoredSkipped') or [])


def run(args):
    from . import beatgen, driver, runner
    ctx = _ctx(args)
    if not args.no_refresh:
        driver.refresh_inputs(ctx)
    casts = [c for c in args.heroines.split(',') if c]
    beats = [b for b in args.beats.split(',') if b]
    skip = not args.no_skip_authored
    t0 = time.monotonic()
    jobs = plan(ctx, args.event, casts, beats, skip)
    out = {'event': args.event, 'skipAuthored': skip, 'drafts': 1, 'cells': [], 'skipped': [], 'calls': [], 'errors': []}
    live = []
    for j in jobs:
        prep = j['prep']
        packet = prep['packet']
        for oid in authored_skipped(packet):
            out['skipped'].append({'castID': j['castID'], 'beatID': j['beatID'], 'optionID': oid, 'why': 'authored'})
        if prep.get('empty'):
            continue
        if prep.get('cached'):
            out['errors'].append({'castID': j['castID'], 'beatID': j['beatID'], 'why': f'cached run {prep["runID"]}'})
            continue
        live.append(j)
        if args.dry_run:
            d = pathlib.Path(ctx.agent_db).resolve().parent / 'prompts'
            d.mkdir(parents=True, exist_ok=True)
            (d / f'{j["beatID"]}.{j["castID"]}.md').write_text(prep['promptText'], encoding='utf-8')
    if args.dry_run:
        print(f'DRY_RUN calls={len(live)} skipped={len(out["skipped"])}')
        return 0

    def one(j):
        prep = j['prep']
        label = f'{j["beatID"]}.{j["castID"]}.v9'
        try:
            run_id, receipt, pkt_path = beatgen.call(ctx, prep, label, timeout=args.timeout)
        except AgentqError as e:
            return j, None, None, f'{e.code}: {e.message}'
        return j, run_id, pkt_path, None

    mark = len(runner.CALLS)
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        results = list(pool.map(one, live))
    calls = runner.CALLS[mark:]
    for j, run_id, pkt_path, err in results:
        if err:
            out['errors'].append({'castID': j['castID'], 'beatID': j['beatID'], 'why': err})
            continue
        res = beatgen.ingest(ctx, run_id, pkt_path)
        cell = {'castID': j['castID'], 'beatID': j['beatID'], 'runID': run_id, 'ingest': res['status'],
                'error': res.get('error'), 'candidateIDs': res.get('candidateIDs')}
        out['cells'].append(cell)
    out['calls'] = [{k: c.get(k) for k in ('label', 'run_id', 'provider', 'model', 'effort', 'elapsed', 'status', 'usage',
                                           'cost_usd', 'input_hash')} for c in calls]
    out['wallSeconds'] = round(time.monotonic() - t0, 1)
    out['workers'] = args.workers
    if args.out:
        pathlib.Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('SCRIPTGEN_DONE ' + json.dumps({'calls': len(calls), 'cells': len(out['cells']), 'skipped': len(out['skipped']),
                                          'errors': len(out['errors']), 'wallSeconds': out['wallSeconds']}))
    return 1 if out['errors'] or any(c['ingest'] == 'format_failed' for c in out['cells']) else 0


def build_parser():
    p = argparse.ArgumentParser(prog='python3 -m db.tools.agentq.scriptgen',
                                description='Experiment: generate heroine reactions from a scene script (template v9).')
    sub = p.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('run')
    s.add_argument('--event', required=True, help='game event ID of the content db (p3.common.m07)')
    s.add_argument('--heroines', required=True, help='comma-separated cast IDs')
    s.add_argument('--beats', required=True, help='comma-separated beat IDs')
    s.add_argument('--no-skip-authored', action='store_true',
                   help='also ask for the options the heroine already has an authored line for (comparison only)')
    s.add_argument('--agent-db', required=True, help='a COPY of agent.db: the run is recorded there')
    s.add_argument('--no-refresh', action='store_true',
                   help='do not rebuild content.db first (needed when several runs start at once)')
    s.add_argument('--workers', type=int, default=4)
    s.add_argument('--timeout', type=int, default=None)
    s.add_argument('--out', default=None, help='write the result JSON here')
    s.add_argument('--dry-run', action='store_true', help='build and write the prompts only: no model call')
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        sys.stdout.reconfigure(line_buffering=True)
        return run(args)
    except AgentqError as e:
        sys.stderr.write(f'ERROR {e.code}: {e.message}\n')
        return e.exit_code


if __name__ == '__main__':
    sys.exit(main())
