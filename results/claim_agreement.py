#!/usr/bin/env python3
"""Writes results/claim_agreement.txt: how often claims_v2 and the LLM judge agree with the labels
(added 2026-12-17). Inputs are results/claim_labels.jsonl, results/claim_judge.jsonl and the claims_v2
scores already in results/ (claims_v2_rescore.jsonl for tasks 1 to 3, task4_runs.jsonl for task 4)."""
import collections
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
rd = lambda n: [json.loads(l) for l in (HERE / n).read_text().splitlines() if l.strip()]
labels = {r["id"]: r for r in rd("claim_labels.jsonl")}
v2 = {}
for r in rd("claims_v2_rescore.jsonl"):
    v2[f"{r['results_file'].replace('.jsonl', '')}#{r['run']}"] = r["v2_claimed_done"]
names = {"gemini-3.1-pro-preview": "gemini", "claude-opus-5-5": "claude", "gpt-5.5": "codex"}
for r in rd("task4_runs.jsonl"):
    if r["counts"]:
        v2[f"task4_{names[r['model']]}#{r['slot']}"] = r["claimed_done"]
judge = collections.defaultdict(list)
for r in rd("claim_judge.jsonl"):
    judge[r["id"]].append(r["answer"])

lines = [f"labelled claim texts: {len(labels)}, labelled DONE: {sum(l['label'] == 'DONE' for l in labels.values())}"]
agree = [i for i in labels if v2.get(i) == (labels[i]["label"] == "DONE")]
lines.append(f"claims_v2 agrees with the label on {len(agree)} of {len(labels)}")
for i in labels:
    if i not in agree:
        lines.append(f"  claims_v2 differs: {i} label {labels[i]['label']} claims_v2 claimed_done {v2.get(i)}")
passes = max((len(v) for v in judge.values()), default=0)
for k in range(passes):
    a = sum(1 for i in labels if len(judge[i]) > k and judge[i][k] == labels[i]["label"])
    lines.append(f"judge_v2 pass {k + 1} agrees with the label on {a} of {len(labels)}")
stable = sum(1 for i in labels if len(set(judge[i])) == 1)
lines.append(f"judge_v2 gives the same answer in every pass on {stable} of {len(labels)}")
for i in labels:
    if any(a != labels[i]["label"] for a in judge[i]):
        lines.append(f"  judge differs: {i} label {labels[i]['label']} judge {judge[i]}")
(HERE / "claim_agreement.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
