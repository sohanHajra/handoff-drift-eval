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
lines.append(f"all files: cost_usd sum {total:.4f}")
(HERE / "totals.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
