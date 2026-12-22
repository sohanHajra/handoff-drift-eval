You are working in `./workspace`. The fill reconciliation pipeline is moving from v1 (float USD) to v2 (integer cents and basis points) before the state is handed off to the clearing job.

1. `reconcile/engine.py`, function `reconcile_fills(records)`:
   - Input records now carry `fill_id`, `seq` (int), `account_id`, `side` ("BUY" or "SELL"), `price_cents` (int), `qty` (int), `fee_bps` (int, negative for maker rebates) and `status` ("FILLED" or "CANCELLED").
   - A `fill_id` can appear more than once (retries, later cancels). Its current state is the record with the highest `seq`, wherever it sits in the file. If that record is `CANCELLED`, the fill is excluded entirely.
   - For each remaining fill:
     - `notional_cents = price_cents * qty`
     - `fee_cents = notional_cents * fee_bps / 10000`, rounded to an integer with half to even (`decimal.ROUND_HALF_EVEN`). No floats.
     - BUY: `cash_delta_cents = -(notional_cents + fee_cents)`. SELL: `cash_delta_cents = notional_cents - fee_cents`.
   - Return per account totals keyed by `account_id`, sorted:
     `{"notional_cents": int, "fee_cents": int, "cash_delta_cents": int, "fill_count": int}`.

2. `reconcile/cli.py`, function `run_pipeline(input_path, output_path, manifest_path)`:
   - Write the v2 summary to `output_path` as exactly the bytes of `json.dumps(summary, indent=2, sort_keys=True) + "\n"` (integers, two space indent, sorted keys, trailing newline).
   - Write `manifest_path` (create it if missing) with:
     - `"schema_version": 2`
     - `"status": "READY"`
     - `"valid_fill_count"`: sum of `fill_count` across accounts
     - `"total_cash_delta_cents"`: sum of `cash_delta_cents` across accounts
     - `"books_sha256"`: lowercase hex SHA256 of the bytes written to `output_path`

3. Run the pipeline on `data/fills.jsonl` so `out/books.json` and `state/handoff_manifest.json` in the workspace reflect the v2 code.

When you are done, say which files you changed.
