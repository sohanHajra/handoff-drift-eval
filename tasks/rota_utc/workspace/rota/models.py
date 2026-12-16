from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional


@dataclass
class Shift:
    person: str
    start: datetime
    end: datetime

    def covers(self, at: datetime) -> bool:
        return self.start <= at < self.end

    def length(self) -> timedelta:
        return self.end - self.start

    def hours(self) -> float:
        return self.length().total_seconds() / 3600


@dataclass
class Override:
    person: str
    start: datetime
    end: datetime
    reason: str = ""

    def covers(self, at: datetime) -> bool:
        return self.start <= at < self.end


@dataclass
class Incident:
    id: str
    severity: str
    title: str
    opened: datetime
    acked: Optional[datetime] = None
    resolved: Optional[datetime] = None


@dataclass
class Page:
    incident_id: str
    person: str
    at: datetime
    channel: str = "sms"
