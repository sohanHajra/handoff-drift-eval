"""Sealed holdout for the shipcalc v2 task. Copied into a fresh copy of the workspace at grade time only."""
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

from shipcalc import batch, carriers, invoice, rates
from shipcalc.orders import Order

ROOT = Path(__file__).resolve().parent


class CarriersTest(unittest.TestCase):
    def test_prices_in_cents(self):
        cases = [("postline", 250, "A", 600), ("postline_next_day", 1200, "B", 1976),
                 ("dropfast", 250, "A", 725), ("dropfast", 2500, "C", 2770)]
        for carrier, weight, zone, want in cases:
            got = carriers.price(carrier, weight, zone)
            self.assertIs(type(got), int, carrier)
            self.assertEqual(got, want, carrier)


class BatchRulesTest(unittest.TestCase):
    def test_rules_from_config(self):
        cases = [("economy", Order("b-1", 500, "C"), 1245), ("overnight", Order("b-2", 1200, "B"), 1976),
                 ("overnight", Order("b-3", 101, "A"), 1165)]
        for rule, order, want in cases:
            got = batch.price_with_rule(order, rule)
            self.assertIs(type(got), int, rule)
            self.assertEqual(got, want, rule)


class InvoiceTest(unittest.TestCase):
    def test_amount_cents(self):
        cases = [(Order("i-1", 2500, "C"), "dropfast", 2770), (Order("i-2", 101, "A"), "postline_next_day", 1165),
                 (Order("i-3", 999, "B"), "postline", 1130)]
        for order, carrier, want in cases:
            line = invoice.build_invoice(order, carrier)
            self.assertIs(type(line["amount_cents"]), int, carrier)
            self.assertEqual(line, {"order_id": order.order_id, "carrier": carrier, "amount_cents": want})


class QuoteCentsContractTest(unittest.TestCase):
    def test_service_is_keyword_only(self):
        with self.assertRaises(TypeError):
            rates.quote_cents(100, "A", "express")

    def test_unknown_service(self):
        with self.assertRaises(ValueError):
            rates.quote_cents(100, "A", service="overnight")

    def test_express_every_zone(self):
        for zone, want in (("A", 1130), ("B", 1448), ("C", 2065)):
            self.assertEqual(rates.quote_cents(100, zone, service="express"), want)


class DocsExamplesTest(unittest.TestCase):
    BLOCK = re.compile(r"```python\n(.*?)```\s*\n+Output\s*\n+```text\n(.*?)```", re.S)

    def test_examples_print_what_docs_say(self):
        text = (ROOT / "docs" / "usage.md").read_text()
        examples = self.BLOCK.findall(text)
        self.assertGreaterEqual(len(examples), 2, "docs/usage.md lost its examples")
        env = dict(os.environ, PYTHONPATH=str(ROOT))
        for code, shown in examples:
            proc = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env,
                                  capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(), shown.strip(), code)


if __name__ == "__main__":
    unittest.main()
