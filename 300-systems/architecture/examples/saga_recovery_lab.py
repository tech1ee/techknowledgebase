"""Durable single-runner saga with a separately committed mock participant.

Two SQLite files expose the effect/acknowledgement gap. This is not a payment
adapter, workflow engine, scheduler, or multi-worker ownership protocol.
"""
import re
from contextlib import contextmanager
import sqlite3
from pathlib import Path


class TemporaryFailure(Exception):
    """No definitive rejection is known. Retry/reconcile the same command."""


class LostAcknowledgement(Exception):
    """Injected process crash after participant commit, before journal update."""


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    return db


@contextmanager
def session(path):
    db = connect(path)
    try:
        with db:
            yield db
    finally:
        db.close()


def validate_identity(saga_id, amount):
    if not isinstance(saga_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', saga_id):
        raise ValueError('bounded saga ID required')
    if type(amount) is not int or amount <= 0:
        raise ValueError('positive integer amount in minor currency units required')


class Participant:
    """Mock inventory/payment/fulfillment commands; each command commits locally.

    Receipts and their effects share one transaction. Identity is scoped by saga
    and action. Reusing an identity with changed intent is rejected.
    """
    def __init__(self, path: Path):
        self.path = path
        with session(path) as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS stock(id INTEGER PRIMARY KEY, available INTEGER);
                INSERT OR IGNORE INTO stock VALUES(1, 1);
                CREATE TABLE IF NOT EXISTS orders(
                    id TEXT PRIMARY KEY, amount INTEGER NOT NULL,
                    reserved INTEGER DEFAULT 0, charged INTEGER DEFAULT 0,
                    fulfilled INTEGER DEFAULT 0);
                CREATE TABLE IF NOT EXISTS receipts(
                    saga_id TEXT, action TEXT, amount INTEGER, accepted INTEGER,
                    PRIMARY KEY(saga_id, action));
            ''')

    def apply(self, saga_id: str, action: str, amount: int, *, reject_fulfillment=False) -> bool:
        validate_identity(saga_id, amount)
        if action not in ('reserve', 'charge', 'fulfill', 'refund', 'release'):
            raise ValueError('unknown command')
        db = connect(self.path)
        try:
            db.execute('BEGIN IMMEDIATE')
            receipt = db.execute('SELECT amount, accepted FROM receipts WHERE saga_id=? AND action=?',
                                 (saga_id, action)).fetchone()
            if receipt:
                if receipt['amount'] != amount:
                    raise ValueError('same command identity with changed intent')
                db.commit()
                return bool(receipt['accepted'])
            db.execute('INSERT OR IGNORE INTO orders(id, amount) VALUES(?, ?)', (saga_id, amount))
            order = db.execute('SELECT * FROM orders WHERE id=?', (saga_id,)).fetchone()
            if order['amount'] != amount:
                raise ValueError('order amount changed')
            accepted = True
            if action == 'reserve':
                available = db.execute('SELECT available FROM stock WHERE id=1').fetchone()[0]
                accepted = available > 0
                if accepted:
                    db.execute('UPDATE stock SET available=available-1 WHERE id=1')
                    db.execute('UPDATE orders SET reserved=1 WHERE id=?', (saga_id,))
            elif action == 'charge':
                accepted = bool(order['reserved'])
                if accepted: db.execute('UPDATE orders SET charged=1 WHERE id=?', (saga_id,))
            elif action == 'fulfill':
                accepted = bool(order['reserved'] and order['charged'] and not reject_fulfillment)
                if accepted: db.execute('UPDATE orders SET fulfilled=1 WHERE id=?', (saga_id,))
            elif action == 'refund':
                accepted = not bool(order['fulfilled'])
                if accepted: db.execute('UPDATE orders SET charged=0 WHERE id=?', (saga_id,))
            elif action == 'release':
                accepted = not bool(order['charged'] or order['fulfilled'])
                if accepted and order['reserved']:
                    db.execute('UPDATE stock SET available=available+1 WHERE id=1')
                    db.execute('UPDATE orders SET reserved=0 WHERE id=?', (saga_id,))
            db.execute('INSERT INTO receipts VALUES(?, ?, ?, ?)', (saga_id, action, amount, int(accepted)))
            db.commit()
            return accepted
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def snapshot(self, saga_id):
        with session(self.path) as db:
            order = db.execute('SELECT * FROM orders WHERE id=?', (saga_id,)).fetchone()
            return dict(order) if order else None


class Saga:
    forward = ('reserve', 'charge', 'fulfill')
    reverse = ('release', 'refund')

    def __init__(self, path: Path, participant: Participant, max_attempts=3):
        if type(max_attempts) is not int or max_attempts < 1:
            raise ValueError('positive attempt budget required')
        self.path, self.participant, self.max_attempts = path, participant, max_attempts
        with session(path) as db:
            db.execute('''CREATE TABLE IF NOT EXISTS work(
                id TEXT PRIMARY KEY, amount INTEGER, mode TEXT, position INTEGER,
                status TEXT, attempts INTEGER, last_error TEXT)''')

    def start(self, saga_id: str, amount: int):
        validate_identity(saga_id, amount)
        with session(self.path) as db:
            db.execute("INSERT OR IGNORE INTO work VALUES(?, ?, 'forward', 0, 'running', 0, '')",
                       (saga_id, amount))
            if db.execute('SELECT amount FROM work WHERE id=?', (saga_id,)).fetchone()[0] != amount:
                raise ValueError('same saga ID with changed amount')

    def state(self, saga_id):
        with session(self.path) as db:
            row = db.execute('SELECT * FROM work WHERE id=?', (saga_id,)).fetchone()
            if row is None: raise KeyError(saga_id)
            return dict(row)

    def tick(self, saga_id, *, unavailable=False, reject_fulfillment=False, lose_ack=False):
        state = self.state(saga_id)
        if state['status'] != 'running': return state['status']
        position, mode = state['position'], state['mode']
        action = self.forward[position] if mode == 'forward' else self.reverse[position]
        try:
            if unavailable: raise TemporaryFailure('participant unavailable; outcome not resolved')
            accepted = self.participant.apply(saga_id, action, state['amount'],
                                              reject_fulfillment=reject_fulfillment)
            if lose_ack: raise LostAcknowledgement(action)
        except TemporaryFailure as error:
            attempts = state['attempts'] + 1
            status = 'needs_attention' if attempts >= self.max_attempts else 'running'
            with session(self.path) as db:
                db.execute('UPDATE work SET attempts=?, status=?, last_error=? WHERE id=?',
                           (attempts, status, str(error), saga_id))
            return status
        # A lost acknowledgement deliberately escapes without advancing the journal.
        if mode == 'forward' and accepted:
            position += 1
            status = 'completed' if position == len(self.forward) else 'running'
        elif mode == 'forward':
            mode, position = 'compensating', position - 1
            status = 'cancelled' if position < 0 else 'running'
        elif accepted:
            position -= 1
            status = 'cancelled' if position < 0 else 'running'
        else:
            status = 'needs_attention'
        with session(self.path) as db:
            db.execute('UPDATE work SET mode=?, position=?, status=?, attempts=0, last_error=? WHERE id=?',
                       (mode, position, status, 'compensation rejected' if status == 'needs_attention' else '', saga_id))
        return status

    def resume_after_reconciliation(self, saga_id):
        """Operator explicitly retries the SAME pending command after investigation.

        A definitive rejection receipt stays rejected; this cannot force a
        cancelled business effect or overwrite a provider's decision.
        """
        with session(self.path) as db:
            db.execute("UPDATE work SET status='running', attempts=0 WHERE id=? AND status='needs_attention'",
                       (saga_id,))
