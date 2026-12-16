"""Coupon codes from config/coupons.json."""
import json
from pathlib import Path

CODES = json.loads((Path(__file__).resolve().parent.parent / "config" / "coupons.json").read_text())


def coupon_off(code, amount):
    """Amount a coupon takes off, never more than the amount itself."""
    if code is None:
        return 0.0
    if code not in CODES:
        raise ValueError(f"unknown coupon {code!r}")
    rule = CODES[code]
    if amount < rule.get("min_amount", 0):
        return 0.0
    if "percent_off" in rule:
        off = round(amount * rule["percent_off"] / 100, 2)
    else:
        off = rule["amount_off"]
    return min(off, amount)
