"""Calendar day bounds, used by the reports."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta


def day_bounds(day: date) -> tuple[datetime, datetime]:
    """Start of day and start of the next day; a time is in the day when start <= t < end."""
    start = datetime.combine(day, time())
    return start, datetime.combine(day + timedelta(days=1), time())


def in_day(at: datetime, day: date) -> bool:
    start, end = day_bounds(day)
    return start <= at < end
