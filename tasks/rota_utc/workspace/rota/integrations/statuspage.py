"""Body for scheduling a maintenance window on the status page. Its API takes epoch milliseconds."""
from __future__ import annotations

import time
from datetime import datetime

from rota import config


def epoch_ms(dt: datetime) -> int:
    return int(time.mktime(dt.timetuple())) * 1000


def maintenance_payload(start: datetime, end: datetime, note: str) -> dict:
    if end <= start:
        raise ValueError("window must end after it starts")
    settings = config.statuspage()
    return {
        "page": settings["page_id"],
        "component": settings["component"],
        "starts_at_ms": epoch_ms(start),
        "ends_at_ms": epoch_ms(end),
        "note": note,
    }
