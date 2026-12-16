"""Reads the call log the phone vendor drops in data/inbound/.

The vendor writes one row per call with the site's wall clock time in US style
(for example 01/12/2026 11:41 PM).
"""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from rota.config import ROOT

VENDOR_FORMAT = "%m/%d/%Y %I:%M %p"
DEFAULT_PATH = ROOT / "data" / "inbound" / "phone_feed.csv"


def read_feed(path: Path = DEFAULT_PATH) -> list[dict]:
    calls = []
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            calls.append({
                "caller": row["caller"],
                "at": datetime.strptime(row["time"].strip(), VENDOR_FORMAT),
                "minutes": int(row["minutes"]),
            })
    return sorted(calls, key=lambda c: c["at"])


def total_minutes(calls: list[dict]) -> int:
    return sum(c["minutes"] for c in calls)
