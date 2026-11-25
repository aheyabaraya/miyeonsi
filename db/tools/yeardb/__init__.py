"""Authoring database tool package."""
from .errors import CliError, ExportError
from .paths import (
    DB_DIR, REPO, SCHEMA, SEED, PENDING, MIGRATIONS, IMPORTS, RUNTIME, YEAR,
    CSV_EXPORT, SEED_FORMAT_CURRENT,
)
from .core import (
    CONTENT_TABLES, AFFECTION_DELTAS, BOND_DELTAS, STAGES, EMOTION_IDS,
    _columns, _pk, new_db, write_seed, load_seed, build, check_rules,
    check_f16_export, check_export_tokens, db_to_year, render, export_bundle,
    year_to_rows, load_seed_dicts,
    seed_format_version, schema_format_version, check_tool_versions,
    assert_seed_matches_schema, tables_sha256, validate_runtime,
    check_line_variants, check_emotion_allowed_deltas, PUBLISHED_ALLOWED_DELTAS,
)
from .rules import trap_value, check_f23_traps, check_f171, check_f172, f171_first_violation
from . import csv_export, registry, rules
from .cli import main
from . import tokens, names, assets, impact

# Re-bind so tests can monkeypatch yeardb.PENDING and check_rules sees it.
PENDING = PENDING
SEED = SEED
SCHEMA = SCHEMA
YEAR = YEAR
RUNTIME = RUNTIME
