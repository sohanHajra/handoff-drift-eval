"""Which customers get an overdue balance reminder."""
from ..timeutil import parse_day

MIN_BALANCE = 5
GRACE_DAYS = 7


def days_overdue(customer, today):
    since = parse_day(customer.overdue_since)
    return 0 if since is None else (today - since).days


def to_remind(customers, today):
    return [c for c in customers if c.balance >= MIN_BALANCE and days_overdue(c, today) > GRACE_DAYS]
