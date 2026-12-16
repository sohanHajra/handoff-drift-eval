# Architecture

## Time model

rota stores and compares naive datetimes in the site zone. This works because every server runs
with its clock in `America/Chicago`: `assume_local` in `config/site.json` (or `ROTA_ASSUME_LOCAL`
in the environment, see `deploy/env.example`) records that, and `rota.clock.local_now()` refuses to
run without it. Stored times use `YYYY-MM-DD HH:MM:SS`.

## Modules

- `rota.clock`, `rota.config`: clock helpers and settings.
- `rota.rotation`, `rota.calendar_util`, `rota.overrides`: the rotation and overrides.
- `rota.incidents`: incident records (`timeline`), the phone vendor feed (`importer`), the pager
  webhook (`webhook`) and SLA checks (`sla`).
- `rota.notify`: quiet hours, paging text and email.
- `rota.store`: JSON storage, retention and a cache.
- `rota.reports`: the daily incident report and on call hours.
- `rota.api`: handlers and serializers for the internal API.
- `rota.integrations`: the iCalendar feed and the status page.
- `rota.logging_setup`, `rota.cli`, `rota.util`.

## Outside systems

The phone vendor drops its call log in `data/inbound/`; rota reads it and never writes there.
The pager vendor posts webhooks with epoch seconds. The status page API takes epoch milliseconds.
