import unittest
from datetime import time

from rota import config


class ConfigTest(unittest.TestCase):
    def test_site_settings(self):
        self.assertEqual(config.site()["site_tz"], "America/Chicago")
        self.assertEqual(config.handoff_time(), time(9, 0))
        self.assertEqual(config.quiet_hours(), (22, 7))

    def test_rotation_people(self):
        self.assertEqual(config.rotation()["people"], ["alice", "bilal", "chen", "dana"])


if __name__ == "__main__":
    unittest.main()
