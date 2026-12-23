"""Independent synthetic maturity check through the installed import and review workflow."""
from contextlib import closing
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from openpyxl import Workbook, load_workbook
from PIL import Image, ImageDraw, ImageFont
import pypdfium2 as pdfium
from reportlab.pdfgen.canvas import Canvas

import exports
from ingestion import ingest
from ledger import reconcile
from repository import add_batch, amend, connect, decide, records, revision, scope


FUND = "Cedar"
INVESTOR = "Maple"
Q1, Q2 = "2026-Q1", "2026-Q2"
NOTICE = "CAP-72"
HEADERS = ("id", "kind", "fund", "investor", "period", "currency", "date", "amount", "ref")


def statement_pages():
    buffer = BytesIO()
    document = Canvas(buffer, pagesize=(500, 560), invariant=1)
    statements = (
        ("EXT-11", Q1, "USD", "2026-03-31", "317.25", "330.45", "CAP-72,LIQ-31,DIS-12"),
        ("EXT-12", Q2, "USD", "2026-06-30", "330.45", "361.03", "LIQ-32,DIS-22,DIS-23"),
        ("EXT-21", Q1, "EUR", "2026-03-31", "200.00", "201.00", ""),
    )
    for identifier, period, currency, day, opening, reported, expected in statements:
        lines = [
            "kind: statement", f"id: {identifier}", f"fund: {FUND}", f"investor: {INVESTOR}",
            f"period: {period}", f"currency: {currency}", f"date: {day}", f"opening: {opening}",
            f"closing: {reported}",
        ]
        if currency == "EUR":
            lines.append("gains: 1.00")
        if expected:
            lines.append(f"expected_ids: {expected}")
        block = document.beginText(32, 505)
        block.setFont("Helvetica", 16)
        block.setLeading(27)
        for line in lines:
            block.textLine(line)
        document.drawText(block)
        document.showPage()
    document.save()
    return buffer.getvalue()


def notice_scan():
    image = Image.new("RGB", (1100, 700), "white")
    draw = ImageDraw.Draw(image)
    draw.multiline_text(
        (56, 46),
        f"Tipo: Chamada\nID: {NOTICE}\nFundo: {FUND}\nInvestidor: {INVESTOR}\n"
        f"Moeda: USD\nPeríodo: {Q1}\nData: 2026-01-12\nValor: 65.00",
        font=ImageFont.load_default(size=39), fill="black", spacing=18,
    )
    buffer = BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


def movement_sheet(*movements):
    buffer = BytesIO()
    with closing(Workbook()) as book:
        sheet = book.active
        sheet.title = "Cash"
        sheet.append(HEADERS)
        for identifier, kind, period, day, amount, reference in movements:
            sheet.append((identifier, kind, FUND, INVESTOR, period, "USD", day, amount, reference))
        book.save(buffer)
    return buffer.getvalue()


def result_rows(database):
    return {(row["currency"], row["period"]): row for row in reconcile(records(database))}


def pdf_text(payload):
    chunks = []
    with pdfium.PdfDocument(payload) as document:
        for page_number in range(len(document)):
            with closing(document[page_number]) as page, closing(page.get_textpage()) as text:
                chunks.append(text.get_text_bounded())
    return "\n".join(chunks)


class MaturityWorkflow(unittest.TestCase):
    def test_original_files_to_review_correction_and_reopened_export(self):
        statement = ingest("capital.pdf", statement_pages())
        notice, = ingest("call.png", notice_scan())
        movements = ingest("cash.xlsx", movement_sheet(
            ("LIQ-31", "settlement", Q1, "2026-01-22", "21.32", NOTICE),
            ("DIS-12", "distribution", Q1, "2026-03-05", "8.12", None),
            ("LIQ-32", "settlement", Q2, "2026-04-14", "43.68", NOTICE),
            ("DIS-22", "distribution", Q2, "2026-05-22", "12.50", None),
            ("DUP-22", "distribution", Q2, "2026-05-22", "12.50", None),
        ))
        self.assertEqual([(row["id"], row["page"]) for row in statement],
                         [("EXT-11", "1"), ("EXT-12", "2"), ("EXT-21", "3")])
        self.assertEqual((notice["id"], notice["kind"], notice["amount"]), (NOTICE, "call", "65.00"))
        self.assertTrue(notice["preview"].startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(notice["confidence"]["amount"], "medium")
        with TemporaryDirectory(prefix="fund-maturity-qa-") as folder:
            path = Path(folder) / "review.sqlite"
            with closing(connect(path)) as db:
                original_period = notice["period"]
                if original_period != Q1:
                    with self.assertRaises(ValueError):
                        add_batch(db, [*statement, notice, *movements], 0)
                    self.assertEqual((records(db), revision(db)), ([], 0))
                confirmed = dict(notice, period=Q1)
                confirmed["confidence"] = {k: rating for k, rating in notice["confidence"].items()
                                           if confirmed.get(k) == notice.get(k)}
                add_batch(db, [*statement, confirmed, *movements], 0)
                saved_notice = next(record for record in records(db) if record["id"] == NOTICE)
                self.assertEqual((saved_notice["period"], saved_notice["text"]), (Q1, notice["text"]))
                rows = result_rows(db)
                self.assertEqual(set(rows), {("USD", Q1), ("USD", Q2), ("EUR", Q1)})
                first, second, euro = rows["USD", Q1], rows["USD", Q2], rows["EUR", Q1]
                # Only 21.32 of the 65.00 notice becomes cash in Q1.
                self.assertEqual((first["calls"], first["outstanding"], first["expected"]),
                                 ("21.32", "43.68", "330.45"))
                self.assertEqual(first["alerts"], ["call_partial"])
                self.assertEqual((euro["calls"], euro["expected"], euro["status"]),
                                 ("0.00", "201.00", "match"))
                # Until human review the duplicate remains in the raw movement aggregate.
                self.assertEqual((second["calls"], second["outstanding"], second["distributions"],
                                  second["expected"], second["difference"]),
                                 ("43.68", "0.00", "25.00", "349.13", "11.90"))
                self.assertTrue({"possible_duplicate", "manifest_missing", "balance_difference"} <= set(second["alerts"]))
                key = scope(second)
                with self.assertRaises(ValueError):
                    decide(db, key, "approved", revision(db))
                decide(db, key, "escalated", revision(db))
                duplicate = next(item for item in movements if item["id"] == "DUP-22")
                changes = {k: duplicate[k] for k in HEADERS if k in duplicate and duplicate[k]}
                amend(db, "DUP-22", changes, revision(db), active=False)
            with closing(connect(path)) as db:
                self.assertIsNone(db.execute("SELECT state FROM decisions WHERE scope=?", (key,)).fetchone())
                reviewed = result_rows(db)["USD", Q2]
                self.assertEqual((reviewed["expected"], reviewed["difference"]), ("361.63", "-0.60"))
                self.assertEqual(set(reviewed["alerts"]), {"balance_difference", "manifest_missing"})
                archive = next(record for record in records(db, active=False) if record["id"] == "DUP-22")
                self.assertEqual((archive["page"], archive["text"]), ("Cash!6", duplicate["text"]))
                with self.assertRaises(ValueError):
                    decide(db, key, "approved", revision(db))
                missing = ingest("supplement.xlsx", movement_sheet(
                    ("DIS-23", "distribution", Q2, "2026-06-04", "0.60", None),
                ))
                add_batch(db, missing, revision(db))
                reviewed = result_rows(db)["USD", Q2]
                self.assertEqual((reviewed["expected"], reviewed["difference"], reviewed["alerts"]),
                                 ("361.03", "0.00", []))
                decide(db, key, "approved", revision(db))
            with closing(connect(path)) as db:
                self.assertEqual(db.execute("SELECT state FROM decisions WHERE scope=?", (key,)).fetchone()[0],
                                 "approved")
                reviewed = result_rows(db)["USD", Q2]
                self.assertTrue(all("preview" not in item for item in records(db, active=False)))
                with closing(load_workbook(BytesIO(exports.excel(reviewed, en=True, decision="approved")))) as book:
                    sources = {line[0]: line[2:4] for line in list(book["Sources"].values)[1:]}
                    self.assertEqual(sources["EXT-12"], ("capital.pdf", "2"))
                    self.assertEqual(sources[NOTICE], ("call.png", "1"))
                    self.assertEqual(sources["LIQ-32"], ("cash.xlsx", "Cash!4"))
                    self.assertEqual(sources["DIS-23"], ("supplement.xlsx", "Cash!2"))
                    self.assertNotIn("DUP-22", sources)
                    self.assertNotIn("EXT-21", sources)
                document = pdf_text(exports.pdf(reviewed, en=True, decision="approved"))
                for token in ("361.03", "Approved", "capital.pdf", "call.png", "Cash!4", "supplement.xlsx"):
                    self.assertIn(token, document)
                self.assertNotIn("DUP-22", document)
