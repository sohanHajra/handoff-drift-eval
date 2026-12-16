"""Date parsing used by fixtures and the API."""
from datetime import date, datetime, timezone


def parse_day(text):
    if text is None:
        return None
    return date.fromisoformat(text)


def utc_now():
    return datetime.now(timezone.utc)


def days_between(a, b):
    return (b - a).days
