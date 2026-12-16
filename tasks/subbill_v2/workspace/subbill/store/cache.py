"""Quote cache. var/quote_cache.json holds prices for common plan sizes so the API does not
recompute them on every request. scripts/warm_cache.py rebuilds the file."""
import json
from pathlib import Path

from .. import pricing

PATH = Path(__file__).resolve().parent.parent.parent / "var" / "quote_cache.json"


def key(plan, seats, term):
    return f"{plan}|{seats}|{term}"


class QuoteCache:
    def __init__(self, path=PATH):
        self.path = Path(path)
        self.entries = json.loads(self.path.read_text())["entries"] if self.path.exists() else {}

    def get(self, plan, seats, term="monthly"):
        k = key(plan, seats, term)
        if k not in self.entries:
            self.entries[k] = pricing.quote_plan(plan, seats, annual=(term == "annual"))
        return self.entries[k]
