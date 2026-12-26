"""Atomic reservations in integer cost units. Unknown usage remains reserved."""
import sqlite3


def connect(path=":memory:"):
    db = sqlite3.connect(path, isolation_level=None)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS budgets(task TEXT PRIMARY KEY, limit_units INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS calls(
            task TEXT NOT NULL, operation TEXT NOT NULL, reserved INTEGER NOT NULL,
            actual INTEGER, state TEXT NOT NULL CHECK(state IN ('held','unknown','settled')),
            PRIMARY KEY(task,operation)
        );
    """)
    return db


def create_budget(db, task, limit):
    if type(limit) is not int or limit < 0:
        raise ValueError("limit must be a nonnegative integer")
    db.execute("INSERT INTO budgets VALUES(?,?)", (task, limit))


def used(db, task):
    return db.execute("""SELECT COALESCE(SUM(CASE WHEN state='settled' THEN actual ELSE reserved END),0)
        FROM calls WHERE task=?""", (task,)).fetchone()[0]


def reserve(db, task, operation, upper_bound):
    if type(upper_bound) is not int or upper_bound <= 0:
        raise ValueError("reservation must be a positive integer")
    with db:
        db.execute("BEGIN IMMEDIATE")
        budget = db.execute("SELECT limit_units FROM budgets WHERE task=?", (task,)).fetchone()
        if budget is None:
            raise ValueError("unknown task")
        previous = db.execute("SELECT reserved FROM calls WHERE task=? AND operation=?",
                              (task, operation)).fetchone()
        if previous:
            if previous[0] != upper_bound:
                raise ValueError("operation key reused with a different reservation")
            return False  # Existing intent is not permission for another execution.
        if used(db, task) + upper_bound > budget[0]:
            return False
        db.execute("INSERT INTO calls VALUES(?,?,?,NULL,'held')", (task, operation, upper_bound))
        return True


def mark_unknown(db, task, operation):
    changed = db.execute("UPDATE calls SET state='unknown' WHERE task=? AND operation=? AND state='held'",
                         (task, operation)).rowcount
    if changed != 1:
        raise ValueError("no held operation")


def settle(db, task, operation, actual):
    if type(actual) is not int or actual < 0:
        raise ValueError("actual must be a nonnegative integer")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT reserved,actual,state FROM calls WHERE task=? AND operation=?",
                         (task, operation)).fetchone()
        if row is None or actual > row[0]:
            raise ValueError("missing reservation or violated upper bound; reconcile explicitly")
        if row[2] == 'settled':
            if row[1] != actual:
                raise ValueError("conflicting settlement")
            return
        db.execute("UPDATE calls SET actual=?,state='settled' WHERE task=? AND operation=?",
                   (actual, task, operation))


def main():
    db = connect()
    try:
        create_budget(db, 'task', 100)
        print('first admitted:', reserve(db, 'task', 'call-a', 60))
        print('second admitted:', reserve(db, 'task', 'call-b', 60))
        mark_unknown(db, 'task', 'call-a')
        print('held after timeout:', used(db, 'task'))
        settle(db, 'task', 'call-a', 35)
        print('second admitted after reconciliation:', reserve(db, 'task', 'call-b', 60))
        print('spent plus held:', used(db, 'task'))
    finally:
        db.close()


if __name__ == '__main__':
    main()
