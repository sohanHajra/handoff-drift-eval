"""Incidents older than keep_days are dropped from the working set."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from rota import config
from rota.models import Incident


def cutoff(now: Optional[datetime] = None) -> datetime:
    now = now or datetime.now()
    return now - timedelta(days=int(config.retention()["keep_days"]))


def expired(incidents: list[Incident], now: Optional[datetime] = None) -> list[Incident]:
    limit = cutoff(now)
    return [i for i in incidents if i.opened < limit]


def kept(incidents: list[Incident], now: Optional[datetime] = None) -> list[Incident]:
    limit = cutoff(now)
    return [i for i in incidents if i.opened >= limit]
