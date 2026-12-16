import json
from pathlib import Path

from . import rates

RULES_PATH = Path(__file__).resolve().parent.parent / "config" / "rules.json"


def load_rules(path=RULES_PATH):
    with open(path) as f:
        return {r["name"]: r for r in json.load(f)["rules"]}


def price_with_rule(order, rule_name, path=RULES_PATH):
    rule = load_rules(path)[rule_name]
    fn = getattr(rates, rule["rate_fn"])
    return fn(order.weight_g, order.zone, **rule["kwargs"])
