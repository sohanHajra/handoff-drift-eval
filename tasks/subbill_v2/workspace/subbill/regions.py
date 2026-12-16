"""Regions the product sells into, with display names for invoices."""

NAMES = {
    "IL": "Illinois",
    "NY": "New York",
    "OR": "Oregon",
    "TX": "Texas",
    "WA": "Washington",
}


def display_name(code):
    if code not in NAMES:
        raise ValueError(f"unknown region {code!r}")
    return NAMES[code]


def supported():
    return sorted(NAMES)
