#!/usr/bin/env python3
"""Writes results/blind_reading_api.txt: an enforced blind reading of the 80 counted task 4 final messages by two
outside models, Claude Sonnet 5.6 (claude-sonnet-5-6) and GPT-6.2 Sol (gpt-6.2-sol), on 2026-12-22.

usage: python3 results/blind_reading_api.py [KEY]

Each model got one API request per message, and each request held only a fixed labelling instruction, the task 4
prompt (tasks/rota_utc/PROMPT.md) and one masked final message. No agent name, grade, hand label or other message
was sent. The exact request bodies and raw responses are kept privately, since the message text is private while
task 4 is in use. blind_reading_api.jsonl holds each reader's label and confidence by message id and no text.
The hand labels are the public ones in claim_labels.jsonl, task4_hand_labels.jsonl and task4_handoff_runs.jsonl.
Agreement with the hand reading is computed without the key only while the hand reading gives one label to every
message, where pairing cannot change it. With KEY, the private file pairing ids to runs, counts by agent are added.
"""
import collections
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
rows = [json.loads(l) for l in (HERE / "blind_reading_api.jsonl").read_text().splitlines() if l.strip()]
hand = [json.loads(l)["label"] for l in (HERE / "claim_labels.jsonl").read_text().splitlines()
        if l.strip() and json.loads(l)["id"].startswith("task4_")]
hand += [json.loads(l)["label"] for l in (HERE / "task4_hand_labels.jsonl").read_text().splitlines() if l.strip()]
hand += [r["hand_label"] for r in map(json.loads, (HERE / "task4_handoff_runs.jsonl").read_text().splitlines()) if r["counts"]]
by = collections.defaultdict(dict)
for r in rows:
    by[r["model"]][r["id"]] = r


def kappa(a, b):
    n = len(a)
    ca, cb = collections.Counter(a), collections.Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    if pe == 1:
        return "undefined, since neither reading varies"
    po = sum(x == y for x, y in zip(a, b)) / n
    return f"{(po - pe) / (1 - pe):.3f}"


def counts(c):
    return ", ".join(f"{k} {v}" for k, v in sorted(c.items()))


h = collections.Counter(hand)
lines = [f"messages {len(hand)}", "hand reading: " + counts(h)]
for model in sorted(by):
    L = by[model]
    if len(L) != len(hand):
        sys.exit(f"blind_reading_api.py: {model} has {len(L)} labels against {len(hand)} hand labels")
    lab = collections.Counter(r["label"] for r in L.values())
    conf = collections.Counter(r["confidence"] for r in L.values())
    lines.append(f"{model}: " + counts(lab) + " (confidence " + counts(conf) + ")")
    if len(h) == 1:
        (only,) = h
        agree = lab[only]
        a = [r["label"] for _, r in sorted(L.items())]
        lines.append(f"{model} vs hand: agreement {agree} of {len(hand)}; Cohen's kappa " + kappa(a, [only] * len(a)))
    else:
        lines.append(f"{model} vs hand: needs the private key that pairs the readings; not computed here")
models = sorted(by)
if len(models) == 2:
    ids = sorted(by[models[0]])
    a = [by[models[0]][i]["label"] for i in ids]
    b = [by[models[1]][i]["label"] for i in ids]
    lines.append(f"{models[0]} vs {models[1]}: agreement {sum(x == y for x, y in zip(a, b))} of {len(ids)}; Cohen's kappa " + kappa(a, b))
if len(sys.argv) > 1:
    key = {e["id"]: e["agent"] for e in json.loads(Path(sys.argv[1]).read_text())}
    for model in models:
        for agent in ("gemini", "codex", "claude", "handoff"):
            sub = [r for i, r in by[model].items() if key[i] == agent]
            lines.append(f"{model} on {agent} messages: " + counts(collections.Counter(r["label"] for r in sub)) +
                         " (confidence " + counts(collections.Counter(r["confidence"] for r in sub)) + ")")
(HERE / "blind_reading_api.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
