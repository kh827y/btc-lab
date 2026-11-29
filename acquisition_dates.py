"""Acquisition date bounds, distinct from research eligibility."""
from datetime import date, datetime, timedelta, timezone

DEVELOPMENT_END = date(2023, 12, 31)

def last_completed_utc_date():
    return datetime.now(timezone.utc).date() - timedelta(days=1)

def year_end(year, through=None):
    if type(year) is not int or year < 2013:
        raise ValueError("Invalid year")
    limit = DEVELOPMENT_END if through is None else through
    if type(limit) is not date or limit > last_completed_utc_date():
        raise ValueError("Acquisition cutoff must be a completed UTC date")
    if year > limit.year:
        raise ValueError("Outside acquisition date range")
    return min(date(year,12,31), limit)

def check_daily_coverage(rows, year, end):
    # Sanity screen, not a full source-specific holiday-calendar audit.
    first = date(year,1,1)
    if end == date(year,12,31):
        minimum, maximum = 230,262
    else:
        days = (end-first).days+1
        weekdays = sum((first+timedelta(days=i)).weekday()<5 for i in range(days))
        minimum,maximum = max(1, weekdays-25),weekdays
    if not minimum <= len(rows) <= maximum:
        raise ValueError("Unexpected date coverage: "+str(len(rows)))
    actual_first,actual_last = date.fromisoformat(min(rows)),date.fromisoformat(max(rows))
    if actual_first < first or actual_last > end or (actual_first-first).days>10 or (end-actual_last).days>10:
        raise ValueError("Unexpected coverage endpoints")
