"""A local order contract, not a payment service or authentication framework.

Python 3.10+, standard library. All effects and receipts share one SQLite
transaction. Caller-supplied Scope is assumed to come from trusted authentication.
"""
from dataclasses import dataclass
from contextlib import contextmanager
import base64
import hashlib
import hmac
import json
import re
import sqlite3
import time


class ContractError(Exception):
    def __init__(self, status, code):
        self.status, self.code = status, code
        super().__init__(code)


@dataclass(frozen=True)
class Scope:
    tenant: str
    subject: str


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


class Orders:
    def __init__(self, path, cursor_secret, clock=time.time):
        if len(cursor_secret) < 32:
            raise ValueError("Use at least 32 random bytes for the cursor key")
        self.path, self.secret, self.clock = str(path), cursor_secret, clock
        with self.connect() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, tenant TEXT NOT NULL,
                    sku TEXT NOT NULL, quantity INTEGER NOT NULL,
                    note TEXT NOT NULL, revision INTEGER NOT NULL,
                    created_at INTEGER NOT NULL, status TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS order_page
                    ON orders(tenant, created_at DESC, id DESC);
                CREATE TABLE IF NOT EXISTS receipts (
                    tenant TEXT NOT NULL, subject TEXT NOT NULL,
                    operation TEXT NOT NULL, request_key TEXT NOT NULL,
                    request TEXT NOT NULL, response TEXT NOT NULL,
                    PRIMARY KEY(tenant, subject, operation, request_key));
            ''')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def representation(row):
        return {"id": str(row["id"]), "sku": row["sku"],
                "quantity": row["quantity"], "note": row["note"],
                "revision": row["revision"], "created_at": row["created_at"],
                "status": row["status"]}

    @staticmethod
    def etag(body):
        # This fixed JSON representation has no negotiated variants.
        return '"' + hashlib.sha256(canonical(body).encode()).hexdigest() + '"'

    def create(self, scope, key, payload, *, fail_before_commit=False):
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", key):
            raise ContractError(400, "invalid_idempotency_key")
        if (not isinstance(payload, dict) or set(payload) != {"sku", "quantity"}
                or not isinstance(payload["sku"], str)
                or not re.fullmatch(r"[A-Z0-9-]{1,32}", payload["sku"])
                or type(payload["quantity"]) is not int
                or not 1 <= payload["quantity"] <= 100):
            raise ContractError(422, "invalid_order")
        request = canonical(payload)
        # Local transaction: no network effect occurs between these statements.
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            receipt = db.execute('''SELECT request,response FROM receipts
                WHERE tenant=? AND subject=? AND operation=? AND request_key=?''',
                (scope.tenant, scope.subject, "create-order", key)).fetchone()
            if receipt:
                if receipt["request"] != request:
                    raise ContractError(409, "idempotency_key_reused")
                return json.loads(receipt["response"])
            row_id = db.execute('''INSERT INTO orders
                (tenant,sku,quantity,note,revision,created_at,status)
                VALUES (?,?,?,'',1,?,'draft')''',
                (scope.tenant,payload["sku"],payload["quantity"],int(self.clock()))).lastrowid
            row = db.execute("SELECT * FROM orders WHERE id=?", (row_id,)).fetchone()
            body = self.representation(row)
            result = {"status":201,"headers":{"Location":f"/orders/{row_id}",
                      "ETag":self.etag(body)},"body":body}
            db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?)",
                       (scope.tenant,scope.subject,"create-order",key,request,canonical(result)))
            if fail_before_commit:
                raise RuntimeError("injected crash before commit")
        return result  # A lost response here does not erase the committed receipt.

    def get(self, scope, order_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM orders WHERE tenant=? AND id=?",
                             (scope.tenant,order_id)).fetchone()
        if row is None:
            raise ContractError(404,"not_found")
        return self.representation(row)

    def replace_note(self, scope, order_id, note, expected_etag):
        # One strong ETag only: deliberately not a complete If-Match grammar.
        if expected_etag is None:
            raise ContractError(428,"precondition_required")
        if not isinstance(note,str) or len(note)>200:
            raise ContractError(422,"invalid_note")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT * FROM orders WHERE tenant=? AND id=?",
                           (scope.tenant,order_id)).fetchone()
            if row is None: raise ContractError(404,"not_found")
            if expected_etag != self.etag(self.representation(row)):
                raise ContractError(412,"stale_representation")
            db.execute("UPDATE orders SET note=?, revision=revision+1 WHERE tenant=? AND id=?",
                       (note,scope.tenant,order_id))
            return self.representation(db.execute("SELECT * FROM orders WHERE id=?",(order_id,)).fetchone())

    def encode_cursor(self, value):
        payload=canonical(value).encode()
        return b64(payload)+"."+b64(hmac.digest(self.secret,payload,"sha256"))

    def decode_cursor(self, token):
        try:
            if not isinstance(token,str) or len(token)>2048: raise ValueError()
            a,b=token.split(".")
            if not all(re.fullmatch(r"[A-Za-z0-9_-]+",x) for x in (a,b)): raise ValueError()
            payload=base64.urlsafe_b64decode(a+"="*(-len(a)%4))
            signature=base64.urlsafe_b64decode(b+"="*(-len(b)%4))
            if not hmac.compare_digest(signature,hmac.digest(self.secret,payload,"sha256")):
                raise ValueError()
            value=json.loads(payload)
            if set(value)!={"v","tenant","status","watermark","after","expires"}: raise ValueError()
            if (value["v"]!=1 or type(value["watermark"]) is not int
                    or type(value["expires"]) is not int
                    or not isinstance(value["after"],list) or len(value["after"])!=2
                    or any(type(i) is not int for i in value["after"])): raise ValueError()
            if value["expires"]<=self.clock(): raise ValueError()
            return value
        except (ValueError,TypeError,KeyError,UnicodeError):
            raise ContractError(400,"invalid_cursor") from None

    def page(self, scope, *, limit=2, status="draft", cursor=None):
        if type(limit) is not int or not 1<=limit<=100:
            raise ContractError(400,"invalid_limit")
        if status not in {"draft","submitted"}:
            raise ContractError(400,"invalid_status")
        value=self.decode_cursor(cursor) if cursor is not None else None
        if value and (value["tenant"]!=scope.tenant or value["status"]!=status):
            raise ContractError(400,"cursor_scope_mismatch")
        with self.connect() as db:
            # One read transaction makes the initial watermark and page agree.
            db.execute("BEGIN")
            watermark=value["watermark"] if value else db.execute(
                "SELECT COALESCE(MAX(id),0) FROM orders WHERE tenant=?",(scope.tenant,)).fetchone()[0]
            query="SELECT * FROM orders WHERE tenant=? AND status=? AND id<=?"
            params=[scope.tenant,status,watermark]
            if value:
                query+=" AND (created_at,id)<(?,?)";params+=value["after"]
            query+=" ORDER BY created_at DESC,id DESC LIMIT ?";params.append(limit+1)
            rows=db.execute(query,params).fetchall()
        more=len(rows)>limit;rows=rows[:limit];next_cursor=None
        if more:
            last=rows[-1]
            next_cursor=self.encode_cursor({"v":1,"tenant":scope.tenant,"status":status,
                "watermark":watermark,"after":[last["created_at"],last["id"]],
                "expires":value["expires"] if value else int(self.clock())+300})
        return {"data":[self.representation(r) for r in rows],"next_cursor":next_cursor}


if __name__ == "__main__":
    import secrets,tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as directory:
        store=Orders(Path(directory)/"orders.db",secrets.token_bytes(32))
        scope=Scope("tenant-a","alice")
        a=store.create(scope,"operation-1",{"sku":"BOOK","quantity":1})
        b=store.create(scope,"operation-1",{"quantity":1,"sku":"BOOK"})
        assert a==b
        print("Replay returned the original order:",b["body"]["id"])
        updated=store.replace_note(scope,a["body"]["id"],"Gift",a["headers"]["ETag"])
        try:store.replace_note(scope,a["body"]["id"],"Stale edit",a["headers"]["ETag"])
        except ContractError as e:print("Stale update:",e.status,e.code)
        print("Current note:",updated["note"])
