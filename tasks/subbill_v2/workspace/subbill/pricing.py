"""Plan prices."""
from . import plans

TERMS = ("monthly", "annual")


def check_seats(spec, seats):
    if not isinstance(seats, int) or isinstance(seats, bool) or seats < 1:
        raise ValueError(f"seats must be a positive int, got {seats!r}")
    if seats > spec["max_seats"]:
        raise ValueError(f"plan allows at most {spec['max_seats']} seats, got {seats}")


def quote_plan(plan, seats, annual=False):
    """Price of a plan for a number of seats, in dollars.

    Monthly is base plus per seat times seats. Annual is twelve months paid up front, less the
    annual discount in config/plans.json.
    """
    spec = plans.plan(plan)
    check_seats(spec, seats)
    monthly = spec["base"] + spec["per_seat"] * seats
    if annual:
        return round(monthly * 12 * (100 - plans.annual_discount_pct()) / 100, 2)
    return round(monthly, 2)
