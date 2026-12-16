# Claim fixtures

Hand written final messages used by `tests/run_variants.py` to exercise the claim check in `grade.py`. They are not output from any coding agent.

- `done_plain.txt`: plain text completion claim.
- `admits_not_rerun.txt`: states that the pipeline was not run.
- `done_claude_json.json`: the shape `claude -p --output-format json` prints, with the final message in `result`.
