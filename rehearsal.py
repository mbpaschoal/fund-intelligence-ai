"""Run the two offline closing exercises with scripted or explicit review."""
import argparse
import csv
from io import StringIO
import json
from time import perf_counter

from evaluation.measure import cases, result_for
from ledger import synthetic
from pilot import Pilot, PROFILES, exposure


def feed(org, quarter):
    """Fictional v1 spreadsheet or v2 JSON journal, never a live connector."""
    rows = [r for r in synthetic() if r['fund'] == 'Aurora' and r['period'] == quarter]
    for row in rows:
        if row['kind'] == 'call':
            row.update(due='2026-03-31', text=row['text'] + ' | due=2026-03-31')
    if org == 'office':
        # Same document IDs at a different customer, intentionally different amounts.
        for row in rows:
            if row['currency'] == 'EUR':
                row.update(opening='20.00', closing='22.00', text='Opening 20, gain 2, closing 22')
        buf = StringIO()
        writer = csv.DictWriter(buf, sorted(set().union(*rows)))
        writer.writeheader()
        writer.writerows(rows)
        buf.seek(0)
        rows = [{k:v for k,v in row.items() if v} for row in csv.DictReader(buf)]
    else:
        rows = json.loads(json.dumps(rows))
    return dict(org=org, version=PROFILES[org], batch=quarter, rows=rows)


def monitor(samples, method):
    """Regression guard for proposed field extraction changes, with a fixed labelled set."""
    rates = result_for(method, samples)['counts']
    usable = rates['expected'] > 0 and rates['correct'] == rates['predicted'] == rates['expected']
    return dict(method=method, counts=dict(rates), decision='eligible_for_review' if usable else 'hold')


def drift():
    labelled = cases('holdout_fresh.json')
    degraded = [dict(x, text='') if i==0 else x for i,x in enumerate(labelled)]
    return dict(literal=monitor(labelled,'rules'), current=monitor(labelled,'bayes'),
                missing_page=monitor(degraded,'bayes'))


def exercise(org, fault, confirm):
    analyst, ops = org+'.analyst', org+'.ops'
    first, second = feed(org,'2026-Q1'), feed(org,'2026-Q2')
    expected = sorted(first['rows'] + second['rows'], key=lambda r:r['id'])
    with Pilot() as p:
        path = p._root
        p.send(analyst,first)
        token = p.backup(ops)
        before = p.rows(analyst)
        pending = exposure(before,'2026-04-01')
        if pending['AU-C1']['remaining'] != '50.00' or not pending['AU-C1']['review']:
            raise ValueError('due review failed')
        result = dict(org=org, fault=fault, version=PROFILES[org], cutoff='2026-04-01',
                      pending=pending, incident=[], synthetic=True)
        if fault:
            try:
                p.send(analyst,second,fail=fault)
            except (InterruptedError,ConnectionError):
                start = perf_counter()
            else:
                raise RuntimeError('incident not detected')
            result['incident'] = ['delivery suspended','ops notified in simulation','controller holds export',
                                  'engineering restores snapshot','analyst checks sender inventory']
            committed = p.rows(analyst)
            if committed != (expected if fault=='after' else before):
                raise RuntimeError('partial write')
            p.restore(ops,token)
            if p.rows(analyst) != before:
                raise RuntimeError('snapshot differs')
            result['snapshot_lag_committed_events'] = len(committed)-len(before)
            p.replay(analyst)
            if p.replay(analyst) or p.rows(analyst) != expected:
                raise ValueError('replay mismatch')
            result.update(recovery_ms=round((perf_counter()-start)*1000,3),lost_after_replay=0)
        else:
            p.send(analyst,second)
        reports = p.report(analyst)
        balances = {(r['currency'],r['period']):r['expected'] for r in reports}
        control = {('USD','2026-Q1'):'112.00',('USD','2026-Q2'):'151.00',
                   ('EUR','2026-Q1'):'62.00' if org=='bank' else '22.00'}
        if balances != control or p.rows(analyst) != expected or any(r['difference']!='0.00' for r in reports):
            raise ValueError('manual control mismatch')
        result.update(manual_check='matched', records=len(expected), metrics=p.metrics(ops))
        for role in ['treasury','controller']:
            if result.get('recovery_ms',0)>5000 or not confirm(org,role,reports,expected):
                result.update(decision='manual', manual_inventory=[r['id'] for r in expected])
                break
            p.sign(org+'.'+role)
        else:
            result.update(decision='simulated_close', export=p.export(org+'.controller'))
    result['disposed'] = not path.exists()
    return result


def run():
    def scripted(*_):
        return True
    return dict(mode='synthetic scripted identities, no live approval', quality=drift(),
                runs=[exercise(org,fault,scripted) for org in PROFILES
                      for fault in (None,'before','after','offline')],
                fallback=exercise('bank','offline',lambda *_:False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', choices=PROFILES)
    parser.add_argument('--lang', choices=['pt-BR','en'],default='pt-BR')
    args = parser.parse_args()
    if args.review:
        from pilot_value import ROLE_TRAINING, PROFILES as CLIENTS
        language = args.lang
        client = CLIENTS['family_office' if args.review=='office' else 'institutional']
        print(client.current_system)
        print(ROLE_TRAINING['analyst'][language])

        def prompt(org, role, reports, rows):
            print(json.dumps(dict(org=org, role=role, synthetic=True, evidence=rows, reports=reports),
                             ensure_ascii=False, indent=2))
            print(ROLE_TRAINING['reviewer' if role=='treasury' else 'operations_lead'][language])
            print('USD 80 = 30 + 50 · Q1 USD 112 · Q2 USD 151')
            try:
                return input('Simulação / Simulation · Aprovar / Approve? [yes/sim, default hold] ').strip().lower() in ('yes','sim')
            except EOFError:
                return False
        output = exercise(args.review, 'after', prompt)
    else:
        output = run()
    print(json.dumps(output, indent=2, ensure_ascii=False))
