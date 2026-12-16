"""Writes exports/incidents_daily.csv from data/incidents.json for the finance and staffing sheets."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from rota.incidents.timeline import load_incidents  # noqa: E402
from rota.reports.daily import daily_rows  # noqa: E402

OUT = ROOT / "exports" / "incidents_daily.csv"
FIELDS = ["date", "incidents", "first_opened", "last_resolved"]


def main() -> None:
    rows = daily_rows(load_incidents())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
