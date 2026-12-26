"""Versioned, tenant-scoped text publication. A lexical fixture, not a vector DB."""
from dataclasses import dataclass
import hashlib
import re
import sqlite3


@dataclass(frozen=True)
class Chunk:
    start: int
    end: int
    text: str


def paragraphs(text: str, max_characters: int = 500) -> list[Chunk]:
    """Keep paragraph boundaries and exact character offsets; reject large blocks."""
    if max_characters < 1:
        raise ValueError("max_characters must be positive")
    chunks = []
    start = 0
    boundaries = [(m.start(), m.end()) for m in re.finditer(r"\n[ \t\r]*\n", text)]
    for end, next_start in boundaries + [(len(text), len(text))]:
        block = text[start:end]
        left = len(block) - len(block.lstrip())
        right = len(block.rstrip())
        if left < right:
            content = block[left:right]
            if len(content) > max_characters:
                raise ValueError("oversized paragraph needs an explicit splitting policy")
            chunks.append(Chunk(start + left, start + right, content))
        start = next_start
    if not chunks:
        raise ValueError("empty extraction must be investigated, not published")
    return chunks


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript("""
        CREATE TABLE documents (
            tenant TEXT NOT NULL, id TEXT NOT NULL,
            revision INTEGER NOT NULL, deleted INTEGER NOT NULL,
            source TEXT NOT NULL, text_hash TEXT NOT NULL,
            PRIMARY KEY(tenant,id)
        );
        CREATE TABLE chunks (
            tenant TEXT NOT NULL, document_id TEXT NOT NULL,
            revision INTEGER NOT NULL, ordinal INTEGER NOT NULL,
            start_offset INTEGER NOT NULL, end_offset INTEGER NOT NULL,
            content TEXT NOT NULL,
            PRIMARY KEY(tenant,document_id,ordinal),
            FOREIGN KEY(tenant,document_id) REFERENCES documents(tenant,id)
        );
    """)
    return conn


def publish(conn, tenant, document_id, source, text, expected_revision=0, max_characters=500):
    chunks = paragraphs(text, max_characters)
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT revision FROM documents WHERE tenant=? AND id=?",
                           (tenant, document_id)).fetchone()
        current = row[0] if row else 0
        if current != expected_revision:
            raise ValueError("stale source revision")
        revision = current + 1
        conn.execute("""INSERT INTO documents VALUES(?,?,?,?,?,?)
            ON CONFLICT(tenant,id) DO UPDATE SET revision=excluded.revision,
            deleted=0,source=excluded.source,text_hash=excluded.text_hash""",
                     (tenant, document_id, revision, 0, source, digest))
        conn.execute("DELETE FROM chunks WHERE tenant=? AND document_id=?", (tenant, document_id))
        conn.executemany("INSERT INTO chunks VALUES(?,?,?,?,?,?,?)",
                         [(tenant, document_id, revision, n, c.start, c.end, c.text)
                          for n, c in enumerate(chunks)])
    return revision


def remove(conn, tenant, document_id, expected_revision):
    with conn:
        conn.execute("BEGIN IMMEDIATE")
        changed = conn.execute("""UPDATE documents SET deleted=1,revision=revision+1
            WHERE tenant=? AND id=? AND revision=? AND deleted=0""",
                               (tenant, document_id, expected_revision)).rowcount
        if changed != 1:
            raise ValueError("missing, deleted, or stale document")
        conn.execute("DELETE FROM chunks WHERE tenant=? AND document_id=?", (tenant, document_id))


def search(conn, tenant, literal):
    # instr is a literal substring search: percent and underscore are not wildcards.
    return conn.execute("""SELECT c.document_id,c.revision,c.start_offset,c.end_offset,c.content,d.source
        FROM chunks c JOIN documents d ON c.tenant=d.tenant AND c.document_id=d.id
        WHERE c.tenant=? AND d.deleted=0 AND c.revision=d.revision AND instr(c.content,?)>0
        ORDER BY c.document_id,c.ordinal""", (tenant, literal)).fetchall()


def main():
    conn = connect()
    try:
        publish(conn, "shop-a", "returns", "fixture://policy", "Unopened: 30 days.\n\nOpened: 14 days.")
        print("before update:", search(conn, "shop-a", "Opened"))
        publish(conn, "shop-a", "returns", "fixture://policy", "Unopened: 30 days.\n\nOpened: 7 days.", 1)
        print("after update:", search(conn, "shop-a", "Opened"))
        remove(conn, "shop-a", "returns", 2)
        print("after deletion:", search(conn, "shop-a", "Opened"))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
