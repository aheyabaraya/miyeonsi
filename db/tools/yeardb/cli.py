"""yeardb CLI: import/build/export/check/impact."""
import argparse, json, pathlib, sys
from .errors import CliError, ExportError
from . import core, csv_export, impact as impactmod, paths, registry


def _print_warnings(warnings):
    for code, _sid, message in warnings:
        sys.stderr.write(f'WARN {code}: {message}\n')


def _actor_paths(year_path, actor_texts):
    year_path = pathlib.Path(year_path)
    out = {}
    for rel, text in actor_texts.items():
        name = pathlib.Path(rel).name
        out[rel] = (year_path.parent / name, text)
    return out


def _compare_fail(path, current, generated):
    try:
        cur, new = json.loads(current), json.loads(generated)
        kind = 'byte drift only (same JSON values)' if cur == new else 'content drift'
    except Exception:
        kind = 'content drift'
    sys.stderr.write(f'FAIL: {path} differs from the seed export: {kind}\n')


def cmd_import(_args):
    raise ExportError('import is retired after seed format 5; use db/tools/migrate.py')


def cmd_build(args):
    core.build(args.db, args.seed_dir).close()
    print(f'database built: {args.db}')
    return 0


def cmd_export(args):
    year_text, actor_texts, warnings = core.export_bundle(
        args.seed_dir, args.channel, args.runtime_root,
    )
    _print_warnings(warnings)
    pathlib.Path(args.year).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(args.year).write_text(year_text, encoding='utf-8')
    for _rel, (dest, text) in sorted(_actor_paths(args.year, actor_texts).items()):
        dest.write_text(text, encoding='utf-8')
    print(f'exported: {args.year}')
    return 0


def cmd_check(args):
    year_text, actor_texts, warnings = core.export_bundle(
        args.seed_dir, args.channel, args.runtime_root,
    )
    year_path = pathlib.Path(args.year)
    failed = False
    if not year_path.is_file():
        _compare_fail(year_path, '', year_text)
        failed = True
    else:
        current = year_path.read_text(encoding='utf-8')
        if year_text != current:
            _compare_fail(year_path, current, year_text)
            failed = True
    actor_ok = []
    for rel in sorted(actor_texts):
        dest, text = _actor_paths(year_path, {rel: actor_texts[rel]})[rel]
        if not dest.is_file():
            _compare_fail(dest, '', text)
            failed = True
            continue
        got = dest.read_text(encoding='utf-8')
        if got != text:
            _compare_fail(dest, got, text)
            failed = True
        else:
            actor_ok.append(dest)
    if failed:
        return 1
    _print_warnings(warnings)
    print(f'OK: seed export is byte-identical to {year_path}')
    for dest in sorted(actor_ok, key=lambda p: str(p)):
        print(f'OK: seed export is byte-identical to {dest}')
    return 0


def cmd_export_csv(args):
    dest = args.dir if args.dir is not None else paths.CSV_EXPORT
    text = csv_export.export_csv(args.seed_dir, dest, check_only=args.check)
    sys.stdout.write(text)
    return 0


def cmd_sync_registry(args):
    if args.dir is None:
        raise CliError('G004', 'invalid registry row: -:-: directory required')
    return registry.sync_registry(
        snapshot_dir=args.dir,
        seed_dir=args.seed_dir,
        check_only=args.check,
        source_commit=args.source_commit,
        runtime_root=args.runtime_root,
        year_path=args.year,
    )


def cmd_impact(args):
    agent_db = args.agent_db
    required = agent_db is not None
    if not required:
        default = pathlib.Path('/Users/yuminseog/loom_hq/.work/miyeonsi-agent/agent.db')
        agent_db = default if default.is_file() else None
    else:
        if not pathlib.Path(agent_db).is_file():
            raise CliError('I001', f'unknown ID {agent_db}')
    rows = impactmod.impact_rows(args.seed_dir, args.id, agent_db=agent_db, agent_required=required)
    sys.stdout.write(impactmod.format_impact(rows, as_json=args.json))
    return 0


def build_parser():
    ap = argparse.ArgumentParser(
        description='Authoring database tool for 두근두근 새내기.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument(
        'command',
        choices=['import', 'build', 'export', 'check', 'impact', 'export-csv', 'sync-registry'],
    )
    ap.add_argument('id', nargs='?', help='ID for impact')
    ap.add_argument('--year', type=pathlib.Path, default=paths.YEAR)
    ap.add_argument('--db', default=str(paths.DB_DIR / 'content.db'))
    ap.add_argument('--seed-dir', type=pathlib.Path, default=paths.SEED)
    ap.add_argument('--runtime-root', type=pathlib.Path, default=paths.RUNTIME)
    ap.add_argument('--channel', choices=['development', 'test', 'release'], default='development')
    ap.add_argument('--agent-db', type=pathlib.Path, default=None)
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--dir', type=pathlib.Path, default=None)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--source-commit', default=None)
    return ap


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    ap = build_parser()
    try:
        args = ap.parse_args(argv)
        if args.command == 'impact':
            if not args.id:
                raise CliError('I001', 'unknown ID ')
            return cmd_impact(args) or 0
        if args.command == 'import':
            return cmd_import(args) or 0
        if args.command == 'build':
            return cmd_build(args) or 0
        if args.command == 'export':
            return cmd_export(args) or 0
        if args.command == 'export-csv':
            return cmd_export_csv(args) or 0
        if args.command == 'sync-registry':
            return cmd_sync_registry(args) or 0
        return cmd_check(args) or 0
    except CliError as e:
        sys.stderr.write(f'ERROR {e.code}: {e.message}\n')
        return 1
    except ExportError as e:
        sys.stderr.write(f'FAIL: {e}\n')
        return 1
