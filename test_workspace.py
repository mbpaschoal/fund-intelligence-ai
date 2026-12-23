"""Exercise the actual Streamlit workflow with a disposable database."""
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

import repository as repo


class Workbench(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)/'sample.db'
        mock = patch.object(repo,'local_db',side_effect=lambda:repo.connect(self.path))
        mock.start()
        self.addCleanup(mock.stop)
        self.page = AppTest.from_file(str(Path(__file__).with_name('app.py')),default_timeout=20).run()
        self.page.toggle[0].set_value(True).run()

    def test_review_and_recalculate(self):
        page = self.page
        page.radio[1].set_value(1).run()
        page.button[0].click().run()
        self.assertFalse(page.error)
        for ix in range(4):
            page.selectbox[0].set_value(ix).run()
            next(x for x in page.button if x.label=='Confirmar campos').click().run()
            self.assertFalse(page.error)
        action = next(x for x in page.button if x.label=='Gravar e conciliar')
        self.assertFalse(action.disabled)
        action.click().run()
        self.assertFalse(page.error)
        page.radio[1].set_value(0).run()
        self.assertEqual(page.metric[0].value,'USD 5.00')
        page.radio[1].set_value(2).run()
        self.assertFalse(page.exception)
        page.selectbox[0].set_value('ST-01').run()
        next(x for x in page.text_input if x.label.startswith('Fechamento')).set_value('110.00')
        page.button[0].click().run()
        self.assertFalse(page.error)
        page.radio[1].set_value(0).run()
        self.assertEqual(page.metric[0].value,'USD 0.00')
        self.assertTrue(any('parcial' in x.value for x in page.warning))

    def test_portfolio_and_assistant(self):
        page = self.page
        page.button[0].click().run()
        page.button[-1].click().run()
        self.assertTrue(any('AU-EUR-Q1' in x.value for x in page.text))
        page.radio[0].set_value('EN').run()
        self.assertFalse(page.exception)
        self.assertEqual(page.header[0].value,'Review queue')
        page.radio[1].set_value(4).run()
        self.assertEqual(len(page.dataframe),2)

    def test_unsaved_decision_cannot_move_when_filter_changes(self):
        page = self.page
        page.button[0].click().run()
        self.assertEqual(page.metric[0].value,'EUR 0.00')
        page.selectbox[1].set_value('escalated').run()
        page.checkbox[0].check().run()
        self.assertEqual(page.metric[0].value,'USD 0.00')
        self.assertEqual(page.selectbox[1].value,'open')
        page.selectbox[1].set_value('escalated').run()
        page.checkbox[0].uncheck().run()
        self.assertEqual(page.metric[0].value,'EUR 0.00')
        self.assertEqual(page.selectbox[1].value,'open')
        db = repo.connect(self.path)
        self.addCleanup(db.close)
        self.assertFalse(db.execute('SELECT * FROM decisions').fetchall())
        page.checkbox[0].check().run()
        page.selectbox[1].set_value('escalated').run()
        next(x for x in page.button if x.label=='Registrar decisão').click().run()
        page.checkbox[0].uncheck().run()
        self.assertEqual(page.selectbox[1].value,'open')
        decisions = list(db.execute('SELECT scope,state FROM decisions'))
        self.assertEqual(len(decisions),1)
        self.assertIn('"USD"',decisions[0]['scope'])
        self.assertEqual(decisions[0]['state'],'escalated')
        targets = list(db.execute("SELECT target FROM events WHERE action='decision'"))
        self.assertEqual([r[0] for r in targets],[decisions[0]['scope']])

    def test_duplicate_correction_survives_new_session(self):
        from ledger import reconcile, synthetic
        batch = synthetic()
        payment = next(r for r in batch if r['id'] == 'AU-P1')
        copy = dict(payment, id='COPY', source='second-sheet')
        db = repo.connect(self.path)
        repo.add_batch(db, batch+[copy], repo.revision(db))
        db.close()
        page = self.page
        page.radio[1].set_value(2).run()
        page.selectbox[0].set_value('COPY').run()
        self.assertTrue(page.checkbox[0].value)
        page.checkbox[0].uncheck().run()
        next(x for x in page.button if x.label=='Salvar e recalcular').click().run()
        self.assertFalse(page.exception or page.error)
        fresh = AppTest.from_file(str(Path(__file__).with_name('app.py'))).run()
        fresh.toggle[0].set_value(True).run()
        fresh.radio[1].set_value(2).run()
        fresh.selectbox[0].set_value('COPY').run()
        self.assertFalse(fresh.checkbox[0].value)
        db = repo.connect(self.path)
        self.addCleanup(db.close)
        actual = reconcile(repo.records(db))
        self.assertEqual(actual, reconcile(batch))
        self.assertEqual([(r['expected'], r['outstanding']) for r in actual
                          if r['fund']=='Aurora' and r['currency']=='USD'],
                         [('112.00','50.00'), ('151.00','0.00')])
        self.assertEqual(db.execute("SELECT count(*) FROM events WHERE action='amend' AND target='COPY'").fetchone()[0], 1)
