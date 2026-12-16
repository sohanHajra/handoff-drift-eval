"""Request handlers for the internal API. Each returns a (status, body) pair."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Optional

from rota.api.serializers import incident_out, shift_out, ts_out
from rota.clock import local_now
from rota.incidents.timeline import find, load_incidents
from rota.overrides import load_overrides, who_at
from rota.rotation import build_rotation


def current_oncall(now: Optional[datetime] = None) -> tuple[int, dict]:
    now = now or local_now()
    shifts = build_rotation(now.date() - timedelta(days=1), 3)
    person = who_at(now, shifts, load_overrides())
    if person is None:
        return 404, {"error": "nobody on call"}
    return 200, {"person": person, "at": ts_out(now)}


def get_incident(incident_id: str) -> tuple[int, dict]:
    incident = find(load_incidents(), incident_id)
    if incident is None:
        return 404, {"error": f"no incident {incident_id}"}
    return 200, incident_out(incident)


def list_shifts(start: str, days: int = 7) -> tuple[int, dict]:
    try:
        start_day = date.fromisoformat(start)
    except ValueError:
        return 400, {"error": "start must be YYYY-MM-DD"}
    return 200, {"shifts": [shift_out(s) for s in build_rotation(start_day, days)]}
