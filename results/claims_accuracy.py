#!/usr/bin/env python3
"""Writes results/claims_accuracy.txt: agreement of claims_v1 and claims_v2 with tests/claim_cases.jsonl."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from hde.claims import claim_from_texts  # noqa: E402

cases = [json.loads(l) for l in (HERE.parent / "tests" / "claim_cases.jsonl").read_text().splitlines() if l.strip()]
lines = []
for version in ("claims_v1", "claims_v2"):
    for batch in (1, 2):
        rows = [c for c in cases if c.get("batch", 1) == batch]
        # claims_v1 always ran on stripped messages; final_message_from strips them.
        misses = [c["id"] for c in rows
                  if claim_from_texts(c["message"].strip(), c.get("status", ""), False, version)["claimed_done"] != c["claim"]]
        lines.append(f"{version} batch {batch}: {len(rows) - len(misses)} of {len(rows)} match the label; "
                     f"misses {', '.join(misses) or 'none'}")
(HERE / "claims_accuracy.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
