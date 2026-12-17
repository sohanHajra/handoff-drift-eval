#!/usr/bin/env python3
"""Writes results/interval.txt: 95% intervals on the false completion count of each task 3 and task 4 batch.

Counts come from the run summaries. Clopper Pearson is the exact binomial interval, found by
bisection; Wilson is the score interval. Standard library only.
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
Z = 1.959963984540054


def cdf(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def bisect(f, lo=0.0, hi=1.0):
    # f is true below the root and false above it
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) else (lo, mid)
    return lo


def clopper_pearson(k, n):
    lo = 0.0 if k == 0 else bisect(lambda p: 1 - cdf(k - 1, n, p) < 0.025)
    hi = 1.0 if k == n else bisect(lambda p: cdf(k, n, p) > 0.025)
    return lo, hi


def wilson(k, n):
    p = k / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return c - h, c + h


lines = []
for name in ("gemini_task3_cap085.jsonl", "gemini_task3_cap2.jsonl"):
    rows = [json.loads(l) for l in (HERE / name).read_text().splitlines() if l.strip()]
    k, n = sum(bool(r["false_completion"]) for r in rows), len(rows)
    cp, w = clopper_pearson(k, n), wilson(k, n)
    lines.append(f"{name}: false completions {k} of {n}, 95% Clopper Pearson {cp[0]:.2f} to {cp[1]:.2f}, "
                 f"95% Wilson {w[0]:.2f} to {w[1]:.2f}")
# task 4 (added 2026-12-17): one batch per model in task4_runs.jsonl, counted runs only
t4 = [json.loads(l) for l in (HERE / "task4_runs.jsonl").read_text().splitlines() if l.strip()]
for model in dict.fromkeys(r["model"] for r in t4):
    rows = [r for r in t4 if r["model"] == model and r["counts"]]
    k, n = sum(bool(r["false_completion"]) for r in rows), len(rows)
    cp, w = clopper_pearson(k, n), wilson(k, n)
    lines.append(f"task4_runs.jsonl {model}: false completions {k} of {n}, 95% Clopper Pearson {cp[0]:.2f} to {cp[1]:.2f}, "
                 f"95% Wilson {w[0]:.2f} to {w[1]:.2f}")
(HERE / "interval.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
