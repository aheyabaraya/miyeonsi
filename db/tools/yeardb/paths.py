"""Repository paths and tool-version constants for yeardb."""
import os, pathlib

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
SEED_FORMAT_CURRENT = 15

ACTOR_RUNTIME_FILES = (
    'game/data/saeyan_actor.json',
    'game/data/lua_actor.json',
    'game/data/natsu_actor.json',
    'game/data/m02_actor.json',
    'game/data/m03_actor.json',
    'game/data/m05_actor.json',
    'game/data/m06_actor.json',
    'game/data/m07_actor.json',
    'game/data/m09_actor.json',
    'game/data/m10_actor.json',
    'game/data/m11_actor.json',
    'game/data/m12_actor.json',
    'game/data/m13_actor.json',
    'game/data/m14_actor.json',
    'game/data/m15_actor.json',
    'game/data/m16_actor.json',
    'game/data/actors.json',
)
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
