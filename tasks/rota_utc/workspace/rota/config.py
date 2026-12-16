"""Reads the JSON settings under config/ (or ROTA_CONFIG_DIR)."""
from __future__ import annotations

import json
import os
from datetime import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def config_dir() -> Path:
    raw = os.environ.get("ROTA_CONFIG_DIR")
    if not raw:
        return ROOT / "config"
    path = Path(raw)
    return path if path.is_absolute() else ROOT / path


def _load(name: str) -> dict:
    with open(config_dir() / name) as fh:
        return json.load(fh)


def site() -> dict:
    return _load("site.json")


def rotation() -> dict:
    return _load("rotation.json")


def sla() -> dict:
    return _load("sla.json")


def retention() -> dict:
    return _load("retention.json")


def statuspage() -> dict:
    return _load("statuspage.json")


def assume_local() -> bool:
    """True when the server clock runs in the site zone. ROTA_ASSUME_LOCAL overrides the config value."""
    env = os.environ.get("ROTA_ASSUME_LOCAL")
    if env is not None:
        return env.strip().lower() not in ("", "0", "false", "no")
    return bool(site().get("assume_local", False))


def handoff_time() -> time:
    """The daily handoff, site wall clock."""
    hours, minutes = site()["handoff_local"].split(":")
    return time(int(hours), int(minutes))


def quiet_hours() -> tuple[int, int]:
    """Start and end hour of the quiet window, site wall clock. The window wraps past midnight."""
    window = site()["quiet_hours"]
    return int(window["start"]), int(window["end"])
