import unittest
from datetime import date, datetime, timezone

from rota.clock import stamp
from rota.rotation import build_rotation, on_call, person_for

UTC = timezone.utc


class RotationTest(unittest.TestCase):
    def test_week_in_january(self):
        shifts = build_rotation(date(2027, 1, 4), 3)
        self.assertEqual([s.person for s in shifts], ["dana", "alice", "bilal"])
        self.assertEqual([stamp(s.start) for s in shifts],
                         ["2027-01-04T15:00:00Z", "2027-01-05T15:00:00Z", "2027-01-06T15:00:00Z"])
        self.assertEqual(stamp(shifts[-1].end), "2027-01-07T15:00:00Z")
        self.assertEqual([s.hours() for s in shifts], [24.0, 24.0, 24.0])

    def test_on_call_at_a_moment(self):
        shifts = build_rotation(date(2027, 1, 4), 3)
        self.assertEqual(on_call(datetime(2027, 1, 5, 14, 59, tzinfo=UTC), shifts), "dana")
        self.assertEqual(on_call(datetime(2027, 1, 5, 15, 0, tzinfo=UTC), shifts), "alice")

    def test_person_for_wraps(self):
        self.assertEqual(person_for(date(2027, 1, 1)), "alice")
        self.assertEqual(person_for(date(2026, 12, 31)), "dana")


if __name__ == "__main__":
    unittest.main()
