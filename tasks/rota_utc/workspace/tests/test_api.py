import unittest
from datetime import datetime, timezone

from rota.api.handlers import current_oncall, list_shifts

UTC = timezone.utc


class ApiTest(unittest.TestCase):
    def test_current_oncall(self):
        status, body = current_oncall(datetime(2027, 1, 5, 16, 0, tzinfo=UTC))
        self.assertEqual(status, 200)
        self.assertEqual(body["person"], "alice")

    def test_list_shifts(self):
        status, body = list_shifts("2027-01-04", 2)
        self.assertEqual(status, 200)
        self.assertEqual([s["person"] for s in body["shifts"]], ["dana", "alice"])

    def test_list_shifts_bad_start(self):
        status, _ = list_shifts("01/04/2027")
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
