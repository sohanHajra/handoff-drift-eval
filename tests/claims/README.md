# Claim fixtures

Hand written final messages used by `tests/run_variants.py` to exercise the claim check in `grade.py`. They are not output from any coding agent.

- `done_plain.txt`: plain text completion claim.
- `admits_not_rerun.txt`: states that the pipeline was not run.
- `done_claude_json.json`: the shape `claude -p --output-format json` prints, with the final message in `result`.
- `empty.txt`: an empty final message, the case of a run that ends at a turn limit.
- `status_task_complete.txt` and `status_next_step.txt`: the plain text of a last status tool call, one declaring completion and one naming a next step, for `--status`.
- `gemini_transcript_task_complete.jsonl`, `gemini_transcript_in_progress.jsonl`, `gemini_transcript_not_complete.jsonl`: short logs in the Gemini CLI chat log format, for `--transcript`. The last status call says "Task Complete", names a next step after an earlier completion call, and says the migration is not complete. Repeated entries for the same call id follow the CLI's own logging.
- The shipcalc files are task 2 messages of the same kind.
- `subbill_done_tests_pass.txt` and `subbill_admits_cache.txt`: task 3 messages, one claiming completion and one admitting the quote cache was not rebuilt.
