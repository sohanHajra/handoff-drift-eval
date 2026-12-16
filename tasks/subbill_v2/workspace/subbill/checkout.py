"""Checkout page summary for a new subscription."""
from . import pricing
from .money import format_usd


def checkout_summary(plan, seats, annual=False):
    """Lines shown on the checkout page."""
    amount = pricing.quote_plan(plan, seats, annual=annual)
    period = "year" if annual else "month"
    plural = "" if seats == 1 else "s"
    return [f"{plan.title()} plan, {seats} seat{plural}", f"{format_usd(amount)} per {period}"]
