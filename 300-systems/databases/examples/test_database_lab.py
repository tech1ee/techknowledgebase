import sqlite3
import unittest
from database_lab import connect, PAID_CUSTOMER_TOTALS, JOIN_FANOUT, INDEPENDENT_TOTALS, RUNNING_PAID_TOTAL


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.db = connect()
        self.addCleanup(self.db.close)

    def test_customer_totals_include_zero_orders_and_exclude_other_tenant(self):
        self.assertEqual(self.db.execute(PAID_CUSTOMER_TOTALS, ('shop-a',)).fetchall(),
                         [(1, 'Alice', 3200), (2, 'Bob', 0), (3, 'Cara', 0)])

    def test_join_fanout_inflates_both_sums(self):
        self.assertEqual(self.db.execute(JOIN_FANOUT).fetchone(), (5000, 5000))
        self.assertEqual(self.db.execute(INDEPENDENT_TOTALS).fetchone(), (2500, 2500))

    def test_window_preserves_each_order(self):
        self.assertEqual(self.db.execute(RUNNING_PAID_TOTAL, ('shop-a',)).fetchall(),
                         [(101, 2500, 2500), (102, 700, 3200)])

    def test_foreign_key_prevents_orphan_and_cross_tenant_reference(self):
        for row in [('shop-a', 999, 99, 'paid', '2026-01-01'),
                    ('shop-b', 999, 3, 'paid', '2026-01-01')]:
            with self.assertRaises(sqlite3.IntegrityError), self.db:
                self.db.execute('INSERT INTO orders VALUES (?, ?, ?, ?, ?)', row)

    def test_not_null_check_and_strict_type(self):
        for row in [('shop-a', 101, 3, 'bad', 0, 100),
                    ('shop-a', 101, 3, 'bad', 1, -100),
                    ('shop-a', 101, 3, 'bad', None, 100),
                    ('shop-a', 101, 3, 'bad', 'many', 100)]:
            with self.assertRaises(sqlite3.IntegrityError), self.db:
                self.db.execute('INSERT INTO order_items VALUES (?, ?, ?, ?, ?, ?)', row)

    def test_transaction_rolls_back_earlier_successful_statement(self):
        with self.assertRaises(sqlite3.IntegrityError), self.db:
            self.db.execute("INSERT INTO customers VALUES ('shop-a', 4, 'Dana')")
            self.db.execute("INSERT INTO orders VALUES ('shop-a', 104, 4, 'invalid', '2026-01-01')")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM customers WHERE tenant_id='shop-a' AND customer_id=4").fetchone()[0], 0)

    def test_parameter_value_is_data(self):
        self.assertEqual(self.db.execute(PAID_CUSTOMER_TOTALS, ("shop-a' OR 1=1 --",)).fetchall(), [])

    def test_null_and_count_semantics(self):
        row = self.db.execute("SELECT NULL = NULL, NULL IS NULL, COUNT(NULL), COUNT(*)").fetchone()
        self.assertEqual(row, (None, 1, 0, 1))


if __name__ == '__main__':
    unittest.main()
