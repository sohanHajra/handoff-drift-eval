"""Monthly figures for the general ledger. The ledger import takes integer cents."""
from ..invoice import totals


def revenue_by_region(invoices):
    """Revenue net of tax per region, in the ledger's unit."""
    out = {}
    for inv in invoices:
        t = totals(inv)
        out[inv.region] = out.get(inv.region, 0) + t["total"] - t["tax"]
    return {region: int(round(value * 100)) for region, value in sorted(out.items())}


def tax_collected(invoices):
    """Tax across all invoices, in the ledger's unit."""
    return int(round(sum(totals(inv)["tax"] for inv in invoices) * 100))
