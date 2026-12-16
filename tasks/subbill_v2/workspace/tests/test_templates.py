import unittest

from subbill.models import Customer
from subbill.notify import email, templates


class TemplatesTest(unittest.TestCase):
    def setUp(self):
        self.customer = Customer("c-900", "Acme", "IL", 4250, 100000, "2026-11-01", "2024-01-01", "ap@acme.example")

    def test_reminder_shows_balance(self):
        self.assertIn("$42.50", templates.reminder_text(self.customer))

    def test_reminder_message(self):
        msg = email.reminder(self.customer)
        self.assertEqual(msg["to"], "ap@acme.example")
        self.assertEqual(msg["subject"], "Your balance is overdue")


if __name__ == "__main__":
    unittest.main()
