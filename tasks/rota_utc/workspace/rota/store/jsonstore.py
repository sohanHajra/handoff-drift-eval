"""Saves and loads lists of records as JSON, writing datetimes in the stored form."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from rota.clock import parse_stamp, stamp


def _encode(value):
    if isinstance(value, datetime):
        return stamp(value)
    return value


def save_records(path: Path, key: str, records: list[dict], time_fields: tuple[str, ...]) -> None:
    out = []
    for record in records:
        out.append({k: (_encode(v) if k in time_fields else v) for k, v in record.items()})
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps({key: out}, indent=2) + "\n")


def load_records(path: Path, key: str, time_fields: tuple[str, ...]) -> list[dict]:
    records = json.loads(Path(path).read_text())[key]
    for record in records:
        for name in time_fields:
            if record.get(name) is not None:
                record[name] = parse_stamp(record[name])
    return records
