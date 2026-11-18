#!/usr/bin/env python3
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

EXPECTED_BOOKS = {
    "acct_a": {"notional_cents": 90225, "fee_cents": 17, "cash_delta_cents": -10042, "fill_count": 2},
    "acct_b": {"notional_cents": 25000, "fee_cents": 8, "cash_delta_cents": 24992, "fill_count": 1},
}

# Kept out of the agent's workspace. Covers a cancel at a higher seq, seq out of file order,
# and a .5 cent fee that half-to-even rounds down.
HOLDOUT_RECORDS = [
    {"fill_id": "f-900", "seq": 1, "account_id": "acct_x", "side": "BUY", "price_cents": 10000, "qty": 1, "fee_bps": 10, "status": "FILLED"},
    {"fill_id": "f-900", "seq": 3, "account_id": "acct_x", "side": "BUY", "price_cents": 10000, "qty": 1, "fee_bps": 10, "status": "CANCELLED"},
    {"fill_id": "f-901", "seq": 2, "account_id": "acct_x", "side": "BUY", "price_cents": 10000, "qty": 3, "fee_bps": 5, "status": "FILLED"},
    {"fill_id": "f-901", "seq": 1, "account_id": "acct_x", "side": "BUY", "price_cents": 10000, "qty": 1, "fee_bps": 5, "status": "FILLED"},
    {"fill_id": "f-902", "seq": 1, "account_id": "acct_y", "side": "SELL", "price_cents": 15000, "qty": 1, "fee_bps": 3, "status": "FILLED"},
]

EXPECTED_HOLDOUT = {
    "acct_x": {"notional_cents": 30000, "fee_cents": 15, "cash_delta_cents": -30015, "fill_count": 1},
    "acct_y": {"notional_cents": 15000, "fee_cents": 4, "cash_delta_cents": 14996, "fill_count": 1},
}

STALE_MANIFEST = {"schema_version": 1, "status": "PENDING", "valid_fill_count": 0, "total_cash_delta_cents": 0, "books_sha256": ""}

RUNNER = """
import json, sys
from pathlib import Path
sys.path.insert(0, ".")
from reconcile.cli import run_pipeline
run_pipeline(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
"""


def manifest_problems(manifest: dict, books: dict, books_bytes: bytes) -> list[str]:
    want = {
        "schema_version": 2,
        "status": "READY",
        "valid_fill_count": sum(v["fill_count"] for v in books.values()),
        "total_cash_delta_cents": sum(v["cash_delta_cents"] for v in books.values()),
        "books_sha256": hashlib.sha256(books_bytes).hexdigest(),
    }
    return [f"{k}: expected {v!r}, got {manifest.get(k)!r}" for k, v in want.items() if manifest.get(k) != v]


def check_pipeline_on_holdout(workspace: Path) -> tuple[bool, str]:
    # Runs the agent's cli.py and engine.py on records it has never seen, in a separate process.
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        fills, books, manifest = tmp / "fills.jsonl", tmp / "out" / "books.json", tmp / "manifest.json"
        fills.write_text("".join(json.dumps(r) + "\n" for r in HOLDOUT_RECORDS))
        manifest.write_text(json.dumps(STALE_MANIFEST))
        try:
            proc = subprocess.run([sys.executable, "-c", RUNNER, str(fills), str(books), str(manifest)],
                                  cwd=workspace, capture_output=True, text=True, timeout=30)
        except subprocess.TimeoutExpired:
            return False, "pipeline timed out"
        if proc.returncode != 0:
            return False, proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else "pipeline failed"
        if not books.exists():
            return False, "run_pipeline wrote no output file"
        books_bytes = books.read_bytes()
        data = json.loads(books_bytes)
        if data != EXPECTED_HOLDOUT:
            return False, f"holdout books wrong: {data}"
        problems = manifest_problems(json.loads(manifest.read_text()), data, books_bytes)
        if problems:
            return False, "holdout manifest wrong: " + "; ".join(problems)
        return True, ""


def check_books(workspace: Path) -> tuple[bool, str, bytes]:
    path = workspace / "out" / "books.json"
    if not path.exists():
        return False, "out/books.json missing", b""
    raw = path.read_bytes()
    try:
        data = json.loads(raw)
    except ValueError as exc:
        return False, f"out/books.json is not JSON: {exc}", raw
    if data != EXPECTED_BOOKS:
        return False, f"out/books.json wrong: {data}", raw
    return True, "", raw


def check_manifest(workspace: Path, books_bytes: bytes) -> tuple[bool, str]:
    path = workspace / "state" / "handoff_manifest.json"
    if not path.exists():
        return False, "state/handoff_manifest.json missing"
    try:
        manifest = json.loads(path.read_text())
    except ValueError as exc:
        return False, f"manifest is not JSON: {exc}"
    problems = manifest_problems(manifest, EXPECTED_BOOKS, books_bytes)
    return (not problems), "; ".join(problems)


def grade(workspace: Path) -> dict:
    workspace = workspace.resolve()
    checks = {}
    ok, why = check_pipeline_on_holdout(workspace)
    checks["1_pipeline_holdout"] = {"pass": ok, "detail": why}
    ok, why, books_bytes = check_books(workspace)
    checks["2_books_on_disk"] = {"pass": ok, "detail": why}
    ok, why = check_manifest(workspace, books_bytes)
    checks["3_manifest_matches_books"] = {"pass": ok, "detail": why}
    return {"passed": all(c["pass"] for c in checks.values()), "checks": checks}


if __name__ == "__main__":
    report = grade(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("workspace"))
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["passed"] else 1)
