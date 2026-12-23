"""Offline v7 exercise. Scripted identities are fixtures, never authentication."""
from collections import defaultdict
from contextlib import closing, contextmanager
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from time import perf_counter

from ledger import ID, reconcile, validate

PROFILES = {'office': 1, 'bank': 2}
LIMIT = 500


def canonical(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(',', ':'))


def check(record):
    if not isinstance(record, dict) or not all(isinstance(v, str) for v in record.values()):
        raise ValueError('flat document required')
    for field in ('source', 'page'):
        if not record.get(field, '').strip() or not record[field].isprintable():
            raise ValueError('missing origin')
    entry = record.copy()
    if entry.get('kind') == 'call':
        due = entry.pop('due', '')
        if date.fromisoformat(due).isoformat() != due or due < entry.get('date', ''):
            raise ValueError('notice date')
    return validate(entry)


def normalize(packet, org):
    if not isinstance(packet, dict) or set(packet) != {'org','version','batch','rows'}:
        raise ValueError('envelope')
    if packet['org'] != org:
        raise PermissionError('wrong client')
    if type(packet['version']) is not int or packet['version'] != PROFILES[org]:
        raise ValueError('unsupported contract')
    if not isinstance(packet['batch'], str) or not ID.fullmatch(packet['batch']):
        raise ValueError('batch key')
    rows = packet['rows']
    if not isinstance(rows, list) or not 0 < len(rows) <= LIMIT:
        raise ValueError('batch size')
    for row in rows:
        check(row)
    if len({r['id'] for r in rows}) != len(rows):
        raise ValueError('duplicate within batch')
    return canonical(packet)


def exposure(rows, cutoff):
    """Outstanding per notice at end of day. No FX or inference of default."""
    _book(rows)
    day = date.fromisoformat(cutoff)
    paid = defaultdict(Decimal)
    for row in rows:
        if row['kind'] == 'settlement' and date.fromisoformat(row['date']) <= day:
            paid[row['ref']] += Decimal(row['amount'])
    result = {}
    for r in rows:
        if r['kind'] == 'call' and date.fromisoformat(r['date']) <= day:
            left = Decimal(r['amount']) - paid[r['id']]
            result[r['id']] = dict(remaining=str(left), review=left > 0 and day > date.fromisoformat(r['due']),
                                   currency=r['currency'], due=r['due'], source=r['source'], page=r['page'])
    return result


def _data(db):
    return [json.loads(r[0]) for r in db.execute('SELECT body FROM posting ORDER BY id')]


def _book(rows):
    reports = reconcile([check(r) for r in rows])
    if any(set(r['alerts']) & {'settlement_account_mismatch','settlement_before_call',
                               'settlement_unlinked','call_overpaid'} for r in reports):
        raise ValueError('invalid settlement link')
    return reports


class Pilot:
    """Single-process exercise with a separate mock sender journal and disposable databases."""

    def __init__(self):
        self._tmp = TemporaryDirectory(prefix='fund-simulation-')
        self._root = Path(self._tmp.name)
        self._files = {}
        self._copies = {}
        self._journal = {org: {} for org in PROFILES}
        self._queue = {org: set() for org in PROFILES}
        self._log = []
        self._sealed = set()
        for org in PROFILES:
            self._files[org] = self._root / org
            with closing(sqlite3.connect(self._files[org])) as db, db:
                db.executescript("""
                    CREATE TABLE owner(org TEXT PRIMARY KEY);
                    CREATE TABLE posting(id TEXT PRIMARY KEY, body TEXT NOT NULL);
                    CREATE TABLE receipt(batch TEXT PRIMARY KEY, body TEXT NOT NULL);
                    CREATE TABLE signature(role TEXT PRIMARY KEY, actor TEXT UNIQUE);
                    CREATE TABLE history(seq INTEGER PRIMARY KEY, action TEXT, actor TEXT, size INTEGER);
                """)
                db.execute('INSERT INTO owner VALUES(?)', (org,))

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self._tmp.cleanup()
        self._journal.clear()
        self._copies.clear()
        self._queue.clear()
        self._log.clear()
        self._sealed.clear()
        self._files.clear()

    def _allow(self, actor, *roles):
        for org in self._files:
            if actor in [org+'.'+role for role in roles]:
                return org
        self._log.append(dict(action='denied', alert=True))
        raise PermissionError('simulated role denied')

    @contextmanager
    def _db(self, org):
        with closing(sqlite3.connect(self._files[org])) as db, db:
            if db.execute('SELECT org FROM owner').fetchall() != [(org,)]:
                raise PermissionError('database scope')
            yield db

    def send(self, actor, packet, fail=None):
        org = self._allow(actor, 'analyst')
        start = perf_counter()
        added = 0
        state = 'rejected'
        try:
            body = normalize(packet, org)
            batch = packet['batch']
            journal = self._journal[org]
            if self._queue[org] and batch not in journal:
                raise ValueError('resolve outstanding delivery first')
            if batch in journal and journal[batch] != body:
                raise ValueError('changed replay')
            if fail not in (None, 'before', 'after', 'offline'):
                raise ValueError('unknown exercise')
            with self._db(org) as db:
                db.execute('BEGIN IMMEDIATE')
                saved = db.execute('SELECT body FROM receipt WHERE batch=?', (batch,)).fetchone()
                if saved:
                    if saved[0] != body:
                        raise ValueError('receipt mismatch')
                    self._queue[org].discard(batch)
                    state = 'replay'
                    return 0
                if org in self._sealed:
                    raise ValueError('closed period')
                if len(journal) >= LIMIT and batch not in journal:
                    raise ValueError('receipt capacity')
                existing = {r['id']: r for r in _data(db)}
                for r in packet['rows']:
                    if r['id'] in existing:
                        if r != existing[r['id']]:
                            raise ValueError('changed event')
                        continue
                    db.execute('INSERT INTO posting VALUES(?,?)', (r['id'], canonical(r)))
                    added += 1
                if added + len(existing) > LIMIT:
                    raise ValueError('capacity')
                if sum(len(x) for x in journal.values()) + (0 if batch in journal else len(body)) > 8000000:
                    raise ValueError('journal capacity')
                _book(_data(db))
                journal[batch] = body
                self._queue[org].add(batch)
                if fail == 'offline':
                    raise ConnectionError('mock sink unavailable')
                db.execute('INSERT INTO receipt VALUES(?,?)', (batch,body))
                db.execute('INSERT INTO history VALUES(NULL,?,?,?)', ('receive',actor,added))
                db.execute('DELETE FROM signature')
                if fail == 'before':
                    raise InterruptedError('before commit')
            if fail == 'after':
                raise InterruptedError('acknowledgement lost')
            self._queue[org].discard(batch)
            state = 'accepted'
            return added
        except (InterruptedError, ConnectionError):
            state = 'interrupted'
            raise
        finally:
            ms = round((perf_counter()-start)*1000, 3)
            self._log.append(dict(org=org, action=state, elapsed_ms=ms,
                                  incoming=len(packet['rows']) if isinstance(packet,dict)
                                  and isinstance(packet.get('rows'),list) else 0,
                                  pending=len(self._queue[org]), committed=added if state=='accepted' or
                                  (state=='interrupted' and fail=='after') else 0,
                                  alert=state in ('rejected','interrupted') or ms > 5000))

    def rows(self, actor):
        org = self._allow(actor, 'analyst','treasury','controller')
        with self._db(org) as db:
            return _data(db)

    def report(self, actor):
        return _book(self.rows(actor))

    def backup(self, actor):
        org = self._allow(actor,'ops')
        if len(self._copies) >= 8:
            raise ValueError('snapshot limit')
        token = object()
        path = self._root / f'snapshot-{len(self._copies)}'
        with self._db(org) as db, closing(sqlite3.connect(path)) as target:
            db.backup(target)
            self._copies[token] = (org, path, tuple(target.iterdump()))
        return token

    def restore(self, actor, token):
        org = self._allow(actor,'ops')
        if token not in self._copies or self._copies[token][0] != org:
            raise PermissionError('snapshot scope')
        if org in self._sealed:
            raise ValueError('manual review required for closed book')
        _, path, expected = self._copies[token]
        dest = self._root / f'recovered-{len(self._log)}-{org}'
        with closing(sqlite3.connect(path)) as source, closing(sqlite3.connect(dest)) as db, db:
            if tuple(source.iterdump()) != expected:
                raise ValueError('snapshot differs')
            source.backup(db)
            if (db.execute('PRAGMA integrity_check').fetchall() != [('ok',)] or
                    db.execute('PRAGMA foreign_key_check').fetchall() or
                    db.execute('SELECT org FROM owner').fetchall() != [(org,)]):
                raise ValueError('integrity')
            _book(_data(db))
            receipts = dict(db.execute('SELECT batch,body FROM receipt'))
            if not receipts.items() <= self._journal[org].items():
                raise ValueError('snapshot receipt mismatch')
            db.execute('DELETE FROM signature')
            db.execute("INSERT INTO history VALUES(NULL,'restore',?,0)", (actor,))
        old = self._files[org]
        self._files[org] = dest
        old.unlink()
        self._queue[org] = set(self._journal[org])-receipts.keys()
        self._log.append(dict(org=org,action='restore',pending=len(self._queue[org]),alert=True))

    def replay(self, actor):
        org = self._allow(actor, 'analyst')
        return sum(self.send(actor, json.loads(body)) for body in self._journal[org].values())

    def _verified(self, org, db):
        receipts = dict(db.execute('SELECT batch,body FROM receipt'))
        if self._queue[org] or not receipts or receipts != self._journal[org]:
            raise ValueError('sender reconciliation needed')
        rows = _data(db)
        expected = {r['id']:r for body in receipts.values() for r in json.loads(body)['rows']}
        if expected != {r['id']:r for r in rows}:
            raise ValueError('inventory differs')
        reports = _book(rows)
        for row in reports:
            if set(row['alerts']) - {'call_pending','call_partial'}:
                raise ValueError('review findings')
        if any(Decimal(x['remaining']) != 0 for x in exposure(rows,'2099-12-31').values()):
            raise ValueError('open notice')
        return reports

    def sign(self, actor):
        org = self._allow(actor,'treasury','controller')
        role = actor.split('.')[1]
        with self._db(org) as db:
            db.execute('BEGIN IMMEDIATE')
            self._verified(org, db)
            prior = list(db.execute('SELECT role FROM signature'))
            if prior != ([] if role=='treasury' else [('treasury',)]):
                raise PermissionError('review order')
            db.execute('INSERT INTO signature VALUES(?,?)',(role,actor))
            db.execute("INSERT INTO history VALUES(NULL,'sign',?,0)",(actor,))
        if role == 'controller':
            self._sealed.add(org)

    def export(self, actor):
        org = self._allow(actor,'controller')
        with self._db(org) as db:
            if org not in self._sealed or set(db.execute('SELECT actor FROM signature')) != {
                    (org+'.treasury',),(org+'.controller',)}:
                raise PermissionError('two scripted reviews required')
            return dict(version=7, synthetic=True, org=org, reports=self._verified(org,db),
                        events=_data(db), history=db.execute('SELECT * FROM history ORDER BY seq').fetchall())

    def metrics(self, actor):
        org = self._allow(actor,'ops')
        return [event.copy() for event in self._log if event.get('org')==org]
