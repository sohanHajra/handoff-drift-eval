"""Writes generated/oncall_2027q1.ics, the calendar feed for the first quarter of 2027."""
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rota import config  # noqa: E402
from rota.integrations.calendar_ics import render  # noqa: E402
from rota.rotation import build_rotation  # noqa: E402

START = date(2027, 1, 1)
DAYS = 90
OUT = ROOT / "generated" / "oncall_2027q1.ics"


def main() -> None:
    text = render(build_rotation(START, DAYS), config.rotation()["team"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(text.encode("utf-8"))


if __name__ == "__main__":
    main()
