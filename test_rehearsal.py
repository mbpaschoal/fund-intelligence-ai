"""Counterexamples against an isolated fake sender and a short-lived SQLite receiver."""
from copy import deepcopy
from pathlib import Path
import sqlite3
import subprocess
import sys
import unittest

from pilot import Pilot
from rehearsal import feed, run, exercise, monitor

# Only the child exits. The parent owns the private directory, sender and checkpoint.
CHILD = """
import os, sys, sqlite3
from pathlib import Path
from pilot import Pilot
from rehearsal import feed
with Pilot() as child:
    child._files['bank'] = Path(sys.argv[1])
    original = sqlite3.connect
    def traced(*args, **kwargs):
        db = original(*args, **kwargs)
        def on_statement(sql):
            if sql.startswith("INSERT INTO receipt") and sys.argv[2]=='before':
                os._exit(71)
        db.set_trace_callback(on_statement)
        return db
    sqlite3.connect = traced
    child._tmp.cleanup()
    child.send('bank.analyst', feed('bank','2026-Q2'))
    os._exit(72)
"""


class Exercises(unittest.TestCase):
    def test_receiver_exit_and_recovery(self):
        for mode in ('before','after'):
            with self.subTest(mode=mode), Pilot() as p:
                user = 'bank.analyst'
                p.send(user,feed('bank','2026-Q1'))
                backup = p.backup('bank.ops')
                original = p.rows(user)
                next_batch = feed('bank','2026-Q2')
                with self.assertRaises(ConnectionError):
                    p.send(user,next_batch,fail='offline')
                proc = subprocess.run([sys.executable,'-B','-c',CHILD,str(p._files['bank']),mode],
                                      cwd=Path(__file__).parent, timeout=5)
                self.assertEqual(proc.returncode, 71 if mode=='before' else 72)
                expected = sorted(original + next_batch['rows'],key=lambda r:r['id'])
                self.assertEqual(p.rows(user), original if mode=='before' else expected)
                with self.assertRaises(ValueError):
                    p.sign('bank.treasury')
                p.restore('bank.ops', backup)
                self.assertEqual(p.rows(user),original)
                self.assertEqual(p.replay(user),3)
                self.assertEqual(p.replay(user),0)
                self.assertEqual(p.rows(user),expected)
                p.sign('bank.treasury')
                p.sign('bank.controller')
                self.assertEqual(len(p.export('bank.controller')['events']),8)

    def test_recovery_objective_and_drift(self):
        report = run()
        self.assertEqual(len(report['runs']),8)
        for record in report['runs']:
            self.assertTrue(record['disposed'])
            self.assertEqual(record['decision'],'simulated_close')
            if record['fault']:
                self.assertLessEqual(record['recovery_ms'],5000)
                self.assertEqual(record['lost_after_replay'],0)
                self.assertEqual(record['snapshot_lag_committed_events'],3 if record['fault']=='after' else 0)
                self.assertEqual(record['metrics'][-1]['pending'],0)
        self.assertEqual(report['quality']['missing_page']['decision'],'hold')
        self.assertEqual(report['quality']['current']['decision'],'eligible_for_review')
        self.assertEqual(monitor([], 'bayes')['decision'],'hold')
        self.assertEqual(report['fallback']['decision'],'manual')
        self.assertNotIn('export',report['fallback'])
        self.assertEqual(len(report['fallback']['manual_inventory']),8)
        result = exercise('office',None,lambda org,role,*args: role=='treasury')
        self.assertNotIn('export',result)

    def test_wrong_role_and_snapshot_change(self):
        with Pilot() as p:
            p.send('bank.analyst',feed('bank','2026-Q1'))
            token = p.backup('bank.ops')
            before = p.rows('bank.analyst')
            for action, actor in [(p.rows,'bank.ops'), (p.export,'bank.analyst'),
                                  (p.export,'office.controller'), (p.metrics,'bank.analyst'),
                                  (p.backup,'bank.controller'), (p.report,'other.analyst')]:
                with self.assertRaises(PermissionError):
                    action(actor)
            with sqlite3.connect(p._copies[token][1]) as db:
                db.execute('DELETE FROM posting')
            db.close()
            with self.assertRaises(ValueError):
                p.restore('bank.ops',token)
            self.assertEqual(p.rows('bank.analyst'),before)

    def test_invalid_delivery_does_not_overwrite_or_sign(self):
        with Pilot() as p:
            packet = feed('office','2026-Q1')
            p.send('office.analyst',packet)
            changed = deepcopy(packet)
            changed['batch']='unrelated'
            changed['rows'][0]['source']='another-file'
            with self.assertRaises(ValueError):
                p.send('office.analyst',changed)
            with self.assertRaises(ValueError):
                p.sign('office.treasury')
            self.assertEqual(p.send('office.analyst',dict(packet,batch='copy')),0)
            self.assertEqual(len(p.rows('office.analyst')),5)
            self.assertNotIn('another-file',str(p.metrics('office.ops')))

    def test_guided_first_use_decline_and_retry(self):
        from pilot_value import ROLE_TRAINING
        for org in ('office','bank'):
            for lang in ('pt-BR','en'):
                for answers in ('', 'yes\nno\n', 'sim\nyes\n'):
                    proc = subprocess.run([sys.executable,'-B','rehearsal.py','--review',org,'--lang',lang],
                                          cwd=Path(__file__).parent, input=answers, text=True,
                                          capture_output=True, check=True, timeout=5)
                    for role in ('analyst','reviewer','operations_lead'):
                        if role!='operations_lead' or answers:
                            self.assertIn(ROLE_TRAINING[role][lang],proc.stdout)
                    self.assertIn('AU-P2',proc.stdout)
                    self.assertEqual('"export":' in proc.stdout, answers.startswith('sim'))
                    self.assertIn('"disposed": true',proc.stdout)
