"""Writes generated/rotation_2027q1.json, the published rotation for the first quarter of 2027."""
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rota import config  # noqa: E402
from rota.clock import stamp  # noqa: E402
from rota.rotation import build_rotation  # noqa: E402

START = date(2027, 1, 1)
DAYS = 90
OUT = ROOT / "generated" / "rotation_2027q1.json"


def main() -> None:
    shifts = build_rotation(START, DAYS)
    table = {
        "schema_version": 1,
        "team": config.rotation()["team"],
        "shifts": [{"person": s.person, "start": stamp(s.start), "end": stamp(s.end)} for s in shifts],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(table, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
