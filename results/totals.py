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
lines.append(f"all files: cost_usd sum {total:.4f}")
(HERE / "totals.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
