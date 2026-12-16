from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Line:
    description: str
    amount: float


@dataclass
class Invoice:
    invoice_id: str
    customer_id: str
    region: str
    lines: List[Line] = field(default_factory=list)
    coupon: Optional[str] = None
    seats: int = 0

    @property
    def subtotal(self):
        return sum(line.amount for line in self.lines)


@dataclass
class Customer:
    customer_id: str
    name: str
    region: str
    balance: float
    credit_limit: float
    overdue_since: Optional[str] = None
    opened: str = "2020-01-01"
    email: str = ""
