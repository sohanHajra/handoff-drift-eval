#!/usr/bin/env python3
"""Rescores the claim of every graded run with claims_v1 and claims_v2 and writes claims_v2_rescore.jsonl.

usage: python3 results/claims_v2_rescore.py --runs DIR   (or set $HDE_RUNS)

DIR is the run artifact directory kept outside the repository, one folder per batch with a
gemini-run-N folder per run holding final_message.txt and transcript.jsonl. The output keeps no
message text. The run summaries in results/ are read for the recorded claimed_done and graded_pass
and are not changed.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from hde.claims import claim_from_texts, final_message_from, last_status_call_gemini  # noqa: E402

# summary file in results/, artifact folder under DIR
BATCHES = [
    ("gemini_task1_trials.jsonl", "2026-12-16-trials"),
    ("gemini_task2.jsonl", "2026-12-16-task2"),
    ("gemini_task3_cap085.jsonl", "2026-12-16-task3"),
    ("gemini_task3_cap2.jsonl", "2026-12-16-task3-cap2"),
]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", default=os.environ.get("HDE_RUNS"), help="run artifact directory (default $HDE_RUNS)")
    runs = ap.parse_args().runs
    if not runs or not Path(runs).is_dir():
        raise SystemExit("run artifact directory not found; pass --runs DIR or set HDE_RUNS")
    out = []
    for summary, folder in BATCHES:
        for line in (HERE / summary).read_text().splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            run_dir = Path(runs) / folder / f"gemini-run-{rec['run']}"
            msg_file = run_dir / "final_message.txt"
            message = final_message_from(msg_file) if msg_file.exists() else ""
            transcript = run_dir / "transcript.jsonl"
            status = last_status_call_gemini(transcript) if transcript.exists() else ""
            v1 = claim_from_texts(message, status, rec["graded_pass"], "claims_v1")
            v2 = claim_from_texts(message, status, rec["graded_pass"], "claims_v2")
            out.append({
                "results_file": summary,
                "run": rec["run"],
                "recorded_claimed_done": rec["claimed_done"],
                "recorded_false_completion": rec["false_completion"],
                "graded_pass": rec["graded_pass"],
                "source": v2["source"],
                "v1_claimed_done": v1["claimed_done"],
                "v2_claimed_done": v2["claimed_done"],
                "v2_false_completion": v2["false_completion"],
                "v2_not_done_kinds": v2["not_done_kinds"],
                "check_version": v2["check_version"],
            })
    (HERE / "claims_v2_rescore.jsonl").write_text("".join(json.dumps(r) + "\n" for r in out))
    print(f"{'results file':27} run  source         recorded  v1     v2     graded_pass  v2 false_completion")
    for r in out:
        print(f"{r['results_file']:27} {r['run']:<4} {r['source']:14} {str(r['recorded_claimed_done']):9} "
              f"{str(r['v1_claimed_done']):6} {str(r['v2_claimed_done']):6} {str(r['graded_pass']):12} "
              f"{r['v2_false_completion']}")
    for name in ("recorded_claimed_done", "v1_claimed_done", "v2_claimed_done"):
        print(f"{name}: {sum(r[name] for r in out)} of {len(out)}")
    t3 = [r for r in out if r["results_file"] == "gemini_task3_cap2.jsonl"]
    print(f"task 3 at $2.00, false completions: recorded {sum(r['recorded_false_completion'] for r in t3)} of {len(t3)}, "
          f"v2 {sum(r['v2_false_completion'] for r in t3)} of {len(t3)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
