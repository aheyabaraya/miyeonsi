#!/usr/bin/env python3
"""Apply db/migrations in order. Seed JSONL in, seed JSONL out."""
import argparse, copy, hashlib, importlib.util, json, os, pathlib, shutil, sys, tempfile

TOOLS = pathlib.Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import yeardb  # noqa: E402
from yeardb.errors import CliError, ExportError  # noqa: E402
from yeardb.paths import DB_DIR, MIGRATIONS, REPO, RUNTIME, SEED, same_bytes  # noqa: E402
from yeardb.cli import generated_files  # noqa: E402

BACKUP_NAME = '.migrate-backup'
NEW_NAME = '.migrate-new'
LOCK_NAME = '.migrate.lock'
REPORT_NAME = 'report.jsonl'


class MigrationContext:
    def __init__(self, repo_root, runtime_root, seed_dir, from_version, to_version, reviews, inject_fail=None):
        self.repo_root = pathlib.Path(repo_root)
        self.runtime_root = pathlib.Path(runtime_root)
        self.seed_dir = pathlib.Path(seed_dir)
        self.from_version = from_version
        self.to_version = to_version
        self._reviews = reviews
        self.inject_fail = inject_fail

    def read_runtime(self, relative_path):
        rel = pathlib.Path(relative_path)
        if rel.is_absolute() or '..' in rel.parts:
            raise CliError('M004', f'phase-1 export differs: {relative_path}')
        dest = (self.runtime_root / rel).resolve()
        root = self.runtime_root.resolve()
        if dest != root and not str(dest).startswith(str(root) + os.sep):
            raise CliError('M004', f'phase-1 export differs: {relative_path}')
        if dest.is_symlink():
            target = dest.resolve()
            if target != root and not str(target).startswith(str(root) + os.sep):
                raise CliError('M004', f'phase-1 export differs: {relative_path}')
        if not dest.is_file():
            raise CliError('M004', f'phase-1 export differs: {relative_path}')
        return dest.read_bytes()

    def emit_review(self, name, rows):
        allowed = { '003_review.jsonl', REPORT_NAME }
        if name not in allowed and not name.endswith('_report.jsonl'):
            raise CliError('M002', f'invalid migration chain at version {self.from_version}')
        self._reviews[name] = list(rows)


def _lock_path(seed_dir):
    return pathlib.Path(seed_dir).resolve().parent / LOCK_NAME


def _backup_dir(seed_dir):
    return pathlib.Path(seed_dir).resolve().parent / BACKUP_NAME


def _new_dir(seed_dir):
    return pathlib.Path(seed_dir).resolve().parent / NEW_NAME


def load_migrations(migrations_dir):
    migrations_dir = pathlib.Path(migrations_dir)
    files = sorted(migrations_dir.glob('[0-9][0-9][0-9]_*.py'))
    mods = []
    for path in files:
        spec = importlib.util.spec_from_file_location(path.stem, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        if not hasattr(mod, 'FROM_VERSION') or not hasattr(mod, 'TO_VERSION') or not hasattr(mod, 'migrate'):
            raise CliError('M002', f'invalid migration chain at version {path.stem}')
        if mod.TO_VERSION != mod.FROM_VERSION + 1:
            raise CliError('M002', f'invalid migration chain at version {mod.FROM_VERSION}')
        num = int(path.name[:3])
        if num != mod.FROM_VERSION:
            raise CliError('M002', f'invalid migration chain at version {mod.FROM_VERSION}')
        mods.append((path.name[:3], path.stem, mod))
    if not mods:
        return mods
    seen = {}
    for num, _name, mod in mods:
        if mod.FROM_VERSION in seen:
            raise CliError('M002', f'invalid migration chain at version {mod.FROM_VERSION}')
        seen[mod.FROM_VERSION] = mod
    start = min(seen)
    expected = start
    for v in sorted(seen):
        if v != expected:
            raise CliError('M002', f'invalid migration chain at version {expected}')
        expected = seen[v].TO_VERSION
    return mods


def pending_steps(mods, current):
    return [(num, name, mod) for num, name, mod in mods if mod.FROM_VERSION >= current]


def _set_version(tables, version):
    rows = list(tables.get('seed_meta') or [])
    if not rows:
        tables['seed_meta'] = [{'id': 1, 'seed_format_version': version}]
        return
    row = dict(rows[0])
    row['id'] = 1
    row['seed_format_version'] = version
    tables['seed_meta'] = [row]


def _file_map(directory):
    directory = pathlib.Path(directory)
    if not directory.exists():
        return {}
    out = {}
    for p in directory.rglob('*'):
        if p.is_file():
            out[str(p.relative_to(directory))] = p.read_bytes()
    return out


def _write_bytes(dest, data):
    dest = pathlib.Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name('.' + dest.name + '.tmp')
    tmp.write_bytes(data)
    os.replace(tmp, dest)


def _restore_map(directory, mapping, previous_names):
    directory = pathlib.Path(directory)
    for name in list(previous_names):
        path = directory / name
        if name not in mapping:
            path.unlink(missing_ok=True)
        else:
            _write_bytes(path, mapping[name])
    for name, data in mapping.items():
        _write_bytes(directory / name, data)


def recover_crash(seed_dir, migrations_dir):
    seed_dir = pathlib.Path(seed_dir)
    backup = _backup_dir(seed_dir)
    new = _new_dir(seed_dir)
    if not backup.exists():
        if new.exists():
            shutil.rmtree(new, ignore_errors=True)
        return
    try:
        yeardb.assert_seed_matches_schema(seed_dir)
        yeardb.build(':memory:', seed_dir).close()
        shutil.rmtree(backup, ignore_errors=True)
        shutil.rmtree(new, ignore_errors=True)
    except Exception:
        old = _file_map(backup)
        current_names = [p.name for p in seed_dir.glob('*.jsonl')]
        _restore_map(seed_dir, old, current_names)
        report_backup = backup / REPORT_NAME
        review_backup = backup / '003_review.jsonl'
        mig = pathlib.Path(migrations_dir)
        if report_backup.exists() or (backup / REPORT_NAME).exists():
            pass
        for extra in (REPORT_NAME, '003_review.jsonl'):
            src = backup / extra
            dest = mig / extra
            if src.exists():
                dest.write_bytes(src.read_bytes())
            elif extra == REPORT_NAME:
                dest.unlink(missing_ok=True)
        shutil.rmtree(backup, ignore_errors=True)
        shutil.rmtree(new, ignore_errors=True)


def apply_in_memory(tables, mods, current, ctx_factory):
    steps = []
    working = copy.deepcopy(tables)
    reviews_all = {}
    cursor = current
    for num, name, mod in pending_steps(mods, current):
        if mod.FROM_VERSION != cursor:
            raise CliError('M002', f'invalid migration chain at version {cursor}')
        incoming = copy.deepcopy(working)
        reviews = {}
        ctx = ctx_factory(mod.FROM_VERSION, mod.TO_VERSION, reviews)
        incoming_sha = yeardb.tables_sha256(incoming)
        result = mod.migrate(incoming, ctx)
        if result is incoming:
            raise CliError('M003', 'migration rolled back: migrate mutated its input')
        _set_version(result, mod.TO_VERSION)
        outgoing_sha = yeardb.tables_sha256(result)
        steps.append({
            'fromVersion': mod.FROM_VERSION, 'toVersion': mod.TO_VERSION, 'step': num,
            'inputSHA256': incoming_sha, 'outputSHA256': outgoing_sha,
            'reviewCount': sum(len(v) for v in reviews.values()),
        })
        reviews_all.update(reviews)
        working = result
        cursor = mod.TO_VERSION
    return working, steps, reviews_all


def _export_hashes(seed_dir, runtime_root, year_path, compare):
    files, _warnings = generated_files(seed_dir, runtime_root, year_path)
    year_path = pathlib.Path(year_path)
    runtime_root = pathlib.Path(runtime_root)
    hashes = {'exportSHA256': {}}
    for dest in sorted(files):
        text = files[dest]
        if compare and not same_bytes(dest, text):
            raise CliError('M004', f'phase-1 export differs: {dest.name}')
        digest = hashlib.sha256(text.encode('utf-8')).hexdigest()
        try:
            rel = dest.relative_to(runtime_root).as_posix()
        except ValueError:
            # --year may point outside the runtime root (the byte-check fixture does).
            rel = 'game/data/year.json' if dest == year_path else 'game/data/' + dest.name
        hashes['exportSHA256'][rel] = digest
        if dest == year_path:
            hashes['yearSHA256'] = digest
        elif rel in yeardb.paths.ACTOR_RUNTIME_FILES:
            hashes[rel] = digest
    return hashes


def run_migrate(
    seed_dir=None, migrations_dir=None, runtime_root=None, repo_root=None,
    year_path=None, check_only=False, inject_fail=None,
):
    seed_dir = pathlib.Path(seed_dir or SEED)
    migrations_dir = pathlib.Path(migrations_dir or MIGRATIONS)
    runtime_root = pathlib.Path(runtime_root or RUNTIME)
    repo_root = pathlib.Path(repo_root or REPO)
    year_path = pathlib.Path(year_path or (runtime_root / 'game/data/year.json'))

    yeardb.check_tool_versions()
    recover_crash(seed_dir, migrations_dir)

    mods = load_migrations(migrations_dir)
    current = yeardb.seed_format_version(seed_dir)
    schema_v = yeardb.SEED_FORMAT_CURRENT
    pending = pending_steps(mods, current)
    if check_only:
        if pending:
            names = ','.join(n for n, _name, _m in pending)
            raise CliError('M001', f'pending seed migrations: {names}')
        if current != schema_v:
            raise CliError('S001', f'seed format {current}, schema expects {schema_v}; run db/tools/migrate.py')
        sys.stdout.write(f'OK migration: seed_format_version={schema_v} pending=0\n')
        return 0

    if not pending:
        if current != schema_v:
            raise CliError('S001', f'seed format {current}, schema expects {schema_v}; run db/tools/migrate.py')
        sys.stdout.write(f'NOOP seed_format_version={schema_v}\n')
        return 0

    output_change = any(getattr(mod, 'OUTPUT_CHANGE', False) is True for _n, _s, mod in pending)

    if current not in [m.FROM_VERSION for _n, _s, m in mods] and current != schema_v:
        # unknown version: not 1 and not a FROM of any module and not current schema
        known = {1} | {m.FROM_VERSION for _n, _s, m in mods} | {m.TO_VERSION for _n, _s, m in mods}
        if current not in known:
            raise CliError('S001', f'seed format {current}, schema expects {schema_v}; run db/tools/migrate.py')

    tables = yeardb.load_seed_dicts(seed_dir)

    def ctx_factory(frm, to, reviews):
        return MigrationContext(
            repo_root, runtime_root, seed_dir, frm, to, reviews, inject_fail=inject_fail,
        )

    try:
        result, steps, reviews = apply_in_memory(tables, mods, current, ctx_factory)
    except CliError:
        raise
    except Exception as e:
        raise CliError('M003', f'migration rolled back: {e}') from e

    new_dir = _new_dir(seed_dir)
    backup = _backup_dir(seed_dir)
    if new_dir.exists():
        shutil.rmtree(new_dir)
    new_dir.mkdir(parents=True)
    try:
        yeardb.write_seed(result, new_dir)
        hashes = _export_hashes(new_dir, runtime_root, year_path, compare=not output_change)
        conn = yeardb.build(':memory:', new_dir)
        try:
            yeardb.check_rules(conn)
        finally:
            conn.close()
    except CliError:
        shutil.rmtree(new_dir, ignore_errors=True)
        raise
    except ExportError as e:
        shutil.rmtree(new_dir, ignore_errors=True)
        raise CliError('M004', f'phase-1 export differs: {e}') from e
    except Exception as e:
        shutil.rmtree(new_dir, ignore_errors=True)
        raise CliError('M003', f'migration rolled back: {e}') from e

    report_rows = []
    for s in steps:
        row = dict(s)
        row.update(hashes)
        row['outputChange'] = output_change
        row['check'] = 'output-changed' if output_change else 'passed'
        report_rows.append(row)
    review_bytes = {}
    if '003_review.jsonl' in reviews:
        lines = [
            json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n'
            for r in reviews['003_review.jsonl']
        ]
        review_bytes['003_review.jsonl'] = ''.join(lines).encode('utf-8')
    report_text = ''.join(
        json.dumps(r, sort_keys=True, ensure_ascii=False, separators=(',', ':')) + '\n'
        for r in report_rows
    )
    review_bytes[REPORT_NAME] = report_text.encode('utf-8')

    old_seed = {p.name: p.read_bytes() for p in seed_dir.glob('*.jsonl')}
    old_reports = {}
    for name in ('003_review.jsonl', REPORT_NAME):
        p = migrations_dir / name
        if p.exists():
            old_reports[name] = p.read_bytes()

    if backup.exists():
        shutil.rmtree(backup)
    backup.mkdir(parents=True)
    for name, data in old_seed.items():
        (backup / name).write_bytes(data)
    for name, data in old_reports.items():
        (backup / name).write_bytes(data)

    replaced = 0
    new_files = {p.name: p.read_bytes() for p in new_dir.glob('*.jsonl')}
    all_names = sorted(set(old_seed) | set(new_files))
    try:
        for name in all_names:
            dest = seed_dir / name
            if name in new_files:
                _write_bytes(dest, new_files[name])
            else:
                dest.unlink(missing_ok=True)
            replaced += 1
            if inject_fail == 'after_first_replace' and replaced == 1:
                raise CliError('M003', 'migration rolled back: injected failure after first file replacement')
        for name, data in review_bytes.items():
            _write_bytes(migrations_dir / name, data)
        yeardb.assert_seed_matches_schema(seed_dir)
        conn = yeardb.build(':memory:', seed_dir)
        try:
            yeardb.check_rules(conn)
        finally:
            conn.close()
        _export_hashes(seed_dir, runtime_root, year_path, compare=not output_change)
    except Exception as e:
        _restore_map(seed_dir, old_seed, [p.name for p in seed_dir.glob('*.jsonl')])
        for name in ('003_review.jsonl', REPORT_NAME):
            dest = migrations_dir / name
            if name in old_reports:
                dest.write_bytes(old_reports[name])
            else:
                dest.unlink(missing_ok=True)
        shutil.rmtree(new_dir, ignore_errors=True)
        shutil.rmtree(backup, ignore_errors=True)
        if isinstance(e, CliError):
            if e.code in ('M003', 'M004'):
                raise
            raise CliError('M003', f'migration rolled back: {e.message}') from e
        raise CliError('M003', f'migration rolled back: {e}') from e

    shutil.rmtree(new_dir, ignore_errors=True)
    shutil.rmtree(backup, ignore_errors=True)
    from_v = steps[0]['fromVersion']
    to_v = steps[-1]['toVersion']
    step_s = ','.join(s['step'] for s in steps)
    sys.stdout.write(f'MIGRATED {from_v} -> {to_v} steps={step_s}\n')
    if output_change:
        sys.stdout.write('OUTPUT_CHANGED run: python3 db/tools/yeardb.py export\n')
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--seed-dir', type=pathlib.Path, default=SEED)
    ap.add_argument('--migrations-dir', type=pathlib.Path, default=MIGRATIONS)
    ap.add_argument('--runtime-root', type=pathlib.Path, default=RUNTIME)
    ap.add_argument('--repo-root', type=pathlib.Path, default=REPO)
    ap.add_argument('--year', type=pathlib.Path, default=None)
    ap.add_argument('--inject-fail', default=None)
    args = ap.parse_args(argv)
    lock_path = _lock_path(args.seed_dir)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fh = open(lock_path, 'a+')
    try:
        import fcntl
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            return run_migrate(
                seed_dir=args.seed_dir, migrations_dir=args.migrations_dir,
                runtime_root=args.runtime_root, repo_root=args.repo_root,
                year_path=args.year, check_only=args.check, inject_fail=args.inject_fail,
            ) or 0
        except CliError as e:
            sys.stderr.write(f'ERROR {e.code}: {e.message}\n')
            return 1
        except ExportError as e:
            sys.stderr.write(f'ERROR M003: migration rolled back: {e}\n')
            return 1
    finally:
        try:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_UN)
        except Exception:
            pass
        fh.close()


if __name__ == '__main__':
    sys.exit(main())
