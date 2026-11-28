"""CLI: python3 -m db.tools.register heroine|event|compat|ids  (exit 0 ok, 1 refused or failed, 2 usage)."""
import argparse
import json
import pathlib
import subprocess
import sys
import tempfile

from . import event, heroine, ids, regen
from .core import DIFF_LINES, ROOT, RegisterError, Report, Scratch, group, write_changes


def _print_diff(changes, full):
    for change in changes:
        print(f'--- {change.kind}: {change.rel}')
        sys.stdout.writelines(change.diff(None if full else DIFF_LINES))


def _print_checklist(report, changes, rows, applied):
    print('\nCHECKLIST')
    for label, files in group(changes).items():
        print(f'  changed [{label}] {len(files)} file(s)')
    for text in report.notes:
        print('  done  ' + text)
    for text in report.warnings:
        print('  WARN  ' + text)
    for text in report.todos:
        print('  HUMAN ' + text)
    if rows:
        from db.tools import verify
        print('\nPRE-MERGE CHECKS (in the scratch copy, before anything was written)')
        print(verify.table(rows))
    print('\n' + ('WRITTEN: %d file(s) changed in the repository.' % len(changes) if applied else
                  'DRY RUN: nothing was written.' if changes else 'Nothing to change.'))
    for text in report.next_steps:
        print('  next  ' + text)


def _structures_at(ref):
    """{route: structure fingerprint} of the game catalogs as committed at a git ref."""
    with tempfile.TemporaryDirectory(prefix='register-ref-') as tmp:
        archive = subprocess.run(['git', '-C', str(ROOT), 'archive', ref, regen.RUNTIME], capture_output=True)
        if archive.returncode != 0:
            raise RegisterError(f'git archive {ref} failed: {archive.stderr.decode(errors="replace").strip()}')
        subprocess.run(['tar', '-x', '-C', tmp], input=archive.stdout, check=True)
        return regen.structures(pathlib.Path(tmp))


def transact(args, build):
    """Stage `build` in a scratch copy, regenerate, draft save compat, verify, then write (unless --dry-run)."""
    report = Report()
    with Scratch(parent=args.tmp) as scratch:
        build(scratch, args, report)
        regen.regenerate(scratch, report)
        pending = regen.draft_compat(scratch, report, args.basis, getattr(args, 'from_ref', None) and _structures_at(args.from_ref))
        changes = scratch.changes()
        rows = None
        if args.verify:
            from db.tools import verify
            hold = {'save_compat check': 'drafted approval line needs a human reference'} if pending else {}
            hold.update({name: 'accepted with --allow-fail: the failure does not depend on this change'
                         for name in args.allow_fail})
            rows, _ = verify.run(scratch.root, hold=hold, restore=False,
                                 progress=lambda r: print(f'  check {r["status"]:<5} {r["step"]}', flush=True))
            failed = [r for r in rows if r['status'] == 'FAIL']
            if failed and not args.force:
                _print_checklist(report, changes, rows, False)
                raise RegisterError('the pre-merge checks failed in the scratch copy; nothing was written '
                                    f'({", ".join(r["step"] for r in failed)})')
        if args.diff or args.dry_run:
            _print_diff(changes, args.full_diff)
        if not args.dry_run:
            write_changes(changes)
        _print_checklist(report, changes, rows, not args.dry_run and bool(changes))
    return 0


def build_parser():
    ap = argparse.ArgumentParser(prog='python3 -m db.tools.register', description=__doc__)
    sub = ap.add_subparsers(dest='command', required=True)

    def common(p):
        p.add_argument('--dry-run', action='store_true', help='stage, check and print the diff; write nothing')
        p.add_argument('--no-verify', dest='verify', action='store_false', help='skip the pre-merge checks in the scratch copy')
        p.add_argument('--force', action='store_true', help='write even when a pre-merge check failed (reported)')
        p.add_argument('--allow-fail', action='append', default=[], metavar='STEP',
                       help='accept one named step failing (shown as HOLD), e.g. a shared-queue check that another '
                            'session changed; every other failing step still stops the write')
        p.add_argument('--diff', action='store_true', help='print the diff also when writing')
        p.add_argument('--full-diff', action='store_true', help='print the whole diff of added files too')
        p.add_argument('--basis', default='drafted by db.tools.register', help='why: written into provenance and approval drafts')
        p.add_argument('--tmp', default=None, help='parent folder of the scratch copy (default: the system temp folder)')

    h = sub.add_parser('heroine', help='register a heroine (relation stub, seed rows through the relgen writer)')
    h.add_argument('--member', help='her member, e.g. M17 (default: the first member without a cast)')
    h.add_argument('--cast', help='her cast ID; the number follows the member number')
    h.add_argument('--type', help='her role MBTI (default: the member\'s canonical MBTI)')
    h.add_argument('--relation', required=True, choices=sorted(heroine.RELATION_KO), help='peer | senior | ta')
    h.add_argument('--place', required=True, help='proposed first-meeting place (Korean)')
    h.add_argument('--month', required=True, help='proposed first-meeting month YYYY-MM')
    h.add_argument('--name', help='Korean name (default: the member name in the seed)')
    common(h)
    e = sub.add_parser('event', help='register a heroine first-meeting event skeleton (event table, template, lines stub)')
    e.add_argument('--heroine', required=True, help='her cast ID, e.g. cast.13')
    e.add_argument('--template', default='heroine_short', choices=('heroine_short',))
    e.add_argument('--date', required=True, help='event day YYYY-MM-DD (a new day goes after the development slice)')
    e.add_argument('--slug', default='meet', help='event name part (default: meet)')
    e.add_argument('--place', help='beat place (default: the first-meeting place of the relation source)')
    e.add_argument('--beats', help='decision beats as axes, e.g. J/P,T/F (default)')
    common(e)
    c = sub.add_parser('compat', help='draft the save-compat inventory and approval line after a hand-made content change')
    c.add_argument('--from-ref', default='HEAD', help='git ref whose game structure is the "before" (default: HEAD)')
    common(c)
    i = sub.add_parser('ids', help='list the registries, the next free IDs and registry consistency')
    i.add_argument('--check', action='store_true', help='exit 1 when the registries disagree')
    return ap


def main(argv=None):
    ap = build_parser()
    args = ap.parse_args(argv)
    try:
        if args.command == 'ids':
            reg = ids.Registry()
            free = [m for m in sorted(reg.members) if 'cast.' + m[1:] not in reg.all_cast_ids()]
            print(f'casts: {len(reg.all_cast_ids())}, next cast number {reg.next_cast_number():02d}, next member M{reg.next_member_number():02d}')
            print(f'members without a cast: {", ".join(free) or "none"}')
            print(f'event-table events: {", ".join(r["eventID"] for r in reg.table_rows)}')
            print('heroines without a first-meeting event: ' + (', '.join(sorted(
                set(reg.cast_rows) - {r.get('castID') for r in reg.table_rows} - set(reg.table['commonSlots'].values()))) or 'none'))
            problems = reg.check()
            print('\n'.join('PROBLEM ' + p for p in problems) if problems else 'IDS OK')
            return 1 if problems and args.check else 0
        if args.command == 'heroine':
            return transact(args, heroine.register)
        if args.command == 'event':
            return transact(args, event.register)
        return transact(args, lambda scratch, a, report: None)   # compat: the draft step alone
    except RegisterError as exc:
        print(f'REFUSED: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
