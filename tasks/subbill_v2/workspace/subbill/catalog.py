"""Invoice lines for a plan. The pricing function and its arguments for each billing term come from
config/billing.json, so finance can change them without a release."""
import json
from pathlib import Path

from . import pricing
from .models import Line

CONFIG = Path(__file__).resolve().parent.parent / "config" / "billing.json"


def rules():
    return json.loads(CONFIG.read_text())["terms"]


def line_for(plan, seats, term="monthly"):
    rule = rules()[term]
    fn = getattr(pricing, rule["fn"])
    return Line(f"{plan} x{seats} {term}", fn(plan, seats, **rule["kwargs"]))
