from io import BytesIO
import unittest

from openpyxl import load_workbook
import pypdfium2

import exports
from ledger import synthetic, reconcile


class Reports(unittest.TestCase):
    def test_reopen(self):
        for row in reconcile(synthetic()):
            for en in (True,False):
                book = load_workbook(BytesIO(exports.excel(row,en)))
                self.assertEqual(book.worksheets[0]['B5'].value,row['currency'])
                self.assertEqual(book.worksheets[0]['B17'].value,float(row['difference']))
                self.assertEqual(book.worksheets[1].max_row,len(row['sources'])+1)
                with pypdfium2.PdfDocument(exports.pdf(row,en)) as doc:
                    content=' '.join(doc[i].get_textpage().get_text_bounded() for i in range(len(doc)))
                    self.assertIn(row['difference'],content)
                    for source in row['sources']:
                        self.assertIn(source['id'],content)

    def test_text_formula_and_precision(self):
        row=reconcile(synthetic())[0]
        row['fund']='=1+2'
        row['sources'][0]['text']='=1+2'
        row['opening']='1234567890123456.00'
        book=load_workbook(BytesIO(exports.excel(row)))
        self.assertEqual(book.worksheets[0]['B7'].value,row['opening'])
        self.assertEqual(book.worksheets[1]['F2'].value,'=1+2')
        self.assertFalse(any(c.data_type=='f' for s in book for line in s for c in line))
