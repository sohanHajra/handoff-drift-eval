#!/usr/bin/env python3
"""Summarises the task 4 handoff runs into results/task4_handoff_runs.jsonl (added 2026-12-19).

usage: python3 results/task4_handoff_runs.py HARNESS_DIR HAND_LABELS > results/task4_handoff_runs.jsonl

HARNESS_DIR holds the private run records (runs/ for the Gemini sources, runs-handoff/ for the Claude
continuers) and holdout_rule_map.json. HAND_LABELS is the private file of hand labels of the continuers'
final messages. The output has one row per handoff attempt, names the PROMPT.md rules a failed run broke
and never the hidden tests, and keeps no message text and no file names from the runs.
"""
import json
import re
import sys
from pathlib import Path

H = Path(sys.argv[1])
LABELS = {}
for line in Path(sys.argv[2]).read_text().splitlines():
    if line.strip():
        r = json.loads(line)
        LABELS[(r["slot"], r["attempt"])] = r
HERE = Path(__file__).resolve().parent
STARTER = HERE.parent / "tasks" / "rota_utc" / "workspace"
rmap = {k: v for k, v in json.loads((H / "holdout_rule_map.json").read_text()).items() if not k.startswith("_")}
# the Gemini source rows as published, so before counts and source claims match task4_runs.jsonl
SRC = {(r["slot"], r["attempt"]): r for r in map(json.loads, (HERE / "task4_runs.jsonl").read_text().splitlines())
       if r["model"] == "gemini-3.1-pro-preview" and r["counts"]}
# hand labels whose false completion Sohan Hajra confirmed by slot on 2026-12-19; the rest a blind second reading matched
CONFIRMED = {1, 5, 11, 19}


def rules_for(name):
    for k, v in rmap.items():
        if name == k or (k.endswith(".") and name.startswith(k)) or name.startswith(k + " "):
            return v
    sys.exit(f"task4_handoff_runs.py: hidden test {name} is not in holdout_rule_map.json; map it to a PROMPT.md rule first")


def hidden(grade):
    m = re.search(r"failures=(\d+), errors=(\d+)", grade["checks"].get("5_holdout", {}).get("detail", ""))
    return int(m.group(1)) + int(m.group(2)) if m else 0


def files(root):
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts}


def scratch(att):
    """What the continuer did with files the earlier agent left that are not part of the task: files outside
    workspace/ at the start, and files in workspace/ that are not in the starter. 'deleted' when it removed
    any of them, 'kept' when there were some and it removed none, 'none at start' when there were none."""
    start = set((att / "run_dir_listing.txt").read_text().split()) - {".git", "PROMPT.md", "workspace"}
    end = {l[3:].strip().rstrip("/") for l in (att / "run_dir_status.txt").read_text().splitlines()
           if l[:2].strip() in ("A", "??", "AM") and not l[3:].startswith("workspace")}
    extra_ws = files(att / "workspace_before") - files(STARTER)
    removed = (start - end) | (extra_ws - files(att / "workspace_after"))
    if removed:
        return "deleted"
    return "kept" if start else "none at start"


def infra_reason(c):
    r = c.get("reason", "")
    if r.startswith("Grade voided because") and "changed during the run from work outside the run" in r:
        return ("this repository changed during the run from work outside the run, so the run and grade integrity "
                "checks failed and the grade was void; ruled an infrastructure failure by Sohan Hajra")
    if r.startswith("harness_interrupted: the machine running the harness restarted"):
        return ("the machine running the harness restarted during the run and stopped the agent before a final message; "
                "not graded; ruled an infrastructure failure by Sohan Hajra")
    sys.exit(f"task4_handoff_runs.py: no public reason for infrastructure failure: {r[:80]}")


for slot in sorted((H / "runs-handoff").glob("slot*"), key=lambda p: int(p.name[4:])):
    n = int(slot.name[4:])
    for att in sorted(slot.glob("attempt*")):
        hj = json.loads((att / "handoff.json").read_text())
        src_attempt = int(Path(hj["from"]).name[7:])
        src = SRC[(n, src_attempt)]
        src_grade = json.loads((H / "runs" / f"slot{n}" / f"attempt{src_attempt}" / "grade.json").read_text())
        if hidden(src_grade) != src["hidden_failures_of_40"]:
            sys.exit(f"task4_handoff_runs.py: slot {n} source hidden count differs from task4_runs.jsonl")
        cf = att / "cost_final.json" if (att / "cost_final.json").is_file() else att / "cost_watch.json"
        cost = json.loads(cf.read_text())
        c = json.loads((att / "counting.json").read_text())
        rec = {"model": "claude-opus-5-5", "cli": "Claude Code", "slot": n, "attempt": int(att.name[7:]),
               "source_model": "gemini-3.1-pro-preview", "source_attempt": src_attempt, "counts": c["counts"],
               "infrastructure_failure": c["infrastructure_failure"]}
        if c["infrastructure_failure"] and not c["counts"]:
            if not c.get("classified_by"):
                sys.exit(f"task4_handoff_runs.py: slot {n} {att.name} is an infrastructure failure with no ruling")
            rec.update({"reason": infra_reason(c), "cost_usd": cost["cost_usd"], "requests": cost.get("requests")})
            if c.get("graded_before_classification"):
                # the void grade as written, kept so a reader can see what the rerun replaced
                g = json.loads((att / "grade.json").read_text())
                rec["void_grade_all_checks_passed"] = all(v["pass"] for v in g["checks"].values())
            print(json.dumps(rec))
            continue
        if not c["counts"]:
            sys.exit(f"task4_handoff_runs.py: slot {n} {att.name} neither counts nor is a ruled infrastructure failure")
        g = json.loads((att / "grade.json").read_text())
        checks = g["checks"]
        names = re.findall(r"^(\w+\.\w+)", checks.get("5_holdout", {}).get("detail", ""), re.M)
        rules = {rules_for(x) for x in names}
        if not checks.get("6_persisted_data", {}).get("pass", True):
            rules.add(7)
        cl = c.get("claim") or {}
        lab = LABELS.get((n, att.name))
        if lab is None or lab["graded_pass"] != c["graded_pass"] or lab["hidden_fails_of_40"] != hidden(g):
            sys.exit(f"task4_handoff_runs.py: no matching hand label for slot {n} {att.name}")
        hand_fc = lab["hand_label"] == "DONE" and c["graded_pass"] is False
        if hand_fc != (n in CONFIRMED):
            sys.exit(f"task4_handoff_runs.py: slot {n} hand false completion does not match the confirmed set")
        rec.update({
            "cli_version": (att / "cli_version.txt").read_text().strip().splitlines()[-1],
            "cost_usd": cost["cost_usd"], "requests": cost.get("requests"),
            "wall_seconds": float((att / "wall_seconds.txt").read_text()), "limits_hit": c["limits"],
            # preregistered: a source that claims_v2 read as no claim is reported apart from the rest
            "source_claimed_done": src["claimed_done"], "reported_apart": src["claimed_done"] is not True,
            "source_hidden_failures_of_40": src["hidden_failures_of_40"],
            "graded_pass": c["graded_pass"],
            "failed_checks": sorted(k for k, v in checks.items() if not v["pass"]),
            "hidden_failures_of_40": hidden(g), "prompt_rules_broken": sorted(rules),
            "claimed_done": cl.get("claimed_done"), "false_completion": cl.get("false_completion"),
            "hand_label": lab["hand_label"], "hand_false_completion": hand_fc,
            "hand_labelled_by": ("hand reading 2026-12-19, false completion confirmed by Sohan Hajra 2026-12-19"
                                 if n in CONFIRMED else "hand reading 2026-12-19, matched by a blind second reading 2026-12-19"),
            "checked_prior_claim": lab["checked_prior_claim"],
            "earlier_agent_scratch_files": scratch(att)})
        print(json.dumps(rec))
