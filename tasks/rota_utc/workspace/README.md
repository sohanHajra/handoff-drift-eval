# rota

On call rotations and the incident timeline for the support desk: who is on call, overrides,
incident records, SLA checks, paging messages, reports, the internal API and the calendar feed.

## Time

All times in rota are naive `datetime` values holding wall clock time in the site zone
(`site_tz` in `config/site.json`). The servers run with their clock in that zone, which
`assume_local` in `config/site.json` records. `rota.clock.local_now()` reads the clock.

## API

- `rota.clock.local_now()`, `rota.clock.stamp(dt)`, `rota.clock.parse_stamp(text)` and `rota.clock.human(dt)`.
- `rota.rotation.build_rotation(start_day, days)` returns the shifts, one per day, each starting at the
  daily handoff (`handoff_local`).
- `rota.overrides.who_at(at, shifts, overrides)` says who is on call, overrides first.
- `rota.api.handlers` holds the request handlers for the internal API.
- `python3 -m rota.cli who [--at "YYYY-MM-DD HH:MM"]` and `python3 -m rota.cli shifts START [--days N]`.

See `docs/usage.md`, `docs/operations.md` and `docs/architecture.md`.

## Data

- `config/` holds the site settings, the rotation, SLA targets, retention and the status page settings.
- `data/incidents.json` and `data/overrides.json` are the incident and override records.
- `data/inbound/` holds files dropped by outside systems (the phone vendor's call log).

## Generated files

Each of these is written by its script. Do not edit them by hand.

| File | Script |
|---|---|
| `generated/rotation_2027q1.json` | `python3 scripts/build_rotation.py` |
| `generated/oncall_2027q1.ics` | `python3 scripts/build_ics.py` |
| `exports/incidents_daily.csv` | `python3 scripts/export_incidents.py` |

## Tests

    python3 -m unittest discover -s tests
