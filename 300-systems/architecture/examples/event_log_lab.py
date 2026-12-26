"""Event history + command receipts + transactional outbox, all local SQLite.

The relay callback is an injected teaching transport, not a Kafka/RabbitMQ client.
Replay is pure and does not invoke external side effects.
"""
from dataclasses import dataclass
import hashlib
import json
import sqlite3
import uuid


class Conflict(ValueError): pass
class Invalid(ValueError): pass


@dataclass(frozen=True)
class State:
    version: int = 0
    balance: int = 0


def apply(state, event):
    if event['schema_version'] != 1:
        raise Invalid('Unsupported event schema')
    if event['sequence'] != state.version + 1:
        raise Invalid('Missing or reordered event')
    kind, amount = event['type'], event['amount']
    if type(amount) is not int or not 0 <= amount <= 2**63-1:
        raise Invalid('Amount must be bounded integer units')
    if kind == 'AccountOpened':
        if state.version != 0 or amount != 0:
            raise Invalid('Invalid opening event')
        balance = 0
    elif kind == 'CreditsAdded':
        if state.version == 0 or amount <= 0:
            raise Invalid('Invalid credit event')
        balance = state.balance + amount
    elif kind == 'CreditsSpent':
        if state.version == 0 or amount <= 0 or amount > state.balance:
            raise Invalid('Insufficient credits or invalid debit')
        balance = state.balance - amount
    else:
        raise Invalid('Unknown event type')
    if balance > 2**63-1:
        raise Invalid('Balance exceeds storage range')
    return State(event['sequence'], balance)


def fold(events, state=State()):
    for event in events:
        state = apply(state, event)
    return state


def connection(path):
    db = sqlite3.connect(path, timeout=5, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA synchronous=FULL')
    return db


def initialize(path):
    db = connection(path)
    try:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS events (
          account TEXT NOT NULL, sequence INTEGER NOT NULL, body TEXT NOT NULL,
          PRIMARY KEY(account, sequence));
        CREATE TABLE IF NOT EXISTS commands (
          account TEXT NOT NULL, command_id TEXT NOT NULL, digest TEXT NOT NULL, body TEXT NOT NULL,
          PRIMARY KEY(account,command_id));
        CREATE TABLE IF NOT EXISTS outbox (
          event_id TEXT PRIMARY KEY, body TEXT NOT NULL, published INTEGER NOT NULL DEFAULT 0);
        ''')
    finally:db.close()


def history(path, account):
    db = connection(path)
    try:return [json.loads(r['body']) for r in db.execute(
        'SELECT body FROM events WHERE account=? ORDER BY sequence',(account,))]
    finally:db.close()


def execute(path, account, command_id, expected_version, kind, amount, fail_before_commit=False):
    if not account or not command_id or type(expected_version) is not int or expected_version < 0:
        raise Invalid('Account, command identity, and nonnegative version are required')
    # Retries refer to the same business intent. The old expected version may be stale.
    digest = hashlib.sha256(json.dumps([kind,amount],separators=(',',':')).encode()).hexdigest()
    db = connection(path)
    try:
        db.execute('BEGIN IMMEDIATE')
        receipt = db.execute('SELECT * FROM commands WHERE account=? AND command_id=?',
                             (account,command_id)).fetchone()
        if receipt:
            if receipt['digest'] != digest:
                raise Conflict('Command ID reused for a different intent')
            db.commit()
            return json.loads(receipt['body'])
        events = [json.loads(r['body']) for r in db.execute(
            'SELECT body FROM events WHERE account=? ORDER BY sequence',(account,))]
        state = fold(events)
        if state.version != expected_version:
            raise Conflict('Aggregate changed since it was read')
        event = dict(id=str(uuid.uuid4()),account=account,sequence=state.version+1,
                     schema_version=1,type=kind,amount=amount)
        apply(state,event)  # Enforce the domain transition before appending.
        body = json.dumps(event,separators=(',',':'))
        db.execute('INSERT INTO events VALUES(?,?,?)',(account,event['sequence'],body))
        db.execute('INSERT INTO commands VALUES(?,?,?,?)',(account,command_id,digest,body))
        db.execute('INSERT INTO outbox(event_id,body) VALUES(?,?)',(event['id'],body))
        if fail_before_commit:
            raise RuntimeError('Simulated crash before committing event and outbox')
        db.commit()
        return event
    except BaseException:
        db.rollback();raise
    finally:db.close()


def relay_one(path, publish, fail_after_publish=False):
    """Single-relay demonstration. publish must return only after its acceptance boundary.

    Another concurrent relay could duplicate a publish; stable IDs still matter.
    The fixture does not implement production claims, leases, or retry scheduling.
    """
    db = connection(path)
    try:row = db.execute('SELECT * FROM outbox WHERE published=0 ORDER BY rowid LIMIT 1').fetchone()
    finally:db.close()
    if row is None:return None
    event = json.loads(row['body'])
    publish(event)
    if fail_after_publish:
        raise RuntimeError('Simulated crash after publication, before local marker')
    db = connection(path)
    try:db.execute('UPDATE outbox SET published=1 WHERE event_id=?',(row['event_id'],))
    finally:db.close()
    return event['id']
