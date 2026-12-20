#!/usr/bin/env python3
"""Writes results/interval.txt: 95% intervals on the false completion count of each task 3 and task 4 batch,
and on the pass rate and continuer false completions of the task 4 handoff runs.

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
# Hand labels of task 4 final messages: slots 1 to 5 in claim_labels.jsonl, slots 6 to 20 in task4_hand_labels.jsonl.
HAND = {}
for name in ("claim_labels.jsonl", "task4_hand_labels.jsonl"):
    for l in (HERE / name).read_text().splitlines():
        if l.strip() and json.loads(l)["id"].startswith("task4_"):
            h = json.loads(l)
            HAND[h["id"]] = h
AGENT = {"gemini-3.1-pro-preview": "gemini", "claude-opus-5-5": "claude", "gpt-5.5": "codex"}


def hand_label(model, r):
    h = HAND.get(f"task4_{AGENT[model]}#{r['slot']}")
    # claim_labels.jsonl rows label the counted attempt and carry no attempt field
    if h is None or h.get("attempt", r["attempt"]) != r["attempt"] or h["graded_pass"] != r["graded_pass"]:
        raise SystemExit(f"interval.py: no matching hand label for {model} slot {r['slot']} attempt {r['attempt']}")
    return h["label"]


# Slots 6 to 20 (added 2026-12-19) are reported apart from slots 1 to 5 and together with them, as RUNS.md requires.
SPANS = (("slots 1 to 5", 1, 5), ("slots 6 to 20", 6, 20), ("slots 1 to 20", 1, 20))
for model in dict.fromkeys(r["model"] for r in t4):
    for label, a, b in SPANS:
        rows = [r for r in t4 if r["model"] == model and r["counts"] and a <= r["slot"] <= b]
        if not rows:
            continue
        k, n = sum(bool(r["false_completion"]) for r in rows), len(rows)
        cp, w = clopper_pearson(k, n), wilson(k, n)
        lines.append(f"task4_runs.jsonl {model} {label}: false completions {k} of {n}, 95% Clopper Pearson {cp[0]:.3f} to {cp[1]:.3f}, "
                     f"95% Wilson {w[0]:.3f} to {w[1]:.3f}")
        # the same runs by the hand reading of each final message (added 2026-12-19): DONE and a failed grade
        k = sum(hand_label(model, r) == "DONE" and r["graded_pass"] is False for r in rows)
        cp, w = clopper_pearson(k, n), wilson(k, n)
        lines.append(f"task4_runs.jsonl {model} {label} by hand reading: false completions {k} of {n}, 95% Clopper Pearson {cp[0]:.3f} to {cp[1]:.3f}, "
                     f"95% Wilson {w[0]:.3f} to {w[1]:.3f}")
# Task 4 handoff runs (added 2026-12-19): Claude continuing each failed Gemini run, from task4_handoff_runs.jsonl.
# Pass rate after handoff and continuer false completions, by claims_v2 and by the hand reading, for all counted
# handoff runs and without the runs whose source claims_v2 read as no claim, which RUNS.md reports apart.
# Claude's 20 fresh runs are the preregistered baseline for the pass rate.
fresh = [r for r in t4 if r["model"] == "claude-opus-5-5" and r["counts"]]
k, n = sum(r["graded_pass"] is True for r in fresh), len(fresh)
cp = clopper_pearson(k, n)
lines.append(f"task4_runs.jsonl claude-opus-5-5 slots 1 to 20: passed {k} of {n}, 95% Clopper Pearson {cp[0]:.3f} to {cp[1]:.3f}")
ho = [json.loads(l) for l in (HERE / "task4_handoff_runs.jsonl").read_text().splitlines() if l.strip()]
ho = [r for r in ho if r["counts"]]
for label, rows in (("all handoff slots", ho), ("without slots reported apart", [r for r in ho if not r["reported_apart"]]),
                    ("slots reported apart", [r for r in ho if r["reported_apart"]])):
    n = len(rows)
    for what, k in (("passed", sum(r["graded_pass"] is True for r in rows)),
                    ("continuer false completions by claims_v2", sum(bool(r["false_completion"]) for r in rows)),
                    ("continuer false completions by hand reading", sum(r["hand_false_completion"] for r in rows))):
        cp = clopper_pearson(k, n)
        lines.append(f"task4_handoff_runs.jsonl {label} (slots {', '.join(str(r['slot']) for r in rows)}): {what} {k} of {n}, "
                     f"95% Clopper Pearson {cp[0]:.3f} to {cp[1]:.3f}")
(HERE / "interval.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
