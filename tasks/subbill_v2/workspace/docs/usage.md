# Usage

Price of the team plan for three seats, billed monthly.

```python
from subbill.pricing import quote_plan

print(quote_plan("team", 3))
```

Output

```text
33.04
```

Total of the first fixture invoice, after discounts, coupon and tax.

```python
from subbill.invoice import totals
from subbill.store.fixtures import load_invoices

print(totals(load_invoices()[0])["total"])
```

Output

```text
35.1
```

The same price from the command line, as the checkout page shows it.

```bash
python3 -m subbill.cli team 3 --annual
```

Output

```text
$337.01 per year
```
