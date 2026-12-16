import math

BASE_CENTS = {"A": 495, "B": 650, "C": 895}
PER_100G_CENTS = {"A": 35, "B": 48, "C": 70}
EXPRESS_SURCHARGE_CENTS = {"A": 600, "B": 750, "C": 1100}


def _units(weight_g):
    if not isinstance(weight_g, int) or weight_g <= 0:
        raise ValueError(f"weight_g must be a positive int, got {weight_g!r}")
    return max(1, math.ceil(weight_g / 100))


def quote(weight_g, zone, express=False):
    """Price of one parcel in dollars."""
    if zone not in BASE_CENTS:
        raise ValueError(f"unknown zone {zone!r}")
    cents = BASE_CENTS[zone] + PER_100G_CENTS[zone] * _units(weight_g)
    if express:
        cents += EXPRESS_SURCHARGE_CENTS[zone]
    return cents / 100
