import unittest
from datetime import date

from subbill import cycles


class CyclesTest(unittest.TestCase):
    def test_add_months_clamps_day(self):
        self.assertEqual(cycles.add_months(date(2026, 1, 31), 1), date(2026, 2, 28))

    def test_next_renewal(self):
        self.assertEqual(cycles.next_renewal(date(2026, 1, 15), "monthly", date(2026, 3, 20)), date(2026, 4, 15))
        self.assertEqual(cycles.next_renewal(date(2025, 6, 1), "annual", date(2026, 3, 1)), date(2026, 6, 1))

    def test_proration(self):
        self.assertEqual(cycles.proration_fraction(date(2026, 4, 1), "monthly", date(2026, 4, 11)), (20, 30))


if __name__ == "__main__":
    unittest.main()
