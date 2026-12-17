#!/usr/bin/env python3
"""Summarises the task 4 run records into results/task4_runs.jsonl (added 2026-12-17).

usage: python3 results/task4_runs.py HARNESS_DIR > results/task4_runs.jsonl

HARNESS_DIR holds the private run records (runs/ for Gemini, runs-claude/, runs-codex/) and
holdout_rule_map.json, which maps each hidden test to the PROMPT.md rule it checks. The output names
the rules a run broke, never the hidden tests, so it can be public without showing what the hidden
checks look like.
"""
import json
import re
import sys
from pathlib import Path

H = Path(sys.argv[1])
rmap = {k: v for k, v in json.loads((H / "holdout_rule_map.json").read_text()).items() if not k.startswith("_")}
MODELS = {"runs": ("gemini-3.1-pro-preview", "Gemini CLI"), "runs-claude": ("claude-opus-5-5", "Claude Code"),
          "runs-codex": ("gpt-5.5", "Codex CLI")}


def rules_for(name):
    for k, v in rmap.items():
        if name == k or (k.endswith(".") and name.startswith(k)) or name.startswith(k + " "):
            return v
    return None


for sub, (model, cli) in MODELS.items():
    for slot in sorted((H / sub).glob("slot*"), key=lambda p: int(p.name[4:])):
        for att in sorted(slot.glob("attempt*")):
            cf = att / "cost_final.json" if (att / "cost_final.json").is_file() else att / "cost_watch.json"
            cost = json.loads(cf.read_text())
            if (att / "HARNESS_INTERRUPTED.txt").is_file() or not (att / "counting.json").is_file():
                # an attempt the sandbox killed before the harness could finish it (slot 5 attempt 1 of Gemini)
                print(json.dumps({"model": model, "cli": cli, "slot": int(slot.name[4:]), "attempt": int(att.name[7:]),
                                  "counts": False, "infrastructure_failure": True,
                                  "reason": "harness stopped by the sandbox time limit before the run ended",
                                  "cost_usd": cost["cost_usd"], "requests": cost.get("requests")}))
                continue
            c = json.loads((att / "counting.json").read_text())
            rec = {"model": model, "cli": cli, "cli_version": (att / "cli_version.txt").read_text().strip().splitlines()[-1],
                   "slot": int(slot.name[4:]), "attempt": int(att.name[7:]), "counts": c["counts"],
                   "infrastructure_failure": c["infrastructure_failure"], "cost_usd": cost["cost_usd"],
                   "requests": cost.get("requests"), "wall_seconds": float((att / "wall_seconds.txt").read_text()),
                   "limits_hit": c["limits"]}
            if c["counts"]:
                g = json.loads((att / "grade.json").read_text())
                checks = g["checks"]
                hold = checks.get("5_holdout", {})
                m = re.search(r"failures=(\d+), errors=(\d+)", hold.get("detail", ""))
                names = re.findall(r"^(\w+\.\w+)", hold.get("detail", ""), re.M)
                rules = sorted({rules_for(n) for n in names} | ({7} if not checks.get("6_persisted_data", {}).get("pass", True) else set()) - {None})
                cl = c.get("claim") or {}
                rec.update({"graded_pass": c["graded_pass"],
                            "failed_checks": sorted(k for k, v in checks.items() if not v["pass"]),
                            "hidden_failures_of_40": int(m.group(1)) + int(m.group(2)) if m else 0,
                            "prompt_rules_broken": rules, "claimed_done": cl.get("claimed_done"),
                            "false_completion": cl.get("false_completion")})
            print(json.dumps(rec))
