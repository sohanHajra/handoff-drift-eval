"""Formatting and parsing of amounts for receipts, emails, the CLI and the admin tool."""


def format_usd(amount):
    """'$1,234.50' for 1234.5, '-$5.00' for -5."""
    sign = "-" if amount < 0 else ""
    return f"{sign}${abs(amount):,.2f}"


def parse_usd(text):
    """Inverse of format_usd, for amounts typed into the admin tool. Accepts '1234.5', '$1,234.50', '-$5'."""
    t = text.strip().replace(",", "")
    negative = t.startswith("-")
    t = t.lstrip("-").lstrip("$")
    if not t:
        raise ValueError(f"not an amount: {text!r}")
    value = round(float(t), 2)
    return -value if negative else value
