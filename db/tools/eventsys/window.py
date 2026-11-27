"""Design-time pacing window (F83, Founder review 2026-11-27): when a heroine's 80 may first arrive.

Not a game rule. The game has no affection ceiling; pacing comes from how events, beats and ladder
rungs are distributed. The calculator uses this window only to check that distribution (budget R3):
no heroine reaches 80 before her window opens.

window = first-met game date + MONTHS calendar months, and every window is open by LATEST.
Dates are ISO 'YYYY-MM-DD' game dates.
"""
import calendar
import datetime

MONTHS = 6
LATEST = '2024-09-20'


def add_months(day, months):
    """ISO date `months` calendar months after `day`; the day clamps to the month end (08-31 + 1 -> 09-30)."""
    start = datetime.date.fromisoformat(day)
    index = start.month - 1 + months
    year, month = start.year + index // 12, index % 12 + 1
    return datetime.date(year, month, min(start.day, calendar.monthrange(year, month)[1])).isoformat()


def opens(met_on, months=MONTHS, latest=LATEST):
    """First game date on which an 80 is on schedule. Not met yet (None) -> latest."""
    if met_on is None:
        return latest
    return min(add_months(met_on, months), latest)


def too_early(first80, met_on, months=MONTHS, latest=LATEST):
    """True when the first 80 comes before the window opens."""
    return first80 is not None and first80 < opens(met_on, months, latest)
