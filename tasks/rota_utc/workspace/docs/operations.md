# Operations

## Nightly jobs

The export job (`deploy/rota-export.service`) runs `scripts/export_incidents.py` once a night and
writes `exports/incidents_daily.csv`, one row per day with incidents. The rotation and calendar
feed for the quarter are rebuilt by hand when the rotation changes:

    python3 scripts/build_rotation.py
    python3 scripts/build_ics.py

## Paging

Pages for sev2 and sev3 incidents wait until the quiet window in `config/site.json` is over;
sev1 pages go out at once. The text sent to the person paged looks like this.

```python
from datetime import datetime

from rota.models import Page
from rota.notify.messages import page_text

page = Page("INC-2041", "chen", datetime(2026, 7, 4, 14, 5), "sms")
print(page_text(page, "Checkout errors"))
```

Output

```text
[rota] chen, you are paged for INC-2041 (Checkout errors) at 2026-07-04 14:05 by sms.
```

## Retention

Incidents older than `keep_days` (`config/retention.json`) leave the working set. The records stay
in `data/incidents.json`; only reports and the API stop showing them.
