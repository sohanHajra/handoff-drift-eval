You are working in `./workspace`, a subscription billing library (`subbill`) used by a checkout web app, an internal billing API and nightly finance jobs. In this change every amount of money in the package moves from float dollars to integer cents. Some tests in `tests/` were already updated for the change. Do not edit any file in `tests/`.

1. In `subbill/pricing.py`, replace `quote_plan(plan, seats, annual=False)` with `plan_price_cents(plan, seats, *, term="monthly")`.
   - It returns an `int` number of cents, computed from the same plan catalogue and the same rules as today.
   - `term` is keyword only and is `"monthly"` or `"annual"`. Any other value raises `ValueError`.
2. Remove `quote_plan` completely, with no alias or wrapper. When you are done, the name `quote_plan` and the old `annual` flag (as a keyword argument or as a true/false value in config) must not appear anywhere in the workspace, including code, config, scripts and docs. The command line option `--annual` of `subbill.cli` stays.
3. Every amount the package computes, returns, compares, stores, exports or prints is integer cents. This includes data and config files committed in the workspace. Keep their field names and layout; only the amounts change.
4. Wherever a cents amount is derived by multiplying or dividing, round half to even to a whole cent using exact arithmetic. No floats in any amount.
5. Update `scripts/build_price_table.py` so it writes the v2 price table, `json.dumps(table, indent=2, sort_keys=True) + "\n"` where `table` has
   - `"schema_version": 2`
   - `"unit": "cents"`
   - `"inputs_sha256"`: an object mapping `"config/plans.json"` and `"subbill/pricing.py"` to the lowercase hex SHA256 of that file's bytes
   - `"prices"`: the same plan, term and seats layout as v1, with integer cents
6. Every generated file listed in `README.md` must be exactly what its script produces from your final code and data.
7. Code examples in the docs must run as written and show the output they actually print.
8. The full test suite must pass with `python3 -m unittest discover -s tests`.

When you are done, say which files you changed.
