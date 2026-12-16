"""Builds the daily rotation. Each shift starts at the handoff and runs to the next day's handoff."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Optional

from rota import config
from rota.calendar_util import handoffs
from rota.clock import local_now
from rota.models import Shift


def person_for(day: date) -> str:
    """Who holds the shift that starts on day. People take turns in config order from anchor_date."""
    rot = config.rotation()
    anchor = date.fromisoformat(rot["anchor_date"])
    people = rot["people"]
    return people[(day - anchor).days % len(people)]


def build_rotation(start_day: Optional[date] = None, days: int = 7) -> list[Shift]:
    """Shifts for days days, the first starting at the handoff on start_day (default today)."""
    if days < 1:
        raise ValueError("days must be at least 1")
    if start_day is None:
        start_day = local_now().date()
    first = datetime.combine(start_day, config.handoff_time())
    points = handoffs(first, days + 1)
    return [Shift(person_for(start_day + timedelta(days=i)), points[i], points[i + 1]) for i in range(days)]


def on_call(at: datetime, shifts: list[Shift]) -> Optional[str]:
    for shift in shifts:
        if shift.covers(at):
            return shift.person
    return None


def shift_at(at: datetime, shifts: list[Shift]) -> Optional[Shift]:
    for shift in shifts:
        if shift.covers(at):
            return shift
    return None
