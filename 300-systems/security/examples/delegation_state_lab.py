"""One-use browser-bound OAuth transaction state and device polling models.

No identity provider. PKCE verifier must remain private for a transaction's life.
"""
import base64
from dataclasses import dataclass
import hashlib
import hmac
import math
import re
import secrets
import sqlite3


def challenge(verifier):
    if not re.fullmatch(r'[A-Za-z0-9._~-]{43,128}',verifier):raise ValueError('invalid verifier syntax')
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode('ascii')).digest()).rstrip(b'=').decode()


def hashed(value):return hashlib.sha256(value.encode()).hexdigest()

def clock(now):
    if not math.isfinite(now) or now<0:raise ValueError('invalid time')
    return now


@dataclass(frozen=True)
class Transaction:
    state: str
    nonce: str
    verifier: str
    issuer: str
    client: str
    redirect: str


class Pending:
    def __init__(self,path):self.path=str(path)
    def init(self):
        with sqlite3.connect(self.path) as db:db.execute('CREATE TABLE pending(state TEXT PRIMARY KEY,browser TEXT,nonce TEXT,verifier TEXT,issuer TEXT,client TEXT,redirect TEXT,expires REAL,used INTEGER DEFAULT 0)')
    def begin(self,browser,issuer,client,redirect,now,lifetime=60):
        clock(now)
        if not math.isfinite(lifetime) or lifetime<=0:raise ValueError('invalid lifetime')
        state=secrets.token_urlsafe(32);nonce=secrets.token_urlsafe(32);verifier=secrets.token_urlsafe(32)
        with sqlite3.connect(self.path) as db:db.execute('INSERT INTO pending VALUES(?,?,?,?,?,?,?,?,0)',(hashed(state),hashed(browser),nonce,verifier,issuer,client,redirect,now+lifetime))
        return Transaction(state,nonce,verifier,issuer,client,redirect)
    def consume(self,state,browser,issuer,redirect,now):
        clock(now);db=sqlite3.connect(self.path,timeout=5)
        try:
            db.execute('BEGIN IMMEDIATE');row=db.execute('SELECT browser,nonce,verifier,issuer,client,redirect,expires,used FROM pending WHERE state=?',(hashed(state),)).fetchone()
            if not row:return None
            bound,nonce,verifier,expected,client,uri,expires,used=row
            if used or now>=expires or not hmac.compare_digest(bound,hashed(browser)) or issuer!=expected or redirect!=uri:return None
            db.execute('UPDATE pending SET used=1 WHERE state=?',(hashed(state),));db.commit()
            return Transaction(state,nonce,verifier,expected,client,uri)
        finally:
            if db.in_transaction:db.rollback()
            db.close()


class DevicePoll:
    """Timing/state only. Caller owns network requests and protocol validation."""
    def __init__(self,now,expires_in,interval=5):
        clock(now)
        if not all(math.isfinite(x) and x>0 for x in [expires_in,interval]):raise ValueError('invalid polling policy')
        self.interval=interval;self.expires=now+expires_in;self.next=now+interval;self.terminal=False
    def request_at(self,now):
        clock(now)
        if self.terminal:return False
        if now>=self.expires:self.terminal=True;return False
        if now<self.next:return False
        return True
    def response(self,status,now):
        if not self.request_at(now):raise ValueError('poll not currently allowed')
        if status in ['success','access_denied','expired_token']:
            self.terminal=True;return
        if status=='slow_down':self.interval+=5
        elif status=='transport_timeout':self.interval*=2
        elif status!='authorization_pending':self.terminal=True;return
        self.next=now+self.interval
