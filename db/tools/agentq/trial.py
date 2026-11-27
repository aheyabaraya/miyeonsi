"""Multi-model generation trial and reviewer comparison (review gate PR, Founder 2026-11-27).

`agentq.py trial --out-dir DIR [--canned DIR] [--record DIR]` runs, for every generation route, the same three
packets (5월 b3 새얀, 5월 b1 루아, 3월 b4 나츠) through the normal pipeline (packet -> model -> format checks F0xx ->
voice check -> rule check -> queue) into its own queue DIR/<route>/agent.db, then every reviewer route over that
queue (`gate review`), and writes two reports: the generation trial and the reviewer comparison. With --canned the
whole trial replays offline from the recordings (receipts keep elapsed time and, for Claude, the cost).
Nothing is approved or promoted: trial queues are throwaway and never the shared agent.db.
"""
import dataclasses, json, pathlib, statistics
from collections import Counter, defaultdict
from .hashing import AgentqError
from . import driver, gate, runner, store

PACKETS = (('p3.common.m05', 'cast.01', 'p3.common.m05.b3'),
           ('p3.common.m05', 'cast.04', 'p3.common.m05.b1'),
           ('p3.common.m03', 'cast.08', 'p3.common.m03.b4'))
ROUTES = ('grok:grok-4.6:xhigh', 'grok:grok-4.7:xhigh', 'claude:claude-opus-5-5:xhigh',
          'claude:claude-sonnet-5-5:xhigh', 'claude:claude-haiku-5-5:xhigh')
REVIEWERS = ('claude:claude-opus-5-5:xhigh', 'grok:grok-4.6:xhigh')
NAME = {'cast.01': '새얀', 'cast.04': '루아', 'cast.08': '나츠'}


def slug(route):
    return route.split(':')[1]


def cmd_trial(ctx, out_dir, canned=None, record=None, report_dir=None, routes=ROUTES, reviewers=REVIEWERS,
              timeout=None, extra=None):
    out_dir = pathlib.Path(out_dir)
    queues = {}
    for route in routes:
        qctx = dataclasses.replace(ctx, agent_db=out_dir / slug(route) / 'agent.db', execution=runner.parse_route(route))
        for event, cast, beat in PACKETS:
            driver.cmd_generate(qctx, event, [cast], [beat], 0, canned, record, timeout, refresh=False)
        queues[route] = qctx.agent_db
    for label, path in (extra or {}).items():
        queues[label] = pathlib.Path(path)
    for path in queues.values():
        for reviewer in reviewers:
            rctx = dataclasses.replace(ctx, agent_db=path, execution=runner.parse_route(reviewer))
            gate.cmd_review(rctx, canned=canned, record_dir=record, timeout=timeout)
    data = collect(queues, ctx.runs_dir, reviewers)
    report_dir = pathlib.Path(report_dir or pathlib.Path(ctx.repo_root) / 'docs/design/voice/reports')
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / 'generation-trial.json').write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n',
                                                      encoding='utf-8')
    (report_dir / 'generation-trial.md').write_text(render_generation(data), encoding='utf-8')
    (report_dir / 'reviewer-comparison.md').write_text(render_reviewers(data), encoding='utf-8')
    print(f'TRIAL_REPORT {report_dir / "generation-trial.md"} {report_dir / "reviewer-comparison.md"}')
    return 0


def _receipt(runs_dir, run_id):
    path = pathlib.Path(runs_dir) / run_id / 'receipt.json'
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}


def collect(queues, runs_dir, reviewers):
    gen, reviews = [], []
    for label, path in queues.items():
        conn = store.open_agent_db(path)
        try:
            gate.ensure_tables(conn)
            for run in conn.execute('SELECT * FROM agent_run ORDER BY ingested_at, run_id'):
                rec = _receipt(runs_dir, run['run_id'])
                pkt = json.loads(run['packet_json'])
                errors = json.loads(run['format_errors_json'])
                cands = []
                for c in conn.execute('SELECT * FROM candidate WHERE run_id=? ORDER BY candidate_id', (run['run_id'],)):
                    revs = {}
                    for r in conn.execute('SELECT * FROM gate_review WHERE candidate_id=? ORDER BY review_id',
                                          (c['candidate_id'],)):
                        key = f'{r["provider"]}:{r["model"]}:{r["effort"]}'
                        revs[key] = {'verdict': r['verdict'], 'auto': r['auto_status'], 'score': r['score'],
                                     'note': r['note'], 'flags': json.loads(r['flags_json']), 'runID': r['run_id']}
                    cands.append({'candidateID': c['candidate_id'], 'optionID': c['option_id'],
                                  'lines': json.loads(c['lines_json']), 'voice': c['voice_status'],
                                  'score': c['score_status'], 'tag': c['tag_status'], 'ruleDelta': c['rule_delta'],
                                  'emotionTag': c['emotion_tag'], 'reviews': revs})
                gen.append({'queue': label, 'runID': run['run_id'], 'event': pkt['eventID'], 'beat': pkt['beatID'],
                            'cast': pkt['castID'], 'speechTiers': pkt.get('speechTiers'),
                            'provider': run['provider'], 'model': run['model'], 'effort': run['effort'],
                            'reported': rec.get('reported_model_ids'), 'elapsed': rec.get('elapsed_seconds'),
                            'costUSD': _usd(rec.get('cost_usd')), 'inputHash': run['input_hash'],
                            'outputSha256': run['raw_output_sha256'], 'format': run['format_status'],
                            'formatErrors': errors, 'candidates': cands})
            seen = set()
            for r in conn.execute('SELECT * FROM gate_review ORDER BY review_id'):
                if r['run_id'] in seen:
                    continue
                seen.add(r['run_id'])
                rec = _receipt(runs_dir, r['run_id'])
                n = conn.execute('SELECT count(*) FROM gate_review WHERE run_id=?', (r['run_id'],)).fetchone()[0]
                reviews.append({'queue': label, 'runID': r['run_id'], 'reviewer': f'{r["provider"]}:{r["model"]}:{r["effort"]}',
                                'host': r['host'], 'reported': r['reported_model'], 'inputHash': r['input_hash'],
                                'outputSha256': r['output_sha256'], 'candidates': n,
                                'elapsed': rec.get('elapsed_seconds'), 'costUSD': _usd(rec.get('cost_usd'))})
        finally:
            conn.close()
    order = {p[2] + p[1]: i for i, p in enumerate(PACKETS)}
    labels = list(queues)
    gen.sort(key=lambda g: (labels.index(g['queue']), order.get(g['beat'] + g['cast'], 99), g['runID']))
    reviews.sort(key=lambda r: (labels.index(r['queue']), r['reviewer'] != list(reviewers)[0], r['inputHash']))
    return {'schema': 'miyeonsi.generation_trial.v1', 'packets': [list(p) for p in PACKETS],
            'reviewers': list(reviewers), 'generation': gen, 'reviewRuns': reviews}


def _usd(v):
    return None if v is None else round(float(v), 4)


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.mean(xs), 2) if xs else None


def _fmt(v, suffix=''):
    return '-' if v is None else f'{v}{suffix}'


def _cell(t):
    return str(t).replace('|', '\\|').replace('\n', ' ')


def route_rows(data):
    by = defaultdict(list)
    for g in data['generation']:
        by[g['queue']].append(g)
    rows = []
    for queue, runs in by.items():
        if not runs or runs[0]['provider'] not in ('grok', 'claude') or queue == 'prod':
            continue
        cands = [c for g in runs for c in g['candidates']]
        row = {'route': queue, 'runs': len(runs), 'formatOK': sum(g['format'] == 'ok' for g in runs),
               'candidates': len(cands), 'voicePass': sum(c['voice'] == 'pass' for c in cands),
               'voiceWarn': sum(c['voice'] == 'warn' for c in cands), 'voiceFail': sum(c['voice'] == 'fail' for c in cands),
               'ruleMatch': sum(c['score'] == 'match' for c in cands), 'tagOK': sum(c['tag'] == 'ok' for c in cands),
               'elapsed': round(sum(g['elapsed'] or 0 for g in runs), 1),
               'cost': round(sum(g['costUSD'] or 0 for g in runs), 4) if any(g['costUSD'] for g in runs) else None,
               'formatErrors': [f'{g["cast"]} {g["beat"].split(".")[-1]}: {e["code"]} {e["message"]}'
                                for g in runs for e in g['formatErrors']]}
        for rv in data['reviewers']:
            got = [c['reviews'][rv] for c in cands if rv in c['reviews']]
            row[rv] = {'reviewed': len(got), 'modelPass': sum(r['verdict'] == 'pass' for r in got),
                       'autoPass': sum(r['auto'] == 'pass' for r in got), 'meanScore': _mean([r['score'] for r in got])}
        rows.append(row)
    return rows


def render_generation(data):
    rv = data['reviewers']
    out = ['# 다중 모델 대사 생성 시험', '',
           '자동 생성 보고. `python3 db/tools/agentq.py trial --canned db/tests/fixtures/agentq_canned_trial ...`로 녹음만으로 '
           '다시 만든다. 시험 후보는 승인하지 않았고 시드·원고에 들어가지 않았다. 등록부 기본 binding은 그대로 `grok-4.6`·`xhigh`.', '',
           '## 같은 입력', '',
           '| 사건 | 비트 | 히로인 | 말투 수준 (첫째 = 관계 원본의 기본 판) |', '|---|---|---|---|']
    tiers = {}
    for g in data['generation']:
        if g['queue'] != 'prod':
            tiers[(g['event'], g['beat'], g['cast'])] = g['speechTiers']
    for event, cast, beat in data['packets']:
        out.append(f'| {event} | {beat.split(".")[-1]} | {NAME[cast]} `{cast}` | {", ".join(tiers.get((event, beat, cast)) or [])} |')
    out += ['', '같은 패킷 v3(장면 맥락·규칙 점수·관계 원본 블록), 프롬프트 `heroine_reaction.v5`, 같은 형식 검사 F001~F021, '
            '말투 검사기, 점수 규칙 검사. 모델만 다르다(입력 해시는 실행 binding을 포함해 경로마다 다름).', '',
            '## 경로별 결과', '',
            '| 생성 경로 | 형식 통과 (실행) | 후보 | 말투 pass·warn·fail | 규칙 점수 일치 | 감정 꼬리표 ok | ' +
            ' | '.join(f'검토 {r.split(":")[1]}: 모델 통과 · 자동 통과 · 평균 점수' for r in rv) +
            ' | 걸린 시간 합 | 비용 (보이는 것) |',
            '|---|---:|---:|---|---:|---:|' + '---|' * len(rv) + '---:|---:|']
    for row in route_rows(data):
        cells = [f'`{row["route"]}`', f'{row["formatOK"]}/{row["runs"]}', str(row['candidates']),
                 f'{row["voicePass"]}·{row["voiceWarn"]}·{row["voiceFail"]}',
                 f'{row["ruleMatch"]}/{row["candidates"]}', f'{row["tagOK"]}/{row["candidates"]}']
        for r in rv:
            s = row[r]
            cells.append(f'{s["modelPass"]}/{s["reviewed"]} · {s["autoPass"]}/{s["reviewed"]} · {_fmt(s["meanScore"])}')
        cells += [f'{row["elapsed"]}초', f'${row["cost"]}' if row['cost'] is not None else '보이지 않음 (Grok 영수증에 없음)']
        out.append('| ' + ' | '.join(cells) + ' |')
    out += ['', '- 자동 통과 = 검토 모델 통과 + 말투 검사기 fail 아님 + 감정 꼬리표 ok(관문 규칙). 점수 규칙 불일치는 승인을 막지 않는다'
            '(점수는 규칙이 정하고 대사는 점수를 쓰지 않는다).', '- 형식 실패 실행은 후보가 없다(관문으로 가지 않음).', '']
    errs = [(row['route'], e) for row in route_rows(data) for e in row['formatErrors']]
    out += ['## 형식 실패', '']
    out += ['없음.'] if not errs else [f'- `{r}` {_cell(e)}' for r, e in errs]
    out += ['', '## 대사 견본', '']
    for event, cast, beat in data['packets']:
        out += [f'### {beat.split(".")[-2][-3:]} {beat.split(".")[-1]} · {NAME[cast]}', '',
                '| 경로 | 선택지 | 규칙 | 대사 (기본 판 먼저) | 말투 | ' + ' | '.join(f'{r.split(":")[1]} 판정' for r in rv) + ' |',
                '|---|---|---:|---|---|' + '---|' * len(rv)]
        for g in data['generation']:
            if (g['event'], g['beat'], g['cast']) != (event, beat, cast) or g['queue'] == 'prod':
                continue
            if g['format'] != 'ok':
                out.append(f'| `{g["queue"]}` | - | - | 형식 실패 {", ".join(e["code"] for e in g["formatErrors"])} | - | ' +
                           ' | '.join('-' for _ in rv) + ' |')
                continue
            for c in g['candidates']:
                order = g['speechTiers'] or list(c['lines'])
                text = ' / '.join(c['lines'][t] for t in order if t in c['lines'])
                verdicts = []
                for r in rv:
                    x = c['reviews'].get(r)
                    verdicts.append('-' if x is None else f'{x["verdict"]} {x["score"]}' +
                                    (' (' + ', '.join(f['axis'] + ':' + f['fit'] for f in x['flags']) + ')' if x['flags'] else ''))
                out.append(f'| `{g["queue"]}` | {c["optionID"].split(".")[-1]} | {c["ruleDelta"]:+d}'
                           f'{" " + c["emotionTag"] if c["emotionTag"] else ""} | {_cell(text)} | {c["voice"]} | ' +
                           ' | '.join(verdicts) + ' |')
        out.append('')
    out += ['## 실행 영수증', '', '| 경로 | 비트·히로인 | 실행 ID | 보고된 모델 | 걸린 시간 | 비용 | 입력 해시 | 출력 sha256 | 형식 |',
            '|---|---|---|---|---:|---:|---|---|---|']
    for g in data['generation']:
        if g['queue'] == 'prod':
            continue
        out.append(f'| `{g["queue"]}` | {g["beat"].split(".")[-1]} {NAME.get(g["cast"], g["cast"])} | `{g["runID"]}` | '
                   f'{",".join(g["reported"] or []) or "-"} | {_fmt(g["elapsed"], "초")} | '
                   f'{"$" + str(g["costUSD"]) if g["costUSD"] is not None else "-"} | `{g["inputHash"][:16]}` | '
                   f'`{(g["outputSha256"] or "")[:16]}` | {g["format"]} |')
    return '\n'.join(out) + '\n'


def render_reviewers(data):
    rv = data['reviewers']
    a, b = rv[0], rv[1] if len(rv) > 1 else rv[0]
    pairs = []
    for g in data['generation']:
        for c in g['candidates']:
            if a in c['reviews'] and b in c['reviews']:
                pairs.append((g, c, c['reviews'][a], c['reviews'][b]))
    agree = sum(x['verdict'] == y['verdict'] for _g, _c, x, y in pairs)
    score_gap = _mean([abs(x['score'] - y['score']) for _g, _c, x, y in pairs])
    runs = defaultdict(list)
    for r in data['reviewRuns']:
        runs[r['reviewer']].append(r)
    out = ['# 원고 검토 관문: 검토 모델 비교', '',
           '자동 생성 보고(`agentq.py trial`). 같은 검토 패킷(사건의 장면·분위기·흐름, 지금 원고 줄, 말투 프로필 + 후보마다 '
           '규칙 점수·감정·관계 원본 블록·닿는 단계·말투 검사 결과)과 같은 프롬프트 `manuscript_gate.v1`, 같은 출력 검사(L002~L011)로 '
           '두 검토 경로를 돌렸다. 사람 검토가 아니다.', '',
           '## 경로', '', '| 검토 경로 | host | 실행 수 | 후보 수 | 실행당 평균 시간 | 비용 합 |', '|---|---|---:|---:|---:|---:|']
    for r in rv:
        rs = runs.get(r, [])
        cost = [x['costUSD'] for x in rs if x['costUSD'] is not None]
        out.append(f'| `{r}` | {rs[0]["host"] if rs else "-"} | {len(rs)} | {sum(x["candidates"] for x in rs)} | '
                   f'{_fmt(_mean([x["elapsed"] for x in rs]), "초")} | {"$" + str(round(sum(cost), 4)) if cost else "보이지 않음"} |')
    out += ['', '형식 검사(L002~L011)를 통과한 실행만 저장된다. 실패한 실행은 `gate review`가 exit 1과 사유를 적고 후보는 검토 없음으로 남는다.', '',
            '## 판정 일치', '',
            f'두 경로가 모두 본 후보 {len(pairs)}개: 통과/실패 판정 일치 {agree}/{len(pairs)}, 점수 차 평균 {_fmt(score_gap)}.', '',
            '| 지표 | ' + ' | '.join(f'`{r}`' for r in rv) + ' |', '|---|' + '---:|' * len(rv)]
    allc = [c for g in data['generation'] for c in g['candidates']]
    for label, fn in (('모델 통과', lambda x: x['verdict'] == 'pass'), ('자동 통과(말투·꼬리표 포함)', lambda x: x['auto'] == 'pass')):
        out.append(f'| {label} | ' + ' | '.join(
            f'{sum(fn(c["reviews"][r]) for c in allc if r in c["reviews"])}/{sum(r in c["reviews"] for c in allc)}' for r in rv) + ' |')
    out.append('| 평균 점수 (1~5) | ' + ' | '.join(_fmt(_mean([c['reviews'][r]['score'] for c in allc if r in c['reviews']])) for r in rv) + ' |')
    flags = {r: Counter(f['axis'] + ':' + f['fit'] for c in allc if r in c['reviews'] for f in c['reviews'][r]['flags']) for r in rv}
    out.append('| 표시 (축:정도) | ' + ' | '.join(', '.join(f'{k} {v}' for k, v in sorted(flags[r].items())) or '-' for r in rv) + ' |')
    out += ['', '## 판정이 갈린 후보', '', '| 큐 | 후보 | 선택지 | 규칙 | 대사 | ' + ' | '.join(f'`{r.split(":")[1]}`' for r in rv) + ' |',
            '|---|---|---|---:|---|' + '---|' * len(rv)]
    split = [(g, c, x, y) for g, c, x, y in pairs if x['verdict'] != y['verdict'] or abs(x['score'] - y['score']) >= 2]
    for g, c, x, y in split:
        text = ' / '.join(c['lines'].values())
        out.append(f'| `{g["queue"]}` | {c["candidateID"]} | {c["optionID"].split(".", 3)[-1]} | {c["ruleDelta"]:+d} | {_cell(text)} | '
                   f'{x["verdict"]} {x["score"]}: {_cell(x["note"])} | {y["verdict"]} {y["score"]}: {_cell(y["note"])} |')
    if not split:
        out.append('| - | - | - | - | 없음 | - | - |')
    out += ['', '## 검토 실행 영수증', '', '| 큐 | 검토 경로 | 실행 ID | 보고된 모델 | 후보 | 시간 | 비용 | 입력 해시 | 출력 sha256 |',
            '|---|---|---|---|---:|---:|---:|---|---|']
    for r in data['reviewRuns']:
        out.append(f'| `{r["queue"]}` | `{r["reviewer"]}` | `{r["runID"]}` | {r["reported"] or "-"} | {r["candidates"]} | '
                   f'{_fmt(r["elapsed"], "초")} | {"$" + str(r["costUSD"]) if r["costUSD"] is not None else "-"} | '
                   f'`{r["inputHash"][:16]}` | `{r["outputSha256"][:16]}` |')
    return '\n'.join(out) + '\n'
