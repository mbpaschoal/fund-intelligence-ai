"""Independent acceptance tests for the synthetic reconciliation demo."""

import json
import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import engine


ROOT = Path(__file__).resolve().parent
AMOUNT_FIELDS = ("opening", "calls", "distributions", "adjustments", "closing", "expected", "difference")
ACCOUNT_FIELDS = ("fund", "period", "currency")
AURORA_Q1_USD = ("Aurora", "2026-Q1", "USD")
AURORA_Q2_USD = ("Aurora", "2026-Q2", "USD")
AURORA_Q2_EUR = ("Aurora", "2026-Q2", "EUR")
VEREDAS_Q2_USD = ("Veredas", "2026-Q2", "USD")

# The README's original USD discrepancy plus the other three synthetic accounts.
EXPECTED_ACCOUNTS = {
    AURORA_Q1_USD: ("100.00", "30.00", "20.00", "0.00", "115.00", "110.00", "5.00", "review"),
    AURORA_Q2_USD: ("115.00", "25.00", "5.00", "-3.00", "132.00", "132.00", "0.00", "match"),
    AURORA_Q2_EUR: ("90.00", "10.00", "0.00", "1.25", "101.25", "101.25", "0.00", "match"),
    VEREDAS_Q2_USD: ("1000.00", "0.00", "100.00", "0.00", "900.00", "900.00", "0.00", "match"),
}

# Six field checks per source: type, fund, period, currency, event date and value.
# A statement's value check requires all three of its monetary fields to match.
EXPECTED_SOURCES = {
    "ST-AUR-Q1-USD": ("statement", AURORA_Q1_USD, "2026-03-31", ("100.00", "0.00", "115.00"), 1),
    "ST-AUR-Q2-USD": ("statement", AURORA_Q2_USD, "2026-06-30", ("115.00", "-3.00", "132.00"), 2),
    "ST-AUR-Q2-EUR": ("statement", AURORA_Q2_EUR, "2026-06-30", ("90.00", "1.25", "101.25"), 2),
    "ST-VER-Q2-USD": ("statement", VEREDAS_Q2_USD, "2026-06-30", ("1000.00", "0.00", "900.00"), 3),
    "CA-AUR-Q1-USD": ("call", AURORA_Q1_USD, "2026-01-19", ("30.00",), 1),
    "CA-AUR-Q1-PENDING": ("call", AURORA_Q1_USD, "2026-03-28", ("45.00",), 1),
    "CA-AUR-Q2-USD": ("call", AURORA_Q2_USD, "2026-04-08", ("25.00",), 2),
    "CA-AUR-Q2-EUR": ("call", AURORA_Q2_EUR, "2026-04-17", ("10.00",), 2),
    "DI-AUR-Q1-USD": ("distribution", AURORA_Q1_USD, "2026-02-09", ("20.00",), 1),
    "DI-AUR-Q2-USD": ("distribution", AURORA_Q2_USD, "2026-05-11", ("5.00",), 2),
    "DI-VER-Q2-USD": ("distribution", VEREDAS_Q2_USD, "2026-06-12", ("100.00",), 2),
}

SOURCE_FILES = {
    "statement": "capital-statements.txt",
    "call": "capital-calls.txt",
    "distribution": "distributions.txt",
}

# Fresh synthetic fixture, separate from the demo measurement and README regression.
QA_STATEMENT = (
    "id=QA-ST | fund=Example | period=2027-Q3 | currency=EUR | date=2027-09-30"
    " | opening=40.11 | adjustments=-1.00 | closing=29.99"
)
QA_CALL = (
    "id=QA-CA | fund=Example | period=2027-Q3 | currency=EUR | notice_date=2027-07-10"
    " | settlement_date=2027-07-13 | status=settled | amount=3.32"
)
QA_PENDING = (
    "id=QA-PENDING | fund=Example | period=2027-Q3 | currency=EUR | notice_date=2027-09-29"
    " | settlement_date=- | status=pending | amount=80.00"
)
QA_DISTRIBUTION = (
    "id=QA-DI | fund=Example | period=2027-Q3 | currency=EUR | notice_date=2027-08-01"
    " | settlement_date=2027-08-03 | status=settled | amount=12.43"
)


def build_qa_fixture(statements=QA_STATEMENT, calls=f"{QA_CALL}\n{QA_PENDING}", distributions=QA_DISTRIBUTION):
    with TemporaryDirectory() as folder:
        path = Path(folder)
        docs = {"statement": statements, "call": calls, "distribution": distributions}
        for kind, records in docs.items():
            (path / SOURCE_FILES[kind]).write_text(f"=== Page 1 ===\n{records}\n", encoding="utf-8")
        with patch.object(engine, "SAMPLES", path):
            return engine.build()


class DemoAcceptance(unittest.TestCase):
    def test_readme_regression(self):
        """USD 100 + 30 - 20 = 110; the stated USD 115 differs by USD 5."""
        rows = engine.build()["rows"]
        matching_rows = [row for row in rows if tuple(row[field] for field in ACCOUNT_FIELDS) == AURORA_Q1_USD]
        self.assertEqual(len(matching_rows), 1)
        row = matching_rows[0]
        self.assertEqual(Decimal(row["opening"]), Decimal("100"))
        self.assertEqual(Decimal(row["calls"]), Decimal("30"))
        self.assertEqual(Decimal(row["distributions"]), Decimal("20"))
        self.assertEqual(Decimal(row["adjustments"]), Decimal("0"))
        self.assertEqual(Decimal(row["closing"]), Decimal("115"))
        self.assertEqual(Decimal(row["expected"]), Decimal("110"))
        self.assertEqual(Decimal(row["difference"]), Decimal("5"))
        self.assertEqual(row["status"], "review")

    def test_four_accounts_isolate_funds_currencies_and_periods(self):
        rows = engine.build()["rows"]
        actual = {
            tuple(row[field] for field in ACCOUNT_FIELDS): tuple(row[field] for field in (*AMOUNT_FIELDS, "status"))
            for row in rows
        }
        self.assertEqual(len(rows), 4)
        self.assertEqual(actual, EXPECTED_ACCOUNTS)

    def test_alert_detection_one_positive_three_negatives(self):
        flagged = {
            tuple(row[field] for field in ACCOUNT_FIELDS)
            for row in engine.build()["rows"] if row["status"] == "review"
        }
        self.assertEqual(flagged, {AURORA_Q1_USD})

    def test_66_fields_and_11_page_traces(self):
        actual_ids = []
        for row in engine.build()["rows"]:
            for source in row["sources"]:
                identifier = source["id"]
                actual_ids.append(identifier)
                with self.subTest(source=identifier):
                    kind, account, day, values, page = EXPECTED_SOURCES[identifier]
                    tokens = dict(token.split("=", 1) for token in source["text"].split(" | "))
                    amount_keys = ("opening", "adjustments", "closing") if kind == "statement" else ("amount",)
                    self.assertEqual(source["kind"], kind)
                    self.assertEqual(tuple(row[field] for field in ACCOUNT_FIELDS), account)
                    self.assertEqual(source["date"], day)
                    self.assertEqual(tuple(tokens[key] for key in amount_keys), values)
                    self.assertEqual(source["page"], page)
                    document = (ROOT / "samples" / SOURCE_FILES[kind]).read_text(encoding="utf-8")
                    page_text = document.split(f"=== Page {page} ===\n", 1)[1].split("=== Page ", 1)[0]
                    self.assertIn(source["text"], page_text.splitlines())
        self.assertCountEqual(actual_ids, EXPECTED_SOURCES.keys())

    def test_browser_report_matches_engine(self):
        report = json.loads((ROOT / "web" / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(report, engine.build())
        self.assertEqual(report["version"], "1.0")
        self.assertIs(report["synthetic"], True)


class FreshAcceptance(unittest.TestCase):
    def test_negative_variance_signed_adjustment_and_pending_notice(self):
        row, = build_qa_fixture()["rows"]
        self.assertEqual(tuple(row[field] for field in ACCOUNT_FIELDS), ("Example", "2027-Q3", "EUR"))
        self.assertEqual(
            tuple(row[field] for field in (*AMOUNT_FIELDS, "status")),
            ("40.11", "3.32", "12.43", "-1.00", "29.99", "30.00", "-0.01", "review"),
        )
        pending, = [source for source in row["sources"] if source["id"] == "QA-PENDING"]
        self.assertEqual(pending["date"], "2027-09-29")
        self.assertIn("status=pending | amount=80.00", pending["text"])

    def test_duplicate_identifier_fails_instead_of_double_counting(self):
        with self.assertRaisesRegex(ValueError, "duplicate document identifier"):
            build_qa_fixture(calls=f"{QA_CALL}\n{QA_CALL}")

    def test_invalid_sign_wrong_currency_or_out_of_period_fail(self):
        cases = (
            ("negative distribution", QA_DISTRIBUTION.replace("12.43", "-12.43"), "positive amount"),
            ("orphan currency", QA_DISTRIBUTION.replace("EUR", "USD"), "missing statement"),
            ("late settlement", QA_DISTRIBUTION.replace("2027-08-03", "2027-10-03"), "does not match the quarter"),
        )
        for scenario, distributions, error in cases:
            with self.subTest(scenario=scenario), self.assertRaisesRegex(ValueError, error):
                build_qa_fixture(distributions=distributions)


if __name__ == "__main__":
    unittest.main()
