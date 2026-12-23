"""Reproducible synthetic upload kit, assembled entirely in memory."""
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.pdfgen.canvas import Canvas
import pypdfium2 as pdfium


def document(lines):
    buf = BytesIO()
    canvas = Canvas(buf, pagesize=(500, 620), invariant=1)
    canvas.setTitle("Synthetic • Aurora")
    canvas.setFillColorRGB(.09, .13, .23)
    canvas.setFont("Helvetica-Bold", 18)
    canvas.drawString(38, 568, "Aurora  /  Capital")
    canvas.setLineWidth(4)
    canvas.setStrokeColorRGB(.9, .12, .33)
    canvas.line(38, 550, 462, 550)
    canvas.setFont("Helvetica", 14)
    for i, line in enumerate(lines):
        canvas.drawString(38, 513 - 29*i, line)
    canvas.setFont("Helvetica", 10)
    canvas.drawString(38, 29, "Synthetic sample   /   Exemplo fictício")
    canvas.save()
    return buf.getvalue()


def files():
    fields = ["Fundo: Aurora", "Investidor: Atlas", "Período: 2026-Q1", "Moeda: USD"]
    statement = document(["Tipo: Extrato", "ID: ST-01", *fields, "Data: 2026-03-31",
                          "Saldo inicial: 100.00", "Saldo final: 115.00", "Compromisso: 500.00",
                          "prior_called: 100.00", "expected_ids: CA-01,PA-01,DI-01"])
    notice = document(["Tipo: Chamada", "ID: CA-01", *fields, "Data: 2026-01-15", "Valor: 40.00"])
    png = BytesIO()
    with pdfium.PdfDocument(notice) as pdf:
        pdf[0].render(scale=3).to_pil().save(png, "PNG")
    book = Workbook()
    sheet = book.active
    sheet.title = 'Movimentos'
    sheet.append(['id', 'kind', 'fund', 'investor', 'period', 'currency', 'date', 'amount', 'ref'])
    sheet.append(['PA-01', 'settlement', 'Aurora', 'Atlas', '2026-Q1', 'USD', '2026-01-19', '30.00', 'CA-01'])
    sheet.append(['DI-01', 'distribution', 'Aurora', 'Atlas', '2026-Q1', 'USD', '2026-02-09', '20.00', ''])
    for cell in sheet[1]:
        cell.fill = PatternFill("solid", fgColor="18203A")
        cell.font = Font(bold=True, color="FAF6E9")
        sheet.column_dimensions[cell.column_letter].width = 18
    xlsx = BytesIO()
    book.save(xlsx)
    return {'statement.pdf': statement, 'call.png': png.getvalue(), 'movements.xlsx': xlsx.getvalue()}


def kit():
    out = BytesIO()
    with ZipFile(out, 'w', ZIP_DEFLATED) as archive:
        for name, content in files().items():
            archive.writestr(name, content)
    return out.getvalue()
