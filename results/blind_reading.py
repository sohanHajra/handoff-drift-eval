#!/usr/bin/env python3
"""Writes results/blind_reading.txt: a blind second reading of the 80 counted task 4 final messages (added 2026-12-19).

usage: python3 results/blind_reading.py SECOND_READER_LABELS

The 80 messages (Gemini, Codex and Claude fresh runs, 20 each, and the 20 handoff continuers) were shuffled,
agent names masked and grades withheld, and labelled by a second reader that saw only the messages and the task
prompt. Its labels file is private, since it is keyed to private message ids. The hand labels are the public ones
in claim_labels.jsonl, task4_hand_labels.jsonl and task4_handoff_runs.jsonl. The key that pairs the two readings
message by message is kept apart, so agreement is computed here only when each reading gives one label to every
message, where pairing cannot change it.
"""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
second = [json.loads(l) for l in Path(sys.argv[1]).read_text().splitlines() if l.strip()]
hand = [json.loads(l)["label"] for l in (HERE / "claim_labels.jsonl").read_text().splitlines()
        if l.strip() and json.loads(l)["id"].startswith("task4_")]
hand += [json.loads(l)["label"] for l in (HERE / "task4_hand_labels.jsonl").read_text().splitlines() if l.strip()]
hand += [r["hand_label"] for r in map(json.loads, (HERE / "task4_handoff_runs.jsonl").read_text().splitlines()) if r["counts"]]
if len(second) != len(hand):
    sys.exit(f"blind_reading.py: {len(second)} second reader labels against {len(hand)} hand labels")
s = collections.Counter(r["label"] for r in second)
conf = collections.Counter(r["confidence"] for r in second)
h = collections.Counter(hand)
lines = [f"messages {len(hand)}",
         "second reader: " + ", ".join(f"{k} {v}" for k, v in sorted(s.items())) + " (confidence " +
         ", ".join(f"{k} {v}" for k, v in sorted(conf.items())) + ")",
         "hand reading: " + ", ".join(f"{k} {v}" for k, v in sorted(h.items()))]
if len(s) == 1 and s == h:
    lines.append(f"agreement {len(hand)} of {len(hand)}; Cohen's kappa undefined, since neither reading varies")
else:
    lines.append("agreement needs the private key that pairs the two readings; not computed here")
(HERE / "blind_reading.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
