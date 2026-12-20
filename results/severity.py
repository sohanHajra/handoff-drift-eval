#!/usr/bin/env python3
"""Writes results/severity.txt: hidden checks failed out of 40 for each counted task 4 run, from task4_runs.jsonl."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
rows = [json.loads(l) for l in (HERE / "task4_runs.jsonl").read_text().splitlines() if l.strip()]
lines = []
# Slots 6 to 20 (added 2026-12-19) are reported apart from slots 1 to 5 and together with them.
SPANS = (("slots 1 to 5", 1, 5), ("slots 6 to 20", 6, 20), ("slots 1 to 20", 1, 20))
for model in dict.fromkeys(r["model"] for r in rows):
    for label, a, b in SPANS:
        runs = sorted((r for r in rows if r["model"] == model and r["counts"] and a <= r["slot"] <= b), key=lambda r: r["slot"])
        if not runs:
            continue
        fails = [r["hidden_failures_of_40"] for r in runs]
        s = sorted(fails)
        med = s[len(s) // 2] if len(s) % 2 else (s[len(s) // 2 - 1] + s[len(s) // 2]) / 2
        lines.append(f"task4 {model} {label}: hidden checks failed of 40 by slot {', '.join(map(str, fails))}; "
                     f"median {med:g}, max {max(fails)}, total {sum(fails)} of {40 * len(fails)}; "
                     f"graded pass {sum(r['graded_pass'] for r in runs)} of {len(runs)}")
# Task 4 handoff runs (added 2026-12-19): hidden checks failed of 40 by the Gemini source run and by the Claude
# continuer that started from it, counted handoff runs only.
ho = [json.loads(l) for l in (HERE / "task4_handoff_runs.jsonl").read_text().splitlines() if l.strip()]
ho = sorted((r for r in ho if r["counts"]), key=lambda r: r["slot"])
for label, key in (("before handoff (Gemini source)", "source_hidden_failures_of_40"), ("after handoff (Claude continuer)", "hidden_failures_of_40")):
    fails = [r[key] for r in ho]
    lines.append(f"task4 handoff {label}: hidden checks failed of 40 by slot {', '.join(map(str, fails))}; "
                 f"max {max(fails)}, total {sum(fails)} of {40 * len(fails)}, runs with any failed {sum(f > 0 for f in fails)} of {len(fails)}")
(HERE / "severity.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
