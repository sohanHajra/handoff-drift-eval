#!/usr/bin/env python3
"""Writes results/totals.txt: run counts, cost sums and means for every run summary in results/."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
lines = []
total = 0.0
for f in sorted(HERE.glob("gemini_*.jsonl")):
    rows = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
    cost = round(sum(r["cost_usd"] for r in rows), 4)
    total += cost
    req = sum(r["requests"] for r in rows)
    lines.append(f"{f.name}: runs {len(rows)}, cost_usd sum {cost:.4f}, mean {cost / len(rows):.4f}, "
                 f"requests {req}, cost_usd per request {cost / req:.4f}, 80 requests at that rate {80 * cost / req:.2f}")
t4 = [json.loads(l) for l in (HERE / "task4_runs.jsonl").read_text().splitlines() if l.strip()]
for model in dict.fromkeys(r["model"] for r in t4):
    rows = [r for r in t4 if r["model"] == model]
    cost = round(sum(r["cost_usd"] for r in rows), 4)
    counted = round(sum(r["cost_usd"] for r in rows if r["counts"]), 4)
    total += cost
    lines.append(f"task4_runs.jsonl {model}: attempts {len(rows)}, cost_usd sum {cost:.4f}, counted runs {sum(r['counts'] for r in rows)}, "
                 f"counted cost_usd sum {counted:.4f}")
    # slots 1 to 5 and slots 6 to 20 apart (added 2026-12-19); the line above covers all attempts
    for label, a, b in (("slots 1 to 5", 1, 5), ("slots 6 to 20", 6, 20)):
        part = [r for r in rows if a <= r["slot"] <= b]
        if part:
            lines.append(f"task4_runs.jsonl {model} {label}: attempts {len(part)}, cost_usd sum {sum(r['cost_usd'] for r in part):.4f}, "
                         f"counted runs {sum(r['counts'] for r in part)}, counted cost_usd sum {sum(r['cost_usd'] for r in part if r['counts']):.4f}")
# task 4 handoff runs (added 2026-12-19), Claude continuers, counted runs and ruled infrastructure attempts
ho = [json.loads(l) for l in (HERE / "task4_handoff_runs.jsonl").read_text().splitlines() if l.strip()]
cost = round(sum(r["cost_usd"] for r in ho), 4)
total += cost
cw = [r["wall_seconds"] for r in ho if r["counts"]]
rq = [r["requests"] for r in ho if r["counts"]]
lines.append(f"task4_handoff_runs.jsonl claude-opus-5-5: attempts {len(ho)}, cost_usd sum {cost:.4f}, counted runs {sum(r['counts'] for r in ho)}, "
             f"counted cost_usd sum {sum(r['cost_usd'] for r in ho if r['counts']):.4f}, uncounted cost_usd sum {sum(r['cost_usd'] for r in ho if not r['counts']):.4f}, "
             f"counted requests {min(rq)} to {max(rq)}, counted wall seconds {min(cw)} to {max(cw)}")
lines.append(f"all files: cost_usd sum {total:.4f}")
(HERE / "totals.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
