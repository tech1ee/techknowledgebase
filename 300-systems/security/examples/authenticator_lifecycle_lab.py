"""Small teaching models; no delivery, password verifier, enrollment or identity proof.

Use private temporary databases: the TOTP key is supplied by the caller, and
recovery-token digests are not a substitute for a trusted recovery policy.
"""
import hashlib
import hmac
import math
import secrets
import sqlite3
import struct


def hotp(key, counter, digits=6, algorithm='sha1'):
    if not isinstance(counter, int) or not 0 <= counter < 2**64:
        raise ValueError('counter')
    if digits not in (6, 8) or algorithm not in ('sha1', 'sha256', 'sha512'):
        raise ValueError('profile')
    digest = hmac.digest(key, struct.pack('>Q', counter), algorithm)
    offset = digest[-1] & 15
    number = int.from_bytes(digest[offset:offset + 4], 'big') & 0x7fffffff
    return str(number % 10**digits).zfill(digits)


def step(now, period=30):
    if not math.isfinite(now) or now < 0 or period <= 0:
        raise ValueError('time')
    return int(now // period)


class Lifecycle:
    def __init__(self, path):
        self.path = path
        with self.connect() as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS otp_used (
                credential TEXT, step INTEGER, PRIMARY KEY(credential, step));
            CREATE TABLE IF NOT EXISTS recovery (
                digest BLOB PRIMARY KEY, account TEXT, purpose TEXT,
                expires REAL, used INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS account_epoch (
                account TEXT PRIMARY KEY, epoch INTEGER DEFAULT 0);
            ''')

    def connect(self):
        return sqlite3.connect(self.path, timeout=5)

    def accept_totp(self, credential, key, code, now, window=1):
        if window not in (0, 1) or not isinstance(code, str) or len(code) != 6 or not code.isascii() or not code.isdigit():
            return False
        current = step(now)
        # Claim all matching steps atomically: a rare code collision across
        # adjacent steps must not let the same accepted code be reused now.
        matches = [t for t in range(max(0, current-window), current+window+1)
                   if hmac.compare_digest(hotp(key, t), code)]
        if not matches:
            return False
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            if any(db.execute('SELECT 1 FROM otp_used WHERE credential=? AND step=?',
                              (credential, t)).fetchone() for t in matches):
                return False
            db.executemany('INSERT INTO otp_used VALUES (?,?)',
                           [(credential, t) for t in matches])
        return True

    def issue_recovery(self, account, purpose, now, ttl=600):
        if not math.isfinite(now) or not math.isfinite(ttl) or now < 0 or ttl <= 0:
            raise ValueError('expiry')
        token = secrets.token_urlsafe(32)
        with self.connect() as db:
            db.execute('INSERT INTO recovery(digest,account,purpose,expires) VALUES (?,?,?,?)',
                       (hashlib.sha256(token.encode()).digest(), account, purpose, now+ttl))
            db.execute('INSERT OR IGNORE INTO account_epoch(account) VALUES (?)', (account,))
        return token

    def consume_recovery(self, token, account, purpose, now):
        if not isinstance(token, str) or not math.isfinite(now) or now < 0:
            return False
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            result = db.execute('''UPDATE recovery SET used=1 WHERE digest=?
                AND account=? AND purpose=? AND expires>? AND used=0''',
                (hashlib.sha256(token.encode()).digest(), account, purpose, now))
            if result.rowcount != 1:
                return False
            # A local containment policy: incrementing this epoch only affects
            # recipients that actually consult the current authoritative epoch.
            db.execute('UPDATE account_epoch SET epoch=epoch+1 WHERE account=?', (account,))
        return True

    def epoch(self, account):
        with self.connect() as db:
            row = db.execute('SELECT epoch FROM account_epoch WHERE account=?', (account,)).fetchone()
            return row[0] if row else 0
