"""Rows for the finance CSV export, one per invoice."""
from ..invoice import totals

COLUMNS = ["invoice_id", "customer_id", "region", "subtotal", "discount", "coupon", "tax", "total"]
MONEY_COLUMNS = ("subtotal", "discount", "coupon", "tax", "total")


def rows(invoices):
    out = []
    for inv in invoices:
        t = totals(inv)
        row = {"invoice_id": inv.invoice_id, "customer_id": inv.customer_id, "region": inv.region}
        row.update({k: t[k] for k in MONEY_COLUMNS})
        out.append(row)
    return out
