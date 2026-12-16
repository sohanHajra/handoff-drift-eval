"""JSON shapes returned by the billing API."""
from ..regions import display_name

TOTAL_KEYS = ("subtotal", "discount", "coupon", "tax", "total")


def invoice_to_dict(inv, totals):
    return {
        "invoice_id": inv.invoice_id,
        "customer_id": inv.customer_id,
        "region": display_name(inv.region),
        "lines": [{"description": line.description, "amount": round(line.amount, 2)} for line in inv.lines],
        **{k: round(totals[k], 2) for k in TOTAL_KEYS},
    }
