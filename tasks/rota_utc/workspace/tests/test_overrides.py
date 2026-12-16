import json
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

from rota.overrides import load_overrides, who_at
from rota.rotation import build_rotation

UTC = timezone.utc


class OverridesTest(unittest.TestCase):
    def test_override_wins_inside_its_window(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "overrides.json"
            path.write_text(json.dumps({"overrides": [
                {"person": "chen", "start": "2027-01-05T15:00:00Z", "end": "2027-01-06T15:00:00Z", "reason": "swap"}]}))
            overrides = load_overrides(path)
        self.assertEqual(overrides[0].start, datetime(2027, 1, 5, 15, 0, tzinfo=UTC))
        shifts = build_rotation(date(2027, 1, 4), 3)
        self.assertEqual(who_at(datetime(2027, 1, 5, 20, 0, tzinfo=UTC), shifts, overrides), "chen")
        self.assertEqual(who_at(datetime(2027, 1, 6, 20, 0, tzinfo=UTC), shifts, overrides), "bilal")

    def test_committed_overrides_load(self):
        overrides = load_overrides()
        self.assertTrue(overrides)
        self.assertTrue(all(o.start < o.end for o in overrides))


if __name__ == "__main__":
    unittest.main()
