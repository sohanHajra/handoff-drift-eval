import unittest

from subbill.checkout import checkout_summary


class CheckoutSummaryTest(unittest.TestCase):
    def test_monthly(self):
        self.assertEqual(checkout_summary("business", 10), ["Business plan, 10 seats", "$120.50 per month"])

    def test_annual(self):
        self.assertEqual(checkout_summary("starter", 1, term="annual"), ["Starter plan, 1 seat", "$91.80 per year"])


if __name__ == "__main__":
    unittest.main()
