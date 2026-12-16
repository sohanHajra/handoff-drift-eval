"""Request handlers for the internal billing API. Each takes a parsed JSON body and returns a dict."""
from .. import credit, events, invoice
from ..money import parse_usd
from ..store import fixtures
from ..store.cache import QuoteCache
from ..validation import clean_seats, require_fields
from . import serializers

_cache = None


def quote_cache():
    global _cache
    if _cache is None:
        _cache = QuoteCache()
    return _cache


def handle_quote(body):
    require_fields(body, "plan", "seats")
    term = body.get("term", "monthly")
    seats = clean_seats(body["seats"])
    amount = quote_cache().get(body["plan"], seats, term)
    events.publish("quote.served", plan=body["plan"], seats=seats, term=term)
    return {"plan": body["plan"], "seats": seats, "term": term, "amount": amount}


def handle_invoice_preview(body):
    require_fields(body, "customer_id", "plan", "seats")
    customer = fixtures.customer(body["customer_id"])
    inv = invoice.build_invoice("preview", customer, body["plan"], clean_seats(body["seats"]),
                                body.get("term", "monthly"), body.get("coupon"))
    events.publish("invoice.previewed", customer_id=customer.customer_id)
    return serializers.invoice_to_dict(inv, invoice.totals(inv))


def handle_credit_check(body):
    require_fields(body, "customer_id", "amount")
    customer = fixtures.customer(body["customer_id"])
    approved = credit.can_charge(customer, parse_usd(body["amount"]))
    events.publish("credit.checked", customer_id=customer.customer_id, approved=approved)
    return {"customer_id": customer.customer_id, "approved": approved}
