"""Actual Argon2id verification and migration; no endpoint or FIPS claim."""
import json
from argon2 import PasswordHasher,Type
from argon2.exceptions import VerifyMismatchError
from importlib.metadata import version

checks=[]
def check(name,truth):
    assert truth,name
    checks.append(name);print('PASS',name)

# Explicit OWASP minimum example; benchmark legitimate load before choosing policy.
ph=PasswordHasher(memory_cost=19456,time_cost=2,parallelism=1,type=Type.ID)
password='a long example passphrase for this fixture'
a,b=ph.hash(password),ph.hash(password)
check('Argon2id format records parameters',a.startswith('$argon2id$v=19$m=19456,t=2,p=1$'))
check('random salts yield different encodings',a!=b)
check('full correct password verifies',ph.verify(a,password))
try:ph.verify(a,password+'x');raise AssertionError('wrong accepted')
except VerifyMismatchError:check('wrong password rejected',True)
old=PasswordHasher(memory_cost=8192,time_cost=1,parallelism=1,type=Type.ID).hash(password)
check('old record still verifies before migration',ph.verify(old,password))
check('old work policy detected',ph.check_needs_rehash(old))
new=ph.hash(password)
check('new record meets current fixture policy',not ph.check_needs_rehash(new) and ph.verify(new,password))
check('long Unicode input verified without bcrypt truncation',ph.verify(ph.hash('é'*100),'é'*100))
print(json.dumps({'checks':len(checks),'passed':checks,'argon2-cffi':version('argon2-cffi'),'scope':'Actual local hashing with explicit19MiB/t2/p1. No measured production latency, endpoint admission, password blocklist, Unicode normalization policy or approved-module/FIPS certification.'},indent=2))
