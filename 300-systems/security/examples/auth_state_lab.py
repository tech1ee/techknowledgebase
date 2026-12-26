"""SQLite teaching contract for session and refresh-family state.

Identity proof occurs upstream; add_user/login are trusted fixture operations.
Explicit times allow deterministic lifecycle tests, not a production time API.
"""
import hashlib
import hmac
import math
import secrets
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass


def digest(token):return hashlib.sha256(token.encode()).hexdigest()

def time_value(now):
    if not math.isfinite(now) or now<0:raise ValueError('nonnegative finite time required')
    return now


@dataclass(frozen=True)
class Principal:
    issuer: str
    subject: str
    tenant: str


@dataclass(frozen=True)
class Renewal:
    status: str
    token: str | None = None


class Store:
    def __init__(self,path):self.path=str(path)
    @contextmanager
    def tx(self):
        db=sqlite3.connect(self.path,timeout=5)
        db.execute('PRAGMA foreign_keys=ON')
        try:
            db.execute('BEGIN IMMEDIATE');yield db;db.commit()
        except BaseException:db.rollback();raise
        finally:db.close()
    def init(self):
        with self.tx() as db:
            for sql in [
                'CREATE TABLE users (issuer TEXT, subject TEXT, tenant TEXT, epoch INTEGER NOT NULL DEFAULT 0, enabled INTEGER NOT NULL DEFAULT 1, PRIMARY KEY(issuer,subject,tenant))',
                'CREATE TABLE sessions (hash TEXT PRIMARY KEY, csrf_hash TEXT NOT NULL, issuer TEXT, subject TEXT, tenant TEXT, epoch INTEGER NOT NULL, created REAL, seen REAL, expires REAL, idle REAL, FOREIGN KEY(issuer,subject,tenant) REFERENCES users(issuer,subject,tenant))',
                'CREATE TABLE families (id TEXT PRIMARY KEY, issuer TEXT, subject TEXT, tenant TEXT, expires REAL, revoked INTEGER NOT NULL DEFAULT 0, FOREIGN KEY(issuer,subject,tenant) REFERENCES users(issuer,subject,tenant))',
                'CREATE TABLE refresh (hash TEXT PRIMARY KEY, family TEXT NOT NULL REFERENCES families(id), used INTEGER NOT NULL DEFAULT 0)']:
                db.execute(sql)
    def add_user(self,p):
        with self.tx() as db:db.execute('INSERT INTO users(issuer,subject,tenant) VALUES(?,?,?)',(p.issuer,p.subject,p.tenant))
    def login(self,p,now,*,absolute=100,idle=20):
        time_value(now)
        if not all(math.isfinite(x) and x>0 for x in [absolute,idle]):raise ValueError('positive finite lifetime required')
        token=secrets.token_urlsafe(32);csrf=secrets.token_urlsafe(32)
        with self.tx() as db:
            row=db.execute('SELECT epoch,enabled FROM users WHERE issuer=? AND subject=? AND tenant=?',(p.issuer,p.subject,p.tenant)).fetchone()
            if not row or not row[1]:raise PermissionError('account unavailable')
            db.execute('INSERT INTO sessions VALUES(?,?,?,?,?,?,?,?,?,?)',(digest(token),digest(csrf),p.issuer,p.subject,p.tenant,row[0],now,now,now+absolute,idle))
        return token,csrf
    def authenticate(self,token,now,*,csrf=None,unsafe=False):
        time_value(now)
        with self.tx() as db:
            row=db.execute('SELECT s.issuer,s.subject,s.tenant,s.epoch,s.seen,s.expires,s.idle,s.csrf_hash,u.epoch,u.enabled FROM sessions s JOIN users u USING(issuer,subject,tenant) WHERE s.hash=?',(digest(token),)).fetchone()
            if not row:return None
            issuer,subject,tenant,epoch,seen,expires,idle,csrf_hash,current,enabled=row
            if now<seen:raise ValueError('clock moved backwards')
            if not enabled or epoch!=current or now>=expires or now-seen>=idle:return None
            if unsafe and (csrf is None or not hmac.compare_digest(digest(csrf),csrf_hash)):return None
            db.execute('UPDATE sessions SET seen=? WHERE hash=?',(now,digest(token)))
            return Principal(issuer,subject,tenant)
    def logout(self,token):
        with self.tx() as db:db.execute('DELETE FROM sessions WHERE hash=?',(digest(token),))
    def revoke_sessions(self,p):
        with self.tx() as db:db.execute('UPDATE users SET epoch=epoch+1 WHERE issuer=? AND subject=? AND tenant=?',(p.issuer,p.subject,p.tenant))
    def disable(self,p):
        with self.tx() as db:db.execute('UPDATE users SET enabled=0 WHERE issuer=? AND subject=? AND tenant=?',(p.issuer,p.subject,p.tenant))
    def new_family(self,p,now,lifetime=100):
        time_value(now)
        if not math.isfinite(lifetime) or lifetime<=0:raise ValueError('positive lifetime required')
        family=secrets.token_hex(16);token=secrets.token_urlsafe(32)
        with self.tx() as db:
            row=db.execute('SELECT enabled FROM users WHERE issuer=? AND subject=? AND tenant=?',(p.issuer,p.subject,p.tenant)).fetchone()
            if not row or not row[0]:raise PermissionError('account unavailable')
            db.execute('INSERT INTO families VALUES(?,?,?,?,?,0)',(family,p.issuer,p.subject,p.tenant,now+lifetime))
            db.execute('INSERT INTO refresh(hash,family) VALUES(?,?)',(digest(token),family))
        return family,token
    def renew(self,token,now):
        time_value(now)
        with self.tx() as db:
            row=db.execute('SELECT r.used,f.id,f.expires,f.revoked,u.enabled FROM refresh r JOIN families f ON f.id=r.family JOIN users u USING(issuer,subject,tenant) WHERE r.hash=?',(digest(token),)).fetchone()
            if not row:return Renewal('unknown')
            used,family,expires,revoked,enabled=row
            if revoked or not enabled or now>=expires:return Renewal('inactive')
            if used:
                db.execute('UPDATE families SET revoked=1 WHERE id=?',(family,))
                # Return normally so the revocation commits; raising in tx would undo it.
                return Renewal('replay')
            new=secrets.token_urlsafe(32)
            db.execute('UPDATE refresh SET used=1 WHERE hash=?',(digest(token),))
            db.execute('INSERT INTO refresh(hash,family) VALUES(?,?)',(digest(new),family))
            return Renewal('ok',new)
