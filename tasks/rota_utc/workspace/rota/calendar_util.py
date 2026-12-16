"""Calendar steps used by the rotation."""
from __future__ import annotations

from datetime import datetime, timedelta

DAY = timedelta(days=1)


def next_handoff(previous: datetime) -> datetime:
    """The handoff one day after previous."""
    return previous + DAY


def handoffs(first: datetime, count: int) -> list[datetime]:
    """count handoffs, one a day, starting with first."""
    points = [first]
    while len(points) < count:
        points.append(next_handoff(points[-1]))
    return points
