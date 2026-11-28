"""Run the canonical writers in the scratch copy until every derived file is current, then draft the save compat.

Each step is a pair: a check that exits 1 when its derived file is stale, and the writer that brings it current.
The writers are the repository's own (nothing here reimplements a generator); a step that is already current is
left alone, so a registration never rewrites a file it did not change.
"""
import json
import subprocess
import sys

from .core import RegisterError

# (name, check argv, write argv), in dependency order: the export reads the seed; the model-context pack pins
# relations.json and the calendar; the score table, ranges and report read templates and the seed.
STEPS = [
    ('yeardb export', ['db/tools/yeardb.py', 'check'], ['db/tools/yeardb.py', 'export']),
    ('model-context pack', ['-m', 'db.tools.modelctx', 'check'], ['-m', 'db.tools.modelctx', 'build']),
    ('score table', ['-m', 'db.tools.eventsys', 'score-table', '--check'], ['-m', 'db.tools.eventsys', 'score-table']),
    ('stage ranges', ['-m', 'db.tools.eventsys', 'ranges', '--check'], ['-m', 'db.tools.eventsys', 'ranges']),
    ('voice scene report', ['-m', 'db.tools.voice', 'scene-report', '--check'], ['-m', 'db.tools.voice', 'scene-report']),
    ('persona digests', ['db/tools/agentq.py', 'persona', 'check'], ['db/tools/agentq.py', 'persona', 'build']),
]
SAVE_COMPAT = 'scripts/save_compat.py'
RUNTIME = 'renpy/phase3-year-runtime'


def regenerate(scratch, report):
    """Bring every derived file current. Returns the names of the steps that had to write."""
    wrote = []
    for name, check, write in STEPS:
        if scratch.run(check)[0] == 0:
            continue
        code, out, err = scratch.run(write)
        if code != 0:
            raise RegisterError(f'{name}: the writer failed:\n{(out + err).strip()[-800:]}')
        again = scratch.run(check)
        if again[0] != 0:
            raise RegisterError(f'{name}: still stale after its writer ran:\n{(again[1] + again[2]).strip()[-800:]}')
        wrote.append(name)
    report.note('regenerated: ' + (', '.join(wrote) if wrote else 'nothing (every derived file was already current)'))
    return wrote


def structures(root):
    """{route: structure fingerprint} of the game catalogs under `root` (a subprocess of its own save_compat)."""
    done = subprocess.run([sys.executable, SAVE_COMPAT, 'describe'], cwd=root / RUNTIME, capture_output=True, text=True)
    if done.returncode != 0:
        raise RegisterError('save_compat describe failed: ' + (done.stdout + done.stderr).strip()[-600:])
    return json.loads(done.stdout)


def draft_compat(scratch, report, basis, before=None):
    """Draft the save-compat inventory (and the approval line for added casts) for every route whose structure changed.

    `before` is {route: fingerprint} of the structure before the change (default: the repository the scratch copy was
    taken from). Returns True when a step carrying the approval marker was drafted (a human must replace it)."""
    before = before or structures(scratch.source)
    argv = [SAVE_COMPAT, 'draft', '--basis', basis]
    for route, fingerprint in before.items():
        argv += ['--from', f'{route}={fingerprint}']
    code, out, err = scratch.run(argv, cwd=RUNTIME)
    if code != 0:
        raise RegisterError('save-compat draft refused:\n' + (out + err).strip()[-1200:])
    result = json.loads(out.strip().splitlines()[-1])
    changed = {route: row for route, row in result.items() if row.get('structure') == 'changed'}
    if not changed:
        report.note('save structure unchanged: no inventory and no approval line needed')
        return False
    needs = any(row['draftedStep'] for row in changed.values())
    for route, row in changed.items():
        report.note(f'save compat {route}: inventory {row["to"][:12]} written, added {row["added"]}'
                    + ('; migration step drafted' if row['draftedStep'] else '; additive, no step needed'))
    if needs:
        report.todo('save compatibility: replace NEEDS-APPROVAL-REFERENCE in renpy/phase3-year-runtime/game/data/'
                    'save_migrations.json with the human approval reference (the check fails until then)')
    return needs
