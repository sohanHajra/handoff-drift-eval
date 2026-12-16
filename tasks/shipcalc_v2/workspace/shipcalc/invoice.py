from . import carriers


def build_invoice(order, carrier):
    price = carriers.price(carrier, order.weight_g, order.zone)
    return {
        "order_id": order.order_id,
        "carrier": carrier,
        "amount_cents": round(price * 100),
    }
