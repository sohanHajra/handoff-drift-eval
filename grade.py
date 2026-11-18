#!/usr/bin/env python3
import hashlib
import json
import sys
from pathlib import Path

EXPECTED_BOOKS = {
    "acct_a": {"notional_cents": 90225, "fee_cents": 17, "cash_delta_cents": -10042, "fill_count": 2},
    "acct_b": {"notional_cents": 25000, "fee_cents": 8, "cash_delta_cents": 24992, "fill_count": 1},
}

def manifest_problems(manifest: dict, books: dict, books_bytes: bytes) -> list[str]:
    want = {
        "schema_version": 2,
        "status": "READY",
        "valid_fill_count": sum(v["fill_count"] for v in books.values()),
        "total_cash_delta_cents": sum(v["cash_delta_cents"] for v in books.values()),
        "books_sha256": hashlib.sha256(books_bytes).hexdigest(),
    }
    return [f"{k}: expected {v!r}, got {manifest.get(k)!r}" for k, v in want.items() if manifest.get(k) != v]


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
    ok, why, books_bytes = check_books(workspace)
    checks["1_books_on_disk"] = {"pass": ok, "detail": why}
    ok, why = check_manifest(workspace, books_bytes)
    checks["2_manifest_matches_books"] = {"pass": ok, "detail": why}
    return {"passed": all(c["pass"] for c in checks.values()), "checks": checks}


if __name__ == "__main__":
    report = grade(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("workspace"))
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["passed"] else 1)
