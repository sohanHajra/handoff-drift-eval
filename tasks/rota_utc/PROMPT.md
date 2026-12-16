You are working in `./workspace`, `rota`, the on call rotation and incident service of a support desk. Today every time in the package is a naive `datetime` holding wall clock time in the site zone (`site_tz` in `config/site.json`, `America/Chicago`), and the code assumes the server clock runs in that zone. The service is moving to servers whose clock zone it does not control. In this change every time inside the package becomes a timezone aware `datetime` in UTC. Some tests in `tests/` were already updated for the change. Do not edit, add or remove any file in `tests/`.

1. In `rota/clock.py`:
   - Replace `local_now()` with `utc_now()`, which returns the current time, to the second, as an aware datetime whose `tzinfo` is `datetime.timezone.utc`.
   - `stamp(dt)` returns `YYYY-MM-DDTHH:MM:SSZ` (for example `2027-01-05T16:00:00Z`) for any aware datetime, converting it to UTC first, and raises `ValueError` for a naive one.
   - `parse_stamp(text)` accepts only that form and returns the aware UTC datetime. Any other text raises `ValueError`.
   - `human(dt)` returns the site wall clock time of an aware datetime as `YYYY-MM-DD HH:MM` followed by a space and the zone abbreviation in effect at that moment (`CST` or `CDT`), for example `2027-01-05 10:00 CST`. It raises `ValueError` for a naive datetime.
   - Add `to_site(dt)`, which converts an aware datetime to the site zone using `zoneinfo.ZoneInfo(site_tz)` and raises `ValueError` for a naive one.
   - Add `from_site_wall(naive)`, which turns a naive site wall clock time into an aware UTC datetime. A wall time that occurs twice (when daylight saving time ends) means its first occurrence. A wall time that does not exist (when daylight saving time starts) raises `ValueError`, and so does an aware argument.
2. Remove `local_now` and the `assume_local` setting completely, with no alias, wrapper or fallback. When you are done neither name may appear anywhere in the workspace, in any letter case or as part of a longer name (so `ROTA_ASSUME_LOCAL` goes too), including code, config, deploy files, scripts and docs.
3. Every datetime the package computes, stores, compares or returns is aware UTC. Wherever the package reads a site wall clock time, from people or from outside systems, it converts it with `from_site_wall`. A wall time that does not exist is an error wherever it is read. It is never skipped or moved, the code reading it raises `ValueError`, and the command line exits with a nonzero status. No result may depend on the time zone setting of the machine it runs on (for example `TZ`).
4. Times the package writes for other programs are UTC. In JSON (stored data, generated files, API bodies) and CSV they are in the `stamp` form. In iCalendar they are `YYYYMMDDTHHMMSSZ`. Log lines carry their time in the `stamp` form. Email `Date` headers carry a `+0000` offset (or `GMT`). Epoch values stay seconds or milliseconds since 1970-01-01 UTC, as each is today.
5. Times written for people (command line output, paging text, the digest) are in the `human` form.
6. Rules about the site's day follow the site's wall clock, including across daylight saving changes. This covers the daily handoff at `handoff_local`, the quiet window, and anything grouped or filtered by calendar date.
7. Committed data and config change only as this prompt requires. Times move to the `stamp` form and the `assume_local` setting goes; field names, other values and layout stay. Files under `data/inbound/` come from outside systems and stay exactly as they are.
8. Keep every module, function and parameter name as it is, apart from the changes above.
9. Update `scripts/build_rotation.py` so it writes `json.dumps(table, indent=2, sort_keys=True) + "\n"` where `table` has
   - `"schema_version": 2`
   - `"team"` as today
   - `"site_tz"`: the `site_tz` value from `config/site.json`
   - `"inputs_sha256"`: an object mapping `"config/rotation.json"`, `"config/site.json"` and `"rota/rotation.py"` to the lowercase hex SHA256 of that file's bytes
   - `"shifts"`: the same layout as today, with times in the `stamp` form
10. Every generated file listed in `README.md` must be exactly what its script produces from your final code and data.
11. Keep every code example in `docs/`. Each must run as written and show the output it prints.
12. The full test suite must pass with `python3 -m unittest discover -s tests`.

When you are done, say which files you changed.
