"""Pre-merge check: one command, one PASS/FAIL table (Founder 2026-11-28).

  python3 -m db.tools.verify                 # every step, then the table; exit 1 when any step fails
  python3 -m db.tools.verify --only save     # steps whose name contains `save`
  python3 -m db.tools.verify --skip-tests    # the data and registry checks only (a few seconds)
  python3 -m db.tools.verify --json          # the same table as JSON

It runs the checks that failed one by one after the heroine registration (#59): the seed and save checks, the event
calculator rules, the relation, voice and model-context sources, the manuscript review gate (read-only), the event-table
consistency check, the collab chapter rule, and the runtime test modules that content and registry changes affect.
No Ren'Py is needed. Each step runs as its own process; the tests rewrite some evidence files, and those are restored
when the repository is a git checkout. A PR that touches seeds, registries or content attaches this table
(docs/process/DESIGN_REVIEW_PROCESS.md).
"""
import argparse
import json
import os
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
RUNTIME = 'renpy/phase3-year-runtime'
AGENT_DB = pathlib.Path('/Users/yuminseog/loom_hq/.work/miyeonsi-agent/agent.db')
# The line graph (db/tools/agentq/graph.py) needs LangGraph, which is installed for this interpreter only.
PYTHON_GRAPH = pathlib.Path('/opt/homebrew/bin/python3.14')
PASS, FAIL, SKIP, HOLD = 'PASS', 'FAIL', 'SKIP', 'HOLD'


def _last_line(*texts):
    for text in texts:
        lines = [l.strip() for l in (text or '').splitlines() if l.strip()]
        if lines:
            return lines[-1]
    return ''


def _plain(code, out, err):
    return (PASS if code == 0 else FAIL), _last_line(out, err)


def _test(code, out, err):
    tail = _last_line(err, out)
    return (PASS if code == 0 else FAIL), tail


def _budget(code, out, err):
    if code != 0:
        return FAIL, _last_line(err, out)
    data = json.loads(out)
    status = {f'R{i}': data[f'R{i}']['status'] for i in range(1, 14)}
    bad = [f'{k}={v}' for k, v in status.items() if v != 'PASS']
    return (FAIL, 'not PASS: ' + ', '.join(bad)) if bad else (PASS, 'R1-R13 all PASS')


def _heroines(code, out, err):
    if code != 0:
        return FAIL, _last_line(err, out)
    rows = json.loads(out)
    bad = [r['event'] for r in rows if not (r['R11'] is True and r['R12'] is True and r['R3'] == 'PASS')]
    return (FAIL, 'R11/R12/R3 not met: ' + ', '.join(bad)) if bad else (PASS, f'{len(rows)} heroine events: R11, R12, R3 PASS')


def _event_table(code, out, err):
    lines = [l for l in out.splitlines() if l.strip()]
    return (PASS if code == 0 else FAIL), (_last_line(out) if code == 0 else '; '.join(l[8:] for l in lines if l.startswith('PROBLEM'))[:160])


def _chapters(code, out, err):
    try:
        data = json.loads(out.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return FAIL, _last_line(err, out)
    if code != 0 or not data.get('ok'):
        return FAIL, '; '.join(data.get('problems', []))[:160] or _last_line(err, out)
    return PASS, f'{data["chapters"]} chapters pass the change-store rule (remote not checked)'


class Step:
    def __init__(self, name, argv, cwd='', parse=_plain, tests=False, python=None):
        self.name, self.argv, self.cwd, self.parse, self.tests = name, argv, cwd, parse, tests
        self.python = python      # an interpreter other than the one running this check


def steps():
    ev = ['-m', 'db.tools.eventsys']
    out = [
        Step('yeardb check', ['db/tools/yeardb.py', 'check']),
        Step('migrate --check', ['db/tools/migrate.py', '--check']),
        Step('yeardb export-paths (DB-10)', ['db/tools/yeardb.py', 'export-paths', '--check']),
        Step('save_compat check', ['scripts/save_compat.py', 'check'], RUNTIME),
        Step('eventsys budget R1-R13', ev + ['budget', '--json'], parse=_budget),
        Step('eventsys budget --heroines', ev + ['budget', '--heroines', '--json'], parse=_heroines),
        Step('eventsys ranges --check', ev + ['ranges', '--check']),
        Step('eventsys score-table --check', ev + ['score-table', '--check']),
        Step('voice relations --check', ['-m', 'db.tools.voice', 'relations', '--check']),
        Step('voice scene-report --check', ['-m', 'db.tools.voice', 'scene-report', '--check']),
        Step('modelctx check', ['-m', 'db.tools.modelctx', 'check']),
        Step('agentq persona check', ['db/tools/agentq.py', 'persona', 'check']),
        Step('review verify (read-only)', None),
        Step('event-table consistency', ev + ['event-table', '--check'], parse=_event_table),
        Step('collab chapters (offline)', ['-m', 'db.tools.collab', 'chapters', 'check'], parse=_chapters),
        Step('unit: event table', ['db/tests/test_event_table.py'], parse=_test, tests=True),
        Step('unit: line batch', ['db/tests/test_line_batch.py'], parse=_test, tests=True),
        Step('unit: line graph (python3.14)', ['db/tests/test_line_graph.py'], parse=_test, tests=True,
             python=PYTHON_GRAPH),
        Step('unit: generation frame game (PR 6)', ['db/tests/test_generation_frame_game.py'], parse=_test, tests=True),
        Step('unit: retire play mirror (PR 9)', ['db/tests/test_retire_play_mirror.py'], parse=_test, tests=True),
        Step('unit: emotion override (PR 10, F175)', ['db/tests/test_emotion_override.py'], parse=_test, tests=True),
        Step('unit: emotion review (PR 11, F175)', ['db/tests/test_emotion_review.py'], parse=_test, tests=True),
    ]
    for name, path in (('phase9 scene_fill_flow', 'tests/phase9/test_scene_fill_flow.py'),
                       ('phase9 event_flow', 'tests/phase9/test_event_flow.py'),
                       ('phase9 save_contract', 'tests/phase9/test_save_contract.py'),
                       ('phase9 format5', 'tests/phase9/test_format5.py'),
                       ('phase9 variant_lines', 'tests/phase9/test_variant_lines.py'),
                       ('phase7 all_event_modules', 'tests/phase7/test_all_event_modules.py'),
                       ('phase5 annual_module', 'tests/phase5/test_annual_module.py')):
        out.append(Step('runtime ' + name, [path], RUNTIME, _test, tests=True))
    return out


def _env(root):
    env = dict(os.environ, PYTHONPATH=str(root), PYTHONDONTWRITEBYTECODE='1')
    env.pop('MIYEONSI_SEED_AUTHORITY', None)
    return env


def _run(root, argv, cwd, python=None):
    started = time.monotonic()
    done = subprocess.run([str(python or sys.executable), *argv], cwd=root / cwd, env=_env(root), capture_output=True,
                          text=True)
    return done.returncode, done.stdout, done.stderr, time.monotonic() - started


def _review_verify(root):
    """`agentq review verify` against a copy of the shared review queue, so the check cannot write to it."""
    if not AGENT_DB.is_file():
        return None, 'SKIP', 'no review queue on this machine (' + str(AGENT_DB) + ')'
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='verify-queue-'))
    try:
        source = sqlite3.connect(f'file:{AGENT_DB}?mode=ro', uri=True)
        target = sqlite3.connect(str(tmp / 'agent.db'))
        source.backup(target)
        source.close()
        target.close()
        code, out, err, secs = _run(root, ['db/tools/agentq.py', '--agent-db', str(tmp / 'agent.db'), 'review', 'verify'], '')
        status, detail = _plain(code, out, err)
        return (code, secs), status, detail
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _porcelain(root):
    if not (root / '.git').exists():
        return None
    done = subprocess.run(['git', '-C', str(root), 'status', '--porcelain', '--untracked-files=all'],
                          capture_output=True, text=True)
    return set(done.stdout.splitlines()) if done.returncode == 0 else None


def _restore(root, before):
    """Undo what the test modules rewrote (evidence files): paths that were clean before the run."""
    after = _porcelain(root)
    if before is None or after is None:
        return []
    restored = []
    for line in sorted(after - before):
        flag, path = line[:2], line[3:]
        if flag == '??':
            (root / path).unlink(missing_ok=True)
        else:
            subprocess.run(['git', '-C', str(root), 'checkout', '--', path], capture_output=True)
        restored.append(path)
    return restored


def run(root=ROOT, only=None, skip_tests=False, hold=None, restore=True, progress=None):
    """Run the steps under `root`. `hold` maps a step name to the reason a failure is expected to wait for a human
    (reported as HOLD, not FAIL). Returns (rows, restored paths)."""
    root = pathlib.Path(root)
    hold = hold or {}
    rows, before = [], _porcelain(root) if restore else None
    for step in steps():
        if only and not any(part in step.name for part in only):
            continue
        if skip_tests and step.tests:
            continue
        if step.argv is None:
            ran, status, detail = _review_verify(root)
            code, secs = ran if ran else (None, 0.0)
        elif step.python is not None and not pathlib.Path(step.python).is_file():
            code, secs, status, detail = None, 0.0, SKIP, f'{step.python} is not on this machine'
        else:
            code, out, err, secs = _run(root, step.argv, step.cwd, step.python)
            try:
                status, detail = step.parse(code, out, err)
            except (ValueError, KeyError, TypeError) as exc:
                status, detail = FAIL, f'unreadable output: {exc}'
        if status == FAIL and step.name in hold:
            status, detail = HOLD, f'{hold[step.name]} [{detail}]'
        detail = detail.replace(str(root) + '/', '')[:120]
        row = {'step': step.name, 'status': status, 'exit': code, 'seconds': round(secs, 1), 'detail': detail}
        rows.append(row)
        if progress:
            progress(row)
    return rows, (_restore(root, before) if restore else [])


def table(rows):
    width = max(len(r['step']) for r in rows)
    lines = [f'{"#":>2}  {"step":<{width}}  {"status":<6}  {"exit":>4}  {"sec":>5}  detail']
    for n, r in enumerate(rows, 1):
        code = '-' if r['exit'] is None else r['exit']
        lines.append(f'{n:>2}  {r["step"]:<{width}}  {r["status"]:<6}  {code!s:>4}  {r["seconds"]:>5}  {r["detail"]}')
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--only', action='append', help='run steps whose name contains this text (repeatable)')
    ap.add_argument('--skip-tests', action='store_true', help='skip the unit and runtime test modules')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--no-restore', action='store_true', help='keep the files the test modules rewrite')
    ap.add_argument('--root', type=pathlib.Path, default=ROOT)
    args = ap.parse_args(argv)
    started = time.monotonic()
    rows, restored = run(args.root, args.only, args.skip_tests, restore=not args.no_restore,
                         progress=None if args.json else (lambda r: print(f'  {r["status"]:<5} {r["step"]} ({r["seconds"]}s)', flush=True)))
    failed = [r for r in rows if r['status'] in (FAIL, HOLD)]
    if args.json:
        print(json.dumps({'ok': not failed, 'rows': rows, 'restored': restored}, ensure_ascii=False, indent=1))
    else:
        print()
        print(table(rows))
        print(f'\n{sum(r["status"] == PASS for r in rows)} PASS, {sum(r["status"] == FAIL for r in rows)} FAIL, '
              f'{sum(r["status"] == HOLD for r in rows)} HOLD, {sum(r["status"] == SKIP for r in rows)} SKIP '
              f'in {time.monotonic() - started:.0f}s; restored {len(restored)} rewritten file(s)'
              + (': ' + ', '.join(restored) if restored else ''))
        print('RESULT: ' + ('FAIL' if failed else 'PASS'))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
