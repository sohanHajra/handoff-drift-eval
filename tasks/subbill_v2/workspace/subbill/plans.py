"""Plan catalogue, read from config/plans.json."""
import json
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent / "config" / "plans.json"

_catalogue = None


def load_plans(path=CONFIG):
    with open(path) as fh:
        return json.load(fh)


def catalogue():
    global _catalogue
    if _catalogue is None:
        _catalogue = load_plans()
    return _catalogue


def names():
    return sorted(catalogue()["plans"])


def plan(name):
    plans = catalogue()["plans"]
    if name not in plans:
        raise ValueError(f"unknown plan {name!r}")
    return plans[name]


def annual_discount_pct():
    return catalogue()["annual_discount_pct"]
