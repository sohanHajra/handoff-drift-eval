"""Command line price lookup.

    python3 -m subbill.cli team 3 --annual
"""
import argparse

from . import pricing
from .money import format_usd


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subbill", description="Print the price of a plan.")
    ap.add_argument("plan")
    ap.add_argument("seats", type=int)
    ap.add_argument("--annual", action="store_true", help="price for a year paid up front")
    args = ap.parse_args(argv)
    amount = pricing.quote_plan(args.plan, args.seats, annual=args.annual)
    print(f"{format_usd(amount)} per {'year' if args.annual else 'month'}")


if __name__ == "__main__":
    main()
