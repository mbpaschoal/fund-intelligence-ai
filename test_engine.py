import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import engine


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.samples = Path(temporary.name) / "samples"
        shutil.copytree(engine.SAMPLES, self.samples)
        samples_patch = patch.object(engine, "SAMPLES", self.samples)
        samples_patch.start()
        self.addCleanup(samples_patch.stop)

    def replace(self, filename, original, replacement):
        path = self.samples / filename
        content = path.read_text(encoding="utf-8")
        self.assertIn(original, content)
        path.write_text(content.replace(original, replacement, 1), encoding="utf-8")

    def test_reconciles_each_fund_quarter_and_currency(self):
        report = engine.build()
        self.assertEqual(report["version"], "1.0")
        self.assertIs(report["synthetic"], True)
        observed = {
            (row["fund"], row["period"], row["currency"]): (
                row["opening"], row["calls"], row["distributions"], row["adjustments"],
                row["closing"], row["expected"], row["difference"], row["status"],
            )
            for row in report["rows"]
        }
        self.assertEqual(observed, {
            ("Aurora", "2026-Q1", "USD"): (
                "100.00", "30.00", "20.00", "0.00", "115.00", "110.00", "5.00", "review",
            ),
            ("Aurora", "2026-Q2", "USD"): (
                "115.00", "25.00", "5.00", "-3.00", "132.00", "132.00", "0.00", "match",
            ),
            ("Aurora", "2026-Q2", "EUR"): (
                "90.00", "10.00", "0.00", "1.25", "101.25", "101.25", "0.00", "match",
            ),
            ("Veredas", "2026-Q2", "USD"): (
                "1000.00", "0.00", "100.00", "0.00", "900.00", "900.00", "0.00", "match",
            ),
        })

    def test_evidence_carries_pending_notice_and_settlement_dates(self):
        first, second, *_ = engine.build()["rows"]
        pending = next(source for source in first["sources"] if "status=pending" in source["text"])
        self.assertEqual(pending["kind"], "call")
        self.assertEqual(pending["page"], 1)
        self.assertEqual(pending["date"], "2026-03-28")
        self.assertIn("amount=45.00", pending["text"])
        self.assertEqual(first["calls"], "30.00")
        settled = next(source for source in second["sources"] if source["kind"] == "call")
        self.assertEqual(settled["page"], 2)
        self.assertEqual(settled["date"], "2026-04-08")
        self.assertIn("notice_date=2026-03-30", settled["text"])

    def test_generated_report_matches_builder(self):
        report = engine.ROOT / "web" / "report.json"
        self.assertEqual(json.loads(report.read_text(encoding="utf-8")), engine.build())

    def test_duplicate_document_identifier_fails(self):
        self.replace("distributions.txt", "id=DI-AUR-Q1-USD", "id=CA-AUR-Q1-USD")
        with self.assertRaisesRegex(ValueError, "duplicate document identifier"):
            engine.build()

    def test_duplicate_statement_fails(self):
        self.replace(
            "capital-statements.txt",
            "id=ST-AUR-Q2-EUR | fund=Aurora | period=2026-Q2 | currency=EUR",
            "id=ST-AUR-Q2-EUR | fund=Aurora | period=2026-Q2 | currency=USD",
        )
        with self.assertRaisesRegex(ValueError, "duplicate statement"):
            engine.build()

    def test_negative_distribution_fails(self):
        self.replace("distributions.txt", "amount=20.00", "amount=-20.00")
        with self.assertRaisesRegex(ValueError, "positive amount"):
            engine.build()

    def test_missing_currency_statement_fails(self):
        self.replace("capital-calls.txt", "currency=USD", "currency=EUR")
        with self.assertRaisesRegex(ValueError, "missing statement"):
            engine.build()

    def test_discontinuous_balance_fails(self):
        self.replace("capital-statements.txt", "opening=115.00", "opening=110.00")
        with self.assertRaisesRegex(ValueError, "opening does not match prior closing"):
            engine.build()

    def test_gap_in_period_fails(self):
        self.replace(
            "capital-statements.txt",
            "period=2026-Q2 | currency=USD | date=2026-06-30",
            "period=2026-Q3 | currency=USD | date=2026-09-30",
        )
        with self.assertRaisesRegex(ValueError, "gap between 2026-Q1 and 2026-Q3"):
            engine.build()

    def test_pending_notice_with_settlement_fails(self):
        self.replace("capital-calls.txt", "settlement_date=-", "settlement_date=2026-03-30")
        with self.assertRaisesRegex(ValueError, "inconsistent settlement status"):
            engine.build()

    def test_out_of_period_settlement_fails(self):
        self.replace("capital-calls.txt", "settlement_date=2026-01-19", "settlement_date=2026-04-01")
        with self.assertRaisesRegex(ValueError, "event date does not match the quarter"):
            engine.build()

    def test_extra_field_fails(self):
        self.replace("capital-calls.txt", "amount=30.00", "amount=30.00 | currency=USD")
        with self.assertRaisesRegex(ValueError, "invalid record fields"):
            engine.build()

    def test_non_decimal_amount_fails(self):
        self.replace("capital-calls.txt", "amount=30.00", "amount=3E+1")
        with self.assertRaisesRegex(ValueError, "invalid amount"):
            engine.build()

    def test_oversized_document_fails(self):
        (self.samples / "capital-calls.txt").write_bytes(b"x" * (engine.MAX_DOCUMENT_BYTES + 1))
        with self.assertRaisesRegex(ValueError, "exceeds the size limit"):
            engine.build()

    def test_failed_generation_preserves_existing_report(self):
        self.replace("capital-calls.txt", "amount=30.00", "amount=-30.00")
        output = self.samples.parent / "web" / "report.json"
        output.parent.mkdir()
        output.write_bytes(b"previous report")
        with patch.object(engine, "ROOT", self.samples.parent):
            with self.assertRaisesRegex(ValueError, "positive amount"):
                engine.main()
        self.assertEqual(output.read_bytes(), b"previous report")


if __name__ == "__main__":
    unittest.main()
