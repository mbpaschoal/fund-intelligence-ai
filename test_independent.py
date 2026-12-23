"""End-to-end checks for the local synthetic workflow."""
import csv
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

from assistant_local import ask
from evaluation.measure import question_records
from exports import excel
from ingestion import ingest, MAX_INPUT
from ledger import reconcile
from repository import add_batch, amend, connect, decide, records, revision, scope


def csv_bytes(record):
    output = StringIO(newline="")
    writer = csv.DictWriter(output, list(record), delimiter=";")
    writer.writeheader()
    writer.writerow(record)
    return output.getvalue().encode()


class Workflow(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "qa.sqlite3"
        self.db = connect(self.path)
        self.addCleanup(self.db.close)

    def test_import_reconcile_question_and_review_from_saved_state(self):
        bundle = []
        for original in question_records():
            with self.subTest(kind=original["kind"]):
                filename = f"{original['id']}.csv"
                record, = ingest(filename, csv_bytes(original))
                self.assertEqual(record["source"], filename)
                self.assertEqual(record["page"], "2")
                bundle.append(record)
        add_batch(self.db, bundle, 0)
        row, = reconcile(records(self.db))
        self.assertEqual((row["calls"], row["expected"], row["difference"]), ("8.32", "104.39", "2.00"))
        answer = ask("Qual é o valor dos aportes liquidados?", row)
        self.assertIs(answer["abstain"], False)
        self.assertEqual(answer["ids"], ["QA-SET"])
        self.assertIn("8.32", answer["answer"])
        before = revision(self.db)
        with self.assertRaises(ValueError):
            decide(self.db, scope(row), "approved", before)
        self.assertEqual(revision(self.db), before)
        decide(self.db, scope(row), "escalated", before)
        second = connect(self.path)
        self.addCleanup(second.close)
        self.assertEqual(second.execute("SELECT state FROM decisions").fetchone()[0], "escalated")

    def test_invalid_second_record_rolls_back_new_account_and_audit(self):
        statement = dict(question_records()[0], source="ledger.csv", page="2",
                         text="Dados sintéticos revisados")
        add_batch(self.db, [statement], 0)
        before = revision(self.db)
        other = dict(statement, fund="Other", id="QA-OTHER")
        invalid = dict(other, id="QA-BAD", closing="invalid")
        with self.assertRaises(ValueError):
            add_batch(self.db, [other, invalid], before)
        self.assertEqual(revision(self.db), before)
        self.assertEqual(records(self.db), [statement])
        self.assertIsNone(self.db.execute("SELECT fund FROM registry WHERE fund='Other'").fetchone())
        changed_evidence = dict(statement, text="New evidence")
        with self.assertRaises(ValueError):
            amend(self.db, statement["id"], changed_evidence, before)
        self.assertEqual(records(self.db), [statement])

    def test_input_controls_reject_formula_and_oversized_file(self):
        original = question_records()[0]
        fixtures = (
            ("synthetic.csv", csv_bytes(dict(original, investor="=1+1"))),
            ("synthetic.csv", b"x" * (MAX_INPUT + 1)),
        )
        for name, content in fixtures:
            with self.subTest(size=len(content)), self.assertRaises(ValueError):
                ingest(name, content)
        self.assertEqual(revision(self.db), 0)

    def test_export_keeps_source_excerpt_literal_and_scope_separate(self):
        synthetic = question_records()
        synthetic[0] = dict(synthetic[0], text="=1+1")
        distinct = dict(synthetic[0], id="QA-EUR", currency="EUR", text="Independent source")
        row = next(row for row in reconcile([*synthetic, distinct]) if row["currency"] == "USD")
        workbook = load_workbook(BytesIO(excel(row, en=True)))
        self.addCleanup(workbook.close)
        sources = list(workbook["Sources"].rows)
        self.assertEqual({line[0].value for line in sources[1:]}, {"QA-ST", "QA-CA", "QA-SET", "QA-DI"})
        original = next(line[-1] for line in sources if line[0].value == "QA-ST")
        self.assertEqual((original.value, original.data_type), ("=1+1", "s"))

    def test_workbench_correction_rejects_invalid_input_and_reopens_review(self):
        source = question_records()
        source[0]["text"] = "Extrato sintético preservado"
        add_batch(self.db, source, 0)
        row, = reconcile(records(self.db))
        decide(self.db, scope(row), "escalated", revision(self.db))
        app_path = Path(__file__).with_name("app.py")
        with patch("repository.local_db", side_effect=lambda: connect(self.path)):
            app = AppTest.from_file(str(app_path)).run()
            app.toggle(key="workbench").set_value(True).run()
            self.assertFalse(app.exception)
            self.assertEqual(app.metric[0].value, "USD 2.00")
            app.radio(key="area").set_value(2).run()
            app.selectbox[0].select("QA-ST").run()
            before = revision(self.db)
            editor = f"edit:{before}:QA-ST:"
            app.text_input(key=editor + "closing").set_value("invalid").run()
            app.button(key=editor + "save").click().run()
            self.assertTrue(app.error)
            self.assertEqual(revision(self.db), before)
            self.assertEqual(self.db.execute("SELECT state FROM decisions").fetchone()[0], "escalated")
            app.text_input(key=editor + "closing").set_value("104.39").run()
            app.button(key=editor + "save").click().run()
            self.assertFalse(app.exception)
            self.assertIsNone(self.db.execute("SELECT state FROM decisions").fetchone())
            original = next(row for row in records(self.db) if row["id"] == "QA-ST")
            self.assertEqual(original["text"], source[0]["text"])
            app.radio(key="area").set_value(0).run()
            app.radio(key="locale").set_value("EN").run()
            self.assertEqual(app.metric[0].label, "Difference")
            self.assertEqual(app.metric[0].value, "USD 0.00")
            self.assertEqual(app.selectbox[1].options, ["Open", "Escalated"])
            corrected, = reconcile(records(self.db))
            self.assertEqual(corrected["alerts"], ["call_partial"])
