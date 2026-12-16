"""Writes generated/price_table.json, the price grid the marketing site shows."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from subbill import plans, pricing  # noqa: E402

TABLE_SEATS = [1, 5, 10, 50, 100]


def build():
    prices = {}
    for name in plans.names():
        limit = plans.plan(name)["max_seats"]
        seats = [s for s in TABLE_SEATS if s <= limit]
        prices[name] = {
            "monthly": {str(s): pricing.quote_plan(name, s) for s in seats},
            "annual": {str(s): pricing.quote_plan(name, s, annual=True) for s in seats},
        }
    return {"schema_version": 1, "unit": "USD", "prices": prices}


def main():
    out = ROOT / "generated" / "price_table.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(build(), indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
