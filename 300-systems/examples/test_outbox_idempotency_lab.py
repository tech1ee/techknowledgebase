import unittest

from outbox_idempotency_lab import (
    IdempotencyConflictError,
    IdempotentEmailConsumer,
    PaymentLedgerStore,
    StaleFencingTokenError,
)


class TestOutboxIdempotencyLab(unittest.TestCase):
    def test_retry_replays_without_double_charge_and_ledger_balances(self) -> None:
        store = PaymentLedgerStore()
        first = store.charge("k1", "buyer_1", "merch_1", amount_cents=4900, fee_cents=150)
        retry = store.charge("k1", "buyer_1", "merch_1", amount_cents=4900, fee_cents=150)
        self.assertFalse(first.replayed)
        self.assertTrue(retry.replayed)
        self.assertEqual(first.tx_id, retry.tx_id)
        self.assertTrue(store.verify_double_entry_balance())
        count = store.conn.execute("SELECT COUNT(*) FROM ledger_entries").fetchone()[0]
        self.assertEqual(count, 3)

    def test_zero_fee_charge_omits_fee_row_and_balances(self) -> None:
        store = PaymentLedgerStore()
        receipt = store.charge("k_free", "buyer_1", "merch_1", amount_cents=2000, fee_cents=0)
        self.assertEqual(receipt.fee_cents, 0)
        self.assertTrue(store.verify_double_entry_balance())
        count = store.conn.execute("SELECT COUNT(*) FROM ledger_entries").fetchone()[0]
        self.assertEqual(count, 2)

    def test_idempotency_keys_are_scoped_per_merchant(self) -> None:
        store = PaymentLedgerStore()
        r1 = store.charge("shared_key", "buyer_1", "merch_a", amount_cents=1000, fee_cents=50)
        r2 = store.charge("shared_key", "buyer_2", "merch_b", amount_cents=2000, fee_cents=50)
        r3 = store.charge("c", "buyer_1", "a_b", amount_cents=1000, fee_cents=0)
        r4 = store.charge("b_c", "buyer_2", "a", amount_cents=1000, fee_cents=0)
        self.assertFalse(r1.replayed)
        self.assertFalse(r2.replayed)
        self.assertNotEqual(r1.tx_id, r2.tx_id)
        self.assertNotEqual(r3.tx_id, r4.tx_id)

    def test_reused_key_with_different_amount_raises_conflict(self) -> None:
        store = PaymentLedgerStore()
        store.charge("k2", "buyer_1", "merch_1", amount_cents=4900, fee_cents=150)
        with self.assertRaises(IdempotencyConflictError):
            store.charge("k2", "buyer_1", "merch_1", amount_cents=9900, fee_cents=150)

    def test_outbox_failed_publish_retries_until_acknowledged_and_consumer_dedups(self) -> None:
        store = PaymentLedgerStore()
        store.charge("k3", "buyer_1", "merch_1", amount_cents=2500, fee_cents=100)
        consumer = IdempotentEmailConsumer()
        attempts = {"count": 0}

        def flaky_publisher(event: dict[str, str]) -> None:
            attempts["count"] += 1
            consumer.handle(event)
            if attempts["count"] == 1:
                raise ConnectionError("Broker timeout after publish")

        with self.assertRaises(ConnectionError):
            store.relay_outbox(publisher=flaky_publisher)

        events = store.relay_outbox(publisher=flaky_publisher)
        self.assertEqual(len(events), 1)
        self.assertEqual(store.relay_outbox(publisher=flaky_publisher), [])
        self.assertEqual(attempts["count"], 2)
        self.assertEqual(consumer.sent_count, 1)

    def test_stale_fencing_token_rejected_while_active_holder_may_update(self) -> None:
        store = PaymentLedgerStore()
        receipt = store.charge("k4", "buyer_1", "merch_1", amount_cents=1000, fee_cents=50)
        store.reconcile_status(receipt.tx_id, "SETTLING", fencing_token=42)
        store.reconcile_status(receipt.tx_id, "SETTLED", fencing_token=42)
        with self.assertRaises(StaleFencingTokenError):
            store.reconcile_status(receipt.tx_id, "FAILED", fencing_token=41)


if __name__ == "__main__":
    unittest.main()
