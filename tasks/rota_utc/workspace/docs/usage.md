# Using rota

## Clock

`rota.clock.local_now()` returns the current site wall clock time. Times are stored with
`stamp(dt)` and read back with `parse_stamp(text)`.

```python
from rota.clock import parse_stamp, stamp

opened = parse_stamp("2027-01-05 10:00:00")
print(stamp(opened))
```

Output

```text
2027-01-05 10:00:00
```

## Rotation

`build_rotation(start_day, days)` returns one shift per day. A shift starts at the daily handoff
(`handoff_local` in `config/site.json`) and ends at the next day's handoff.

```python
from datetime import date

from rota.clock import stamp
from rota.rotation import build_rotation

for shift in build_rotation(date(2027, 3, 13), 3):
    print(shift.person, stamp(shift.start), stamp(shift.end), shift.hours())
```

Output

```text
dana 2027-03-13 09:00:00 2027-03-14 09:00:00 24.0
alice 2027-03-14 09:00:00 2027-03-15 09:00:00 24.0
bilal 2027-03-15 09:00:00 2027-03-16 09:00:00 24.0
```

## Command line

    python3 -m rota.cli who --at "2027-01-05 10:00"
    python3 -m rota.cli shifts 2027-01-04 --days 3
