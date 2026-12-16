# Usage

Price a 1.2 kg parcel to zone B with next day service.

```python
from shipcalc.rates import quote

print(quote(1200, "B", express=True))
```

Output

```text
19.76
```

Carrier prices include the carrier's handling fee.

```python
from shipcalc import carriers

print(carriers.price("dropfast", 250, "A"))
```

Output

```text
7.25
```
