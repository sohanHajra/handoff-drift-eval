from . import rates

# carrier code -> (rates function, keyword arguments, handling fee in dollars)
HANDLERS = {
    "postline": ("quote", {}, 0.0),
    "postline_next_day": ("quote", {"express": True}, 0.0),
    "dropfast": ("quote", {}, 1.25),
}


def price(carrier, weight_g, zone):
    fn_name, kwargs, handling = HANDLERS[carrier]
    return getattr(rates, fn_name)(weight_g, zone, **kwargs) + handling
