"""Writes export rows as CSV for the finance team's ledger import."""
import csv

from .rows import COLUMNS, MONEY_COLUMNS


def write_csv(rows, fh):
    writer = csv.writer(fh, lineterminator="\n")
    writer.writerow(COLUMNS)
    for row in rows:
        writer.writerow([f"{row[c]:.2f}" if c in MONEY_COLUMNS else row[c] for c in COLUMNS])
