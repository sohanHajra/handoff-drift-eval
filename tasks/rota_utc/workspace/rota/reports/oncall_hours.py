"""Hours on call per person, for the on call allowance."""
from __future__ import annotations

from collections import defaultdict

from rota.models import Shift


def hours_by_person(shifts: list[Shift]) -> dict[str, float]:
    totals: dict[str, float] = defaultdict(float)
    for shift in shifts:
        totals[shift.person] += shift.hours()
    return {person: round(hours, 2) for person, hours in sorted(totals.items())}
