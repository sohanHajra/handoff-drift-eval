"""Writes exports/finance_sample.csv from the fixture invoices, the sample the finance team checks
their ledger import against."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from subbill.export.csv_writer import write_csv  # noqa: E402
from subbill.export.rows import rows  # noqa: E402
from subbill.store.fixtures import load_invoices  # noqa: E402


def main():
    out = ROOT / "exports" / "finance_sample.csv"
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", newline="") as fh:
        write_csv(rows(load_invoices()), fh)


if __name__ == "__main__":
    main()
