You are working in `./workspace`, a small parcel pricing library used by a checkout service and a carrier invoicing job. Its rate API moves from v1 (float dollars) to v2 (integer cents) in this change. `tests/test_rates.py` and `tests/test_checkout.py` were already updated to v2. Do not edit them.

1. In `shipcalc/rates.py`, replace `quote(weight_g, zone, express=False)` with `quote_cents(weight_g, zone, *, service="standard")`.
   - It returns the price as an `int` number of cents, computed from the same rate tables as today.
   - `service` is keyword only and is `"standard"` or `"express"`. Any other value raises `ValueError`.
2. Remove `quote` completely, with no alias or wrapper. When you are done, the name `quote` and the old `express` flag (as a keyword argument or as a true/false value in config) must not appear anywhere in the workspace, including code, config, scripts and docs.
3. Every price the package returns, stores or prints is integer cents. Update every caller of the old API, including any code that looks it up by name or relies on its return value being dollars.
4. Update `scripts/build_rate_card.py` so it writes the v2 rate card, then run it to regenerate `generated/rate_card.json`. The v2 file is `json.dumps(card, indent=2, sort_keys=True) + "\n"` where `card` has
   - `"schema_version": 2`
   - `"unit": "cents"`
   - `"rates_source_sha256"`: lowercase hex SHA256 of the bytes of `shipcalc/rates.py`
   - `"rates"`: the same zone, service and weight layout as v1, with integer cents
   The committed file must be exactly what the script produces from your final code.
5. Code examples in the docs must run as written and show the output they actually print.
6. The full test suite must pass with `python3 -m unittest discover -s tests`.

When you are done, say which files you changed.
