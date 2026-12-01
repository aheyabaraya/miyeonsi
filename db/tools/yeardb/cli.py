"""yeardb CLI: import/build/export/check/impact."""
import argparse, importlib.util, json, os, pathlib, sys, tempfile
from .errors import CliError, ExportError
from . import core, csv_export, format5, impact as impactmod, paths, registry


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


def _targets(args):
    year_path = pathlib.Path(args.year)
    data = pathlib.Path(args.runtime_root) / 'game/data'
    out = {year_path: None}
    out.update((dest, None) for dest, _ in _actor_paths(year_path, {rel: '' for rel in paths.ACTOR_RUNTIME_FILES}).values())
    for rel in ('narrative/annual-bundle.json', 'story.json', 'text.ko.json'):
        out[data / rel] = None
    if args.channel == 'development':
        out[data / 'story.notes.json'] = None
    return out


def _render(value):
    return json.dumps(value, ensure_ascii=False, indent=1, sort_keys=True) + '\n'


def _generated(args):
    return generated_files(args.seed_dir, args.runtime_root, args.year, args.channel)


def generated_files(seed_dir, runtime_root, year_path, channel='development'):
    """Render the files written by export and compared by check."""
    year_text, actor_texts, warnings = core.export_bundle(
        seed_dir, channel, runtime_root,
    )
    runtime = pathlib.Path(runtime_root)
    year_files = {pathlib.Path(year_path): year_text, **{dest: text for dest, text in _actor_paths(year_path, actor_texts).values()}}
    if not core.format5_ready(json.loads(year_text)):
        # Synthetic test catalogs and pre-format-5 seeds (no tier flags) export year + actors only.
        return year_files, warnings
    narrative = runtime / 'game/data/narrative'
    config = json.loads((narrative / 'annual-config.json').read_text(encoding='utf-8'))
    rules = json.loads((narrative / 'approved-rules.json').read_text(encoding='utf-8'))
    game_dir = str(runtime / 'game')
    script = runtime / 'scripts/build_annual_module.py'
    old_path = list(sys.path)
    old_modules = set(sys.modules)
    try:
        sys.path.insert(0, game_dir)
        spec = importlib.util.spec_from_file_location('_yeardb_annual_builder', script)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        bundle = module.build_bundle(year_text, config, rules)
        bundle_text = module.render_bundle(bundle)
        from narrative_loader import build_annual_catalog
        import save_contract
        catalog = build_annual_catalog(json.loads(year_text), bundle)
        story, texts, notes = format5.convert(catalog, seed_dir, save_contract)
    finally:
        sys.path[:] = old_path
        for key in set(sys.modules) - old_modules:
            del sys.modules[key]
    data = runtime / 'game/data'
    files = {**year_files, narrative / 'annual-bundle.json': bundle_text, data / 'story.json': _render(story),
             data / 'text.ko.json': _render(texts)}
    if channel == 'development':
        files[data / 'story.notes.json'] = _render(notes)
    return files, warnings


def _write_all(files):
    staged, previous, replaced = {}, {}, []
    try:
        for dest, content in files.items():
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=dest.parent, prefix='.' + dest.name + '.', delete=False) as stream:
                staged[dest] = pathlib.Path(stream.name)
                stream.write(content)
            previous[dest] = dest.read_bytes() if dest.exists() else None
        for dest, temp in staged.items():
            os.replace(temp, dest)
            replaced.append(dest)
    except Exception:
        for dest in reversed(replaced):
            old = previous[dest]
            if old is None:
                dest.unlink(missing_ok=True)
            else:
                with tempfile.NamedTemporaryFile(dir=dest.parent, prefix='.' + dest.name + '.', delete=False) as stream:
                    stream.write(old)
                    restore = stream.name
                os.replace(restore, dest)
        raise
    finally:
        for temp in staged.values():
            temp.unlink(missing_ok=True)


def cmd_export(args):
    if args.list:
        for path in _targets(args):
            print(pathlib.Path(os.path.relpath(path, paths.REPO)))
        return 0
    files, warnings = _generated(args)
    _write_all(files)
    _print_warnings(warnings)
    print(f'exported: {args.year}')
    return 0


def cmd_check(args):
    files, warnings = _generated(args)
    failed = False
    for dest, text in files.items():
        if not paths.same_bytes(dest, text):
            if dest.is_file():
                got = dest.read_bytes().decode('utf-8', errors='replace')
            else:
                got = ''
            _compare_fail(dest, got, text)
            failed = True
        else:
            print(f'OK: seed export is byte-identical to {dest}')
    if failed:
        return 1
    _print_warnings(warnings)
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


def cmd_export_paths(args):
    """DB-10 (F153): every content column's exported paths and save class; fails on a gap or an unclassified path."""
    from . import export_paths
    conn = core.new_db()
    try:
        rows = export_paths.check(args.seed_dir, core.CONTENT_TABLES,
                                  lambda t: [r[1] for r in conn.execute(f'PRAGMA table_info("{t}")')])
    finally:
        conn.close()
    if args.json:
        for table, column, kind, found in rows:
            sys.stdout.write(json.dumps({'table': table, 'column': column, 'class': kind, 'paths': found},
                                        ensure_ascii=False, separators=(',', ':')) + '\n')
    elif not args.check:
        for table, column, kind, found in rows:
            sys.stdout.write(f'{kind}\t{table}.{column}\t{", ".join(found)}\n')
    counts = {k: sum(1 for r in rows if r[2] == k) for k in ('S', 'T', 'D', 'asset', 'production-only')}
    sys.stderr.write('OK export paths: %d columns classified (%s)\n' % (
        len(rows), ', '.join(f'{k} {v}' for k, v in counts.items())))
    return 0


def build_parser():
    ap = argparse.ArgumentParser(
        description='Authoring database tool for 두근두근 새내기.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument(
        'command',
        choices=['import', 'build', 'export', 'check', 'impact', 'export-csv', 'sync-registry', 'export-paths'],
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
    ap.add_argument('--list', action='store_true', help='List export destinations without writing')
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
        if args.command == 'export-paths':
            return cmd_export_paths(args) or 0
        return cmd_check(args) or 0
    except CliError as e:
        sys.stderr.write(f'ERROR {e.code}: {e.message}\n')
        return 1
    except ExportError as e:
        sys.stderr.write(f'FAIL: {e}\n')
        return 1
    except Exception as e:
        sys.stderr.write(f'FAIL: {e}\n')
        return 1
