"""Low severity pages wait until the quiet window (config quiet_hours) is over."""
from __future__ import annotations

from datetime import datetime, timedelta

from rota import config


def in_quiet_hours(at: datetime) -> bool:
    start, end = config.quiet_hours()
    return at.hour >= start or at.hour < end


def next_allowed(at: datetime) -> datetime:
    """at itself outside the window, otherwise the end of the window."""
    if not in_quiet_hours(at):
        return at
    start, end = config.quiet_hours()
    allowed = at.replace(hour=end, minute=0, second=0, microsecond=0)
    if at.hour >= start:
        allowed += timedelta(days=1)
    return allowed


def should_hold(severity: str, at: datetime) -> bool:
    return severity != "sev1" and in_quiet_hours(at)
