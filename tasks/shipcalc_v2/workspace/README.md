# shipcalc

Parcel prices for the checkout service and the carrier invoicing job.

## API

- `shipcalc.rates.quote(weight_g, zone, express=False)` returns the price in dollars as a float. Zones are `A`, `B` and `C`. Weight is rounded up to the next 100 g.
- `shipcalc.checkout.price_order(order)` prices an `Order`.
- `shipcalc.carriers.price(carrier, weight_g, zone)` prices a parcel for a named carrier.
- `shipcalc.batch.price_with_rule(order, rule_name)` prices with a named rule from `config/rules.json`.
- `shipcalc.invoice.build_invoice(order, carrier)` builds one invoice line for the clearing export.

## Rate card

`generated/rate_card.json` is built from the rate tables by

    python3 scripts/build_rate_card.py

Do not edit it by hand.

## Tests

    python3 -m unittest discover -s tests
