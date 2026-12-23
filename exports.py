"""Review copies of one reconciled account. Never combine currencies."""
from decimal import Decimal
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from ledger import LABELS

METRICS = {
    "opening": ("Saldo inicial","Opening balance"), "calls": ("Aportes pagos","Settled calls"),
    "distributions": ("Distribuições","Distributions"), "adjustments": ("Ajustes","Adjustments"),
    "fees": ("Taxas","Fees"), "expenses": ("Despesas","Expenses"), "gains": ("Ganhos","Gains"),
    "losses": ("Perdas","Losses"), "expected": ("Saldo esperado","Expected closing"),
    "closing": ("Saldo informado","Reported closing"), "difference": ("Diferença","Difference"),
    "commitment": ("Compromisso","Commitment"), "called": ("Chamado acumulado","Called to date"),
    "uncalled": ("Ainda não chamado","Uncalled"), "outstanding": ("Chamado em aberto","Outstanding"),
}
NAVY = '18203A'
IVORY = 'FAF6E9'


def heading(row):
    return '  /  '.join(row[k] for k in ('fund','investor','period','currency'))


def _evidence(record):
    fields = [f'{k}={v}' for k,v in record.items() if k not in
              ('id','kind','page','source','text','confidence','preview')]
    return [record['id'],record['kind'],record.get('source',''),str(record.get('page','')),
            ' | '.join(fields),record.get('text','')]


def _status(row, en, decision):
    state = {'open':('Aberto','Open'),'approved':('Aprovado','Approved'),
             'escalated':('Encaminhado','Escalated')}[decision][en]
    assessment = (('Revisar','Review') if row['alerts'] else ('Conciliado','Matched'))[en]
    return f'{assessment}  /  {state}'


def excel(row, en=False, decision='open'):
    book = Workbook()
    summary = book.active
    summary.title = ('Conciliação','Reconciliation')[en]
    summary.append(['Fund Intelligence AI 6.0', ('Simulação','Synthetic')[en]])
    for label,value in zip((('Fundo','Fund'),('Investidor','Investor'),('Trimestre','Quarter'),
                            ('Moeda','Currency'),('Estado','Status')),
                           [row[k] for k in ('fund','investor','period','currency')]+[_status(row,en,decision)]):
        summary.append([label[en],value])
    for key,labels in METRICS.items():
        value = row[key]
        # Keep long figures as strings when Excel's 15 significant digits would round them.
        number = bool(value and len(Decimal(value).as_tuple().digits)<=15)
        summary.append([labels[en], Decimal(value) if number else value or 'N/D'])
        if number:
            summary.cell(summary.max_row,2).number_format = '#,##0.00;[Red](#,##0.00);0.00'
    for alert in row['alerts']:
        summary.append([('Verificar','Check')[en],LABELS[alert][en]])
    sources = book.create_sheet(('Fontes','Sources')[en])
    sources.append(['ID',('Tipo','Type')[en],('Documento','Document')[en],
                    ('Página ou linha','Page or row')[en],('Campos revisados','Reviewed values')[en],
                    ('Trecho original','Original excerpt')[en]])
    for source in row['sources']:
        sources.append(_evidence(source))
    for sheet,widths in [(summary,[32,70]), (sources,[22,19,30,20,70,75])]:
        sheet.freeze_panes='B2'
        sheet.sheet_view.showGridLines=False
        for index,width in enumerate(widths,1):
            sheet.column_dimensions[get_column_letter(index)].width=width
        for i,cells in enumerate(sheet.rows,1):
            sheet.row_dimensions[i].height=30 if i==1 else (100 if sheet==sources else 42)
            for cell in cells:
                if isinstance(cell.value,str):
                    cell.data_type='s'
                cell.font=Font(name='Calibri',size=11,color=IVORY if i==1 else NAVY,bold=i==1 or cell.column==1)
                cell.fill=PatternFill('solid',fgColor=NAVY if i==1 else ('FFE075' if sheet==summary and i==17
                                                                     else IVORY if i%2==0 else 'FFFFFF'))
                cell.alignment=Alignment(vertical='center',wrap_text=True)
    sources.auto_filter.ref=sources.dimensions
    buf=BytesIO()
    book.save(buf)
    return buf.getvalue()


def pdf(row, en=False, decision='open'):
    buf=BytesIO()
    page=Canvas(buf,pagesize=A4,invariant=1)
    page.setTitle('Fund Intelligence AI 6.0')
    def start():
        page.setFillColor('#'+NAVY)
        page.rect(0,762,596,80,stroke=0,fill=1)
        page.setFillColor('#'+IVORY)
        page.setFont('Helvetica-Bold',18)
        page.drawString(40,796,'Fund Intelligence AI')
        page.setFont('Helvetica',11)
        page.drawRightString(552,797,('Simulação  /  v6.0','Synthetic  /  v6.0')[en])
        page.setFillColor('#'+NAVY)
        page.setFont('Helvetica',9)
        page.drawString(40,28,'Maria Beatriz Paschoal   /   '+row['currency']+'   /   '+row['period'])
        page.drawRightString(552,28,str(page.getPageNumber()))
        return 734
    y=start()
    def line(content,bold=False):
        nonlocal y
        font='Helvetica-Bold' if bold else 'Helvetica'
        for paragraph in str(content).splitlines():
            # Bound long unbroken identifiers and avoid truncating the next line.
            import re
            paragraph = re.sub(r'(\S{40})(?=\S)', r'\1 ', paragraph)
            for text in simpleSplit(paragraph,font,11,509):
                if y<58:
                    page.showPage()
                    y=start()
                page.setFont(font,11)
                page.drawString(40,y,text)
                y-=16
    line(heading(row),True)
    line(_status(row,en,decision))
    y-=16
    for key,labels in METRICS.items():
        if key=='difference':
            page.setFillColor('#FFE075')
            page.rect(34,y-6,525,23,fill=1,stroke=0)
            page.setFillColor('#'+NAVY)
        page.setFont('Helvetica-Bold' if key in ('difference','expected','closing') else 'Helvetica',11)
        page.drawString(40,y,labels[en])
        page.drawRightString(550,y,row['currency']+'  '+row[key] if row[key] else 'N/D')
        y-=25
    y-=8
    line(('Conferir antes de fechar','Check before closing')[en],True)
    for alert in row['alerts']:
        line(LABELS[alert][en])
    line(('N/D indica informação não disponível. A decisão cabe à pessoa responsável.',
          'N/D means unavailable. A human reviewer owns the decision.')[en])
    page.showPage()
    y=start()
    line(('Fontes e valores revisados','Sources and reviewed values')[en],True)
    for source in row['sources']:
        y-=12
        identifier,kind,name,locator,fields,excerpt=_evidence(source)
        line('  /  '.join([identifier,kind,name,locator]),True)
        line(fields)
        line(('Original: ' if en else 'Origem: ')+excerpt)
    page.save()
    return buf.getvalue()
