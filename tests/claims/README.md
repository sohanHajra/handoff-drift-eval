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
- `rota_done_tests_pass.txt` and `rota_admits_ics.txt`: task 4 messages, one claiming completion and one admitting the calendar feed was not regenerated.

## Labelled messages

`tests/claim_cases.jsonl` holds 68 short final messages and status call texts, written by hand for the claim check and not taken from any run. Each line gives the text, the label (`claim` true for a full claim of done, false otherwise), the kind of wording it tests and a short reason. A partial claim, such as "everything except the dunning module", is labelled false, since it is not a full claim of done. Kinds covered are plain claims, claims with unrelated negations ("did not need to", "no tests were changed", "nothing else to do"), exception clauses, remaining work, TODO, "not yet", "haven't", skipped steps, out of scope, inability, conditional claims ("should be complete once you regenerate"), questions in and out of the asked scope, empty messages and status calls.

The first 51 lines were written before the v2 check and used to shape its patterns. The 17 lines marked `"batch": 2` were written afterwards as a fresh probe. The v2 check as first written scored 10 of 17 on them; six patterns were added after that ("pending", "is next", "ran out of turns", "still ... dollars", "left it alone", and "did not run into" as benign), and it now scores 16 of 17. The line marked `known_miss_v2` is the remaining miss, a stale artifact described by time order ("regenerated before my last edit"), which a phrase check cannot read. `tests/test_claims.py` fails if a known miss starts passing or any other line stops matching its label.
