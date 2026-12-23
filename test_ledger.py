"""Regression and contract tests for the capital account ledger."""

from decimal import localcontext
import unittest

from ledger import LABELS, reconcile, synthetic, validate


def statement(identifier, period, day, **fields):
    return {
        "id": identifier, "kind": "statement", "fund": "Fundo Exemplo",
        "investor": "Investidor A", "currency": "USD", "period": period, "date": day,
        "opening": "10.00", "closing": "10.00", **fields,
    }


def movement(identifier, kind, day, amount, **fields):
    period = {"03": "2026-Q1", "04": "2026-Q2", "07": "2026-Q3"}[day[5:7]]
    return {
        "id": identifier, "kind": kind, "fund": "Fundo Exemplo",
        "investor": "Investidor A", "currency": "USD", "period": period, "date": day,
        "amount": amount, **fields,
    }


class LedgerTests(unittest.TestCase):
    def test_synthetic_walkthrough(self):
        rows = reconcile(synthetic())
        self.assertEqual(rows, reconcile(list(reversed(synthetic()))))
        eur, usd_q1, usd_q2, brl = rows
        self.assertEqual((eur["currency"], eur["expected"], eur["status"]), ("EUR", "62.00", "match"))
        self.assertEqual(
            [usd_q1[key] for key in ("calls", "expected", "difference", "called", "uncalled", "outstanding")],
            ["30.00", "112.00", "0.00", "80.00", "170.00", "50.00"],
        )
        self.assertEqual(usd_q1["alerts"], ["call_partial"])
        self.assertEqual(
            [usd_q2[key] for key in ("calls", "expected", "difference", "called", "uncalled", "outstanding", "status")],
            ["50.00", "151.00", "0.00", "80.00", "170.00", "0.00", "match"],
        )
        self.assertTrue({"AU-C1", "AU-P1", "AU-P2"}.issubset(record["id"] for record in usd_q2["sources"]))
        self.assertEqual((brl["distributions"], brl["difference"]), ("8.00", "4.00"))
        self.assertEqual(
            set(brl["alerts"]), {"possible_duplicate", "manifest_missing", "balance_difference", "hypothesis_duplicate"},
        )
        self.assertTrue(all(code in LABELS for row in rows for code in row["alerts"]))

    def test_split_payments_follow_payment_quarters(self):
        rows = reconcile([
            statement("q1", "2026-Q1", "2026-03-31", closing="10.00"),
            statement("q2", "2026-Q2", "2026-06-30", closing="11.00"),
            statement("q3", "2026-Q3", "2026-09-30", opening="11.00", closing="13.00"),
            movement("notice", "call", "2026-03-30", "3.00"),
            movement("payment1", "settlement", "2026-04-02", "1.00", ref="notice"),
            movement("payment2", "settlement", "2026-07-02", "2.00", ref="notice"),
        ])
        self.assertEqual([row["calls"] for row in rows], ["0.00", "1.00", "2.00"])
        self.assertEqual([row["outstanding"] for row in rows], ["3.00", "2.00", "0.00"])
        self.assertEqual([row["alerts"] for row in rows], [["call_pending"], ["call_partial"], []])

    def test_account_and_currency_boundaries(self):
        rows = reconcile([
            statement("alice-usd", "2026-Q1", "2026-03-31"),
            statement("bob-usd", "2026-Q1", "2026-03-31", investor="Investidor B", closing="20.00"),
            statement("alice-eur", "2026-Q1", "2026-03-31", currency="EUR", closing="20.00"),
            movement("call", "call", "2026-03-01", "10.00"),
            movement("eur", "settlement", "2026-03-03", "10.00", ref="call", currency="EUR"),
            movement("bob", "settlement", "2026-03-03", "10.00", ref="call", investor="Investidor B"),
        ])
        self.assertEqual([(row["currency"], row["calls"], row["outstanding"]) for row in rows], [
            ("EUR", "10.00", "0.00"), ("USD", "0.00", "10.00"), ("USD", "10.00", "0.00"),
        ])
        self.assertIn("settlement_account_mismatch", rows[0]["alerts"])
        self.assertIn("settlement_account_mismatch", rows[2]["alerts"])
        self.assertEqual({"alice-eur", "eur"}, {record["id"] for record in rows[0]["sources"]})

    def test_all_balance_components_and_cent_exactness(self):
        record = statement(
            "q1", "2026-Q1", "2026-03-31", closing="10.06",
            adjustments="-0.02", fees="0.01", expenses="0.02", gains="0.15", losses="0.04",
        )
        with localcontext() as context:
            context.prec = 2
            row, = reconcile([record])
        self.assertEqual((row["expected"], row["difference"], row["status"]), ("10.06", "0.00", "match"))
        record["closing"] = "10.05"
        row, = reconcile([record])
        self.assertEqual((row["difference"], row["status"]), ("-0.01", "review"))

    def test_commitment_limits_and_continuity(self):
        before = statement("q1", "2026-Q1", "2026-03-31", commitment="100.00", prior_called="95.00")
        after = statement(
            "q2", "2026-Q2", "2026-06-30", opening="11.00", closing="11.00",
            commitment="110.00", prior_called="97.00",
        )
        first, second = reconcile([before, after, movement("call", "call", "2026-03-30", "10.00")])
        self.assertEqual((first["called"], first["uncalled"]), ("105.00", "-5.00"))
        self.assertIn("commitment_exceeded", first["alerts"])
        self.assertEqual((second["called"], second["uncalled"]), ("97.00", "13.00"))
        self.assertTrue({
            "opening_discontinuity", "prior_called_discontinuity", "commitment_changed", "call_pending",
        }.issubset(second["alerts"]))

    def test_period_gap_preserves_notice_but_does_not_infer_prior_called(self):
        first, third = reconcile([
            statement("q1", "2026-Q1", "2026-03-31", prior_called="0.00"),
            statement("q3", "2026-Q3", "2026-09-30", commitment="100.00"),
            movement("notice", "call", "2026-03-29", "33.00"),
        ])
        self.assertEqual(first["called"], "33.00")
        self.assertEqual((third["called"], third["uncalled"], third["outstanding"]), ("", "", "33.00"))
        self.assertEqual(set(third["alerts"]), {"call_pending", "period_gap"})

    def test_missing_and_conflicting_statements_remain_in_review(self):
        paid = movement("dist", "distribution", "2026-03-23", "1.00")
        missing, = reconcile([paid])
        self.assertEqual(missing["distributions"], "1.00")
        self.assertEqual(missing["alerts"], ["statement_missing"])
        self.assertEqual(missing["expected"], "")
        conflicting, = reconcile([
            paid, statement("one", "2026-Q1", "2026-03-31"), statement("two", "2026-Q1", "2026-03-31", closing="50.00"),
        ])
        self.assertEqual(conflicting["expected"], "")
        self.assertEqual(conflicting["alerts"], ["statement_multiple"])
        self.assertEqual(len(conflicting["sources"]), 3)

    def test_unlinked_early_and_overpaid_settlements(self):
        row, = reconcile([
            statement("q1", "2026-Q1", "2026-03-31", closing="17.00"),
            movement("notice", "call", "2026-03-19", "2.00"),
            movement("early", "settlement", "2026-03-18", "1.00", ref="notice"),
            movement("unknown", "settlement", "2026-03-18", "3.00", ref="not-in-batch"),
            movement("rest", "settlement", "2026-03-21", "3.00", ref="notice"),
        ])
        self.assertEqual((row["calls"], row["outstanding"], row["difference"]), ("7.00", "0.00", "0.00"))
        self.assertEqual(set(row["alerts"]), {"settlement_unlinked", "settlement_before_call", "call_overpaid"})

    def test_manifest_links_are_account_and_period_bound(self):
        first, second = reconcile([
            statement("q1", "2026-Q1", "2026-03-31", expected_ids="q1,dist,absent"),
            statement("q2", "2026-Q2", "2026-06-30"),
            movement("dist", "distribution", "2026-04-02", "0.01"),
        ])
        self.assertEqual(set(first["alerts"]), {"manifest_mismatch", "manifest_missing"})
        self.assertIn("balance_difference", second["alerts"])
        self.assertNotIn("dist", {record["id"] for record in first["sources"]})

    def test_duplicate_settlements_preserved_with_specific_hypothesis(self):
        row, = reconcile([
            statement("q1", "2026-Q1", "2026-03-31", closing="11.00"),
            movement("notice", "call", "2026-03-01", "2.00"),
            movement("payment", "settlement", "2026-03-10", "1.00", ref="notice", source="doc-1"),
            movement("copy", "settlement", "2026-03-10", "1.00", ref="notice", source="doc-2"),
        ])
        self.assertEqual((row["calls"], row["difference"]), ("2.00", "-1.00"))
        self.assertTrue({"possible_duplicate", "hypothesis_duplicate"}.issubset(row["alerts"]))
        self.assertEqual({record["id"] for record in row["sources"]}, {"q1", "notice", "payment", "copy"})

    def test_invalid_input_is_rejected(self):
        record = statement("q1", "2026-Q1", "2026-03-31")
        for updates in (
            {"amount": "1.00"}, {"currency": "GBP"}, {"closing": "NaN"},
            {"adjustments": "-0.00"}, {"fees": "-1.00"}, {"closing": "1.001"},
            {"closing": "1e3"}, {"opening": "1000000000000.00"}, {"date": "2026-04-01"},
            {"date": "2026-02-30"}, {"date": "2026-03-01"}, {"period": "2026-Q5"},
            {"investor": "Investidor A\n"}, {"expected_ids": "id,id"},
            {"kind": []}, {"preview": b"unrecognized"}, {"confidence": {"closing": "100%"}},
        ):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                validate(record | updates)
        with self.assertRaisesRegex(ValueError, "positive"):
            validate(movement("no-money", "call", "2026-03-20", "0.00"))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            reconcile([record, record.copy()])

    def test_preview_removed_without_modifying_the_ingested_record(self):
        preview = b"\x89PNG\r\n\x1a\n"
        record = statement(
            "q1", "2026-Q1", "2026-03-31",
            preview=preview, confidence={"closing": "high"}, text="Evidence",
        )
        self.assertIs(validate(record), record)
        row, = reconcile([record])
        evidence, = row["sources"]
        self.assertNotIn("preview", evidence)
        self.assertEqual(evidence["text"], "Evidence")
        evidence["confidence"]["closing"] = "low"
        self.assertEqual(record["confidence"], {"closing": "high"})
        self.assertEqual(record["preview"], preview)


if __name__ == "__main__":
    unittest.main()
