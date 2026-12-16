import unittest
from datetime import date

from subbill.risk.score import needs_review, review_reasons

OPENED = date(2024, 1, 1)
TODAY = date(2026, 12, 1)


class ReviewTest(unittest.TestCase):
    def test_large_invoice(self):
        self.assertEqual(review_reasons(500000, 10, OPENED, TODAY), ["amount"])

    def test_small_invoice(self):
        self.assertFalse(needs_review(1999, 1, OPENED, TODAY))

    def test_many_seats(self):
        self.assertEqual(review_reasons(1000, 250, OPENED, TODAY), ["seats"])


if __name__ == "__main__":
    unittest.main()
