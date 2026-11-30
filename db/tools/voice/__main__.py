"""CLI: python3 -m db.tools.voice check|scene-report  (exit 0 = no fail, 1 = fail found, 2 = usage/profile error)."""
import argparse, json, sys
from . import check_line, check_variants, load_profile, VoiceProfileError
from . import scene_report, quick_report


def _check(args):
    try:
        prof = load_profile(args.profile)
    except VoiceProfileError as e:
        print(f'ERROR {e}', file=sys.stderr)
        return 2
    worst = 0
    out = open(args.out, 'w', encoding='utf-8') if args.out else sys.stdout
    with open(args.input, encoding='utf-8') as f:
        for n, raw in enumerate(f, 1):
            if not raw.strip():
                continue
            try:
                item = json.loads(raw)
            except json.JSONDecodeError as e:
                print(f'ERROR line {n}: {e}', file=sys.stderr)
                return 2
            if 'variants' in item:
                res = check_variants(item['variants'], prof, item.get('ctx') or {})
            else:
                res = check_line(item.get('text'), prof, item.get('ctx') or {})
            worst = max(worst, 1 if res['verdict'] == 'fail' else 0)
            out.write(json.dumps(res, ensure_ascii=False, sort_keys=True) + '\n')
    if args.out:
        out.close()
    return worst


def _scene(args):
    if args.check:
        fresh, fails = scene_report.check_written()
        if not fresh:
            print('STALE voice scene report (rerun scene-report)')
            return 1
        if fails:
            print(f'FAIL voice scene report: {fails} real voice failure(s) (content to-dos excluded)')
            return 1
        print('OK voice scene report up to date, 0 real voice failures')
        return 0
    path, data = scene_report.write()
    for key, s in data['summary'].items():
        print(f"{key}\tlines={s['lines']}\tpass={s['pass']}\twarn={s['warn']}\tfail={s['fail']}")
    for key, s in data['summary'].items():
        if s['contentTodo']:
            print(f"{key}\tcontentTodo={s['contentTodo']}")
    print(f'WROTE {path.relative_to(scene_report.ROOT)}')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python3 -m db.tools.voice')
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('check', help='check JSONL lines {"text"|"variants", "ctx"} against one profile')
    c.add_argument('--profile', required=True)
    c.add_argument('--input', required=True)
    c.add_argument('--out')
    s = sub.add_parser('scene-report', help='check the scene-fill draft lines in the seed and write the report JSON')
    s.add_argument('--check', action='store_true', help='only verify that the written report is current')
    q = sub.add_parser('quick-report', help='check the quick-ending draft lines in the seed')
    q.add_argument('--check', action='store_true')
    r = sub.add_parser('relations', help='show each cast relation and speech-level timeline (db/voice/relations.json)')
    r.add_argument('--check', action='store_true', help='fail when the seed, profiles or manuscript disagree')
    r.add_argument('--stages-csv', action='store_true',
                   help='rewrite the relation_ko column of the stages.csv ledger from the seed (EV37)')
    args = ap.parse_args(argv)
    if args.cmd == 'relations':
        from . import relations
        if args.stages_csv:
            print('WROTE ' + str(relations.write_stages_csv().relative_to(relations.ROOT)))
            return 0
        if args.check:
            problems = relations.check()
            for line in problems:
                print('RELATION_MISMATCH ' + line)
            print('OK relation source agrees with seed, profiles and manuscript' if not problems else
                  f'FAIL {len(problems)} relation mismatch(es)')
            return 1 if problems else 0
        for sp in relations.table():
            print(f"{sp['castID']}\t{sp['month']}\t{sp['relation']}({sp['relationKo']})\tbase={sp['baseTier']}\t"
                  f"firstMeeting={'before' if sp['beforeFirstMeeting'] else 'after'}\t{','.join(sp['decisions'])}")
        return 0
    if args.cmd == 'quick-report':
        if args.check:
            fresh, fails = quick_report.check_written()
            print(f'quick report fresh={fresh} realFailures={fails}')
            return 0 if fresh and fails == 0 else 1
        data = quick_report.write()
        print('WROTE quick report ' + json.dumps(data['summary'], sort_keys=True))
        return 0
    return _check(args) if args.cmd == 'check' else _scene(args)


if __name__ == '__main__':
    sys.exit(main())
