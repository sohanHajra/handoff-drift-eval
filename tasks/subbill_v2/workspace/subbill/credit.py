"""Credit checks before a charge."""


def headroom(customer):
    return customer.credit_limit - customer.balance


def can_charge(customer, amount):
    return amount <= headroom(customer)
