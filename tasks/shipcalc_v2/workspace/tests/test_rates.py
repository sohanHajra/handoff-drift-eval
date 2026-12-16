import unittest

from shipcalc.rates import quote_cents


class QuoteCentsTest(unittest.TestCase):
    def test_standard(self):
        self.assertEqual(quote_cents(100, "A"), 530)
        self.assertEqual(quote_cents(1200, "B"), 1226)

    def test_weight_rounds_up_to_next_100g(self):
        self.assertEqual(quote_cents(101, "C"), 1035)

    def test_express(self):
        self.assertEqual(quote_cents(1200, "B", service="express"), 1976)

    def test_returns_int(self):
        self.assertIs(type(quote_cents(250, "A")), int)

    def test_unknown_zone(self):
        with self.assertRaises(ValueError):
            quote_cents(100, "Z")


if __name__ == "__main__":
    unittest.main()
