from .rates import quote


def price_order(order):
    return quote(order.weight_g, order.zone, express=order.service == "express")


def order_summary(order):
    return f"{order.order_id}: ${price_order(order):.2f}"
