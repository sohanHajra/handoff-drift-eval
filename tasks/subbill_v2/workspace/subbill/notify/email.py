"""Outgoing email messages. Delivery is done by the mail relay; this module only builds messages."""
from ..validation import valid_email
from . import templates

SENDER = "billing@subbill.example"


def message(to, subject, body):
    if not valid_email(to):
        raise ValueError(f"bad address {to!r}")
    return {"from": SENDER, "to": to, "subject": subject, "body": body}


def reminder(customer):
    return message(customer.email, "Your balance is overdue", templates.reminder_text(customer))


def receipt(customer, amount):
    return message(customer.email, "Payment received", templates.receipt_text(customer, amount))
