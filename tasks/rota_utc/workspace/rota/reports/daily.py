"""Incidents per calendar day, used by the nightly export."""
from __future__ import annotations

from collections import Counter
from datetime import date

from rota.clock import stamp
from rota.models import Incident
from rota.util.dates import in_day


def incident_day(incident: Incident) -> str:
    return incident.opened.date().isoformat()


def incidents_by_day(incidents: list[Incident]) -> dict[str, int]:
    counts = Counter(incident_day(i) for i in incidents)
    return dict(sorted(counts.items()))


def incidents_on(incidents: list[Incident], day: date) -> list[Incident]:
    return [i for i in incidents if in_day(i.opened, day)]


def daily_rows(incidents: list[Incident]) -> list[dict]:
    """One row per day with incidents: the day, the count, the first opened and the last resolved time."""
    rows = []
    for day, count in incidents_by_day(incidents).items():
        group = [i for i in incidents if incident_day(i) == day]
        resolved = [i.resolved for i in group if i.resolved is not None]
        rows.append({
            "date": day,
            "incidents": count,
            "first_opened": stamp(min(i.opened for i in group)),
            "last_resolved": stamp(max(resolved)) if resolved else "",
        })
    return rows
