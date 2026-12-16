"""Append only audit trail of billing events, kept in memory and flushed by the API process."""
from . import events

_trail = []


def record(kind, payload):
    _trail.append({"kind": kind, **payload})


def trail():
    return list(_trail)


def reset():
    _trail.clear()


def install():
    for kind in ("invoice.previewed", "credit.checked", "quote.served"):
        events.subscribe(kind, record)
