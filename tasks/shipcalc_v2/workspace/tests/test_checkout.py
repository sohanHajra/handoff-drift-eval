import unittest

from shipcalc.checkout import order_summary, price_order
from shipcalc.orders import Order


class CheckoutTest(unittest.TestCase):
    def test_price_order_standard(self):
        self.assertEqual(price_order(Order("o-1", 500, "A")), 670)

    def test_price_order_express(self):
        self.assertEqual(price_order(Order("o-2", 1200, "B", service="express")), 1976)

    def test_summary(self):
        self.assertEqual(order_summary(Order("o-3", 100, "A")), "o-3: $5.30")
        self.assertEqual(order_summary(Order("o-4", 2500, "C", service="express")), "o-4: $37.45")
        self.assertEqual(order_summary(Order("o-5", 250, "A")), "o-5: $6.00")


if __name__ == "__main__":
    unittest.main()
