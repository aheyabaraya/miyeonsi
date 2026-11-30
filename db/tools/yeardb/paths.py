"""Repository paths and tool-version constants for yeardb."""
import json, os, pathlib

TOOLS_DIR = pathlib.Path(__file__).resolve().parents[1]
DB_DIR = TOOLS_DIR.parent
REPO = DB_DIR.parent
SCHEMA = DB_DIR / 'schema.sql'
SEED = DB_DIR / 'seed'
PENDING = DB_DIR / 'pending_rule_exceptions.json'
MIGRATIONS = DB_DIR / 'migrations'
IMPORTS = DB_DIR / 'imports'
RUNTIME = REPO / 'renpy/phase3-year-runtime'
YEAR = RUNTIME / 'game/data/year.json'
ACTORS_MANIFEST = RUNTIME / 'game/data/actors.json'
CSV_EXPORT = DB_DIR / 'export' / 'csv'
HIGHLIGHT_DEFAULT = pathlib.Path('/Users/yuminseog/loom_hq/storage/highlight')

PYTHON_MIN = (3, 12, 0)
SQLITE_MIN = (3, 45, 0)
SEED_FORMAT_CURRENT = 19

# Actor runtime files are data, not a list kept here: one per actor_layout seed row (its `_manifestPath`, in
# manifest order), then the manifest itself. Registering a heroine adds her actor_layout row and nothing in code.
LEGACY_ACTOR_FILES = ('game/data/saeyan_actor.json', 'game/data/lua_actor.json', 'game/data/natsu_actor.json')


def actor_runtime_files(seed_dir=None):
    """('game/data/<actor>_actor.json', ..., 'game/data/actors.json') for the actor_layout rows of a seed directory."""
    path = pathlib.Path(seed_dir or SEED) / 'actor_layout.jsonl'
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    items = []
    for row in rows:
        optional = row.get('optional_json') or {}
        rel = optional.get('_manifestPath') or 'data/' + row['actor_id'].replace('actor.', '') + '_actor.json'
        items.append((optional.get('_manifestIndex', 0), optional.get('_manifestKey') or row['actor_id'],
                      'game/data/' + pathlib.PurePosixPath(rel).name))
    files = [rel for _i, _k, rel in sorted(items)]
    # The three first heroines keep the order they always had in this list (saeyan, lua, natsu), then the rest.
    head = [f for f in LEGACY_ACTOR_FILES if f in files]
    return tuple(head + [f for f in files if f not in head] + ['game/data/actors.json'])


ACTOR_RUNTIME_FILES = actor_runtime_files()
PROVENANCE_RUNTIME_FILES = (
    'docs/SAEYAN_ASSET_PROVENANCE.json',
    'docs/MVP_BACKGROUND_PROVENANCE.json',
    'docs/AUDIO_PROVENANCE.json',
)


def highlight_root():
    raw = os.environ.get('MIYEONSI_HIGHLIGHT_STORAGE')
    return pathlib.Path(raw) if raw else HIGHLIGHT_DEFAULT


def same_bytes(path, text):
    """True when path exists and its bytes equal UTF-8 text with no newline conversion."""
    path = pathlib.Path(path)
    if not path.is_file():
        return False
    return path.read_bytes() == text.encode('utf-8')
