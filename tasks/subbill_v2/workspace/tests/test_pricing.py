import unittest

from subbill.pricing import plan_price_cents


class PlanPriceCentsTest(unittest.TestCase):
    def test_monthly(self):
        self.assertEqual(plan_price_cents("starter", 1), 900)
        self.assertEqual(plan_price_cents("business", 10), 12050)

    def test_annual(self):
        self.assertEqual(plan_price_cents("business", 10, term="annual"), 122910)

    def test_returns_int(self):
        self.assertIs(type(plan_price_cents("business", 50)), int)

    def test_unknown_term(self):
        with self.assertRaises(ValueError):
            plan_price_cents("business", 10, term="weekly")

    def test_seat_limit(self):
        with self.assertRaises(ValueError):
            plan_price_cents("starter", 2)


if __name__ == "__main__":
    unittest.main()
