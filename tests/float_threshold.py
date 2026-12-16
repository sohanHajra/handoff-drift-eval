#!/usr/bin/env python3
"""Samples fees within 0.0001 cent of a .5 tie and counts where float division plus round()
disagrees with decimal half to even, below and above 2^40 cents."""
import random
from decimal import Decimal, ROUND_HALF_EVEN


def dec(n: int) -> int:
    return int((Decimal(n) / Decimal(10000)).quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


random.seed(0)
below = [s * (random.randrange(1, 2**40) * 10000 + r) for _ in range(200000) for r in (4999, 5000, 5001) for s in (1, -1)]
above = [random.randrange(2**40, 2**41) * 10000 + r for _ in range(200000) for r in (4999, 5001)]
for label, cases in (("fee below 2^40 cents", below), ("fee in [2^40, 2^41) cents", above)):
    bad = sum(dec(n) != round(n / 10000) for n in cases)
    print(f"{label}: {bad} of {len(cases)} near ties disagree")
