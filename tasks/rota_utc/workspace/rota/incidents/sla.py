"""Acknowledgement targets per severity."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from rota import config
from rota.models import Incident


def ack_deadline(incident: Incident) -> datetime:
    minutes = config.sla()["ack_minutes"][incident.severity]
    return incident.opened + timedelta(minutes=minutes)


def breached(incident: Incident, now: Optional[datetime] = None) -> bool:
    """True when the incident was acked late, or is still unacked past its deadline."""
    if incident.acked is not None:
        return incident.acked > ack_deadline(incident)
    now = now or datetime.now()
    return now > ack_deadline(incident)


def breaches(incidents: list[Incident], now: Optional[datetime] = None) -> list[str]:
    return [i.id for i in incidents if breached(i, now)]
