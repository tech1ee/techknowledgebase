"""Durable receipt before acknowledgement; local effects and completion are atomic.

The signing envelope is a deliberately bounded HMAC teaching contract inspired by
Standard Webhooks, not a Stripe/GitHub adapter or full conformance implementation.
The caller supplies Endpoint from trusted configuration, never from request JSON.
"""
from dataclasses import dataclass
import base64
import hashlib
import hmac
import json
import re
import sqlite3


class Rejected(ValueError):
    pass


class Conflict(ValueError):
    pass


@dataclass(frozen=True)
class Endpoint:
    id: str
    tenant: str
    keys: tuple[bytes, ...]


def signature(key: bytes, event_id: str, timestamp: str, raw: bytes) -> str:
    message = event_id.encode() + b"." + timestamp.encode() + b"." + raw
    return "v1," + base64.b64encode(hmac.digest(key, message, "sha256")).decode()


def verify(endpoint, event_id, timestamp, signatures, raw, now):
    if not isinstance(raw, bytes) or len(raw) > 65536:
        raise Rejected("Body must be bytes, at most 64 KiB")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", event_id):
        raise Rejected("Invalid event identifier")
    if not re.fullmatch(r"[0-9]{1,12}", timestamp):
        raise Rejected("Invalid delivery timestamp")
    age = now - int(timestamp)
    if age > 300 or age < -30:
        raise Rejected("Delivery timestamp outside the accepted window")
    if not endpoint.keys or any(len(key) < 32 for key in endpoint.keys):
        raise ValueError("Configure at least one 32-byte signing key")
    tokens = signatures.split()
    if not 1 <= len(tokens) <= 4:
        raise Rejected("Expected one to four signatures")
    received = []
    for token in tokens:
        try:
            version, encoded = token.split(",", 1)
            if version != "v1":
                raise ValueError("Unsupported version")
            value = base64.b64decode(encoded, validate=True)
            if len(value) != 32:
                raise ValueError("Wrong signature length")
            received.append(value)
        except ValueError as error:
            raise Rejected("Malformed signature") from error
    message = event_id.encode() + b"." + timestamp.encode() + b"." + raw
    # Evaluate each configured candidate; no string equality on secret MAC bytes.
    matches = [hmac.compare_digest(hmac.digest(key, message, "sha256"), mac)
               for key in endpoint.keys for mac in received]
    if not any(matches):
        raise Rejected("Invalid signature")
    try:
        event = json.loads(raw)
    except (ValueError, UnicodeDecodeError) as error:
        raise Rejected("Invalid JSON") from error
    if not isinstance(event, dict) or event.get("id") != event_id:
        raise Rejected("Envelope identifier mismatch")
    return event


def connect(path):
    db = sqlite3.connect(path, timeout=5, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA synchronous=FULL")
    return db


def initialize(path):
    db = connect(path)
    try:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS inbox (
          endpoint TEXT NOT NULL, event_id TEXT NOT NULL, tenant TEXT NOT NULL,
          digest TEXT NOT NULL, body BLOB NOT NULL,
          state TEXT NOT NULL DEFAULT 'pending', outcome TEXT,
          PRIMARY KEY(endpoint, event_id)
        );
        CREATE TABLE IF NOT EXISTS orders (
          tenant TEXT NOT NULL, order_id TEXT NOT NULL,
          revision INTEGER NOT NULL, status TEXT NOT NULL,
          PRIMARY KEY(tenant, order_id)
        );
        """)
    finally:
        db.close()


def accept(path, endpoint, event_id, timestamp, signatures, raw, now, fail_before_commit=False):
    verify(endpoint, event_id, timestamp, signatures, raw, now)
    digest = hashlib.sha256(raw).hexdigest()
    db = connect(path)
    try:
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute("SELECT digest,tenant FROM inbox WHERE endpoint=? AND event_id=?",
                              (endpoint.id, event_id)).fetchone()
        if previous:
            if previous["digest"] != digest or previous["tenant"] != endpoint.tenant:
                raise Conflict("Event ID already belongs to different content or scope")
            result = "duplicate"
        else:
            db.execute("INSERT INTO inbox(endpoint,event_id,tenant,digest,body) VALUES(?,?,?,?,?)",
                       (endpoint.id, event_id, endpoint.tenant, digest, raw))
            result = "accepted"
        if fail_before_commit:
            raise RuntimeError("Simulated failure before durable receipt")
        db.commit()
        # An HTTP adapter may acknowledge only after this return.
        return result
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def process_one(path, fail_after_effect=False):
    """Apply full snapshots by monotonic resource revision, not arrival timestamp.

    All effects are SQLite writes in the same transaction. This does not cover
    email, provider calls, or any effect outside the database transaction.
    """
    db = connect(path)
    try:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM inbox WHERE state='pending' ORDER BY rowid LIMIT 1").fetchone()
        if row is None:
            db.commit()
            return None
        event = json.loads(row["body"])
        order_id, revision, status = event.get("order_id"), event.get("revision"), event.get("status")
        valid = (event.get("type") == "order.snapshot" and isinstance(order_id, str)
                 and 0 < len(order_id) <= 128 and type(revision) is int
                 and 0 <= revision <= 2**63-1 and status in ("confirmed", "shipped", "cancelled"))
        state, outcome = "processed", "applied"
        if not valid:
            state, outcome = "failed", "Unsupported or invalid snapshot"
        else:
            prior = db.execute("SELECT revision,status FROM orders WHERE tenant=? AND order_id=?",
                               (row["tenant"], order_id)).fetchone()
            if prior and revision < prior["revision"]:
                outcome = "stale"
            elif prior and revision == prior["revision"]:
                if status == prior["status"]:
                    outcome = "already-current"
                else:
                    state, outcome = "failed", "Conflicting state at the same revision"
            else:
                db.execute("""INSERT INTO orders VALUES(?,?,?,?)
                  ON CONFLICT(tenant,order_id) DO UPDATE SET revision=excluded.revision,status=excluded.status""",
                           (row["tenant"], order_id, revision, status))
        if fail_after_effect:
            raise RuntimeError("Simulated failure between effect and completion")
        db.execute("UPDATE inbox SET state=?,outcome=? WHERE endpoint=? AND event_id=?",
                   (state, outcome, row["endpoint"], row["event_id"]))
        db.commit()
        return outcome
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()
