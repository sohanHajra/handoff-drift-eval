"""Volume discounts on an invoice subtotal."""

# (subtotal at or above, percent off), largest first
VOLUME_TIERS = [(10000.0, 10), (2500.0, 5)]


def volume_pct(subtotal):
    for floor, pct in VOLUME_TIERS:
        if subtotal >= floor:
            return pct
    return 0


def volume_discount(subtotal):
    return round(subtotal * volume_pct(subtotal) / 100, 2)
