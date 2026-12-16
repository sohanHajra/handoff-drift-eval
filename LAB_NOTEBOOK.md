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
