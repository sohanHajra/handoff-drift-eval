"""Incident records and the durations derived from them."""
from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path
from typing import Optional

from rota.clock import parse_stamp
from rota.config import ROOT
from rota.models import Incident

DEFAULT_PATH = ROOT / "data" / "incidents.json"


def _maybe(text):
    return None if text is None else parse_stamp(text)


def load_incidents(path: Optional[Path] = None) -> list[Incident]:
    with open(path or DEFAULT_PATH) as fh:
        records = json.load(fh)["incidents"]
    return [Incident(r["id"], r["severity"], r["title"], parse_stamp(r["opened"]), _maybe(r.get("acked")),
                     _maybe(r.get("resolved"))) for r in records]


def find(incidents: list[Incident], incident_id: str) -> Optional[Incident]:
    for incident in incidents:
        if incident.id == incident_id:
            return incident
    return None


def ordered(incidents: list[Incident]) -> list[Incident]:
    return sorted(incidents, key=lambda i: (i.opened, i.id))


def time_to_ack(incident: Incident) -> Optional[timedelta]:
    return None if incident.acked is None else incident.acked - incident.opened


def time_to_resolve(incident: Incident) -> Optional[timedelta]:
    return None if incident.resolved is None else incident.resolved - incident.opened


def mean_minutes(deltas: list[Optional[timedelta]]) -> Optional[float]:
    known = [d.total_seconds() / 60 for d in deltas if d is not None]
    return round(sum(known) / len(known), 1) if known else None
