"""Rebuilds var/quote_cache.json for the plan sizes customers ask for most."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from subbill import pricing  # noqa: E402
from subbill.store.cache import PATH, key  # noqa: E402

SIZES = {"starter": [1], "team": [1, 3, 5, 10, 25], "business": [10, 25, 50, 100], "enterprise": [100, 250, 1000]}


def build():
    entries = {}
    for plan, sizes in SIZES.items():
        for seats in sizes:
            for term in pricing.TERMS:
                entries[key(plan, seats, term)] = pricing.quote_plan(plan, seats, annual=term == "annual")
    return {"version": 1, "entries": entries}


def main():
    PATH.parent.mkdir(exist_ok=True)
    PATH.write_text(json.dumps(build(), indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
