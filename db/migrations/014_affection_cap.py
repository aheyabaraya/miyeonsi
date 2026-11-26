"""F83 "too-early 80" affection cap (version 14 -> 15).

Adds the empty one-row table rule_affection_cap (cap_value, months, release_by). Format only:
the rule row itself is seed data, and export writes rules.affectionCap only when the row exists,
so a seed without the row (the frozen v1 chain) exports exactly as before.
"""
import copy

FROM_VERSION = 14
TO_VERSION = 15


def migrate(tables, ctx):
    out = copy.deepcopy(tables)
    out.setdefault('rule_affection_cap', [])
    return out
