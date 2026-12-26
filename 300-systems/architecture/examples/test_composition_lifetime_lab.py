from dataclasses import FrozenInstanceError
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import tempfile
import unittest
from composition_lifetime_lab import (
    Price, QuoteService, RecordingPrices, SqlitePrices, request_service,
)

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


class FakePrices:
    def __init__(self, minor=500, currency='USD'):
        self.value = Price(minor, currency)

    def get(self, sku):
        if sku != 'book':
            raise LookupError(sku)
        return self.value


class CompositionTests(unittest.TestCase):
    def service(self, **overrides):
        return QuoteService(**({'prices': FakePrices(), 'clock': lambda: NOW} | overrides))

    def test_manual_composition_without_container(self):
        q = self.service().quote('book', 3)
        self.assertEqual((q.total, q.generated_at), (Price(1500, 'USD'), NOW))

    def test_function_strategy_can_be_injected(self):
        self.assertEqual(self.service(discount=lambda n: n * 9 // 10).quote('book', 3).total.minor, 1350)

    def test_decorator_preserves_contract_and_records_reads(self):
        observed = RecordingPrices(FakePrices())
        self.assertEqual(self.service(prices=observed).quote('book', 1).total.minor, 500)
        self.assertEqual(observed.reads, ['book'])

    def test_required_argument_missing_fails_at_construction(self):
        with self.assertRaises(TypeError):
            QuoteService(FakePrices())

    def test_annotations_do_not_validate_runtime_contract(self):
        service = self.service(prices=object())
        with self.assertRaises(AttributeError):
            service.quote('book', 1)

    def test_frozen_binding_does_not_freeze_dependency(self):
        prices = FakePrices()
        service = self.service(prices=prices)
        with self.assertRaises(FrozenInstanceError):
            service.prices = FakePrices(600)
        prices.value = Price(700, 'USD')
        self.assertEqual(service.quote('book', 1).total.minor, 700)

    def test_invalid_quantity_refused(self):
        for quantity in [0, -1, True, 1.5]:
            with self.subTest(quantity=quantity), self.assertRaises(ValueError):
                self.service().quote('book', quantity)

    def test_empty_sku_refused(self):
        with self.assertRaises(ValueError):
            self.service().quote('', 1)

    def test_missing_price_propagates(self):
        with self.assertRaises(LookupError):
            self.service().quote('missing', 1)

    def test_discount_contract_refused(self):
        for result in [-1, 501, True, 1.5]:
            with self.subTest(result=result), self.assertRaises(ValueError):
                self.service(discount=lambda n: result).quote('book', 1)

    def test_naive_clock_refused(self):
        with self.assertRaises(ValueError):
            self.service(clock=lambda: datetime(2026, 1, 1)).quote('book', 1)

    def test_price_value_validation(self):
        for minor, currency in [(-1, 'USD'), (True, 'USD'), (1.5, 'USD'), (1, 'XXX')]:
            with self.subTest(minor=minor, currency=currency), self.assertRaises(ValueError):
                Price(minor, currency)


class LifetimeTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.database = str(Path(self.directory.name) / 'prices.sqlite')
        self.opened = []
        connection = sqlite3.connect(self.database)
        try:
            connection.execute('CREATE TABLE prices(tenant TEXT, sku TEXT, minor INTEGER, currency TEXT, PRIMARY KEY(tenant,sku))')
            connection.executemany('INSERT INTO prices VALUES(?,?,?,?)', [('a','book',500,'USD'),('b','book',900,'EUR')])
            connection.commit()
        finally:
            connection.close()

    def connect(self, path):
        connection = sqlite3.connect(path)
        self.opened.append(connection)
        return connection

    def scope(self, tenant='a', **kwargs):
        return request_service(self.database, tenant, lambda: NOW, connect=self.connect, **kwargs)

    def assert_closed(self, connection):
        with self.assertRaises(sqlite3.ProgrammingError):
            connection.execute('SELECT 1')

    def test_separate_scopes_and_tenant_bound_repositories(self):
        with self.scope('a') as a, self.scope('b') as b:
            self.assertIsNot(a.prices.connection, b.prices.connection)
            self.assertEqual(a.quote('book', 1).total, Price(500, 'USD'))
            self.assertEqual(b.quote('book', 1).total, Price(900, 'EUR'))
            self.assertEqual(a.quote('book', 1).total, Price(500, 'USD'))
        for connection in self.opened:
            self.assert_closed(connection)

    def test_connection_closed_on_normal_exit(self):
        with self.scope() as service:
            self.assertEqual(service.quote('book', 1).total.minor, 500)
        self.assert_closed(self.opened[0])

    def test_connection_closed_on_business_exception(self):
        with self.assertRaises(LookupError):
            with self.scope() as service:
                service.quote('missing', 1)
        self.assert_closed(self.opened[0])

    def test_partial_construction_failure_closes_resource(self):
        with self.assertRaises(ValueError):
            with self.scope(''):
                self.fail('must not yield an invalid repository')
        self.assert_closed(self.opened[0])

    def test_escaped_service_has_captive_closed_dependency(self):
        with self.scope() as escaped:
            pass
        with self.assertRaises(sqlite3.ProgrammingError):
            escaped.quote('book', 1)

    def test_materialized_quote_survives_scope_exit(self):
        with self.scope() as service:
            quote = service.quote('book', 2)
        self.assertEqual(quote.total, Price(1000, 'USD'))

    def test_caller_owned_policy_is_not_closed(self):
        class Policy:
            closed = False
            def __call__(self, n): return n
            def close(self): self.closed = True
        policy = Policy()
        with self.scope(discount=policy) as service:
            service.quote('book', 1)
        self.assertFalse(policy.closed)

    def test_parameter_binding_does_not_turn_sku_into_sql(self):
        with self.scope() as service:
            with self.assertRaises(LookupError):
                service.quote("book' OR 1=1 --", 1)

    def test_singleton_captured_tenant_can_leak_semantics(self):
        # Deliberately wrong composition: reuse tenant-a service for a b request.
        with self.scope('a') as reused:
            b_result = reused.quote('book', 1)
            self.assertEqual(b_result.total, Price(500, 'USD'))
            self.assertNotEqual(b_result.total, Price(900, 'EUR'))

    def test_sqlite_transaction_context_does_not_close_connection(self):
        connection = self.connect(self.database)
        try:
            with connection:
                connection.execute('SELECT 1')
            self.assertEqual(connection.execute('SELECT 2').fetchone(), (2,))
        finally:
            connection.close()
        self.assert_closed(connection)


if __name__ == '__main__':
    unittest.main()
