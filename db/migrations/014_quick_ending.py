"""Add the quick-ending rule table (seed format 14 -> 15)."""
import copy

FROM_VERSION = 14
TO_VERSION = 15


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    out.setdefault('rule_quick_ending', [])
    return out
