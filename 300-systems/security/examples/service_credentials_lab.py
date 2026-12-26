"""Bounded in-memory credential policies and a custom signed-request fixture.

The HMAC format is educational, not Stripe, SigV4, or RFC9421 wire compatibility.
Replay state is local; a durable receiver needs an atomic receipt/effect boundary.
"""
from dataclasses import dataclass
import hashlib
import hmac
import math
import re
import secrets


@dataclass
class Credential:
    principal: str
    digest: str
    services: frozenset
    actions: frozenset
    expires: float
    active: bool = True


class Keys:
    def __init__(self):self.records={}
    def issue(self,principal,services,actions,expires):
        if not math.isfinite(expires) or expires<=0:raise ValueError('finite positive expiration required')
        kid=secrets.token_hex(8);secret=secrets.token_urlsafe(32)
        self.records[kid]=Credential(principal,hashlib.sha256(secret.encode()).hexdigest(),frozenset(services),frozenset(actions),expires)
        return kid,secret
    def use(self,kid,secret,now,service,action):
        if not math.isfinite(now) or now<0:raise ValueError('invalid clock')
        if not isinstance(secret,str):return None
        row=self.records.get(kid)
        if not row or not row.active or now>=row.expires:return None
        if not hmac.compare_digest(row.digest,hashlib.sha256(secret.encode()).hexdigest()):return None
        if service not in row.services or action not in row.actions:return None
        return row.principal
    def revoke(self,kid):self.records[kid].active=False


@dataclass(frozen=True)
class Request:
    method: str
    target: str
    host: str
    timestamp: int
    nonce: str
    body: bytes


def canonical(req):
    if not re.fullmatch(r'[A-Z]+',req.method) or not req.target.startswith('/') or not req.target.isascii() or any(x in req.target+req.host for x in '\r\n'):
        raise ValueError('invalid request components')
    if not isinstance(req.timestamp,int) or req.timestamp<0 or not re.fullmatch(r'[A-Za-z0-9_-]{8,128}',req.nonce) or not isinstance(req.body,bytes):raise ValueError('invalid timestamp, nonce or body')
    return '\n'.join(['fixture-v1',req.method,req.target,req.host.lower(),str(req.timestamp),req.nonce,hashlib.sha256(req.body).hexdigest()]).encode('ascii')


def sign(req,secret):return hmac.new(secret,canonical(req),hashlib.sha256).hexdigest()


class Verify:
    def __init__(self,secrets_by_id):self.secrets=dict(secrets_by_id);self.used=set()
    def accept(self,kid,req,signature,now,window=60):
        if not math.isfinite(now) or now<0 or not math.isfinite(window) or window<=0:return False
        if kid not in self.secrets or not isinstance(signature,str) or not re.fullmatch(r'[0-9a-f]{64}',signature):return False
        try:expected=sign(req,self.secrets[kid])
        except (ValueError,TypeError,AttributeError,UnicodeEncodeError):return False
        if abs(now-req.timestamp)>window or not hmac.compare_digest(expected,signature):return False
        receipt=(kid,req.nonce)
        if receipt in self.used:return False
        self.used.add(receipt);return True
