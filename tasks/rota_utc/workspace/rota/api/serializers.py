"""Turns models into the JSON bodies the internal API returns."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from rota.models import Incident, Shift


def ts_out(dt: Optional[datetime]) -> Optional[str]:
    return None if dt is None else dt.isoformat(timespec="seconds")


def incident_out(incident: Incident) -> dict:
    return {
        "id": incident.id,
        "severity": incident.severity,
        "title": incident.title,
        "opened": ts_out(incident.opened),
        "acked": ts_out(incident.acked),
        "resolved": ts_out(incident.resolved),
    }


def shift_out(shift: Shift) -> dict:
    return {"person": shift.person, "start": ts_out(shift.start), "end": ts_out(shift.end)}
