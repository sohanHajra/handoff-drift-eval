from dataclasses import dataclass


@dataclass(frozen=True)
class Order:
    order_id: str
    weight_g: int
    zone: str
    service: str = "standard"
