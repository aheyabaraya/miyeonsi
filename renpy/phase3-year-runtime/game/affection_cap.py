"""F83 "too-early 80" affection cap: the single rule implementation.

A heroine's affection cannot rise above rule['value'] (75) until rule['months']
calendar months after the game date she was first met (the date her
relationship flag `introduced` became true), and the cap is lifted no later
than rule['releaseBy'] in any case. Not counted by events.

Pure and standard-library only. The game (p2_core.apply_effect) and the
calculator (db/tools/eventsys/rules.py) both import this module; there is no
second copy of the rule.

rule = {"value": 75, "months": 6, "releaseBy": "2024-09-20"} (catalog rules.affectionCap).
Dates are ISO 'YYYY-MM-DD' game dates, never PC time.
"""
import calendar
import datetime

MAX_AFFECTION = 100
RULE_KEYS = ('value', 'months', 'releaseBy')


def rule_problem(rule):
    """Return a message when the rule shape is invalid, else None."""
    if not isinstance(rule, dict) or set(rule) != set(RULE_KEYS):
        return 'rules.affectionCap needs exactly value, months, releaseBy'
    if type(rule['value']) is not int or not 0 <= rule['value'] <= MAX_AFFECTION:
        return 'rules.affectionCap.value must be an integer 0..100'
    if type(rule['months']) is not int or rule['months'] < 0:
        return 'rules.affectionCap.months must be a non-negative integer'
    if not is_iso_date(rule['releaseBy']):
        return 'rules.affectionCap.releaseBy must be an ISO date'
    return None


def is_iso_date(value):
    if not isinstance(value, str) or len(value) != 10:
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def add_months(day, months):
    """ISO date `months` calendar months after `day`; the day clamps to the month end (08-31 + 1 -> 09-30)."""
    start = datetime.date.fromisoformat(day)
    index = start.month - 1 + months
    year, month = start.year + index // 12, index % 12 + 1
    return datetime.date(year, month, min(start.day, calendar.monthrange(year, month)[1])).isoformat()


def release_date(met_on, rule):
    """First game date on which the cap no longer applies. Not met yet (None) -> releaseBy."""
    if met_on is None:
        return rule['releaseBy']
    return min(add_months(met_on, rule['months']), rule['releaseBy'])


def upper_bound(old, met_on, date, rule):
    """Highest affection a change may reach on `date`. Past affection is never lowered:
    a value already above the cap stays the bound while the cap holds."""
    if rule is None or date >= release_date(met_on, rule):
        return MAX_AFFECTION
    return max(rule['value'], old)


def is_capped(affection, met_on, date, rule):
    """True when the heroine sits at the cap: she cannot gain affection on `date`."""
    return rule is not None and date < release_date(met_on, rule) and affection >= rule['value']
