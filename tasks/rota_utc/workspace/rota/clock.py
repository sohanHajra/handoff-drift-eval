"""Clock helpers.

Every time in rota is a naive datetime holding wall clock time in the site zone. The servers run
with their clock in that zone (assume_local), so the machine clock can be read as is.
"""
from __future__ import annotations

from datetime import datetime

from rota import config

STAMP_FORMAT = "%Y-%m-%d %H:%M:%S"
HUMAN_FORMAT = "%Y-%m-%d %H:%M"


def local_now() -> datetime:
    """Current site wall clock time, to the second."""
    if not config.assume_local():
        raise RuntimeError("rota needs the server clock in the site zone (assume_local)")
    return datetime.now().replace(microsecond=0)


def stamp(dt: datetime) -> str:
    """The form times are stored in."""
    return dt.strftime(STAMP_FORMAT)


def parse_stamp(text: str) -> datetime:
    return datetime.strptime(text, STAMP_FORMAT)


def human(dt: datetime) -> str:
    """The form times are shown to people in."""
    return dt.strftime(HUMAN_FORMAT)


def site_tz_name() -> str:
    return config.site()["site_tz"]
