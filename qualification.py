"""Local release rehearsal. No credentials, real signatories, or live deployments."""
from decimal import Decimal
from importlib.metadata import PackageNotFoundError, version
import json
from pathlib import Path

from pilot_value import report, _decision, _maintenance
from rehearsal import feed, run, drift
from pilot import PROFILES, exposure, check as validate_event
from ledger import reconcile

ROOT = Path(__file__).parent
CLIENTS = {'bank':'institutional', 'office':'family_office'}


def inventory(pins, credits):
    """Verify installed versions and linked declarations. License review remains manual."""
    seen = set()
    for line in pins.splitlines():
        package, sep, expected = line.partition('==')
        if not sep or not expected or package in seen:
            return False
        try:
            if version(package) != expected or f'[{package} {expected}]' not in credits:
                return False
        except PackageNotFoundError:
            return False
        seen.add(package)
    return len(seen) == 42


def manual(org, rows):
    """Second calculation on the original control sheet, independent of the receiver."""
    source = [r for quarter in ('2026-Q1','2026-Q2') for r in feed(org,quarter)['rows']]
    if sorted(rows,key=lambda r:r['id']) != sorted(source,key=lambda r:r['id']):
        raise ValueError('incomplete control sheet')
    checks = []
    for s in source:
        if s['kind'] != 'statement':
            continue
        key = ('fund','investor','currency','period')
        group = [r for r in rows if all(r[k]==s[k] for k in key)]
        balance = Decimal(s['opening']) + Decimal(s.get('adjustments','0'))
        balance += Decimal(s.get('gains','0')) - Decimal(s.get('fees','0'))
        for item in group:
            if item['kind'] in ('settlement','distribution'):
                balance += Decimal(item['amount']) * (1 if item['kind']=='settlement' else -1)
        if balance != Decimal(s['closing']):
            raise ValueError('manual discrepancy')
        checks.append(dict(statement=s['id'], amount=str(balance), currency=s['currency'],
                           ids=sorted(r['id'] for r in group)))
    return checks


def trace_matches(org, r):
    """Compare the two-delivery exercise to its expected transactional history."""
    fail = r['fault']
    if (r['records'] != 8 or r['manual_check'] != 'matched' or r['cutoff'] != '2026-04-01'
            or r['pending'] != exposure(feed(org,'2026-Q1')['rows'], r['cutoff'])):
        return False
    expected = [('receive',org+'.analyst',5)]
    counters = [('accepted',5,5,0,False)]
    if fail:
        lag = 3 if fail=='after' else 0
        if r['snapshot_lag_committed_events']!=lag or r['incident'] != [
                'delivery suspended','ops notified in simulation','controller holds export',
                'engineering restores snapshot','analyst checks sender inventory']:
            return False
        expected.append(('restore',org+'.ops',0))
        counters.extend([('interrupted',3,lag,1,True),('restore',0,0,1,True),('replay',5,0,1,False)])
    elif r['incident']:
        return False
    expected.extend([('receive',org+'.analyst',3),('sign',org+'.treasury',0),('sign',org+'.controller',0)])
    counters.append(('accepted',3,3,0,False))
    if fail:
        counters.extend([('replay',5,0,0,False),('replay',3,0,0,False)])
    actual = [(m['action'],m.get('incoming',0),m.get('committed',0),m['pending'],m['alert'])
              for m in r['metrics']]
    for metric in r['metrics']:
        if metric['action']!='restore':
            elapsed = metric['elapsed_ms']
            if type(elapsed) not in (int,float) or not 0 <= elapsed <= 5000:
                return False
    if actual!=counters or any(m['org']!=org for m in r['metrics']):
        return False
    if r['decision']=='manual':
        return 'export' not in r and r['manual_inventory']==sorted(
            row['id'] for quarter in ('2026-Q1','2026-Q2') for row in feed(org,quarter)['rows'])
    return [tuple(x) for x in r['export']['history']]==[(i,*x) for i,x in enumerate(expected,1)]


def qualified(org, runs):
    group = [r for r in runs if r['org']==org]
    if len(group)!=4 or {r['fault'] for r in group}!={None,'before','after','offline'}:
        return False
    for r in group:
        if not trace_matches(org,r) or r['decision']!='simulated_close' or not r['disposed'] or r['metrics'][-1]['pending']:
            return False
        if r['fault'] and (r['lost_after_replay'] or not 0 <= r['recovery_ms'] <= 5000):
            return False
        result = r['export']
        if (result['org'] != org or result['synthetic'] is not True or result['version'] != 7
                or r['version'] != PROFILES[org] or r['synthetic'] is not True):
            return False
        if reconcile([validate_event(row) for row in result['events']]) != result['reports']:
            return False
        reviewers = [actor for _,action,actor,_ in result['history'] if action=='sign']
        if reviewers != [org+'.treasury',org+'.controller']:
            return False
        checks = manual(org,result['events'])
        if len(result['reports']) != len(checks):
            return False
        for check in checks:
            matching = [row for row in result['reports'] if row['currency']==check['currency']
                        and check['statement'] in {s['id'] for s in row['sources']
                                                   if s['period']==row['period']}]
            if len(matching)!=1 or matching[0]['expected'] != check['amount']:
                return False
    return True


def attendance(adoption, baseline):
    """Only attendance outcomes can change for the pre-registered cohort."""
    cohort = {e['actor']:e['role'] for e in baseline['events']}
    events = adoption['events']
    if not events or len(events)!=len(cohort):
        return False
    for e in events:
        if cohort.pop(e['actor'])!=e['role'] or e['status'] not in (
                'trained','activated','repeated','declined'):
            return False
        if (e['trained'] is not (e['status']!='declined') or
            e['declined'] is not (e['status']=='declined') or
            e['completed_first_close'] is not (e['status'] in ('activated','repeated')) or
            e['completed_second_close'] is not (e['status']=='repeated')):
            return False
    first = sum(e['completed_first_close'] for e in events)
    repeat = sum(e['completed_second_close'] for e in events)
    totals = dict(invited=len(events), trained=sum(e['trained'] for e in events),
                  declined=sum(e['declined'] for e in events), activated=first, repeated=repeat,
                  activation_rate=first/len(events), repeat_rate_among_activated=repeat/first if first else 0)
    return all(adoption[k]==v for k,v in totals.items())


def assess(ops, business, pinned):
    """A simulated expansion means another synthetic rehearsal only."""
    decisions = {}
    expected = json.loads(json.dumps(report()))
    reference = expected['profiles']
    correct_version = all(business.get(k)==expected[k] for k in
                          ('classification','version','horizon_months','currency','actual_spend_brl','targets'))
    quality = (ops.get('quality')==drift() and
               ops['quality']['current']['decision']=='eligible_for_review')
    try:
        fallback = ops['fallback']
        safe_return = (fallback['org']=='bank' and fallback['fault']=='offline' and
                       fallback['decision']=='manual' and fallback['disposed'] is True and
                       fallback['version']==2 and fallback['synthetic'] is True and
                       0 <= fallback['recovery_ms'] <= 5000 and
                       fallback['lost_after_replay']==0 and trace_matches('bank',fallback))
    except (KeyError,TypeError,ValueError):
        safe_return = False
    for org, name in CLIENTS.items():
        profile = business.get('profiles',{}).get(name,{})
        base = reference[name]
        try:
            trained = attendance(profile['adoption'],base['adoption'])
        except (TypeError,KeyError,ValueError):
            trained = False
        try:
            recovered = safe_return and qualified(org,ops['runs'])
        except (ValueError,KeyError,IndexError,TypeError):
            recovered = False
        matched = all(json.loads(json.dumps(profile.get(k)))==reference[name][k] for k in
                      ('profile','paired_lots','investment','alternatives'))
        accepted = pinned is True and quality and recovered and matched and trained and correct_version
        adoption = profile['adoption'] if trained else dict(activation_rate=0,repeat_rate_among_activated=0)
        decision = _decision(base['investment'],base['paired_lots'] if matched else [],adoption,
                             recoverable=recovered)
        if not matched:
            decision['gates']['quality'] = False
        if not accepted:
            decision['action']='stop'
        sheet = [r for quarter in ('2026-Q1','2026-Q2') for r in feed(org,quarter)['rows']]
        control_sheet = manual(org,sheet)
        decision.update(technical_pass=accepted, pinned=pinned, field_check=quality,
                        manual_sheet=control_sheet, scripted_manual_review=['operations','controller'],
                        route='control_sheet' if decision['action']=='stop' else 'synthetic_only',
                        support=_maintenance(source_missing=not recovered,
                                             adoption_below_target=not (decision['gates']['activation'] and decision['gates']['repeat']),
                                             export_requested=False)['queue'])
        decisions[org]=decision
    return decisions


if __name__=='__main__':
    pinned = inventory((ROOT/'requirements.txt').read_text(),(ROOT/'DEPENDENCIES.md').read_text())
    print(json.dumps(assess(run(),report(),pinned),indent=2))
