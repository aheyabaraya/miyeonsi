"""mbti-criteria registry snapshot parse and sync-registry (F23)."""
import copy, hashlib, json, os, pathlib, re, shutil, sys, tempfile

from .errors import CliError
from . import paths

SITUATION_TAGS_FILE = 'situation_tags.json'
TYPE_TRAPS_FILE = 'type_traps.json'
EXPECTED_SHA256 = {
    SITUATION_TAGS_FILE: 'a06cc3d4d752438755644634fbb1b2a6e1ec5f6cc58b80fadea12ebee46d7f12',
    TYPE_TRAPS_FILE: '6e1eafaaa747cc4d37be45fdb5d93ca3dd22975001421fe813eec7b0690f4d3a',
}
SOURCE_COMMIT_010 = '3bb1736'
IMPORTED_ON = '2026-11-25'
SOURCE_REPO_PREFIX = 'docs/research/mbti/registry/'
REGISTRY_DIR_REL = 'db/imports/mbti-registry'

TAG_FIELDS = ('situation_tag_id', 'label_ko', 'description_ko')
INTENT_FIELDS = ('intent_id', 'situation_tag_id', 'label_ko')
TRAP_FIELDS = (
    'trap_id', 'mbti', 'situation_tag_id', 'intent_id', 'delta', 'emotion_tag',
    'type_doc_ref', 'evidence', 'hint_text_key', 'journal_text_key',
    'hint_text_draft', 'journal_text_draft',
)
COMMIT_RE = re.compile(r'^[0-9a-f]{40}$|^[0-9a-f]{7,12}$')


def file_sha256(data):
    return hashlib.sha256(data).hexdigest()


def _err(code, filename, array, index, reason):
    loc = f'{filename}:{array}[{index}]' if array is not None else f'{filename}:-'
    raise CliError(code, f'invalid registry row: {loc}: {reason}')


def loads_strict(data, filename, error_code):
    def hook(pairs):
        keys = [k for k, _ in pairs]
        if len(keys) != len(set(keys)):
            _err(error_code, filename, 'root', 0, 'duplicate JSON key')
        return dict(pairs)

    if isinstance(data, (bytes, bytearray)):
        try:
            text = data.decode('utf-8')
        except UnicodeDecodeError as e:
            _err(error_code, filename, 'root', 0, f'invalid UTF-8: {e}')
            return None
    else:
        text = data
    try:
        obj = json.loads(text, object_pairs_hook=hook)
    except CliError:
        raise
    except json.JSONDecodeError as e:
        _err(error_code, filename, 'root', 0, f'invalid JSON: {e}')
    if not isinstance(obj, dict):
        _err(error_code, filename, 'root', 0, 'root is not an object')
    return obj


def _require_list(obj, filename, array, error_code):
    if array not in obj:
        _err(error_code, filename, array, 0, 'missing array')
    value = obj[array]
    if not isinstance(value, list):
        _err(error_code, filename, array, 0, 'missing array')
    return value


def _str_field(row, field, filename, array, index, error_code, allow_empty=False):
    if field not in row:
        _err(error_code, filename, array, index, f'missing field {field}')
    value = row[field]
    if not isinstance(value, str):
        _err(error_code, filename, array, index, f'wrong type {field}')
    if not allow_empty and value == '':
        _err(error_code, filename, array, index, f'wrong type {field}')
    return value


def _opt_str(row, field, filename, array, index, error_code):
    if field not in row:
        _err(error_code, filename, array, index, f'missing field {field}')
    value = row[field]
    if value is None:
        return None
    if not isinstance(value, str):
        _err(error_code, filename, array, index, f'wrong type {field}')
    return value


def _row_object(row, filename, array, index, fields, error_code):
    if not isinstance(row, dict):
        _err(error_code, filename, array, index, 'row is not an object')
    extra = set(row) - set(fields)
    if extra:
        _err(error_code, filename, array, index, f'unknown field {sorted(extra)[0]}')
    return row


def parse_registry(tag_bytes, trap_bytes, error_code, require_tag_version=None):
    tag_obj = loads_strict(tag_bytes, SITUATION_TAGS_FILE, error_code)
    trap_obj = loads_strict(trap_bytes, TYPE_TRAPS_FILE, error_code)
    version = tag_obj.get('registryVersion')
    if type(version) is not int or version < 1:
        _err(error_code, SITUATION_TAGS_FILE, 'root', 0, 'wrong type registryVersion')
    if require_tag_version is not None and version != require_tag_version:
        _err(
            error_code, SITUATION_TAGS_FILE, 'root', 0,
            f'registryVersion must be {require_tag_version}',
        )
    tags_raw = _require_list(tag_obj, SITUATION_TAGS_FILE, 'situation_tags', error_code)
    intents_raw = _require_list(tag_obj, SITUATION_TAGS_FILE, 'option_intents', error_code)
    traps_raw = _require_list(trap_obj, TYPE_TRAPS_FILE, 'type_traps', error_code)
    return {
        'registryVersion': version,
        'situation_tags': tags_raw,
        'option_intents': intents_raw,
        'type_traps': traps_raw,
        'tag_sha256': file_sha256(tag_bytes),
        'trap_sha256': file_sha256(trap_bytes),
    }


def rows_from_parsed(parsed, mbti_codes, emotion_ids, error_code):
    tags, tag_ids = [], set()
    for i, raw in enumerate(parsed['situation_tags']):
        row = _row_object(raw, SITUATION_TAGS_FILE, 'situation_tags', i, TAG_FIELDS, error_code)
        sid = _str_field(row, 'situation_tag_id', SITUATION_TAGS_FILE, 'situation_tags', i, error_code)
        if sid in tag_ids:
            _err(error_code, SITUATION_TAGS_FILE, 'situation_tags', i, f'duplicate id {sid}')
        tag_ids.add(sid)
        tags.append({
            'situation_tag_id': sid,
            'label_ko': _str_field(row, 'label_ko', SITUATION_TAGS_FILE, 'situation_tags', i, error_code),
            'description_ko': _str_field(
                row, 'description_ko', SITUATION_TAGS_FILE, 'situation_tags', i, error_code,
            ),
            'sort_order': i,
        })

    intents, intent_ids = [], set()
    per_tag = {}
    for i, raw in enumerate(parsed['option_intents']):
        row = _row_object(raw, SITUATION_TAGS_FILE, 'option_intents', i, INTENT_FIELDS, error_code)
        iid = _str_field(row, 'intent_id', SITUATION_TAGS_FILE, 'option_intents', i, error_code)
        sid = _str_field(row, 'situation_tag_id', SITUATION_TAGS_FILE, 'option_intents', i, error_code)
        if iid in intent_ids:
            _err(error_code, SITUATION_TAGS_FILE, 'option_intents', i, f'duplicate id {iid}')
        if sid not in tag_ids:
            _err(error_code, SITUATION_TAGS_FILE, 'option_intents', i, f'unknown situation_tag_id {sid}')
        intent_ids.add(iid)
        order = per_tag.get(sid, 0)
        per_tag[sid] = order + 1
        intents.append({
            'intent_id': iid,
            'situation_tag_id': sid,
            'label_ko': _str_field(row, 'label_ko', SITUATION_TAGS_FILE, 'option_intents', i, error_code),
            'sort_order': order,
        })
    intent_tag = {r['intent_id']: r['situation_tag_id'] for r in intents}

    traps, trap_ids, trap_keys = [], set(), set()
    for i, raw in enumerate(parsed['type_traps']):
        row = _row_object(raw, TYPE_TRAPS_FILE, 'type_traps', i, TRAP_FIELDS, error_code)
        tid = _str_field(row, 'trap_id', TYPE_TRAPS_FILE, 'type_traps', i, error_code)
        if tid in trap_ids:
            _err(error_code, TYPE_TRAPS_FILE, 'type_traps', i, f'duplicate id {tid}')
        mbti = _str_field(row, 'mbti', TYPE_TRAPS_FILE, 'type_traps', i, error_code)
        if mbti not in mbti_codes:
            _err(error_code, TYPE_TRAPS_FILE, 'type_traps', i, f'unknown mbti {mbti}')
        sid = _str_field(row, 'situation_tag_id', TYPE_TRAPS_FILE, 'type_traps', i, error_code)
        iid = _str_field(row, 'intent_id', TYPE_TRAPS_FILE, 'type_traps', i, error_code)
        if sid not in tag_ids:
            _err(error_code, TYPE_TRAPS_FILE, 'type_traps', i, f'unknown situation_tag_id {sid}')
        if iid not in intent_tag:
            _err(error_code, TYPE_TRAPS_FILE, 'type_traps', i, f'unknown intent_id {iid}')
        if intent_tag[iid] != sid:
            _err(error_code, TYPE_TRAPS_FILE, 'type_traps', i, 'intent does not belong to situation tag')
        delta = row.get('delta')
        if type(delta) is not int or delta not in (-5, 0, 5):
            _err(error_code, TYPE_TRAPS_FILE, 'type_traps', i, 'invalid delta')
        emotion = _opt_str(row, 'emotion_tag', TYPE_TRAPS_FILE, 'type_traps', i, error_code)
        if emotion is not None and emotion not in emotion_ids:
            _err(error_code, TYPE_TRAPS_FILE, 'type_traps', i, f'unknown emotion_tag {emotion}')
        doc = _str_field(row, 'type_doc_ref', TYPE_TRAPS_FILE, 'type_traps', i, error_code)
        if not doc.strip():
            _err(error_code, TYPE_TRAPS_FILE, 'type_traps', i, 'empty type_doc_ref')
        key = (mbti, sid, iid)
        if key in trap_keys:
            _err(error_code, TYPE_TRAPS_FILE, 'type_traps', i, f'duplicate id {tid}')
        trap_keys.add(key)
        trap_ids.add(tid)
        traps.append({
            'trap_id': tid,
            'mbti': mbti,
            'situation_tag_id': sid,
            'intent_id': iid,
            'delta': delta,
            'emotion_tag': emotion,
            'type_doc_ref': doc,
            'evidence': _opt_str(row, 'evidence', TYPE_TRAPS_FILE, 'type_traps', i, error_code),
            'hint_text_key': _opt_str(row, 'hint_text_key', TYPE_TRAPS_FILE, 'type_traps', i, error_code),
            'journal_text_key': _opt_str(
                row, 'journal_text_key', TYPE_TRAPS_FILE, 'type_traps', i, error_code,
            ),
            'hint_text_draft': _opt_str(
                row, 'hint_text_draft', TYPE_TRAPS_FILE, 'type_traps', i, error_code,
            ),
            'journal_text_draft': _opt_str(
                row, 'journal_text_draft', TYPE_TRAPS_FILE, 'type_traps', i, error_code,
            ),
        })
    return tags, intents, traps


def registry_import_rows(tag_sha, trap_sha, source_commit, tag_version):
    return [
        {
            'registry': 'situation_tags',
            'source_repo_path': SOURCE_REPO_PREFIX + SITUATION_TAGS_FILE,
            'source_commit': source_commit,
            'file_sha256': tag_sha,
            'registry_version': tag_version,
            'imported_on': IMPORTED_ON,
        },
        {
            'registry': 'type_traps',
            'source_repo_path': SOURCE_REPO_PREFIX + TYPE_TRAPS_FILE,
            'source_commit': source_commit,
            'file_sha256': trap_sha,
            'registry_version': None,
            'imported_on': IMPORTED_ON,
        },
    ]


def read_registry_dir(directory, error_code):
    directory = pathlib.Path(directory)
    if not directory.is_dir():
        _err(error_code, SITUATION_TAGS_FILE, None, 0, 'missing file')
    root = directory.resolve()
    out = {}
    for name in (SITUATION_TAGS_FILE, TYPE_TRAPS_FILE):
        dest = (root / name).resolve()
        if dest != root and not str(dest).startswith(str(root) + os.sep):
            _err(error_code, name, None, 0, 'unsafe path')
        if dest.is_symlink():
            target = dest.resolve()
            if target != root and not str(target).startswith(str(root) + os.sep):
                _err(error_code, name, None, 0, 'unsafe path')
        if not dest.is_file():
            _err(error_code, name, None, 0, 'missing file')
        out[name] = dest.read_bytes()
    return out[SITUATION_TAGS_FILE], out[TYPE_TRAPS_FILE]


def verify_010_hashes(tag_bytes, trap_bytes):
    for name, data in ((SITUATION_TAGS_FILE, tag_bytes), (TYPE_TRAPS_FILE, trap_bytes)):
        actual = file_sha256(data)
        expected = EXPECTED_SHA256[name]
        if actual != expected:
            raise CliError(
                'M005',
                f'registry sha256 mismatch: {name} expected={expected} actual={actual}',
            )


def load_010_rows(directory, mbti_codes, emotion_ids):
    tag_bytes, trap_bytes = read_registry_dir(directory, 'M006')
    verify_010_hashes(tag_bytes, trap_bytes)
    parsed = parse_registry(tag_bytes, trap_bytes, 'M006', require_tag_version=1)
    tags, intents, traps = rows_from_parsed(parsed, mbti_codes, emotion_ids, 'M006')
    imports = registry_import_rows(
        parsed['tag_sha256'], parsed['trap_sha256'], SOURCE_COMMIT_010, parsed['registryVersion'],
    )
    return tags, intents, traps, imports


def _norm_commit(value):
    if value is None:
        return None
    text = str(value).strip().lower()
    if not COMMIT_RE.fullmatch(text):
        return None
    return text


def _id_csv(ids):
    return ','.join(sorted(ids)) if ids else '-'


def _row_canon(row):
    return json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def _by_pk(rows, pk):
    return {r[pk]: r for r in rows}


def _diff_ids(old_rows, new_rows, pk):
    old_map, new_map = _by_pk(old_rows, pk), _by_pk(new_rows, pk)
    old_ids, new_ids = set(old_map), set(new_map)
    added = new_ids - old_ids
    removed = old_ids - new_ids
    changed = set()
    for key in old_ids & new_ids:
        if _row_canon(old_map[key]) != _row_canon(new_map[key]):
            changed.add(key)
    return added, removed, changed


def _sync_line(table, added, removed, changed):
    return (
        f'SYNC {table} added={_id_csv(added)} removed={_id_csv(removed)} '
        f'changed={_id_csv(changed)}\n'
    )


def _stored_imports(rows):
    by_reg = {r['registry']: r for r in rows or []}
    return by_reg.get('situation_tags') or {}, by_reg.get('type_traps') or {}


def _g003(conn, removed_intents, removed_tags, surviving_traps=()):
    hits = []
    for iid in removed_intents:
        if conn.execute('SELECT 1 FROM choice_option WHERE intent_id=?', (iid,)).fetchone():
            hits.append((0, 'choice_option', iid))
    for sid in removed_tags:
        if conn.execute('SELECT 1 FROM template_beat WHERE situation_tag_id=?', (sid,)).fetchone():
            hits.append((1, 'template_beat', sid))
    for t in surviving_traps:
        if t['intent_id'] in removed_intents:
            hits.append((2, 'type_trap', t['intent_id']))
        if t['situation_tag_id'] in removed_tags:
            hits.append((2, 'type_trap', t['situation_tag_id']))
    if not hits:
        return
    hits.sort(key=lambda h: (h[0], h[2]))
    _table, ident = hits[0][1], hits[0][2]
    raise CliError('G003', f'referenced registry ID: {_table}:{ident}')


def _lock_path(seed_dir):
    return pathlib.Path(seed_dir).resolve().parent / '.migrate.lock'


def _write_bytes(dest, data):
    dest = pathlib.Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name('.' + dest.name + '.tmp')
    tmp.write_bytes(data)
    os.replace(tmp, dest)


def _k1_against_runtime(seed_dir, runtime_root, year_path):
    from . import core
    year_text, actor_texts, _warnings = core.export_bundle(seed_dir, 'development', runtime_root)
    year_path = pathlib.Path(year_path)
    if year_text != year_path.read_text(encoding='utf-8'):
        raise CliError('M004', f'phase-1 export differs: {year_path.name}')
    for rel, text in actor_texts.items():
        dest = year_path.parent / pathlib.Path(rel).name
        if not dest.is_file() or dest.read_text(encoding='utf-8') != text:
            raise CliError('M004', f'phase-1 export differs: {rel}')


def sync_registry(
    snapshot_dir, seed_dir=None, check_only=False, source_commit=None,
    runtime_root=None, year_path=None,
):
    from . import core
    seed_dir = pathlib.Path(seed_dir or paths.SEED)
    runtime_root = pathlib.Path(runtime_root or paths.RUNTIME)
    year_path = pathlib.Path(year_path or (runtime_root / 'game/data/year.json'))

    def run():
        return _sync_body(
            snapshot_dir, seed_dir, check_only, source_commit, runtime_root, year_path,
        )

    if check_only:
        return run()
    lock_path = _lock_path(seed_dir)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fh = open(lock_path, 'a+')
    try:
        import fcntl
        fcntl.flock(fh, fcntl.LOCK_EX)
        return run()
    finally:
        try:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_UN)
        except Exception:
            pass
        fh.close()


def _sync_body(snapshot_dir, seed_dir, check_only, source_commit, runtime_root, year_path):
    from . import core
    if snapshot_dir is None:
        _err('G004', '-', None, 0, 'directory required')
    tag_bytes, trap_bytes = read_registry_dir(snapshot_dir, 'G004')
    parsed = parse_registry(tag_bytes, trap_bytes, 'G004')
    tables = core.load_seed_dicts(seed_dir)
    mbti = {r['code'] for r in tables.get('mbti_type') or []}
    emotion = {r['emotion_id'] for r in tables.get('emotion') or []}
    tags, intents, traps = rows_from_parsed(parsed, mbti, emotion, 'G004')
    n_tag, n_intent, n_trap = len(tags), len(intents), len(traps)
    old_tags = list(tables.get('situation_tag') or [])
    old_intents = list(tables.get('option_intent') or [])
    old_traps = list(tables.get('type_trap') or [])
    old_imports = list(tables.get('registry_import') or [])
    stored_tags, stored_traps = _stored_imports(old_imports)
    tag_hash_changed = stored_tags.get('file_sha256') != parsed['tag_sha256']
    trap_hash_changed = stored_traps.get('file_sha256') != parsed['trap_sha256']
    rows_match = (
        [_row_canon(r) for r in sorted(old_tags, key=lambda r: r['situation_tag_id'])]
        == [_row_canon(r) for r in sorted(tags, key=lambda r: r['situation_tag_id'])]
        and [_row_canon(r) for r in sorted(old_intents, key=lambda r: r['intent_id'])]
        == [_row_canon(r) for r in sorted(intents, key=lambda r: r['intent_id'])]
        and [_row_canon(r) for r in sorted(old_traps, key=lambda r: r['trap_id'])]
        == [_row_canon(r) for r in sorted(traps, key=lambda r: r['trap_id'])]
        and stored_tags.get('file_sha256') == parsed['tag_sha256']
        and stored_traps.get('file_sha256') == parsed['trap_sha256']
    )
    counts = f'situation_tags={n_tag} option_intents={n_intent} type_traps={n_trap}'
    if check_only:
        if rows_match:
            sys.stdout.write(f'OK registry: {counts}\n')
            return 0
        sys.stderr.write('ERROR G001: registry sync pending\n')
        return 1
    if rows_match:
        sys.stdout.write(f'NOOP registry: {counts}\n')
        return 0
    if tag_hash_changed or trap_hash_changed:
        commit = _norm_commit(source_commit)
        if commit is None:
            raise CliError('G002', 'source commit unavailable for registry snapshot')
    else:
        commit = _norm_commit(source_commit) or stored_tags.get('source_commit') or SOURCE_COMMIT_010
    if tag_hash_changed:
        stored_ver = stored_tags.get('registry_version')
        stored_n = int(stored_ver) if stored_ver is not None else 0
        if parsed['registryVersion'] <= stored_n:
            raise CliError('G005', 'registryVersion must increase: situation_tags')
    removed_intents = {r['intent_id'] for r in old_intents} - {r['intent_id'] for r in intents}
    removed_tags = {r['situation_tag_id'] for r in old_tags} - {r['situation_tag_id'] for r in tags}
    conn = core.build(':memory:', seed_dir)
    try:
        _g003(conn, removed_intents, removed_tags, traps)
    finally:
        conn.close()
    result = copy.deepcopy(tables)
    result['situation_tag'] = tags
    result['option_intent'] = intents
    result['type_trap'] = traps
    result['registry_import'] = registry_import_rows(
        parsed['tag_sha256'], parsed['trap_sha256'], commit, parsed['registryVersion'],
    )
    new_dir = pathlib.Path(tempfile.mkdtemp(prefix='yeardb-sync-'))
    touched = ('registry_import', 'situation_tag', 'option_intent', 'type_trap')
    backup = {}
    try:
        core.write_seed(result, new_dir)
        conn = core.build(':memory:', new_dir)
        try:
            core.check_rules(conn)
        finally:
            conn.close()
        _k1_against_runtime(new_dir, runtime_root, year_path)
        for name in touched:
            path = seed_dir / f'{name}.jsonl'
            backup[name] = path.read_bytes() if path.exists() else None
        for name in touched:
            src = new_dir / f'{name}.jsonl'
            _write_bytes(seed_dir / f'{name}.jsonl', src.read_bytes())
        conn = core.build(':memory:', seed_dir)
        try:
            core.check_rules(conn)
        finally:
            conn.close()
        _k1_against_runtime(seed_dir, runtime_root, year_path)
    except Exception:
        for name, data in backup.items():
            dest = seed_dir / f'{name}.jsonl'
            if data is None:
                dest.unlink(missing_ok=True)
            else:
                _write_bytes(dest, data)
        shutil.rmtree(new_dir, ignore_errors=True)
        raise
    shutil.rmtree(new_dir, ignore_errors=True)
    a, r, c = _diff_ids(old_tags, tags, 'situation_tag_id')
    sys.stdout.write(_sync_line('situation_tag', a, r, c))
    a, r, c = _diff_ids(old_intents, intents, 'intent_id')
    sys.stdout.write(_sync_line('option_intent', a, r, c))
    a, r, c = _diff_ids(old_traps, traps, 'trap_id')
    sys.stdout.write(_sync_line('type_trap', a, r, c))
    sys.stdout.write('SYNCED registry_import=2\n')
    return 0
