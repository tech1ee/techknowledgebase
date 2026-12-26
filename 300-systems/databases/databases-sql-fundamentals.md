---
title: "SQL Fundamentals: Rows, Joins, Aggregates, and Window Functions"
created: 2025-12-22
modified: 2026-10-27
sources_checked: 2026-10-27
lang: en
type: concept
status: published
difficulty: 3
tags:
  - topic/databases
  - type/concept
  - level/beginner
prerequisites:
  - "databases-fundamentals-complete.md"
related:
  - "database-design-optimization.md"
  - "databases-transactions-acid.md"
  - "databases-overview.md"
sources:
  - https://www.postgresql.org/docs/current/sql-select.html
  - https://www.postgresql.org/docs/current/tutorial-window.html
  - https://www.postgresql.org/docs/current/functions-comparison.html
  - https://www.postgresql.org/docs/current/using-explain.html
---

# SQL Fundamentals: Rows, Joins, Aggregates, and Window Functions

A SQL query is a statement about the result you want. “Show each customer's paid total, including customers who have never paid” sounds simple, but it contains several decisions: which orders count, which tenant is in scope, how line items become order totals, and whether customers without matching rows remain visible. Correct SQL makes those decisions explicit.

The most useful habit is to name the **grain** of the result: what one output row represents. One row per order differs from one row per customer, and a join can change that grain. Many convincing but wrong reports come from losing track of row multiplication before computing a total.

This chapter uses the in-memory order database from [Databases Fundamentals Complete](databases-fundamentals-complete.md). Its [complete Python lab](examples/database_lab.py) creates customers, orders, line items, and payments for two tenants. Queries below use SQLite-compatible syntax unless a PostgreSQL behavior is explicitly identified.

## Start with a small result you can predict

The fixture contains Alice, Bob, and Cara in `shop-a`. Alice has paid orders 101 and 102, Bob has pending order 103, and Cara has no orders. Another tenant has a customer with the same numeric customer ID as Alice. The tenant ID is therefore part of every relevant key and join.

```sql
SELECT order_id, customer_id, status
FROM orders
WHERE tenant_id = 'shop-a'
ORDER BY order_id;
```

The result is:

| order_id | customer_id | status |
|---|---|---|
| 101 | 1 | paid |
| 102 | 1 | paid |
| 103 | 2 | pending |

`SELECT` chooses output expressions, `FROM` identifies the input relation, and `WHERE` keeps rows for which its predicate is true. `ORDER BY` specifies output ordering. Without it, a query does not promise a stable order merely because results happened to arrive in primary-key order during a test.

Use explicit column names when a client depends on the result shape. `SELECT *` can be convenient during exploration, but schema additions can change what an application receives. It also retrieves columns that may be unnecessary or sensitive.

## Understand duplicates and null before combining data

SQL query results ordinarily have bag semantics: duplicate rows can remain. `SELECT customer_id FROM orders` returns Alice's ID twice because she has two orders. `DISTINCT` removes duplicate output rows, but it does not establish whether the underlying query is correct.

```sql
SELECT DISTINCT customer_id
FROM orders
WHERE tenant_id = 'shop-a'
ORDER BY customer_id;
```

This returns IDs 1 and 2. It answers which customers have at least one order; it does not include Cara. If that distinction matters, choose the starting relation accordingly.

`NULL` represents an absent or unknown value in SQL's expression semantics. It is not zero, an empty string, or a string containing the word “NULL.” Ordinary comparisons involving it produce unknown, so `NULL = NULL` is not true. Use `IS NULL` or `IS NOT NULL` to test for null explicitly. PostgreSQL's [comparison documentation](https://www.postgresql.org/docs/current/functions-comparison.html) explains the corresponding predicates and null-safe comparisons.

```sql
SELECT NULL = NULL AS ordinary_equality,
       NULL IS NULL AS null_test,
       COUNT(NULL) AS nonnull_count,
       COUNT(*) AS row_count;
```

In SQLite, the result is `(NULL, 1, 0, 1)`. `COUNT(expression)` counts non-null expression values; `COUNT(*)` counts rows. This distinction becomes especially important after an outer join, which can preserve a row while supplying nulls for the missing side.

A related trap is `NOT IN` when its candidate set contains null. “Not equal to every candidate” can become unknown rather than true. For absence checks over another table, `NOT EXISTS` often expresses the intended relationship more directly and avoids that particular null trap.

## Join on the complete relationship

An inner join returns combinations of rows satisfying its condition. It does not mean “look up exactly one related row” unless the schema and condition establish that cardinality.

```sql
SELECT o.order_id, c.name, o.status
FROM orders AS o
JOIN customers AS c
  ON c.tenant_id = o.tenant_id
 AND c.customer_id = o.customer_id
WHERE o.tenant_id = 'shop-a'
ORDER BY o.order_id;
```

Joining only on `customer_id` would match both Alice and the other tenant's customer with ID 1. Adding a tenant filter on the order alone would not repair that incomplete join. The relationship itself needs the full composite key.

A left join preserves rows from its left input even when the right side has no match. That lets a report include customers with no paid orders:

```sql
SELECT c.customer_id, c.name, COUNT(o.order_id) AS paid_order_count
FROM customers AS c
LEFT JOIN orders AS o
  ON o.tenant_id = c.tenant_id
 AND o.customer_id = c.customer_id
 AND o.status = 'paid'
WHERE c.tenant_id = 'shop-a'
GROUP BY c.customer_id, c.name
ORDER BY c.customer_id;
```

Alice's count is 2, while Bob's and Cara's are 0. The paid-status condition is part of finding a matching order. Moving `o.status = 'paid'` into `WHERE` removes the null-extended rows and loses customers without a paid match. Neither placement is universally correct; they ask different questions.

`COUNT(*)` would count a preserved customer row even when no order matched. `COUNT(o.order_id)` counts only actual matched order IDs. A small fixture containing zero, one, and several matches is a strong defense against this class of reporting error.

## Aggregate at the intended grain

`GROUP BY` changes the result from individual input rows to groups. Aggregate functions calculate over each group. `WHERE` filters input rows before grouping; `HAVING` filters groups based on aggregate conditions.

```sql
SELECT order_id, SUM(quantity * unit_price_cents) AS total_cents
FROM order_items
WHERE tenant_id = 'shop-a'
GROUP BY order_id
HAVING SUM(quantity * unit_price_cents) >= 1000
ORDER BY order_id;
```

Orders 101 and 103 appear with totals 2500 and 2000 cents. Order 102's total is 700, so it fails the group predicate. This query does not filter to paid orders; the result includes Bob's pending order. A plausible number is not evidence that the business definition was applied.

Most non-count aggregates return null when there are no input values. `COALESCE(value, 0)` can turn an absent aggregate into zero when zero is the intended domain result. Do not use it to conceal a missing price or an unknown exchange rate: those are not necessarily zero-valued facts.

### See how a join doubles a total

Order 101 has two line items and two payments. The following query joins every item with every payment for that order:

```sql
SELECT SUM(i.quantity * i.unit_price_cents) AS item_total,
       SUM(p.amount_cents) AS payment_total
FROM order_items AS i
JOIN payments AS p
  ON p.tenant_id = i.tenant_id AND p.order_id = i.order_id
WHERE i.tenant_id = 'shop-a' AND i.order_id = 101;
```

It returns `(5000, 5000)`, although both correct totals are 2500. The join creates four rows: each of the two items appears with each of the two payments. Summing afterward counts each amount twice.

`SUM(DISTINCT amount)` is not a general solution. Two legitimate payments may have the same amount, and two legitimate line totals may be equal. Removing equal values would discard real contributions. Instead, aggregate each child relation to one row per order before joining:

```sql
WITH item_totals AS (
    SELECT tenant_id, order_id,
           SUM(quantity * unit_price_cents) AS total_cents
    FROM order_items
    GROUP BY tenant_id, order_id
), payment_totals AS (
    SELECT tenant_id, order_id, SUM(amount_cents) AS paid_cents
    FROM payments
    GROUP BY tenant_id, order_id
)
SELECT i.total_cents, p.paid_cents
FROM item_totals AS i
JOIN payment_totals AS p
  ON p.tenant_id = i.tenant_id AND p.order_id = i.order_id
WHERE i.tenant_id = 'shop-a' AND i.order_id = 101;
```

Now the join combines one item-total row with one payment-total row and returns `(2500, 2500)`. The common table expressions, or CTEs, name intermediate results so their grain is visible. A CTE is not automatically a temporary table or a guaranteed optimization barrier; physical treatment depends on the engine, version, and query.

## Use existence when you only need existence

A join can multiply customer rows when the real question is simply whether a matching order exists. `EXISTS` expresses that question without requesting the matching rows as output:

```sql
SELECT c.customer_id, c.name
FROM customers AS c
WHERE c.tenant_id = 'shop-a'
  AND EXISTS (
      SELECT 1
      FROM orders AS o
      WHERE o.tenant_id = c.tenant_id
        AND o.customer_id = c.customer_id
        AND o.status = 'paid'
  )
ORDER BY c.customer_id;
```

Only Alice appears. The subquery is correlated because it refers to the outer customer row. The optimizer may transform the execution plan; SQL's conceptual relationship does not require a literal slow loop for every implementation.

Replace `EXISTS` with `NOT EXISTS` to find customers with no paid order. That returns Bob and Cara. A scalar subquery, a derived table in `FROM`, and an existence subquery serve different purposes, so choose the form that states the intended result most clearly.

## Window functions preserve rows while adding context

An aggregate grouped by customer collapses orders into one customer row. A window function can compute a total or rank while preserving each order row. This is useful for running totals, comparisons with a previous event, and selecting a representative row within a group.

```sql
WITH totals AS (
    SELECT o.order_id, o.created_at,
           SUM(i.quantity * i.unit_price_cents) AS total_cents
    FROM orders AS o
    JOIN order_items AS i
      ON i.tenant_id = o.tenant_id AND i.order_id = o.order_id
    WHERE o.tenant_id = 'shop-a' AND o.status = 'paid'
    GROUP BY o.order_id, o.created_at
)
SELECT order_id, total_cents,
       SUM(total_cents) OVER (
           ORDER BY created_at, order_id
           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS running_total_cents
FROM totals
ORDER BY created_at, order_id;
```

The rows are `(101, 2500, 2500)` and `(102, 700, 3200)`. The window orders the rows for its calculation, and the outer `ORDER BY` orders the displayed result. These are separate responsibilities.

A window's `PARTITION BY` divides rows into independent calculation groups. Add it when a running total should restart for each customer or tenant. Its `ORDER BY` establishes the sequence within each partition, and the frame determines which rows contribute to a frame-sensitive function such as `SUM`.

The explicit `ROWS` frame above makes the intended row-by-row accumulation visible. Default frames can include peers with equal ordering values, so an apparent running total can jump across a group of ties. Add a meaningful tie-breaker when the task requires deterministic row ordering. PostgreSQL's [window-function tutorial](https://www.postgresql.org/docs/current/tutorial-window.html) develops these distinctions.

`ROW_NUMBER`, `RANK`, and `DENSE_RANK` also differ on ties. Row number assigns a position; rank leaves gaps after tied ranks; dense rank does not. A “top three” requirement must specify whether ties can produce more than three rows.

## Paginate with a stable ordering

`LIMIT` without `ORDER BY` chooses an unspecified subset. Ordering only by a non-unique timestamp still leaves ties unspecified. Include a stable key when the interface needs repeatable navigation.

Offset pagination skips a number of rows. Large offsets can require substantial work, and concurrent inserts can shift which rows appear on later pages. Keyset pagination continues after the last seen ordering key:

```sql
SELECT order_id, created_at
FROM orders
WHERE tenant_id = 'shop-a'
  AND (created_at, order_id) > ('2026-01-01', 101)
ORDER BY created_at, order_id
LIMIT 2;
```

This returns orders 102 and 103 in the fixture. The tuple comparison and index support should be verified for the target engine and query. Keyset pagination does not automatically provide a frozen snapshot: updates to ordering values or changing visibility can still affect later pages. Decide whether the product needs a stable historical result or a live view.

## Bind data and constrain writes

The lab uses driver parameters for values:

```python
from database_lab import connect, PAID_CUSTOMER_TOTALS

db = connect()
try:
    rows = db.execute(PAID_CUSTOMER_TOTALS, ("shop-a",)).fetchall()
    print(rows)
finally:
    db.close()
```

Run this snippet from the lab directory or put that directory on Python's import path. The `?` placeholder is SQLite's driver syntax; other drivers use different placeholder conventions. A tuple containing a malicious-looking string remains a value rather than becoming SQL syntax. Identifiers such as table names generally need a separate allowlist or a driver-supported SQL-composition mechanism, not ordinary value placeholders.

`INSERT`, `UPDATE`, and `DELETE` change rows. Check the intended scope before a write, use constraints for invariants, and inspect affected-row counts when they determine success. An `UPDATE` that matches zero rows is not necessarily an exception, and an accidentally missing predicate can affect an entire table.

For a read-modify-write operation, a transaction and appropriate concurrency strategy are essential. Reading a quantity into application memory and later writing a computed value can lose another request's update. [Databases Transactions Acid](databases-transactions-acid.md) compares conditional updates, locks, version checks, and serializable execution.

## Read the execution plan after establishing correctness

A logically correct query can still be too expensive. Look for unnecessary columns, repeated work, large intermediate joins, poor estimates, and filters that cannot use an appropriate access path. Indexes should match actual predicates and ordering requirements, not a general desire to make every column “fast.”

PostgreSQL's [EXPLAIN documentation](https://www.postgresql.org/docs/current/using-explain.html) distinguishes estimated plans from measured execution. `EXPLAIN ANALYZE` runs the query, including writes. Measure on representative data and concurrency; the tiny in-memory lab demonstrates semantics, not production performance.

The conceptual order—form input rows, filter, group, filter groups, calculate output, remove duplicates where requested, order, and limit—is useful for reasoning. It is not a mandatory physical execution sequence. The optimizer may rearrange work while preserving the query's semantics. The [SELECT reference](https://www.postgresql.org/docs/current/sql-select.html) provides the precise behavior for PostgreSQL.

## Practice by predicting the wrong answer

> **Repair the customer report:**
> Write a report with one row per `shop-a` customer and their paid order total. Include Bob and Cara with zero. Predict what happens if you move the paid-status predicate from `ON` to `WHERE`, omit the tenant from the join, or join payments before summing line items. Compare each result with the lab's expected totals.

<details>
<summary>Why is `DISTINCT` sometimes a misleading fix?</summary>

It can hide accidental duplicate output rows without repairing a wrong join or inflated aggregate. It can also remove legitimate equal values. Establish the intended grain and cardinality first.

</details>

<details>
<summary>Why does `COUNT(*)` differ from `COUNT(order_id)` after a left join?</summary>

The preserved left-side row exists even when no order matches. Its right-side order ID is null, so the column count excludes it while the row count includes it.

</details>

<details>
<summary>Why use a window function instead of `GROUP BY` for a running total?</summary>

The window adds a calculation while retaining each order row. Grouping would collapse rows to the selected grouping grain.

</details>

<details>
<summary>Does parameter binding enforce tenant isolation?</summary>

It prevents a value from changing SQL syntax. The application still has to supply an authorized tenant and maintain complete tenant-aware joins and database policies.

</details>

Continue to [Databases Transactions Acid](databases-transactions-acid.md) for concurrent updates and [Database Design Optimization](database-design-optimization.md) for schema and plan design. Use the runnable fixture whenever a query explanation becomes abstract: a handful of deliberately chosen rows can expose a semantic mistake more clearly than a large benchmark.
