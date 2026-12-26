"""SQLite 3.37+, Python 3.10+: orders, constraints, joins, and aggregation.

Everything runs in memory. All prices are fictional integer cents in one
teaching currency. Tenant filters illustrate scope, not application identity.
"""
import sqlite3

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE customers (
    tenant_id TEXT NOT NULL,
    customer_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    PRIMARY KEY (tenant_id, customer_id)
) STRICT;
CREATE TABLE orders (
    tenant_id TEXT NOT NULL,
    order_id INTEGER NOT NULL,
    customer_id INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending', 'paid', 'cancelled')),
    created_at TEXT NOT NULL,
    PRIMARY KEY (tenant_id, order_id),
    FOREIGN KEY (tenant_id, customer_id) REFERENCES customers(tenant_id, customer_id)
) STRICT;
CREATE TABLE order_items (
    tenant_id TEXT NOT NULL,
    order_id INTEGER NOT NULL,
    line_no INTEGER NOT NULL,
    sku TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_cents INTEGER NOT NULL CHECK (unit_price_cents >= 0),
    PRIMARY KEY (tenant_id, order_id, line_no),
    FOREIGN KEY (tenant_id, order_id) REFERENCES orders(tenant_id, order_id)
) STRICT;
CREATE TABLE payments (
    tenant_id TEXT NOT NULL,
    payment_id INTEGER NOT NULL,
    order_id INTEGER NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    PRIMARY KEY (tenant_id, payment_id),
    FOREIGN KEY (tenant_id, order_id) REFERENCES orders(tenant_id, order_id)
) STRICT;
CREATE INDEX orders_customer_idx ON orders(tenant_id, customer_id, created_at);
"""

ORDER_TOTALS = """
SELECT tenant_id, order_id, SUM(quantity * unit_price_cents) AS total_cents
FROM order_items GROUP BY tenant_id, order_id
"""

PAID_CUSTOMER_TOTALS = """
WITH totals AS (
    SELECT tenant_id, order_id, SUM(quantity * unit_price_cents) AS total_cents
    FROM order_items GROUP BY tenant_id, order_id
)
SELECT c.customer_id, c.name, COALESCE(SUM(t.total_cents), 0) AS paid_total_cents
FROM customers c
LEFT JOIN orders o
  ON o.tenant_id=c.tenant_id AND o.customer_id=c.customer_id AND o.status='paid'
LEFT JOIN totals t ON t.tenant_id=o.tenant_id AND t.order_id=o.order_id
WHERE c.tenant_id=?
GROUP BY c.customer_id, c.name
ORDER BY c.customer_id
"""

JOIN_FANOUT = """
SELECT SUM(i.quantity * i.unit_price_cents), SUM(p.amount_cents)
FROM order_items i JOIN payments p
  ON p.tenant_id=i.tenant_id AND p.order_id=i.order_id
WHERE i.tenant_id='shop-a' AND i.order_id=101
"""

INDEPENDENT_TOTALS = """
WITH items AS (
    SELECT tenant_id, order_id, SUM(quantity * unit_price_cents) AS total_cents
    FROM order_items GROUP BY tenant_id, order_id
), paid AS (
    SELECT tenant_id, order_id, SUM(amount_cents) AS paid_cents
    FROM payments GROUP BY tenant_id, order_id
)
SELECT i.total_cents, p.paid_cents
FROM items i JOIN paid p ON p.tenant_id=i.tenant_id AND p.order_id=i.order_id
WHERE i.tenant_id='shop-a' AND i.order_id=101
"""

RUNNING_PAID_TOTAL = """
WITH totals AS (
    SELECT o.order_id, o.created_at, SUM(i.quantity * i.unit_price_cents) AS total_cents
    FROM orders o JOIN order_items i
      ON i.tenant_id=o.tenant_id AND i.order_id=o.order_id
    WHERE o.tenant_id=? AND o.status='paid'
    GROUP BY o.order_id, o.created_at
)
SELECT order_id, total_cents,
       SUM(total_cents) OVER (ORDER BY created_at, order_id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
FROM totals ORDER BY created_at, order_id
"""


def connect():
    if sqlite3.sqlite_version_info < (3, 37, 0):
        raise RuntimeError("This exercise needs SQLite 3.37+ for STRICT tables")
    db = sqlite3.connect(":memory:")
    db.executescript(SCHEMA)
    assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    with db:
        db.executemany("INSERT INTO customers VALUES (?, ?, ?)", [
            ("shop-a", 1, "Alice"), ("shop-a", 2, "Bob"), ("shop-a", 3, "Cara"), ("shop-b", 1, "Eve")])
        db.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", [
            ("shop-a", 101, 1, "paid", "2026-01-01"),
            ("shop-a", 102, 1, "paid", "2026-01-02"),
            ("shop-a", 103, 2, "pending", "2026-01-03"),
            ("shop-b", 201, 1, "paid", "2026-01-01")])
        db.executemany("INSERT INTO order_items VALUES (?, ?, ?, ?, ?, ?)", [
            ("shop-a", 101, 1, "A", 2, 1000), ("shop-a", 101, 2, "B", 1, 500),
            ("shop-a", 102, 1, "C", 1, 700), ("shop-a", 103, 1, "D", 1, 2000),
            ("shop-b", 201, 1, "A", 1, 99900)])
        db.executemany("INSERT INTO payments VALUES (?, ?, ?, ?)", [
            ("shop-a", 1, 101, 1500), ("shop-a", 2, 101, 1000),
            ("shop-a", 3, 102, 700), ("shop-b", 1, 201, 99900)])
    return db


if __name__ == "__main__":
    db = connect()
    try:
        print("paid customer totals:", db.execute(PAID_CUSTOMER_TOTALS, ("shop-a",)).fetchall())
        print("incorrect join totals:", db.execute(JOIN_FANOUT).fetchone())
        print("independent totals:", db.execute(INDEPENDENT_TOTALS).fetchone())
        print("running paid total:", db.execute(RUNNING_PAID_TOTAL, ("shop-a",)).fetchall())
    finally:
        db.close()
