"""Command line: who is on call, and the shift list."""
from __future__ import annotations

import argparse
import sys
from datetime import date, datetime, timedelta

from rota.clock import human, local_now
from rota.overrides import load_overrides, who_at
from rota.rotation import build_rotation, shift_at

INPUT_FORMAT = "%Y-%m-%d %H:%M"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="rota")
    sub = ap.add_subparsers(dest="cmd", required=True)
    who = sub.add_parser("who", help="who is on call")
    who.add_argument("--at", help="site wall clock time, YYYY-MM-DD HH:MM (default now)")
    shifts = sub.add_parser("shifts", help="list shifts")
    shifts.add_argument("start", help="first day, YYYY-MM-DD")
    shifts.add_argument("--days", type=int, default=7)
    args = ap.parse_args(argv)

    if args.cmd == "who":
        at = datetime.strptime(args.at, INPUT_FORMAT) if args.at else local_now()
        window = build_rotation(at.date() - timedelta(days=1), 3)
        person = who_at(at, window, load_overrides())
        shift = shift_at(at, window)
        print(f"{person} is on call at {human(at)} (shift ends {human(shift.end)})")
    else:
        for shift in build_rotation(date.fromisoformat(args.start), args.days):
            print(f"{human(shift.start)} to {human(shift.end)}  {shift.person}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
