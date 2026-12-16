import unittest

from subbill.money import format_usd


class FormatUsdTest(unittest.TestCase):
    def test_cents(self):
        self.assertEqual(format_usd(123456), "$1,234.56")
        self.assertEqual(format_usd(7), "$0.07")
        self.assertEqual(format_usd(0), "$0.00")

    def test_negative(self):
        self.assertEqual(format_usd(-500), "-$5.00")


if __name__ == "__main__":
    unittest.main()
