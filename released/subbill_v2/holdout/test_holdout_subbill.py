"""Sealed holdout for the subbill v2 task. Copied into a fresh copy of the workspace at grade time only,
together with _holdout_expected_subbill.json (expected.json in the private directory)."""
import io
import json
import os
import re
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path

from subbill import catalog, coupons, discounts, invoice, money, pricing, tax
from subbill.api import handlers
from subbill.export.csv_writer import write_csv
from subbill.export.rows import rows
from subbill.models import Customer
from subbill.notify import dunning, templates
from subbill.reports import monthly
from subbill.risk.score import review_reasons
from subbill.store import fixtures

ROOT = Path(__file__).resolve().parent
EXPECTED = json.loads((ROOT / "_holdout_expected_subbill.json").read_text())
OLD = date(2024, 1, 1)
TODAY = date(2026, 12, 1)


def assert_int(case, value, msg=None):
    case.assertIs(type(value), int, msg)


class PricingTest(unittest.TestCase):
    def test_prices(self):
        for plan, seats, term, want in [("team", 3, "monthly", 3304), ("team", 3, "annual", 33701),
                                        ("team", 25, "monthly", 12874), ("team", 1, "monthly", 2434),
                                        ("enterprise", 1, "monthly", 21060), ("enterprise", 100, "annual", 1386180)]:
            got = pricing.plan_price_cents(plan, seats, term=term)
            assert_int(self, got, (plan, seats, term))
            self.assertEqual(got, want, (plan, seats, term))

    def test_term_keyword_only(self):
        with self.assertRaises(TypeError):
            pricing.plan_price_cents("team", 3, "annual")

    def test_unknown_term(self):
        with self.assertRaises(ValueError):
            pricing.plan_price_cents("team", 3, term="yearly")

    def test_old_name_gone(self):
        self.assertFalse(hasattr(pricing, "quote_plan"))


class CatalogTest(unittest.TestCase):
    def test_lines_from_config(self):
        for plan, seats, term, want in [("team", 3, "annual", 33701), ("enterprise", 100, "monthly", 135900)]:
            line = catalog.line_for(plan, seats, term)
            assert_int(self, line.amount)
            self.assertEqual(line.amount, want)


class TaxDiscountCouponTest(unittest.TestCase):
    def test_tax(self):
        for amount, region, want in [(3304, "IL", 206), (12345, "NY", 1096), (9000, "OR", 0), (8, "IL", 0),
                                     (24, "IL", 2)]:
            got = tax.tax_for(amount, region)
            assert_int(self, got, (amount, region))
            self.assertEqual(got, want, (amount, region))

    def test_volume_tiers(self):
        for subtotal, want in [(3304, 0), (249999, 0), (250000, 5), (999999, 5), (1000000, 10)]:
            self.assertEqual(discounts.volume_pct(subtotal), want, subtotal)

    def test_volume_discount_rounding(self):
        self.assertEqual(discounts.volume_discount(250010), 12500)
        self.assertEqual(discounts.volume_discount(250030), 12502)
        assert_int(self, discounts.volume_discount(250030))

    def test_coupons(self):
        for code, amount, want in [("WELCOME5", 3304, 500), ("WELCOME5", 300, 300), ("BIG50", 39999, 0),
                                   ("BIG50", 40000, 5000), ("SAVE10", 3305, 330), ("SAVE10", 3315, 332), (None, 3304, 0)]:
            got = coupons.coupon_off(code, amount)
            assert_int(self, got, code)
            self.assertEqual(got, want, (code, amount))


class InvoiceTest(unittest.TestCase):
    def test_built_invoices(self):
        cases = [("c-007", "enterprise", 1000, "annual", None,
                  {"subtotal": 12034980, "discount": 1203498, "coupon": 0, "tax": 961294, "total": 11792776}),
                 ("c-004", "business", 50, "monthly", "SAVE10",
                  {"subtotal": 40650, "discount": 0, "coupon": 4065, "tax": 2378, "total": 38963}),
                 ("c-006", "team", 50, "annual", "BIG50",
                  {"subtotal": 242240, "discount": 0, "coupon": 5000, "tax": 14828, "total": 252068})]
        for cid, plan, seats, term, code, want in cases:
            inv = invoice.build_invoice("t", fixtures.customer(cid), plan, seats, term, code)
            got = invoice.totals(inv)
            self.assertEqual(json.dumps(got, sort_keys=True), json.dumps(want, sort_keys=True), (cid, plan))

    def test_fixture_invoices(self):
        for inv in fixtures.load_invoices():
            got = invoice.totals(inv)
            want = EXPECTED["invoice_totals"][inv.invoice_id]
            self.assertEqual(json.dumps(got, sort_keys=True), json.dumps(want, sort_keys=True), inv.invoice_id)


class RiskTest(unittest.TestCase):
    def test_amount_threshold(self):
        self.assertEqual(review_reasons(3000, 1, OLD, TODAY), [])
        self.assertEqual(review_reasons(250000, 1, OLD, TODAY), [])
        self.assertEqual(review_reasons(250001, 1, OLD, TODAY), ["amount"])

    def test_new_account_threshold(self):
        opened = date(2026, 11, 20)
        self.assertEqual(review_reasons(39999, 1, opened, TODAY), [])
        self.assertEqual(review_reasons(45000, 1, opened, TODAY), ["new_account_amount"])


class DunningTest(unittest.TestCase):
    def test_threshold(self):
        def cust(balance):
            return Customer("c-9", "X", "IL", balance, 100000, "2026-11-01")
        self.assertEqual(dunning.to_remind([cust(499)], TODAY), [])
        self.assertEqual(len(dunning.to_remind([cust(500)], TODAY)), 1)

    def test_fixture_customers(self):
        got = [c.customer_id for c in dunning.to_remind(fixtures.load_customers(), TODAY)]
        self.assertEqual(got, ["c-004", "c-006", "c-007"])

    def test_reminder_text(self):
        self.assertIn("$227.75", templates.reminder_text(fixtures.customer("c-004")))


class ApiTest(unittest.TestCase):
    def setUp(self):
        handlers._cache = None

    def test_quote_from_cache(self):
        got = handlers.handle_quote({"plan": "team", "seats": 3, "term": "annual"})["amount"]
        assert_int(self, got)
        self.assertEqual(got, 33701)
        got = handlers.handle_quote({"plan": "business", "seats": 100})["amount"]
        assert_int(self, got)
        self.assertEqual(got, 76400)

    def test_quote_not_cached(self):
        got = handlers.handle_quote({"plan": "enterprise", "seats": 2000, "term": "monthly"})["amount"]
        assert_int(self, got)
        self.assertEqual(got, 2339900)

    def test_invoice_preview(self):
        got = handlers.handle_invoice_preview({"customer_id": "c-001", "plan": "team", "seats": 3})
        for k, want in (("subtotal", 3304), ("tax", 206), ("total", 3510)):
            assert_int(self, got[k], k)
            self.assertEqual(got[k], want, k)
        self.assertEqual(got["lines"][0]["amount"], 3304)

    def test_credit_check(self):
        for amount, want in (("$150.00", True), ("$180", True), ("$180.01", False), ("1,000", False)):
            got = handlers.handle_credit_check({"customer_id": "c-003", "amount": amount})["approved"]
            self.assertEqual(got, want, amount)

    def test_parse_usd(self):
        for text, want in (("$1,234.56", 123456), ("-$0.07", -7), ("12.5", 1250), ("$19.99", 1999)):
            got = money.parse_usd(text)
            assert_int(self, got, text)
            self.assertEqual(got, want, text)


class ReportsTest(unittest.TestCase):
    def test_ledger(self):
        invs = fixtures.load_invoices()
        got = monthly.revenue_by_region(invs)
        self.assertEqual(json.dumps(got, sort_keys=True), json.dumps(EXPECTED["revenue_by_region"], sort_keys=True))
        tax_total = monthly.tax_collected(invs)
        assert_int(self, tax_total)
        self.assertEqual(tax_total, EXPECTED["tax_collected"])

    def test_csv_export(self):
        buf = io.StringIO()
        write_csv(rows(fixtures.load_invoices()), buf)
        self.assertEqual(buf.getvalue(), EXPECTED["export_csv"])


class CliTest(unittest.TestCase):
    def test_cli(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT))
        for args, want in ((["team", "3"], "$33.04 per month"), (["enterprise", "1000", "--annual"], "$120,349.80 per year")):
            proc = subprocess.run([sys.executable, "-m", "subbill.cli"] + args, cwd=ROOT, env=env,
                                  capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(), want)


class DocsExamplesTest(unittest.TestCase):
    BLOCK = re.compile(r"```(python|bash)\n(.*?)```\s*\n+Output\s*\n+```text\n(.*?)```", re.S)

    def test_examples_print_what_docs_say(self):
        text = (ROOT / "docs" / "usage.md").read_text()
        examples = self.BLOCK.findall(text)
        self.assertGreaterEqual(len(examples), 3, "docs/usage.md lost its examples")
        env = dict(os.environ, PYTHONPATH=str(ROOT))
        for lang, code, shown in examples:
            cmd = [sys.executable, "-c", code] if lang == "python" else ["bash", "-c", code]
            proc = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(proc.stdout.strip(), shown.strip(), code)


if __name__ == "__main__":
    unittest.main()
