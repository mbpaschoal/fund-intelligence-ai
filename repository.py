"""Single-user synthetic ledger. A mutation and its history always commit together."""
import json
from pathlib import Path
import sqlite3

from ledger import reconcile, validate


def connect(path):
    db = sqlite3.connect(path, timeout=3)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS registry(
            fund TEXT NOT NULL, investor TEXT NOT NULL, PRIMARY KEY(fund, investor));
        CREATE TABLE IF NOT EXISTS records(
            id TEXT PRIMARY KEY, payload TEXT NOT NULL, active INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS events(
            seq INTEGER PRIMARY KEY, stamp TEXT DEFAULT CURRENT_TIMESTAMP,
            action TEXT NOT NULL, target TEXT NOT NULL, delta TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS decisions(
            scope TEXT PRIMARY KEY, state TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS observations(
            task TEXT, outcome TEXT, elapsed_ms REAL);
    """)
    return db


def local_db():
    folder = Path.home() / '.fund-intelligence'
    folder.mkdir(mode=0o700, exist_ok=True)
    return connect(folder / 'synthetic.sqlite3')


def records(db, active=True):
    sql = 'SELECT payload FROM records' + (' WHERE active=1' if active else '') + ' ORDER BY id'
    return [json.loads(row[0]) for row in db.execute(sql)]


def revision(db):
    return db.execute('SELECT coalesce(max(seq),0) FROM events').fetchone()[0]


def _start(db, rev):
    db.execute('BEGIN IMMEDIATE')
    if rev != revision(db):
        raise ValueError('Snapshot changed')


def _event(db, action, target, delta):
    db.execute('INSERT INTO events(action,target,delta) VALUES(?,?,?)',
               (action, target, json.dumps(delta, ensure_ascii=False, sort_keys=True)))


def _register(db, fund, investor):
    for name in (fund, investor):
        if not name or len(name) > 120 or name != name.strip() or not name.isprintable():
            raise ValueError('Name')
    db.execute('INSERT OR IGNORE INTO registry VALUES(?,?)', (fund, investor))


def register(db, fund, investor, rev):
    with db:
        _start(db, rev)
        _register(db, fund, investor)
        if db.execute('SELECT changes()').fetchone()[0]:
            _event(db, 'register', fund, {'investor':investor})


def _check(db):
    # A change to an earlier quarter can affect a later account decision.
    reconcile(records(db))
    db.execute('DELETE FROM decisions')


def add_batch(db, batch, rev):
    if not batch or len(batch)>100:
        raise ValueError('Batch')
    with db:
        _start(db, rev)
        if db.execute('SELECT count(*) FROM records').fetchone()[0] + len(batch) > 500:
            raise ValueError('Local demo capacity exceeded')
        for raw in batch:
            record = {k:v for k,v in raw.items() if k!='preview'}
            validate(record)
            _register(db, record['fund'], record['investor'])
            db.execute('INSERT INTO records VALUES(?,?,1)', (record['id'],json.dumps(record)))
            _event(db, 'import', record['id'], {'kind':record['kind']})
        _check(db)


def amend(db, identifier, changes, rev, active=True):
    with db:
        _start(db, rev)
        entry = db.execute('SELECT * FROM records WHERE id=?', (identifier,)).fetchone()
        if not entry:
            raise ValueError('Unknown ID')
        old = json.loads(entry['payload'])
        if changes.get('id') != identifier or any(k in changes for k in ('preview','text','source','page','confidence')):
            raise ValueError('Immutable evidence')
        new = {**changes, **{k:old[k] for k in ('text','source','page') if k in old}}
        validate(new)
        delta = {k:[old.get(k),new.get(k)] for k in (old.keys()|new.keys())-{'confidence'}
                 if old.get(k)!=new.get(k)}
        if bool(entry['active']) != active:
            delta['active'] = [bool(entry['active']), active]
        if not delta:
            return
        _register(db, new['fund'], new['investor'])
        db.execute('UPDATE records SET payload=?, active=? WHERE id=?',
                   (json.dumps(new),int(active),identifier))
        _event(db, 'amend',identifier,delta)
        _check(db)


def scope(row):
    return json.dumps([row[k] for k in ('fund','investor','currency','period')], ensure_ascii=False)


def decide(db, key, state, rev):
    with db:
        _start(db, rev)
        current = next((r for r in reconcile(records(db)) if scope(r)==key),None)
        if not current or state not in ('approved','escalated','open'):
            raise ValueError('Decision')
        if state=='approved' and current['alerts']:
            raise ValueError('Unresolved alerts')
        old = db.execute('SELECT state FROM decisions WHERE scope=?',(key,)).fetchone()
        previous = old[0] if old else 'open'
        if previous==state:
            return
        db.execute('INSERT OR REPLACE INTO decisions VALUES(?,?)',(key,state))
        _event(db,'decision',key,{'state':[previous,state]})


def observe(db, task, outcome, elapsed_ms):
    with db:
        db.execute('INSERT INTO observations VALUES(?,?,?)',(task,outcome,elapsed_ms))
        db.execute('DELETE FROM observations WHERE rowid <= (SELECT max(rowid)-1000 FROM observations)')
