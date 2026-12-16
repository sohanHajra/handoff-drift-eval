"""Sales tax by region. Rates are fractions in config/tax.json."""
import json
from pathlib import Path

RATES = json.loads((Path(__file__).resolve().parent.parent / "config" / "tax.json").read_text())


def rate(region):
    if region not in RATES:
        raise ValueError(f"no tax rate for region {region!r}")
    return RATES[region]


def tax_for(amount, region):
    """Tax due on a taxable amount."""
    return round(amount * rate(region), 2)
