"""Billing cycle dates."""
import calendar
from datetime import date, timedelta


def add_months(d, months):
    month = d.month - 1 + months
    year = d.year + month // 12
    month = month % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def next_renewal(start, term, today):
    step = 12 if term == "annual" else 1
    renewal = start
    while renewal <= today:
        renewal = add_months(renewal, step)
    return renewal


def cycle_days(start, term):
    return (add_months(start, 12 if term == "annual" else 1) - start).days


def proration_fraction(start, term, change_day):
    """Share of the current cycle left after change_day, as (days left, days in cycle)."""
    days = cycle_days(start, term)
    left = (add_months(start, 12 if term == "annual" else 1) - change_day).days
    if not 0 <= left <= days:
        raise ValueError("change_day is outside the cycle")
    return left, days


def grace_end(due, days=7):
    return due + timedelta(days=days)
