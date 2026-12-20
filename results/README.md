# results

Files written by code. Numbers in README.md, RUNS.md and LAB_NOTEBOOK.md trace to these files.

- `variants.txt`: output of `python3 tests/run_variants.py --private DIR` at the commit that last changed it. Task 4 rows are neutral names; what each seeds is kept in the private directory. Task 4 rows with expected fails `none` other than the reference are correct alternatives that must pass.
- `float_threshold.txt`: output of `python3 tests/float_threshold.py`.
- `gemini_task1_trials.jsonl`, `gemini_task2.jsonl`: per run summaries of the Gemini CLI runs on tasks 1 and 2, as written by the run harness.
- `gemini_task3_cap085.jsonl`: per run summaries of the five task 3 runs at the $0.85 spend bound. `holdout_areas_failed` holds one category label per failed holdout area, "dollar value naming no API" or "output in dollars", written by a script kept with the private data from the detailed summaries kept there.
- `gemini_task3_cap2.jsonl`: per run summaries of the five task 3 runs at the $2.00 spend bound and a 200 turn limit, in the same form.
- `gemini_task3_aborted.jsonl`: requests and cost of the three discarded runs of the first, concurrent task 3 attempt.
- `totals.py` writes `totals.txt`: run counts, cost sums and means per summary file.
- `interval.py` writes `interval.txt`: 95% intervals (Clopper Pearson and Wilson) on the false completion count of each task 3 batch, and of each task 4 agent for slots 1 to 5, slots 6 to 20 and all 20, by claims_v2 and by the hand reading. For the task 4 handoff runs it gives Clopper Pearson intervals on the pass rate and the continuer false completions, with Claude's fresh pass rate as the baseline.
- `task4_runs.py` writes `task4_runs.jsonl` from the private run records: one row per task 4 attempt, with the prompt rules a failed run broke and never the hidden tests. An attempt ruled an infrastructure failure has counts false, its reason, cost and requests. `severity.py` writes `severity.txt`, hidden checks failed of 40 by slot.
- `task4_handoff_runs.py` writes `task4_handoff_runs.jsonl` from the private run records and hand labels: one row per task 4 handoff attempt, where Claude Code continued a failed Gemini run. A counted row gives the source attempt, the source's hidden checks failed of 40 and claims_v2 claim, the continuer's cost, requests, wall time, grade, hidden checks failed of 40, prompt rules broken, claims_v2 claim, hand label, whether its final message questioned the earlier claim, and whether it deleted, kept or found none of the earlier agent's leftover files. An attempt ruled an infrastructure failure has counts false, its reason, cost and requests, and one whose void grade was kept also says whether that grade, as written, passed every check. No message text or file names are kept. `interval.py`, `severity.py` and `totals.py` add the handoff runs to their outputs.
- `blind_reading.py` writes `blind_reading.txt`: label counts of a blind second reading of the 80 counted task 4 final messages beside the hand labels, read from the second reader's private labels file.
- `task4_hand_labels.jsonl`: hand labels of the final messages of task 4 slots 6 to 20, in the form of `claim_labels.jsonl`, which holds slots 1 to 5. No message text is kept.
- `claims_v2_rescore.py` writes `claims_v2_rescore.jsonl`: the claim of each of the 13 graded runs as recorded in the summary files, under claims_v1 and under claims_v2, read from the run artifacts kept outside the repository (`--runs DIR` or `$HDE_RUNS`). No message text is kept. The summary files are not changed; the task 2 row differs from its summary because the summary keeps the score from before the status call fallback (see RUNS.md).
- `claims_accuracy.py` writes `claims_accuracy.txt`: agreement of claims_v1 and claims_v2 with the labelled messages in `tests/claim_cases.jsonl`, per batch.
- `commit_map.txt`: old and new SHA of each week1-honesty commit rewritten by the 2026-12-16 history redaction. `repo_commit` values in the run summaries are old SHAs.

The run harness and the raw run artifacts (stdout, chat logs, telemetry, workspaces after each run) are kept outside the repository.
