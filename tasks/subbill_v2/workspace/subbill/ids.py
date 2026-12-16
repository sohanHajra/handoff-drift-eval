"""Identifiers for invoices, credit notes and events."""
import itertools
import re

_INVOICE = re.compile(r"^inv-(\d{4,})$")
_counter = itertools.count(1)


def invoice_id(number):
    if number < 1:
        raise ValueError("invoice numbers start at 1")
    return f"inv-{number:04d}"


def parse_invoice_id(text):
    m = _INVOICE.match(text)
    if not m:
        raise ValueError(f"not an invoice id: {text!r}")
    return int(m.group(1))


def credit_note_id(invoice):
    return f"cn-{parse_invoice_id(invoice):04d}"


def event_id(prefix="evt"):
    return f"{prefix}-{next(_counter):06d}"
