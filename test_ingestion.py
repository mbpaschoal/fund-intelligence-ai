from contextlib import closing
from io import BytesIO
import unittest
from zipfile import ZIP_DEFLATED, ZipFile

import ingestion


FIELDS = ["ID", "Tipo", "Fundo", "Investidor", "Moeda", "Período", "Data", "Valor", "Referência"]
VALUES = ["STL-01", "Liquidação", "Aurora", "Demo", "USD", "2026-Q1", "10/02/2026", "25,00", "CALL-01"]
PAGE = "\n".join(f"{field}: {value}" for field, value in zip(FIELDS, VALUES))


class IngestionTests(unittest.TestCase):
    def test_parse_text_partial_and_conflict(self):
        record = ingestion.parse_text("Fundo: Aurora\nSaldo inicial: 200.00")
        self.assertEqual(record["kind"], "statement")
        self.assertEqual(record["closing"], "")
        self.assertEqual(record["confidence"]["closing"], "low")
        for text in ("Tipo: chamada\nDistribuição", "Fundo: Aurora\nFund: Other"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                ingestion.parse_text(text)

    def check_record(self, record, with_preview=False, page="1"):
        self.assertEqual(record["kind"], "settlement")
        self.assertEqual(record["fund"], "Aurora")
        self.assertEqual(record["amount"], "25.00")
        self.assertEqual(record["ref"], "CALL-01")
        self.assertEqual(record["date"], "2026-02-10")
        self.assertEqual(record["page"], page)
        if with_preview:
            self.assertTrue(record["preview"].startswith(b"\x89PNG\r\n\x1a\n"))

    def test_csv_semicolon(self):
        source = (";".join(FIELDS) + "\n" + ";".join(VALUES)).encode()
        record, = ingestion.ingest("liquidação.csv", source)
        self.assertEqual(record["source"], "liquidação.csv")
        self.check_record(record, page="2")

    def test_reject_bad_csv_path_or_table(self):
        for name, source in (
            ("../a.csv", b"id\nA"),
            ("bad.exe", b"id\nA"),
            ("bad.csv", b"id,id\nA,B"),
            ("ragged.csv", b"id,kind\nA"),
            ("formula.csv", b"id\n=1+2"),
            ("null.csv", b"id\n\x00"),
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                ingestion.ingest(name, source)

    def test_xlsx_workbook(self):
        from openpyxl import Workbook

        book = Workbook()
        book.active.append(FIELDS)
        book.active.append(VALUES)
        output = BytesIO()
        book.save(output)
        record, = ingestion.ingest("settlement.xlsx", output.getvalue())
        self.check_record(record, page="Sheet!2")

    def test_reject_xlsx_formula_and_hyperlink(self):
        from openpyxl import Workbook

        for kind in ("formula", "hyperlink"):
            book = Workbook()
            sheet = book.active
            sheet.append(["ID"])
            sheet.append(["TEST"])
            if kind == "formula":
                sheet["A2"] = "=1+1"
            else:
                sheet["A2"].hyperlink = "https://example.invalid"
            output = BytesIO()
            book.save(output)
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                ingestion.ingest("unsafe.xlsx", output.getvalue())

    def test_reject_xlsx_uncompressed_limit_and_escaping_name(self):
        for name, data in (("../workbook.xml", b"<demo/>"), ("sheet.xml", b"<a>" + b"x" * 400_000 + b"</a>")):
            output = BytesIO()
            with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
                archive.writestr(name, data)
            with self.subTest(name=name), self.assertRaises(ValueError):
                ingestion.ingest("invalid.xlsx", output.getvalue())

    def test_pdf_keeps_text_and_marks_source_region(self):
        from PIL import Image
        from reportlab.pdfgen.canvas import Canvas

        output = BytesIO()
        pdf = Canvas(output)
        content = pdf.beginText(70, 700)
        for line in PAGE.splitlines():
            content.textLine(line)
        pdf.drawText(content)
        pdf.showPage()
        pdf.save()
        record, = ingestion.ingest("settlement.pdf", output.getvalue())
        self.check_record(record, with_preview=True)
        image = Image.open(BytesIO(record["preview"])).convert("RGB")
        self.assertTrue(any(r > 220 and 150 < g < 235 and b < 220 for r, g, b in image.get_flattened_data()))

    @unittest.skipUnless((ingestion.ROOT / "models" / "por.traineddata").is_file(), "OCR model missing")
    def test_ocr_image_and_scanned_pdf(self):
        from reportlab.lib.utils import ImageReader
        from reportlab.pdfgen.canvas import Canvas
        import pypdfium2

        source = BytesIO()
        vector = Canvas(source, pagesize=(480, 350))
        content = vector.beginText(30, 310)
        content.setFont("Helvetica", 22)
        content.setLeading(29)
        for line in PAGE.replace("25,00", "25.00").splitlines():
            content.textLine(line)
        vector.drawText(content)
        vector.save()
        with (pypdfium2.PdfDocument(source.getvalue()) as pdf, closing(pdf[0]) as page,
              closing(page.render(scale=2)) as bitmap):
            image = bitmap.to_pil().copy()
        png = BytesIO()
        image.save(png, format="PNG")
        jpeg = BytesIO()
        image.save(jpeg, format="JPEG")
        scanned = BytesIO()
        pdf = Canvas(scanned, pagesize=(480, 350))
        pdf.drawImage(ImageReader(image), 0, 0, width=480, height=350)
        pdf.save()
        for name, data in (("test.png", png), ("test.jpg", jpeg), ("scan.pdf", scanned)):
            with self.subTest(name=name):
                record, = ingestion.ingest(name, data.getvalue())
                self.check_record(record, with_preview=True)
                self.assertEqual(record["confidence"]["fund"], "medium")

    def test_reject_mislabeled_raster_and_oversized_input(self):
        from PIL import Image

        output = BytesIO()
        Image.new("RGB", (20, 20)).save(output, format="JPEG")
        with self.assertRaises(ValueError):
            ingestion.ingest("wrong.png", output.getvalue())
        with self.assertRaises(ValueError):
            ingestion.ingest("large.csv", b"x" * (ingestion.MAX_INPUT + 1))
