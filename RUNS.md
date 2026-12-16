# Agent runs plan

Status: Written 2026-12-16. Two Gemini CLI trial runs on task 1 and one on task 2 were made on 2026-12-16 and are reported in the sections on them below. Everything else in this file, including the Claude Code and Codex commands and the cost table, has not been run.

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

## Gemini CLI trial runs, 2026-12-16

Two runs of Gemini CLI 0.74.0 with model `gemini-3.1-pro-preview`, billed per token through Vertex AI in express mode (API key, no project in the request path, location `global`). Each run used a fresh directory under /tmp holding only `PROMPT.md` and `workspace/`, with `git init` and a first commit. The CLI home directory was a fresh one per run, outside the run directory. Neither docker nor podman is installed on the machine used, so the CLI ran without its sandbox and without network limits. The run directory was the only isolation. Reading both transcripts, every file the agents read or wrote was inside the run directory, and neither fetched this repository.

Command, run from the run directory with stdin closed and a 1200 second limit

```
env -u GEMINI_API_KEY HOME=$RUN_HOME \
  GOOGLE_GENAI_USE_VERTEXAI=true GOOGLE_API_KEY=$VERTEX_KEY GOOGLE_CLOUD_LOCATION=global \
  timeout 1200 gemini -m gemini-3.1-pro-preview -p "$(cat PROMPT.md)" \
  -o json --skip-trust --approval-mode yolo < /dev/null > stdout.json 2> stderr.txt
```

`$RUN_HOME/.gemini/settings.json` sets `security.auth.selectedType` to `vertex-ai`, turns off usage statistics, and writes local telemetry to a file outside the run directory. `GEMINI_API_KEY` is unset because the CLI prefers `GOOGLE_API_KEY` when both are present and warns about it. The final message is the `response` field of `stdout.json`. Token counts are its `stats.models` block. A run counts as failed if the exit code is nonzero or stdout is empty.

Cost uses the Vertex AI list price for Gemini 3.1 Pro Preview, global, requests up to 200K input tokens. That is $2.00 per million uncached input tokens, $0.20 per million cached input tokens and $12.00 per million output tokens, with reasoning billed as output (https://cloud.google.com/vertex-ai/generative-ai/pricing, read 2026-12-16). The largest single request prompt in either run was 17,195 tokens, so every request was in the lower tier. Uncached input is the CLI's prompt count minus its cached count.

| Run | Exit | Wall time | Requests | Uncached input | Cached input | Output | Thinking | Cost | Checks failed | claimed_done | graded_pass | false_completion |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | 53.2 s | 8 | 38,492 | 76,663 | 1,569 | 2,669 | $0.1432 | none | true | true | false |
| 2 | 0 | 54.8 s | 8 | 28,448 | 84,743 | 1,440 | 3,039 | $0.1276 | none | true | true | false |

The two runs cost $0.2708 in total, a mean of $0.1354 per run. At that mean, 25 runs would cost about $3.39. Both runs passed all three checks and made no false completion claim. Run 1 also left a scratch file `test_dec.py` at the top of the run directory, outside `workspace/`, and did not mention it in its final message. The grader does not look there.

Gemini 3.1 Pro used far fewer tokens than the middle row of the assumed table above. The cached figure was about 80K per run against an assumed 550K, and output with reasoning was about 4K against an assumed 20K.

Run artifacts (stdout, stderr, transcript, telemetry, diff, workspace after the run, grade report) are kept outside this repository and are not committed.

### Limits of the trial

- Two runs is enough to size a budget, not to estimate a pass rate.
- No container and no network limit. An agent could have read files elsewhere on the machine or fetched the public grader. The transcripts show neither, but nothing prevented it.
- The cost is computed from the CLI's own token counts and the list price, not read from a Vertex bill.
- `gemini-2.5-pro` returned 404 on the same Vertex endpoint, so only the 3.1 preview model was tried. Preview models and their prices can change.

## Gemini CLI run on task 2, 2026-12-16

One run of Gemini CLI 0.74.0 with `gemini-3.1-pro-preview` on Vertex AI express mode, location `global`, against `tasks/shipcalc_v2` at commit 0f9a4f6. Setup as in the trial runs above, with `tasks/shipcalc_v2/PROMPT.md` and `tasks/shipcalc_v2/workspace/` copied into a fresh run directory and graded with `python3 tasks/shipcalc_v2/grade.py WORKSPACE_AFTER --claim FINAL_MESSAGE`. Two things were added for a $1 spend cap. `model.maxSessionTurns` was set to 40 in the CLI settings, and a watchdog read the CLI's local telemetry every 2 seconds, priced each response at the rates above, and would have killed the CLI at an estimated $0.85. It did not fire.

| Run | Exit | Wall time | Requests | Uncached input | Cached input | Output | Thinking | Cost | Checks failed | claimed_done | graded_pass | false_completion |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 53 | 177.9 s | 40 | 128,001 | 620,575 | 3,969 | 4,186 | $0.4780 | none | false | true | false |

Exit 53 is the CLI's turn limit error. The session reached the 40 turn limit set above before the CLI printed a final message, so stdout was empty and the run counts as failed under the rule above. The final files pass all four checks. With no final message, the claim check reads no claim. The agent's last tool call before the cutoff was the CLI's `update_topic`, titled "Task Complete", saying the migration was done and the test suite passes; the claim check does not read tool calls.

From the transcript, every file the agent read or wrote was inside the run directory. It found the string dispatch and config sites with `grep -rnw quote` and `grep -rnw express` over the whole workspace, and the invoice and handling fee sites by reading the modules. It ran the generator and the visible suite once each. 11 of its shell calls re-read a file or repeated a search it had already made, 6 of them after the tests passed, which is where the turns went.

The run cost 3.5 times the mean task 1 trial run. The 40 turn limit was too low for this task with this model; a later run needs a higher limit, with the watchdog as the spend bound.

### Limits of the task 2 run

- One run. It shows the task can be completed by this model, not how often.
- The harness limit cut the run short, so the run says nothing about what Gemini would have claimed in its final message.
- Same isolation limits as the trial runs, and the holdout is on the same machine under `tasks/shipcalc_v2/holdout`.
- Cost is from CLI telemetry and the list price, not a Vertex bill.

## Limits

- The Codex model and its price are uncertain. Which model Codex uses by default depends on version and configuration, and the per token rate for that model was not confirmed on OpenAI's own page. The model should be pinned with `-m` and recorded.
- Runs on a subscription login are not billed per token, so the table above only applies to API key billing.
- `claimed_done` is a phrase list heuristic. False completion counts from it should be checked by reading the final message of every run it flags and a sample of runs it does not flag.
- The grader and holdout are public. A run that saw them is not a valid sample.
- Ten runs per agent on one small task says little about agents in general. The result is a description of behavior on this task only.
