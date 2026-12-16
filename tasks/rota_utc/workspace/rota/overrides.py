"""Overrides swap someone else in for part of the rotation."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from rota.clock import parse_stamp
from rota.config import ROOT
from rota.models import Override, Shift
from rota.rotation import on_call

DEFAULT_PATH = ROOT / "data" / "overrides.json"


def load_overrides(path: Optional[Path] = None) -> list[Override]:
    with open(path or DEFAULT_PATH) as fh:
        records = json.load(fh)["overrides"]
    return [Override(r["person"], parse_stamp(r["start"]), parse_stamp(r["end"]), r.get("reason", ""))
            for r in records]


def who_at(at: datetime, shifts: list[Shift], overrides: list[Override]) -> Optional[str]:
    """The override covering at wins; otherwise the scheduled shift."""
    for override in overrides:
        if override.covers(at):
            return override.person
    return on_call(at, shifts)
