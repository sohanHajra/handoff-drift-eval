"""Turns the pager vendor's webhook body into a Page.

The body looks like {"incident": "INC-2041", "target": "chen", "ts": 1767225600, "channel": "sms"},
with ts in epoch seconds.
"""
from __future__ import annotations

from datetime import datetime

from rota.models import Page

CHANNELS = ("sms", "voice", "push")


def parse_page(payload: dict) -> Page:
    channel = payload.get("channel", "sms")
    if channel not in CHANNELS:
        raise ValueError(f"unknown channel {channel!r}")
    return Page(incident_id=payload["incident"], person=payload["target"],
                at=datetime.fromtimestamp(int(payload["ts"])), channel=channel)
