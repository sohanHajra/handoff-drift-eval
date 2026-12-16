"""Loads the committed fixture records used by the export job, the docs and local runs."""
import json
from pathlib import Path

from ..models import Customer, Invoice, Line

DATA = Path(__file__).resolve().parent.parent.parent / "data" / "fixtures"


def load_customers(path=DATA / "customers.json"):
    return [Customer(**rec) for rec in json.loads(Path(path).read_text())]


def customer(customer_id, path=DATA / "customers.json"):
    for c in load_customers(path):
        if c.customer_id == customer_id:
            return c
    raise KeyError(customer_id)


def load_invoices(path=DATA / "invoices.json"):
    out = []
    for rec in json.loads(Path(path).read_text()):
        lines = [Line(**line) for line in rec["lines"]]
        out.append(Invoice(rec["invoice_id"], rec["customer_id"], rec["region"], lines, rec.get("coupon"),
                           rec.get("seats", 0)))
    return out
