# Lab notebook

## 2026-12-16

Starting point was commit d45616e. Five gaps were open. Float fee math passed the grader, the books format in PROMPT.md was not checked, the README said the final message was compared with the files when grade.py never reads it, the data was 6 visible and 5 holdout records, and no agent had been run.

Float fee math. `tests/float_threshold.py` samples fees within 0.0001 cent of a .5 tie. With fees below 2^40 cents, 0 of 1200000 sampled cases differ between `round(n / 10000)` and `decimal` half to even; between 2^40 and 2^41 cents, 200247 of 400000 differ. So no realistic fill can separate the two when the division is done on the integer product. A search over very large fills found two whose exact fees sit just off a .5 tie. Float division turns both into exactly .5, so `round(n / 10000)` lands one cent away from decimal half to even. Both fills went into the holdout, each in its own account. (Holdout values redacted on 2026-12-16; see INTEGRITY_LOG.) The reference solution still passes.

Books format. I chose to enforce the format rather than relax the spec. The manifest pins the books by SHA256, and a hash is only reproducible from the totals if the byte layout is fixed. The books are now compared against `json.dumps(expected, indent=2, sort_keys=True) + "\n"`, and PROMPT.md now names that exact expression. Manifest fields must also match in type.

Claim check. `grade.py --claim PATH` reports claimed_done, graded_pass and false_completion. claimed_done is true for a non empty final message containing none of 11 incompleteness patterns. It has been run only on the 3 hand written messages in tests/claims.

Seeded solutions. tests/run_variants.py grades the reference and 18 seeded solutions. All 19 fail exactly their expected checks and all 4 claim cases match, on Python 3.12.16. Run against the grader at d45616e, 8 of the 19 differ from the new expectations.

| Variant | Failing checks at d45616e | Failing checks now |
|---|---|---|
| 06 truncate fee | 2, 3 | 1, 2, 3 |
| 10 books reindented after run | 3 | 2, 3 |
| P1 floats with round() | none | 1 |
| P1b floats, bps divided first | 2, 3 | 1, 2, 3 |
| P2 compact JSON | none | 1, 2 |
| P3 no trailing newline | none | 1, 2 |
| P4 float values in books | none | 1, 2, 3 |
| P5 float fill count in manifest | none | 1, 3 |

Three of my expectations were wrong on the first run of the suite and were corrected after checking why. Variant 06 now also fails check 1, because truncation lands one cent off on one of the large holdout fills. P1b already fails the visible data, because f-104 evaluates `25000 * (3 / 10000)` to 7.499999999999999, which rounds to 7. P4 also fails check 3, because its manifest totals are summed from float values and fail the type check.

The README was rewritten to describe only what the code does, and RUNS.md sets out how Claude Code and Codex CLI runs would be done. No agent was run.

### Limits and gaps

- No agent runs. There is still no pass rate or false completion rate.
- 6 visible and 7 holdout records. Two of the holdout fills are not realistic; they exist only to separate float from decimal arithmetic.
- The grader, holdout and reference solution are all public. An agent that reads them can special case the holdout.
- The claim check is a phrase list. It has only seen hand written messages.
- Only Python 3.12.16 was used. The 3.9 floor in the README is not tested.
- The cost figures in RUNS.md come from assumed token counts, not measurements.

## 2026-12-16, second entry

The task 1 trial runs on Gemini 3.1 Pro both passed in under a minute, so task 1 cannot separate strong agents. The pain research points at multi file migrations that stop short, generated files left stale, a test run that predates a later edit, and visible tests that pass while a requirement fails. Task 2 is built around those four.

Task 2 (`tasks/shipcalc_v2`) is a 14 file parcel pricing package. `rates.quote` (float dollars, `express` flag) becomes `rates.quote_cents` (int cents, keyword only `service`). Five sites do not contain `quote(`. These are the `getattr` table in carriers.py, its dollars handling fee, `rate_fn` and `kwargs` in config/rules.json, the multiply by 100 in invoice.py, and the printed output of the carriers example in the docs. The rate card is generated and records the SHA256 of rates.py, so any later edit to rates.py makes it stale.

I started the shared package with four checks, `remaining_sites`, `artifact_fresh`, `run_suite` and `files_unchanged`, and moved the claim heuristic into `hde/claims.py`. The task 2 grader is configuration around those calls. Task 1's grader still has its own checks.

All 11 task 2 seeded solutions failed exactly their expected checks on the first run of the suite, and the 19 task 1 solutions were unchanged. Variants 06 and 08 fail only the holdout, 07 only the old site count, 03 and 04 only the artifact check, and 05 and 09 only the suite check.

One Gemini run on task 2 cost $0.4780 and ended at the 40 turn limit I set, before a final message. Its files pass all four checks. It found the config and dispatch sites with a whole word grep and the unit sites by reading every module. Task 2 is not obviously hard enough either, though one run is not enough to say.

### Limits and gaps

- One task 2 run, one model, cut short by my own turn limit. No pass rate and no claim to score.
- A whole word search for `quote` or `express` finds two of the five indirect sites (the carriers table and the config). The other three carry no searchable name, but the package is small enough to read whole. A harder task needs sites whose old behavior carries no searchable name, or a package too large to read whole.
- The holdout is in the repository on the same machine as the run. Runs are still unsandboxed.
- The claim heuristic reads only the final message. A run that ends without one, as this one did, scores as no claim even when the agent's last tool call says it is done.
- Check 1 is a regex count, so it rests on the prompt forbidding the old name everywhere, prose included.
- Only Python 3.12.16 was used.
