import unittest

from subbill import ids, validation


class IdsTest(unittest.TestCase):
    def test_round_trip(self):
        self.assertEqual(ids.parse_invoice_id(ids.invoice_id(42)), 42)
        self.assertEqual(ids.credit_note_id("inv-1007"), "cn-1007")

    def test_validation(self):
        self.assertTrue(validation.valid_customer_id("c-004"))
        self.assertFalse(validation.valid_email("not an email"))
        with self.assertRaises(ValueError):
            validation.require_fields({"plan": "team"}, "plan", "seats")


if __name__ == "__main__":
    unittest.main()
