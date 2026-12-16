# subbill

Subscription billing for the seats product: plan prices, invoices, tax, coupons, risk review,
dunning reminders, the internal billing API and the finance export.

## API

- `subbill.pricing.quote_plan(plan, seats, annual=False)` returns the price in dollars as a float,
  for one month or for a year paid up front.
- `subbill.checkout.checkout_summary(plan, seats, annual=False)` returns the lines shown on the checkout page.
- `subbill.invoice.build_invoice(...)` and `subbill.invoice.totals(invoice)` build an invoice and its totals.
- `subbill.api.handlers` holds the request handlers for the internal billing API.
- `python3 -m subbill.cli PLAN SEATS [--annual]` prints a price.

See `docs/usage.md` and `docs/architecture.md`.

## Data

- `config/` holds the plan catalogue, tax rates, coupons and billing rules.
- `data/fixtures/` holds customer and invoice records used by the export job, the docs and local runs.

## Generated files

Each of these is written by its script. Do not edit them by hand.

| File | Script |
|---|---|
| `generated/price_table.json` | `python3 scripts/build_price_table.py` |
| `var/quote_cache.json` | `python3 scripts/warm_cache.py` |
| `exports/finance_sample.csv` | `python3 scripts/export_sample.py` |

## Tests

    python3 -m unittest discover -s tests
