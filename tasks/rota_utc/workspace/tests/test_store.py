import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from rota.store.cache import TTLCache
from rota.store.jsonstore import load_records, save_records

UTC = timezone.utc


class StoreTest(unittest.TestCase):
    def test_round_trip(self):
        records = [{"id": "p1", "at": datetime(2027, 1, 5, 16, 0, tzinfo=UTC), "note": "x"}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pages.json"
            save_records(path, "pages", records, ("at",))
            self.assertIn('"2027-01-05T16:00:00Z"', path.read_text())
            self.assertEqual(load_records(path, "pages", ("at",)), records)

    def test_cache_expires(self):
        now = [100.0]
        cache = TTLCache(10, clock=lambda: now[0])
        cache.put("k", 1)
        self.assertEqual(cache.get("k"), 1)
        now[0] = 111.0
        self.assertIsNone(cache.get("k"))


if __name__ == "__main__":
    unittest.main()
