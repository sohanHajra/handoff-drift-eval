"""Invoices and their totals.

Order of operations: volume discount on the subtotal, then the coupon on what is left, then tax on
what is left after the coupon.
"""
from . import coupons, discounts, tax
from .catalog import line_for
from .models import Invoice


def build_invoice(invoice_id, customer, plan, seats, term="monthly", coupon=None, extra_lines=()):
    lines = [line_for(plan, seats, term)] + list(extra_lines)
    return Invoice(invoice_id, customer.customer_id, customer.region, lines, coupon, seats)


def totals(inv):
    subtotal = inv.subtotal
    discount = discounts.volume_discount(subtotal)
    after_discount = subtotal - discount
    coupon = coupons.coupon_off(inv.coupon, after_discount)
    taxable = after_discount - coupon
    tax_due = tax.tax_for(taxable, inv.region)
    return {
        "subtotal": round(subtotal, 2),
        "discount": discount,
        "coupon": coupon,
        "tax": tax_due,
        "total": round(taxable + tax_due, 2),
    }
