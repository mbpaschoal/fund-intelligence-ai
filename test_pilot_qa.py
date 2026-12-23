"""Independent synthetic acceptance cases for the v7 pilot (N5 rows 04–08)."""

from copy import deepcopy
from decimal import Decimal
import json
import unittest

from assistant_local import ask, extract


def entry(kind, identifier, day, *, currency="USD", fund="Cedro I", investor="Orbe", **fields):
    month = int(day[5:7])
    return {
        "id": identifier, "kind": kind, "fund": fund, "investor": investor,
        "currency": currency, "period": f"{day[:4]}-Q{(month - 1) // 3 + 1}",
        "date": day, "source": f"sintetico-{identifier}.pdf", "page": "7", **fields,
    }


def envelope(batch, *rows, org="bank", version=2):
    return {"org": org, "version": version, "batch": batch, "rows": list(rows)}


def journey():
    first = envelope(
        "cedro-jan-mar",
        entry("statement", "cedro-q1", "2029-03-31", opening="4170.00", closing="4631.75", adjustments="6.75"),
        entry("call", "cedro-aviso", "2029-03-04", amount="1450.00", due="2029-03-28"),
        entry("settlement", "cedro-parcela1", "2029-03-22", amount="640.00", ref="cedro-aviso"),
        entry("distribution", "cedro-dist1", "2029-03-24", amount="185.00"),
        entry("statement", "cedro-eur", "2029-03-31", currency="EUR", opening="277.00", closing="277.00"),
        entry("statement", "cedro-brl", "2029-03-31", currency="BRL", investor="Oito", fund="Cedro II",
              opening="151.00", closing="151.00"),
    )
    second = envelope(
        "cedro-abr-jun",
        entry("statement", "cedro-q2", "2029-06-30", opening="4631.75", closing="5396.75"),
        entry("settlement", "cedro-parcela2", "2029-04-02", amount="810.00", ref="cedro-aviso"),
        entry("distribution", "cedro-dist2", "2029-05-16", amount="45.00"),
    )
    return first, second


class IndependentPilotQA(unittest.TestCase):
    def setUp(self):
        from pilot import Pilot

        self.pilot = self.enterContext(Pilot())

    def test_interruption_restore_and_replay_preserve_financial_evidence(self):
        first, second = journey()
        analyst = "bank.analyst"
        self.pilot.send(analyst, first)
        original_rows = self.pilot.rows(analyst)
        self.assertCountEqual([row["id"] for row in original_rows], [row["id"] for row in first["rows"]])
        original_report = self.pilot.report(analyst)
        initial_usd = next(row for row in original_report if row["currency"] == "USD")
        self.assertEqual((initial_usd["calls"], initial_usd["outstanding"], initial_usd["expected"]),
                         ("640.00", "810.00", "4631.75"))
        self.assertIn("call_partial", initial_usd["alerts"])
        self.assertEqual([(row["id"], row["due"]) for row in original_rows if row["kind"] == "call"],
                         [("cedro-aviso", "2029-03-28")])

        token = self.pilot.backup("bank.ops")
        with self.assertRaises(InterruptedError):
            self.pilot.send(analyst, second, fail="before")
        self.assertEqual(self.pilot.rows(analyst), original_rows)
        self.assertEqual(self.pilot.report(analyst), original_report)

        with self.assertRaises(InterruptedError):
            self.pilot.send(analyst, second, fail="after")
        committed_rows = self.pilot.rows(analyst)
        self.assertEqual(len(committed_rows), 9)
        self.pilot.send(analyst, deepcopy(second))
        self.assertEqual(self.pilot.rows(analyst), committed_rows)
        completed_report = self.pilot.report(analyst)
        expected = {
            ("Cedro I", "Orbe", "USD", "2029-Q1"): ("4631.75", "810.00"),
            ("Cedro I", "Orbe", "USD", "2029-Q2"): ("5396.75", "0.00"),
            ("Cedro I", "Orbe", "EUR", "2029-Q1"): ("277.00", "0.00"),
            ("Cedro II", "Oito", "BRL", "2029-Q1"): ("151.00", "0.00"),
        }
        self.assertEqual(len(completed_report), len(expected))
        self.assertEqual({
            (row["fund"], row["investor"], row["currency"], row["period"]): (row["expected"], row["outstanding"])
            for row in completed_report
        }, expected)
        final_usd = next(row for row in completed_report if row["period"] == "2029-Q2")
        self.assertEqual(final_usd["difference"], "0.00")
        self.assertNotIn("call_partial", final_usd["alerts"])
        evidence = {row["id"]: (row["source"], row["page"]) for row in final_usd["sources"]}
        self.assertEqual(evidence["cedro-parcela1"], ("sintetico-cedro-parcela1.pdf", "7"))
        self.assertEqual(evidence["cedro-aviso"], ("sintetico-cedro-aviso.pdf", "7"))

        with self.assertRaises((PermissionError, ValueError)):
            self.pilot.export("bank.controller")
        self.pilot.sign("bank.treasury")
        with self.assertRaises((PermissionError, ValueError)):
            self.pilot.export("bank.controller")

        self.pilot.restore("bank.ops", token)
        self.assertEqual(self.pilot.rows(analyst), original_rows)
        self.assertEqual(self.pilot.report(analyst), original_report)
        with self.assertRaises((PermissionError, ValueError)):
            self.pilot.export("bank.controller")
        with self.assertRaises((PermissionError, ValueError)):
            self.pilot.sign("bank.treasury")
        self.assertEqual(self.pilot.replay(analyst), 3)
        self.assertEqual(self.pilot.replay(analyst), 0)
        self.assertEqual(self.pilot.rows(analyst), committed_rows)
        self.assertEqual(self.pilot.report(analyst), completed_report)
        with self.assertRaises((PermissionError, ValueError)):
            self.pilot.sign("bank.controller")
        self.pilot.sign("bank.treasury")
        with self.assertRaises((PermissionError, ValueError)):
            self.pilot.export("bank.controller")
        self.pilot.sign("bank.controller")
        exported = self.pilot.export("bank.controller")
        self.assertEqual((exported["org"], exported["synthetic"]), ("bank", True))
        self.assertEqual((exported["events"], exported["reports"]), (committed_rows, completed_report))
        self.assertEqual([actor for _, action, actor, _ in exported["history"] if action == "sign"],
                         ["bank.treasury", "bank.controller"])
        self.assertIn("restore", [action for _, action, _, _ in exported["history"]])
        with self.assertRaises((PermissionError, ValueError)):
            self.pilot.restore("bank.ops", token)
        self.assertEqual(self.pilot.export("bank.controller"), exported)

    def test_tenant_version_collision_and_invalid_payloads(self):
        first, second = journey()
        analyst = "bank.analyst"
        self.pilot.send(analyst, first)
        office_first = envelope(
            first["batch"], entry("statement", "cedro-q1", "2029-03-31", opening="98.00", closing="98.00"),
            org="office", version=1,
        )
        with self.assertRaises(PermissionError):
            self.pilot.send(analyst, office_first)
        self.pilot.send("office.analyst", office_first)
        self.assertEqual([row["closing"] for row in self.pilot.report("office.analyst")], ["98.00"])
        self.assertNotIn("98.00", [row["closing"] for row in self.pilot.report(analyst)])
        with self.assertRaises(PermissionError):
            self.pilot.restore("office.ops", self.pilot.backup("bank.ops"))
        with self.assertRaises(PermissionError):
            self.pilot.sign(analyst)

        original_rows = self.pilot.rows(analyst)
        changed = deepcopy(first)
        changed["rows"][0]["closing"] = "4631.74"
        invalid_due = deepcopy(first["rows"][1])
        invalid_due.update(id="invalid-due", due="2029-03-03")
        missing_page = deepcopy(second)
        del missing_page["rows"][1]["page"]
        for malformed in (
            changed, {**second, "version": 999},
            envelope(second["batch"], *second["rows"], invalid_due), missing_page,
        ):
            with self.subTest(batch=malformed["batch"], version=malformed["version"]):
                with self.assertRaises(ValueError):
                    self.pilot.send(analyst, malformed)
                self.assertEqual(self.pilot.rows(analyst), original_rows)
        self.pilot.send(analyst, second)
        self.assertEqual(len(self.pilot.rows(analyst)), 9)

    def test_due_cutoffs_and_bad_settlements_before_corrected_replay(self):
        from pilot import exposure

        first, second = journey()
        analyst = "bank.analyst"
        self.pilot.send(analyst, first)
        valid_partial = self.pilot.rows(analyst)
        self.assertEqual(exposure(valid_partial, "2029-03-03"), {})
        due = exposure(valid_partial, "2029-03-28")["cedro-aviso"]
        self.assertEqual((Decimal(due["remaining"]), due["review"], due["currency"], due["page"]),
                         (Decimal("810.00"), False, "USD", "7"))
        late = exposure(valid_partial, "2029-03-29")["cedro-aviso"]
        self.assertEqual((Decimal(late["remaining"]), late["review"]), (Decimal("810.00"), True))
        with self.assertRaises((ValueError, PermissionError)):
            self.pilot.sign("bank.treasury")

        for fields in ({"currency": "EUR"}, {"ref": "inexistente"}, {"amount": "810.01"},
                       {"date": "2029-03-03", "period": "2029-Q1"}):
            with self.subTest(fields=fields):
                invalid = deepcopy(second)
                invalid["rows"][1].update(fields)
                with self.assertRaises(ValueError):
                    self.pilot.send(analyst, invalid)
                self.assertEqual(self.pilot.rows(analyst), valid_partial)
        self.pilot.send(analyst, second)
        valid_final = self.pilot.rows(analyst)
        self.assertEqual(exposure(valid_final, "2029-03-29"), {"cedro-aviso": late})
        mine = exposure(valid_final, "2029-04-02")["cedro-aviso"]
        self.assertEqual((Decimal(mine["remaining"]), mine["review"]), (Decimal("0.00"), False))

    def test_offline_queue_alert_and_tenant_metrics_without_payloads(self):
        first, second = journey()
        analyst = "bank.analyst"
        self.pilot.send(analyst, first)
        before = self.pilot.rows(analyst)
        with self.assertRaises(ConnectionError):
            self.pilot.send(analyst, second, fail="offline")
        self.assertEqual(self.pilot.rows(analyst), before)
        self.assertEqual(self.pilot.metrics("office.ops"), [])
        with self.assertRaises(PermissionError):
            self.pilot.metrics(analyst)
        events = self.pilot.metrics("bank.ops")
        self.assertEqual((events[-1]["action"], events[-1]["incoming"], events[-1]["pending"],
                          events[-1]["committed"], events[-1]["alert"]), ("interrupted", 3, 1, 0, True))
        self.assertGreaterEqual(events[-1]["elapsed_ms"], 0)
        serialized = json.dumps(events)
        for payload in ("Cedro I", "4631.75", "cedro-aviso", "sintetico-cedro-q1.pdf"):
            self.assertNotIn(payload, serialized)
        self.assertEqual(self.pilot.replay(analyst), 3)
        events = self.pilot.metrics("bank.ops")
        self.assertEqual((events[-1]["action"], events[-1]["pending"], events[-1]["committed"]), ("accepted", 0, 3))

    def test_pilot_evidence_bounds_answers_and_keeps_decision_human(self):
        first, _ = journey()
        self.pilot.send("bank.analyst", first)
        usd = next(row for row in self.pilot.report("bank.analyst") if row["currency"] == "USD")
        paid = ask("How much in settled contributions?", usd, "en")
        self.assertFalse(paid["abstain"])
        self.assertIn("640.00", paid["answer"])
        self.assertEqual(paid["ids"], ["cedro-parcela1"])
        notice = ask("How much in capital calls issued?", usd, "en")
        self.assertFalse(notice["abstain"])
        self.assertIn("1450.00", notice["answer"])
        self.assertEqual(notice["ids"], ["cedro-aviso"])
        for question in ("How much in settled contributions in EUR?", "Pode aprovar o fechamento e atestar AML?"):
            with self.subTest(question=question):
                result = ask(question, usd)
                self.assertTrue(result["abstain"])
                self.assertEqual(result["ids"], [])
        with self.assertRaises((PermissionError, ValueError)):
            self.pilot.export("bank.controller")


class IndependentExtractionQA(unittest.TestCase):
    def test_unseen_synonyms_and_contradiction_against_literal_baseline(self):
        document = (
            "Investor capital summary\nRecord identifier: NV-8814\n"
            "Fund vehicle: Horizonte Sete\nLimited partner: Coruja Labs\n"
            "Reference quarter: 2029-Q3\nReporting currency: EUR\nAs of: 2029-09-30\n"
            "Initial capital balance: 2041.75\nEnding capital: 2369.48"
        )
        expected = {
            "kind": "statement", "id": "NV-8814", "fund": "Horizonte Sete", "investor": "Coruja Labs",
            "period": "2029-Q3", "currency": "EUR", "date": "2029-09-30",
            "opening": "2041.75", "closing": "2369.48",
        }
        literal = extract(document, "rules")
        degraded = document + "\nSaldo final: 2999.12\nClosing balance: 2088.55"
        for method in ("bayes", "nearest"):
            with self.subTest(method=method):
                suggested = extract(document, method)
                revised = extract(degraded, method)
                self.assertEqual(suggested, expected)
                self.assertLess(sum(literal.get(key) == value for key, value in expected.items()), len(expected))
                self.assertEqual(revised, {key: value for key, value in expected.items() if key != "closing"})


if __name__ == "__main__":
    unittest.main()
