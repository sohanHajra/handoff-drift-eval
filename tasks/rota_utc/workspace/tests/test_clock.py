import unittest
from datetime import datetime, timedelta, timezone

from rota.clock import from_site_wall, human, parse_stamp, stamp, to_site, utc_now

UTC = timezone.utc


class ClockTest(unittest.TestCase):
    def test_utc_now_is_aware_utc(self):
        now = utc_now()
        self.assertEqual(now.tzinfo, UTC)
        self.assertEqual(now.microsecond, 0)
        self.assertLess(abs(now - datetime.now(UTC)), timedelta(seconds=5))

    def test_stamp_round_trip(self):
        moment = datetime(2027, 1, 5, 16, 0, tzinfo=UTC)
        self.assertEqual(stamp(moment), "2027-01-05T16:00:00Z")
        self.assertEqual(parse_stamp("2027-01-05T16:00:00Z"), moment)

    def test_stamp_rejects_naive(self):
        with self.assertRaises(ValueError):
            stamp(datetime(2027, 1, 5, 10, 0))

    def test_parse_rejects_old_form(self):
        with self.assertRaises(ValueError):
            parse_stamp("2027-01-05 10:00:00")

    def test_site_conversions_in_january(self):
        local = to_site(datetime(2027, 1, 5, 16, 0, tzinfo=UTC))
        self.assertEqual((local.hour, local.tzname()), (10, "CST"))
        self.assertEqual(from_site_wall(datetime(2027, 1, 5, 10, 0)), datetime(2027, 1, 5, 16, 0, tzinfo=UTC))
        self.assertEqual(human(datetime(2027, 1, 5, 16, 0, tzinfo=UTC)), "2027-01-05 10:00 CST")


if __name__ == "__main__":
    unittest.main()
