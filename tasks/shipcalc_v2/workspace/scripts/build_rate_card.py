"""Writes generated/rate_card.json from the rate tables in shipcalc/rates.py."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shipcalc import rates  # noqa: E402

WEIGHTS_G = [100, 250, 500, 1000, 2500]


def build():
    card = {}
    for zone in sorted(rates.BASE_CENTS):
        card[zone] = {
            "standard": {str(w): rates.quote(w, zone) for w in WEIGHTS_G},
            "express": {str(w): rates.quote(w, zone, express=True) for w in WEIGHTS_G},
        }
    return {"schema_version": 1, "unit": "usd", "rates": card}


def main():
    out = ROOT / "generated" / "rate_card.json"
    out.write_text(json.dumps(build(), indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
