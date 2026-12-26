from __future__ import annotations

import hashlib
import json
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass


class IdempotencyConflictError(ValueError):
    pass


class StaleFencingTokenError(RuntimeError):
    pass


@dataclass(frozen=True)
class PaymentReceipt:
    tx_id: str
    amount_cents: int
    fee_cents: int
    replayed: bool


class PaymentLedgerStore:
    def __init__(self) -> None:
        self.conn = sqlite3.connect(":memory:")
        self.conn.executescript(
            """
            CREATE TABLE idempotency_keys (
                merchant_id TEXT NOT NULL,
                idem_key TEXT NOT NULL,
                request_hash TEXT NOT NULL,
                response_json TEXT NOT NULL,
                PRIMARY KEY (merchant_id, idem_key)
            );
            CREATE TABLE ledger_entries (
                entry_id INTEGER PRIMARY KEY AUTOINCREMENT,
                tx_id TEXT NOT NULL,
                account_id TEXT NOT NULL,
                direction TEXT NOT NULL CHECK (direction IN ('DEBIT', 'CREDIT')),
                amount_cents INTEGER NOT NULL CHECK (amount_cents > 0)
            );
            CREATE TABLE outbox_events (
                event_id TEXT PRIMARY KEY,
                event_type TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                published INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE reconciliation_state (
                tx_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                fencing_token INTEGER NOT NULL
            );
            """
        )

    def charge(
        self,
        idem_key: str,
        buyer_account: str,
        merchant_account: str,
        amount_cents: int,
        fee_cents: int,
    ) -> PaymentReceipt:
        if amount_cents <= 0 or fee_cents < 0 or fee_cents >= amount_cents:
            raise ValueError("Invalid charge or fee amounts")

        payload = {
            "buyer": buyer_account,
            "merchant": merchant_account,
            "amount_cents": amount_cents,
            "fee_cents": fee_cents,
        }
        request_hash = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()

        with self.conn:
            row = self.conn.execute(
                "SELECT request_hash, response_json FROM idempotency_keys WHERE merchant_id = ? AND idem_key = ?",
                (merchant_account, idem_key),
            ).fetchone()
            if row is not None:
                stored_hash, stored_json = row
                if stored_hash != request_hash:
                    raise IdempotencyConflictError("Idempotency-Key reused with different payload")
                cached = json.loads(stored_json)
                return PaymentReceipt(
                    tx_id=cached["tx_id"],
                    amount_cents=cached["amount_cents"],
                    fee_cents=cached["fee_cents"],
                    replayed=True,
                )

            tx_digest = hashlib.sha256(
                json.dumps([merchant_account, idem_key]).encode("utf-8")
            ).hexdigest()[:24]
            tx_id = f"tx_{tx_digest}"
            merchant_net = amount_cents - fee_cents
            entries = [
                (tx_id, buyer_account, "DEBIT", amount_cents),
                (tx_id, merchant_account, "CREDIT", merchant_net),
            ]
            if fee_cents > 0:
                entries.append((tx_id, "platform_fees", "CREDIT", fee_cents))
            self.conn.executemany(
                "INSERT INTO ledger_entries(tx_id, account_id, direction, amount_cents) VALUES (?, ?, ?, ?)",
                entries,
            )
            response_body = {
                "tx_id": tx_id,
                "amount_cents": amount_cents,
                "fee_cents": fee_cents,
            }
            self.conn.execute(
                "INSERT INTO idempotency_keys(merchant_id, idem_key, request_hash, response_json) VALUES (?, ?, ?, ?)",
                (merchant_account, idem_key, request_hash, json.dumps(response_body)),
            )
            self.conn.execute(
                "INSERT INTO outbox_events(event_id, event_type, payload_json) VALUES (?, ?, ?)",
                (f"evt_{tx_id}", "PaymentCaptured", json.dumps(response_body)),
            )
            self.conn.execute(
                "INSERT INTO reconciliation_state(tx_id, status, fencing_token) VALUES (?, ?, ?)",
                (tx_id, "CAPTURED", 1),
            )
        return PaymentReceipt(tx_id=tx_id, amount_cents=amount_cents, fee_cents=fee_cents, replayed=False)

    def verify_double_entry_balance(self) -> bool:
        rows = self.conn.execute(
            """
            SELECT tx_id,
                   SUM(CASE WHEN direction = 'DEBIT' THEN amount_cents ELSE 0 END) AS debits,
                   SUM(CASE WHEN direction = 'CREDIT' THEN amount_cents ELSE 0 END) AS credits
            FROM ledger_entries
            GROUP BY tx_id
            """
        ).fetchall()
        return bool(rows) and all(debits == credits for _, debits, credits in rows)

    def relay_outbox(self, publisher: Callable[[dict[str, str]], None] | None = None) -> list[dict[str, str]]:
        delivered: list[dict[str, str]] = []
        rows = self.conn.execute(
            "SELECT event_id, event_type, payload_json FROM outbox_events WHERE published = 0 ORDER BY rowid"
        ).fetchall()
        for event_id, event_type, payload_json in rows:
            event = {"event_id": event_id, "event_type": event_type, "payload": payload_json}
            if publisher is not None:
                publisher(event)
            with self.conn:
                self.conn.execute("UPDATE outbox_events SET published = 1 WHERE event_id = ?", (event_id,))
            delivered.append(event)
        return delivered

    def reconcile_status(self, tx_id: str, new_status: str, fencing_token: int) -> None:
        with self.conn:
            row = self.conn.execute(
                "SELECT fencing_token FROM reconciliation_state WHERE tx_id = ?",
                (tx_id,),
            ).fetchone()
            if row is None:
                raise KeyError(f"Unknown tx_id: {tx_id}")
            current_token = row[0]
            if fencing_token < current_token:
                raise StaleFencingTokenError(
                    f"Rejected stale fencing token {fencing_token} < current {current_token}"
                )
            self.conn.execute(
                "UPDATE reconciliation_state SET status = ?, fencing_token = ? WHERE tx_id = ?",
                (new_status, fencing_token, tx_id),
            )


class IdempotentEmailConsumer:
    def __init__(self) -> None:
        self.processed_ids: set[str] = set()
        self.sent_count: int = 0

    def handle(self, event: dict[str, str]) -> bool:
        event_id = event["event_id"]
        if event_id in self.processed_ids:
            return False
        self.processed_ids.add(event_id)
        self.sent_count += 1
        return True


if __name__ == "__main__":
    store = PaymentLedgerStore()
    first = store.charge("ord_001", "buyer_7", "merchant_9", amount_cents=4900, fee_cents=150)
    retry = store.charge("ord_001", "buyer_7", "merchant_9", amount_cents=4900, fee_cents=150)
    consumer = IdempotentEmailConsumer()
    relayed = store.relay_outbox(publisher=lambda evt: consumer.handle(evt))
    consumer.handle(relayed[0])
    store.reconcile_status(first.tx_id, "SETTLED", fencing_token=42)
    print(f"First charge replayed={first.replayed}, retry replayed={retry.replayed}")
    print(f"Double-entry balanced={store.verify_double_entry_balance()}, emails_sent={consumer.sent_count}")
