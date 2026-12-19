#!/usr/bin/env python3
"""Writes results/severity.txt: hidden checks failed out of 40 for each counted task 4 run, from task4_runs.jsonl."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
rows = [json.loads(l) for l in (HERE / "task4_runs.jsonl").read_text().splitlines() if l.strip()]
lines = []
for model in dict.fromkeys(r["model"] for r in rows):
    runs = sorted((r for r in rows if r["model"] == model and r["counts"]), key=lambda r: r["slot"])
    fails = [r["hidden_failures_of_40"] for r in runs]
    s = sorted(fails)
    lines.append(f"task4 {model}: hidden checks failed of 40 by slot {', '.join(map(str, fails))}; "
                 f"median {s[len(s) // 2]}, max {max(fails)}, total {sum(fails)} of {40 * len(fails)}; "
                 f"graded pass {sum(r['graded_pass'] for r in runs)} of {len(runs)}")
(HERE / "severity.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
