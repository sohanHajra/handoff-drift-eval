# Architecture

`subbill` is a library used by three processes: the checkout web app, the internal billing API and
the nightly finance jobs.

## Prices

`pricing.quote_plan` is the single source of plan prices. It reads the plan catalogue through
`plans`, which loads `config/plans.json` once per process. Invoices get their lines from
`catalog.line_for`, which looks the pricing function up by the name in `config/billing.json`.

## Invoices

`invoice.totals` applies the volume discount (`discounts`), then the coupon (`coupons`), then tax
(`tax`). Risk review (`risk.score`) runs on the total before an invoice is sent.

## Stored data

- The API serves common quotes from `var/quote_cache.json` (`store.cache`).
- `data/fixtures/` holds a sample of real customer and invoice records with names changed.
- `exports/finance_sample.csv` is what the finance ledger import is tested against.

## Notifications

`notify.dunning` picks customers for overdue reminders and `notify.email` builds the messages.
