"""Text of customer emails."""
from ..money import format_usd

REMINDER = (
    "Hello {name},\n\n"
    "Your balance of {balance} has been overdue since {since}. "
    "Please pay it from the billing page to keep your seats active.\n"
)

RECEIPT = "Hello {name},\n\nThank you. We received your payment of {amount}.\n"


def reminder_text(customer):
    return REMINDER.format(name=customer.name, balance=format_usd(customer.balance), since=customer.overdue_since)


def receipt_text(customer, amount):
    return RECEIPT.format(name=customer.name, amount=format_usd(amount))
