import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from rota.incidents.timeline import load_incidents, mean_minutes, ordered, time_to_ack, time_to_resolve

RECORDS = {"incidents": [
    {"id": "INC-9", "severity": "sev2", "title": "b", "opened": "2027-01-05T16:00:00Z",
     "acked": "2027-01-05T16:12:00Z", "resolved": "2027-01-05T18:00:00Z"},
    {"id": "INC-8", "severity": "sev1", "title": "a", "opened": "2027-01-05T15:30:00Z",
     "acked": "2027-01-05T15:34:00Z", "resolved": None},
]}


class TimelineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        path = Path(self.tmp.name) / "incidents.json"
        path.write_text(json.dumps(RECORDS))
        self.incidents = load_incidents(path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_durations(self):
        first, second = self.incidents
        self.assertEqual(time_to_ack(first), timedelta(minutes=12))
        self.assertEqual(time_to_resolve(first), timedelta(hours=2))
        self.assertIsNone(time_to_resolve(second))
        self.assertEqual(mean_minutes([time_to_ack(i) for i in self.incidents]), 8.0)

    def test_ordered(self):
        self.assertEqual([i.id for i in ordered(self.incidents)], ["INC-8", "INC-9"])


if __name__ == "__main__":
    unittest.main()
