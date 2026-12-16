"""Renders shifts as an iCalendar feed people can subscribe to."""
from __future__ import annotations

from rota.models import Shift

PRODID = "-//Lakeside//rota//EN"


def ics_time(dt) -> str:
    return dt.strftime("%Y%m%dT%H%M%S")


def render(shifts: list[Shift], team: str) -> str:
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:{PRODID}", f"X-WR-CALNAME:{team} on call"]
    for shift in shifts:
        lines += [
            "BEGIN:VEVENT",
            f"UID:{team}-{shift.start:%Y%m%d}@rota",
            f"DTSTART:{ics_time(shift.start)}",
            f"DTEND:{ics_time(shift.end)}",
            f"SUMMARY:On call: {shift.person}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
