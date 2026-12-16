"""Formats durations for reports and messages."""
from __future__ import annotations

from datetime import timedelta


def format_duration(delta: timedelta) -> str:
    """2h 05m style. Negative durations keep their sign."""
    total = int(delta.total_seconds())
    sign = "-" if total < 0 else ""
    total = abs(total)
    hours, rest = divmod(total, 3600)
    return f"{sign}{hours}h {rest // 60:02d}m"
