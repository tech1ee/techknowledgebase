"""SQLite job ownership and a local atomic effect. No remote exactly-once claim."""
from dataclasses import dataclass
import json
import sqlite3


@dataclass(frozen=True)
class Lease:
    job_id: int
    generation: int


def connect(path: str = ":memory:") -> sqlite3.Connection:
    conn = sqlite3.connect(path, isolation_level=None, timeout=2)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY,
            tenant TEXT NOT NULL,
            request_key TEXT NOT NULL,
            payload TEXT NOT NULL,
            state TEXT NOT NULL CHECK(state IN ('queued','running','succeeded','cancelled')),
            generation INTEGER NOT NULL DEFAULT 0,
            lease_until INTEGER,
            UNIQUE(tenant, request_key)
        );
        CREATE TABLE IF NOT EXISTS results (
            job_id INTEGER PRIMARY KEY REFERENCES jobs(id),
            value TEXT NOT NULL
        );
    """)
    return conn


def submit(conn: sqlite3.Connection, tenant: str, key: str, payload: dict) -> int:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT id, payload FROM jobs WHERE tenant=? AND request_key=?",
                           (tenant, key)).fetchone()
        if row:
            if row[1] != encoded:
                raise ValueError("same operation key used for different parameters")
            return row[0]
        cursor = conn.execute("INSERT INTO jobs(tenant,request_key,payload,state) VALUES(?,?,?,'queued')",
                              (tenant, key, encoded))
        return cursor.lastrowid


def claim(conn: sqlite3.Connection, now: int, duration: int = 30) -> Lease | None:
    if duration <= 0:
        raise ValueError("lease duration must be positive")
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("""
            SELECT id,generation FROM jobs
            WHERE state='queued' OR (state='running' AND lease_until<=?)
            ORDER BY id LIMIT 1
        """, (now,)).fetchone()
        if row is None:
            return None
        job_id, generation = row
        generation += 1
        conn.execute("UPDATE jobs SET state='running',generation=?,lease_until=? WHERE id=?",
                     (generation, now + duration, job_id))
        return Lease(job_id, generation)


def complete(conn: sqlite3.Connection, lease: Lease, now: int, value: str) -> bool:
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        cursor = conn.execute("""
            UPDATE jobs SET state='succeeded',lease_until=NULL
            WHERE id=? AND state='running' AND generation=? AND lease_until>?
        """, (lease.job_id, lease.generation, now))
        if cursor.rowcount != 1:
            return False
        conn.execute("INSERT INTO results(job_id,value) VALUES(?,?)", (lease.job_id, value))
        return True


def cancel_queued(conn: sqlite3.Connection, tenant: str, job_id: int) -> bool:
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        return conn.execute("UPDATE jobs SET state='cancelled' WHERE id=? AND tenant=? AND state='queued'",
                            (job_id, tenant)).rowcount == 1


def status(conn: sqlite3.Connection, tenant: str, job_id: int) -> str | None:
    row = conn.execute("SELECT state FROM jobs WHERE id=? AND tenant=?", (job_id, tenant)).fetchone()
    return row[0] if row else None


def main() -> None:
    conn = connect()
    try:
        job = submit(conn, "shop-a", "operation-1", {"question": "return policy"})
        first = claim(conn, now=100, duration=10)
        replacement = claim(conn, now=110, duration=10)
        assert first is not None and replacement is not None
        print("old worker accepted:", complete(conn, first, now=111, value="stale"))
        print("new worker accepted:", complete(conn, replacement, now=111, value="checked result"))
        print("durable status:", status(conn, "shop-a", job))
        print("results:", conn.execute("SELECT value FROM results").fetchall())
    finally:
        conn.close()


if __name__ == "__main__":
    main()
