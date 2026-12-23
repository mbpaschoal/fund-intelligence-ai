from copy import deepcopy
import unittest

from qualification import inventory, ROOT, run, report, assess, manual
from rehearsal import feed


class Release(unittest.TestCase):
    def test_upgrade_and_revert(self):
        pins = (ROOT/'requirements.txt').read_text()
        licenses = (ROOT/'DEPENDENCIES.md').read_text()
        self.assertTrue(inventory(pins,licenses))
        self.assertFalse(inventory(pins.replace('pillow==13.0.0','pillow==12.3.0'),licenses))
        self.assertFalse(inventory(pins,licenses.replace('[watchdog ','[removed ')))
        ops, business = run(),report()
        self.assertEqual(assess(ops,business,False)['bank']['action'],'stop')
        base = assess(ops,business,True)
        self.assertEqual(base['office']['action'],'stop')
        self.assertEqual(base['bank']['action'],'expand')
        self.assertEqual([r['amount'] for r in base['bank']['manual_sheet']],['112.00','62.00','151.00'])
        with self.assertRaises(ValueError):
            manual('bank',feed('bank','2026-Q1')['rows'])
        for defect in ('delay','missing','drift','signature','version','empty','origin'):
            trial = deepcopy(ops)
            case = trial['runs'][-1]
            if defect=='delay':
                case['recovery_ms']=5001
            elif defect=='missing':
                case['export']['events'].pop()
            elif defect=='drift':
                trial['quality']['current']=trial['quality']['missing_page']
            elif defect=='signature':
                case['export']['history'].pop()
            elif defect=='version':
                case['export']['version']=6
            elif defect=='origin':
                case['export']['events'][0]['page']='7'
            else:
                trial['runs']=[]
            with self.subTest(defect=defect):
                self.assertEqual(assess(trial,business,True)['bank']['action'],'stop')
        self.assertEqual(assess(ops,business,True),base)

    def test_inconsistent_evidence_blocks_simulated_release(self):
        ops, values = run(),report()
        for issue in ('quality','batch','history','incident','manual','count','metrics','fallback'):
            o, v = deepcopy(ops), deepcopy(values)
            row = next(r for r in o['runs'] if r['org']=='bank' and r['fault']=='after')
            if issue=='quality':
                o['quality']['current']['counts']['correct']=0
            elif issue=='batch':
                del v['profiles']['institutional']['paired_lots'][0]['id']
            elif issue=='history':
                row['export']['history']=row['export']['history'][-2:]
            elif issue=='incident':
                row['incident']=[]
            elif issue=='manual':
                row['manual_check']='failed'
            elif issue=='count':
                row['records']=0
            elif issue=='fallback':
                o['fallback']['manual_inventory']=[]
            else:
                row['metrics'][1]['committed']=0
            with self.subTest(case=issue):
                self.assertEqual(assess(o,v,True)['bank']['action'],'stop')
        attendance=values['profiles']['institutional']['adoption']
        attendance['events'][0].update(status='activated',completed_second_close=False)
        attendance.update(repeated=3, repeat_rate_among_activated=.60)
        bank=assess(ops,values,True)['bank']
        self.assertEqual(bank['action'],'correct')
        self.assertEqual(bank['support'][0]['id'],'adoption_below_target')

    def test_archived_release_can_be_replayed(self):
        import json
        def load(name):
            return json.loads((ROOT/'evaluation'/'pilot'/(name+'.json')).read_text())
        self.assertEqual(assess(load('ops'),load('value'),True),load('qualification'))

    def test_training_and_delivery_need_measured_events(self):
        ops, values = run(), report()
        for defect in ('empty','unmeasured','duplicate','denominator','latency','stale'):
            o, v = deepcopy(ops),deepcopy(values)
            adoption=v['profiles']['institutional']['adoption']
            if defect=='empty':
                adoption.update(events=[],activated=0,repeated=0)
            elif defect=='unmeasured':
                del adoption['events'][0]['trained']
            elif defect=='duplicate':
                adoption['events'][0]['actor']=adoption['events'][1]['actor']
            elif defect=='denominator':
                adoption['invited']-=1
            elif defect=='latency':
                del o['runs'][-1]['metrics'][0]['elapsed_ms']
            else:
                adoption['activation_rate']=1
            with self.subTest(case=defect):
                self.assertEqual(assess(o,v,True)['bank']['action'],'stop')
