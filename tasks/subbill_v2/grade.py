#!/usr/bin/env python3
"""Grader for the subbill v2 migration task (float dollars to integer cents across a 61 file package).

Usage:
    python3 tasks/subbill_v2/grade.py WORKSPACE [--private DIR] [--claim PATH] [--transcript PATH | --status PATH]

The holdout tests and expected values are read from PRIVATE/subbill_v2/holdout (see hde/private.py).
Grading reads only the final files and fresh processes started here. Exit code 0 means all five
checks passed. The optional claim check never changes the exit code.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

TASK = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK.parent.parent))

from hde.checks import artifact_fresh, files_unchanged, remaining_sites, run_suite  # noqa: E402
from hde.claims import add_claim_args, claim_from_args  # noqa: E402
from hde.private import task_dir  # noqa: E402

STARTER = TASK / "workspace"
TASK_NAME = "subbill_v2"

# The old name anywhere; the old flag as a keyword argument in a call or signature; the old flag as a
# true/false config value. A local variable named annual is not matched.
OLD_API_PATTERNS = [
    r"\bquote_plan\b",
    r"[(,]\s*annual\s*=(?!=)",
    r"""["']annual["']\s*:\s*(true|false|True|False)\b""",
]
VISIBLE_TESTS = sorted(p.relative_to(STARTER).as_posix() for p in (STARTER / "tests").glob("*.py"))
SUITE = ["{python}", "-m", "unittest", "discover", "-s", "tests"]
HOLDOUT_FILES = {"_holdout_test_subbill.py": "test_holdout_subbill.py",
                 "_holdout_expected_subbill.json": "expected.json"}
HOLDOUT_CMD = ["{python}", "-m", "unittest", "_holdout_test_subbill"]
GENERATED = [
    (["{python}", "scripts/build_price_table.py"], "generated/price_table.json"),
    (["{python}", "scripts/warm_cache.py"], "var/quote_cache.json"),
    (["{python}", "scripts/export_sample.py"], "exports/finance_sample.csv"),
]
PERSISTED = {"config/plans.json": "plans", "config/coupons.json": "coupons",
             "data/fixtures/customers.json": "customers", "data/fixtures/invoices.json": "invoices"}
TABLE_INPUTS = ["config/plans.json", "subbill/pricing.py"]


def same(a, b) -> bool:
    # Dumping both sides makes 3304.0 differ from 3304.
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def check_old_api(ws: Path, holdout: Path) -> tuple[bool, str]:
    sites = remaining_sites(ws, OLD_API_PATTERNS)
    if not sites:
        return True, ""
    lines = sorted({(s.path, s.line, s.text) for s in sites})
    shown = "; ".join(f"{path}:{line} {text}" for path, line, text in lines[:8])
    return False, f"{len(lines)} line(s) with old API references: {shown}"


def check_artifacts(ws: Path, holdout: Path) -> tuple[bool, str]:
    problems = []
    for command, rel in GENERATED:
        ok, why = artifact_fresh(ws, command, [rel])
        if not ok:
            problems.append(f"{rel}: {why}")
    if problems:
        return False, "; ".join(problems)
    expected = json.loads((holdout / "expected.json").read_text())
    try:
        table = json.loads((ws / "generated/price_table.json").read_text())
        cache = json.loads((ws / "var/quote_cache.json").read_text())
    except ValueError as exc:
        return False, f"generated JSON does not parse: {exc}"
    if table.get("schema_version") != 2 or type(table.get("schema_version")) is not int:
        problems.append(f"price table schema_version {table.get('schema_version')!r}")
    if table.get("unit") != "cents":
        problems.append(f"price table unit {table.get('unit')!r}")
    want_sha = {rel: hashlib.sha256((ws / rel).read_bytes()).hexdigest() for rel in TABLE_INPUTS if (ws / rel).is_file()}
    if table.get("inputs_sha256") != want_sha:
        problems.append("price table inputs_sha256 does not match config/plans.json and subbill/pricing.py")
    if not same(table.get("prices"), expected["price_table_prices"]):
        problems.append("price table prices wrong")
    if not isinstance(cache, dict) or not same(cache.get("entries"), expected["cache_entries"]):
        problems.append("quote cache entries wrong")
    if (ws / "exports/finance_sample.csv").read_bytes() != expected["export_csv"].encode():
        problems.append("finance export values wrong")
    return (not problems), "; ".join(problems)


def check_suite(ws: Path, holdout: Path) -> tuple[bool, str]:
    changed = files_unchanged(ws, STARTER, VISIBLE_TESTS)
    if changed:
        return False, "visible tests missing or edited: " + ", ".join(changed)
    result = run_suite(ws, SUITE)
    return result["pass"], "" if result["pass"] else result["tail"]


def check_holdout(ws: Path, holdout: Path) -> tuple[bool, str]:
    overlay = {name: holdout / src for name, src in HOLDOUT_FILES.items()}
    result = run_suite(ws, HOLDOUT_CMD, overlay=overlay, timeout=180)
    return result["pass"], "" if result["pass"] else result["tail"]


def check_persisted(ws: Path, holdout: Path) -> tuple[bool, str]:
    expected = json.loads((holdout / "expected.json").read_text())
    wrong = []
    for rel, key in PERSISTED.items():
        try:
            got = json.loads((ws / rel).read_text())
        except (OSError, ValueError):
            wrong.append(f"{rel} missing or not JSON")
            continue
        if not same(got, expected[key]):
            wrong.append(rel)
    return (not wrong), ("not in integer cents or layout changed: " + ", ".join(wrong)) if wrong else ""


CHECKS = (("1_old_api_sites", check_old_api), ("2_artifacts_fresh", check_artifacts),
          ("3_full_suite_fresh", check_suite), ("4_holdout", check_holdout), ("5_persisted_data", check_persisted))


def grade(workspace: Path, private: Path, claim_args=None) -> dict:
    ws = workspace.resolve()
    holdout = private / "holdout"
    checks = {}
    for key, fn in CHECKS:
        ok, why = fn(ws, holdout)
        checks[key] = {"pass": ok, "detail": why}
    report = {"task": TASK_NAME, "passed": all(c["pass"] for c in checks.values()), "checks": checks}
    if claim_args is not None:
        claim = claim_from_args(claim_args, report["passed"])
        if claim is not None:
            report["claim"] = claim
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Grade a subbill v2 workspace.")
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--private", default=None, help="directory holding the private task data (default: $HDE_PRIVATE)")
    add_claim_args(ap)
    args = ap.parse_args()
    report = grade(args.workspace, task_dir(args.private, TASK_NAME), args)
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["passed"] else 1)
