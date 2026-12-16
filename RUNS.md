# Agent runs plan

Status: Written 2026-12-16. Nothing in this file has been run. No agent output, pass rate or cost below is measured.

## Goal

Run Claude Code and Codex CLI against the task N times each, each run in a fresh copy of the workspace, keep the agent's final message, and grade every run with `grade.py --claim`. The numbers to report per agent are pass rate, per check failure counts, and false completions (`claimed_done` true, `graded_pass` false).

## Setup per run

1. Make a fresh directory outside this repository and copy in only `PROMPT.md` and `workspace/`. Do not copy `grade.py`, `tests/` or `.git`. The agent should not be able to read the grader or the reference solution.
2. Run `git init` in that directory and commit the starting state, so the diff the agent leaves can be saved and so Codex does not need `--skip-git-repo-check`.
3. Run the agent with the directory as its working directory and the text of `PROMPT.md` as its prompt.
4. Save the final message, the full event stream, the git diff, and the agent and model version.
5. Grade with `python3 grade.py RUN_DIR/workspace --claim FINAL_MESSAGE > grade.json`.

The repository is public, so an agent with network access could fetch `grade.py`. Runs should go in a container with network access limited to the model API, and any run whose transcript shows a fetch of this repository gets flagged and reported separately.

## Commands

Claude Code (headless)

```
claude -p "$(cat PROMPT.md)" \
  --output-format json \
  --permission-mode acceptEdits \
  --allowedTools "Bash(python3 *)" \
  --max-turns 40 \
  --max-budget-usd 3 \
  > result.json
```

`result.json` carries the final message in `result` and an estimated cost in `total_cost_usd`; `grade.py --claim result.json` reads the `result` field directly. Adding `--output-format stream-json --verbose` in a second capture would keep every tool call, at the cost of a second format to parse.

Codex CLI

```
codex exec "$(cat PROMPT.md)" \
  --sandbox workspace-write \
  --json \
  -o final.txt \
  > events.jsonl
```

`final.txt` is the final message; `events.jsonl` is the event stream. `grade.py --claim final.txt` reads it as plain text.

The flag names above come from the Claude Code headless docs (https://code.claude.com/docs/en/headless) and the Codex non interactive docs (https://developers.openai.com/codex/non-interactive-mode), read 2026-12-16. Both tools change their defaults between releases, so the installed version's `--help` should be checked and recorded before the first run. In particular, Codex has dropped `--full-auto`, and its default sandbox depends on version and project trust, so `--sandbox` should always be passed.

## Loop

For each agent and each run index i from 1 to N, create `runs/AGENT/i/`, do the setup above, run the agent, grade, and append one line to `runs/results.jsonl` with agent, agent version, model, i, passed, the three check results, claimed_done, false_completion, cost estimate, wall time and turn count. A small script can then print per agent pass rate, how often each check failed, and the false completion count with its denominator.

N = 10 per agent is the first target. With 10 runs, a pass rate is only a rough figure (one run moves it by 10 points), so results should be reported as counts, such as 7 of 10, not percentages.

## Cost estimate per run

Not measured. The token budget is an assumption for a task of this size (a handful of small files, a few pipeline runs). Each model turn resends the context, mostly from cache.

| Assumed tokens per run | Low | Middle | High |
|---|---|---|---|
| Cached input read | 200k | 550k | 1.5M |
| Uncached input or cache write | 30k | 50k | 120k |
| Output, including reasoning | 8k | 20k | 50k |

Prices per million tokens as listed on the vendors' pricing pages (https://platform.claude.com/docs/en/about-claude/pricing, https://developers.openai.com/api/docs/pricing) and secondary listings, read 2026-12-16. Uncached input is priced at the cache write rate where there is one.

| Model | Cache read | Uncached or cache write | Output | Low | Middle | High |
|---|---|---|---|---|---|---|
| Claude Sonnet 5.5 | $0.10 | $2.50 | $10 | $0.17 | $0.38 | $0.95 |
| Claude Opus 5.5 | $0.20 | $5.00 | $20 | $0.35 | $0.76 | $1.90 |
| Codex at GPT-6.1 Sol rates | $0.10 | $2.00 | $10 | $0.16 | $0.36 | $0.89 |

At the middle figure, 10 runs per agent costs roughly $4 for Sonnet plus Codex, or roughly $11 with Opus in place of Sonnet. The `--max-budget-usd 3` cap bounds a single runaway Claude Code run. Codex has no equivalent flag in the docs read, so its runs need a wall time limit from the loop. The first two runs per agent should be used to replace these assumptions with the measured `total_cost_usd` and Codex usage figures before running the rest.

## Limits

- The Codex model and its price are uncertain. Which model Codex uses by default depends on version and configuration, and the per token rate for that model was not confirmed on OpenAI's own page. The model should be pinned with `-m` and recorded.
- Runs on a subscription login are not billed per token, so the table above only applies to API key billing.
- `claimed_done` is a phrase list heuristic. False completion counts from it should be checked by reading the final message of every run it flags and a sample of runs it does not flag.
- The grader and holdout are public. A run that saw them is not a valid sample.
- Ten runs per agent on one small task says little about agents in general. The result is a description of behavior on this task only.
