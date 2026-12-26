"""PostgreSQL learning database only: deterministic two-connection schedules.

Creates and removes its own randomly named schema. Requires an explicit DSN;
never connects to a default database. Tested with PostgreSQL 17.11, psycopg 3.
"""
import argparse
import uuid

import psycopg
from psycopg import sql
from psycopg.errors import SerializationFailure


def run(dsn):
    schema = "isolation_lab_" + uuid.uuid4().hex
    admin = psycopg.connect(dsn, autocommit=True)
    connections = []
    created = False
    try:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        created = True
        admin.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
        admin.execute("CREATE TABLE stock (id int PRIMARY KEY, quantity int NOT NULL CHECK (quantity >= 0))")
        admin.execute("INSERT INTO stock VALUES (1, 100)")
        admin.execute("CREATE TABLE reviewers (name text PRIMARY KEY, active boolean NOT NULL)")
        admin.execute("INSERT INTO reviewers VALUES ('alice', true), ('bob', true)")
        for _ in range(2):
            connection = psycopg.connect(dsn, autocommit=True)
            connection.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
            connection.execute("SET statement_timeout = '3s'")
            connection.execute("SET lock_timeout = '1s'")
            connection.autocommit = False
            connections.append(connection)
        a, b = connections

        for level, expected in [("READ COMMITTED", 90), ("REPEATABLE READ", 100)]:
            admin.execute("UPDATE stock SET quantity=100 WHERE id=1")
            # The isolation-level strings are fixed program constants, not user input.
            a.execute("BEGIN ISOLATION LEVEL " + level)
            first = a.execute("SELECT quantity FROM stock WHERE id=1").fetchone()[0]
            b.execute("UPDATE stock SET quantity=90 WHERE id=1")
            b.commit()
            second = a.execute("SELECT quantity FROM stock WHERE id=1").fetchone()[0]
            a.commit()
            assert (first, second) == (100, expected)
            print(level + " reads:", first, second)

        admin.execute("UPDATE stock SET quantity=100 WHERE id=1")
        a_value = a.execute("SELECT quantity FROM stock WHERE id=1").fetchone()[0]
        a.commit()
        b_value = b.execute("SELECT quantity FROM stock WHERE id=1").fetchone()[0]
        b.commit()
        a.execute("UPDATE stock SET quantity=%s WHERE id=1", (a_value - 10,))
        a.commit()
        b.execute("UPDATE stock SET quantity=%s WHERE id=1", (b_value - 10,))
        b.commit()
        quantity = admin.execute("SELECT quantity FROM stock WHERE id=1").fetchone()[0]
        assert quantity == 90  # Two intended decrements would have produced 80.
        print("stale read-modify-write:", quantity)

        admin.execute("UPDATE stock SET quantity=1 WHERE id=1")
        statement = "UPDATE stock SET quantity=quantity-1 WHERE id=1 AND quantity>=1 RETURNING quantity"
        first = a.execute(statement).fetchone()
        a.commit()
        second = b.execute(statement).fetchone()
        b.commit()
        assert first == (0,) and second is None
        print("conditional reservation:", first, second)

        for level in ["REPEATABLE READ", "SERIALIZABLE"]:
            admin.execute("UPDATE reviewers SET active=true")
            a.execute("BEGIN ISOLATION LEVEL " + level)
            b.execute("BEGIN ISOLATION LEVEL " + level)
            assert a.execute("SELECT count(*) FROM reviewers WHERE active").fetchone()[0] == 2
            assert b.execute("SELECT count(*) FROM reviewers WHERE active").fetchone()[0] == 2
            a.execute("UPDATE reviewers SET active=false WHERE name='alice'")
            a.commit()
            aborted = False
            try:
                b.execute("UPDATE reviewers SET active=false WHERE name='bob'")
                b.commit()
            except SerializationFailure:
                aborted = True
                b.rollback()
            active = admin.execute("SELECT count(*) FROM reviewers WHERE active").fetchone()[0]
            assert (active, aborted) == ((0, False) if level == "REPEATABLE READ" else (1, True))
            print(level + " write skew:", "active=", active, "serialization_failure=", aborted)
    finally:
        for connection in connections:
            connection.rollback()
            connection.close()
        if created:
            admin.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
        admin.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dsn", required=True, help="An explicit DSN for a disposable learning database")
    run(parser.parse_args().dsn)
