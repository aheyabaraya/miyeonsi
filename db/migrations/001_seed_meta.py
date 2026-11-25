"""Introduce seed_meta (version 1 -> 2)."""
import copy

FROM_VERSION = 1
TO_VERSION = 2


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    out['seed_meta'] = [{'id': 1, 'seed_format_version': TO_VERSION}]
    return out
