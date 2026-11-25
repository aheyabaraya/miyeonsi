"""Canonical JSON, hashes, errors, and path helpers."""
import hashlib, json, pathlib, re


class AgentqError(Exception):
    def __init__(self, code, message, exit_code=1):
        super().__init__(f'{code}: {message}')
        self.code = code
        self.message = message
        self.exit_code = exit_code


class FormatError(Exception):
    def __init__(self, code, message):
        super().__init__(f'{code}: {message}')
        self.code = code
        self.message = message


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_text(text):
    return sha256_bytes(text.encode('utf-8'))


def input_hash(bundle):
    return sha256_text(canonical(bundle))


def utc_now():
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


_RUN_SEP = re.compile(r'[/\\]|[\x00-\x1f]')


def validate_run_id(run_id):
    if not isinstance(run_id, str) or not run_id or _RUN_SEP.search(run_id) or '..' in run_id:
        raise AgentqError('I002', f'invalid run id: {run_id}')
    return run_id


def resolve_repo_path(repo_root, rel, kind='path'):
    if not isinstance(rel, str) or not rel.strip():
        raise AgentqError('P007', f'absent {kind}')
    p = pathlib.Path(rel)
    if p.is_absolute() or '..' in p.parts:
        raise AgentqError('P007', f'escaping {kind}: {rel}')
    root = pathlib.Path(repo_root).resolve()
    full = (root / rel).resolve()
    try:
        full.relative_to(root)
    except ValueError:
        raise AgentqError('P007', f'escaping {kind}: {rel}') from None
    if not full.is_file():
        raise AgentqError('P007', f'absent {kind}: {rel}')
    try:
        data = full.read_bytes()
    except OSError as e:
        raise AgentqError('P007', f'unreadable {kind}: {rel}') from e
    return full, data
