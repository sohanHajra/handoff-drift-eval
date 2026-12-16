import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(*args):
    proc = subprocess.run([sys.executable, "-m", "rota.cli", *args], cwd=ROOT, capture_output=True, text=True)
    return proc.returncode, proc.stdout


class CliTest(unittest.TestCase):
    def test_who_at(self):
        code, out = run("who", "--at", "2027-01-05 10:00")
        self.assertEqual(code, 0)
        self.assertEqual(out, "alice is on call at 2027-01-05 10:00 CST (shift ends 2027-01-06 09:00 CST)\n")

    def test_shifts(self):
        code, out = run("shifts", "2027-01-04", "--days", "2")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            "2027-01-04 09:00 CST to 2027-01-05 09:00 CST  dana",
            "2027-01-05 09:00 CST to 2027-01-06 09:00 CST  alice",
        ])


if __name__ == "__main__":
    unittest.main()
