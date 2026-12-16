"""Input validation for the API and the admin tool."""
import re

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.IGNORECASE)
_CUSTOMER = re.compile(r"^c-\d{3,}$")


def valid_email(text):
    return bool(_EMAIL.match(text or ""))


def valid_customer_id(text):
    return bool(_CUSTOMER.match(text or ""))


def require_fields(body, *names):
    missing = [n for n in names if n not in body]
    if missing:
        raise ValueError("missing fields: " + ", ".join(missing))
    return body


def clean_seats(value):
    seats = int(value)
    if seats < 1:
        raise ValueError("seats must be at least 1")
    return seats
