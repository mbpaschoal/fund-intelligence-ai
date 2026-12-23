import sqlite3
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
import repository as repo
from ledger import synthetic, reconcile


class AccountBook(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'lab.db'
        self.db = repo.connect(self.path)
        self.addCleanup(self.db.close)
        self.data = synthetic()
        repo.add_batch(self.db,self.data,0)

    def test_atomic_and_stale(self):
        rev = repo.revision(self.db)
        with self.assertRaises(sqlite3.IntegrityError):
            repo.add_batch(self.db,[dict(self.data[0],id='NEW'),self.data[0]],rev)
        self.assertEqual(repo.revision(self.db),rev)
        self.assertEqual(len(repo.records(self.db)),len(self.data))
        with patch.object(repo,'_event',side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                repo.register(self.db,'A','B',rev)
        self.assertFalse(self.db.execute("SELECT * FROM registry WHERE fund='A'").fetchall())
        second = repo.connect(self.path)
        self.addCleanup(second.close)
        repo.register(second, 'A','B',rev)
        with self.assertRaises(ValueError):
            repo.register(self.db,'C','D',rev)

    def test_decision_reopen_amend(self):
        account = next(r for r in reconcile(repo.records(self.db)) if not r['alerts'])
        key = repo.scope(account)
        repo.decide(self.db,key,'approved',repo.revision(self.db))
        rev = repo.revision(self.db)
        repo.decide(self.db,key,'approved',rev)
        self.assertEqual(repo.revision(self.db),rev)
        reopened = repo.connect(self.path)
        self.addCleanup(reopened.close)
        self.assertEqual(reopened.execute('SELECT state FROM decisions').fetchone()[0],'approved')
        source = next(s for s in account['sources'] if s['kind']=='statement')
        fields = {k:v for k,v in source.items() if k not in ('text','page','source','confidence')}
        repo.amend(self.db,source['id'],dict(fields, closing='1.00'),rev)
        self.assertFalse(reopened.execute('SELECT * FROM decisions').fetchall())
        self.assertIn('closing',reopened.execute("SELECT delta FROM events WHERE action='amend'").fetchone()[0])
        with self.assertRaises(ValueError):
            repo.decide(self.db,key,'approved',repo.revision(self.db))

    def test_exclude_restore(self):
        src = self.data[-1]
        fields = {k:v for k,v in src.items() if k not in ('text','page','source','confidence')}
        for flag in [False,True]:
            repo.amend(self.db,src['id'],fields,repo.revision(self.db),flag)
            self.assertEqual(len(repo.records(self.db)),len(self.data)-int(not flag))
