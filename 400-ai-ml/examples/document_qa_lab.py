"""Page-aware lexical retrieval and narrow extractive QA; no model calls.

Uses SQLite FTS5. Tenant is a trusted application input, not authentication.
All state is in memory for this teaching exercise.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import re
import sqlite3
from corpus_lifecycle_lab import paragraphs


def connect():
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""
      CREATE TABLE documents(tenant TEXT, id TEXT, revision INTEGER NOT NULL,
        source_hash TEXT NOT NULL, extraction_hash TEXT NOT NULL, deleted INTEGER NOT NULL,
        PRIMARY KEY(tenant,id));
      CREATE TABLE passages(id INTEGER PRIMARY KEY, tenant TEXT, doc TEXT, revision INTEGER,
        page INTEGER, start INTEGER, end INTEGER, text TEXT,
        FOREIGN KEY(tenant,doc) REFERENCES documents(tenant,id));
      CREATE VIRTUAL TABLE search_index USING fts5(text);
    """)
    return db


def publish(db, tenant, doc, source_bytes, pages, *, parser, expected_revision=0):
    if not tenant or not doc or not parser or not source_bytes or not pages:
        raise ValueError("source identity, parser, bytes, and pages are required")
    chunks = []
    for page, text in enumerate(pages, 1):
        if not isinstance(text, str):
            raise ValueError("pages must contain extracted strings")
        if text.strip():
            for c in paragraphs(text, max_characters=2000):
                chunks.append((page, c.start, c.end, c.text))
    if not chunks:
        raise ValueError("no searchable extraction; investigate OCR or parser failure")
    source_hash = hashlib.sha256(source_bytes).hexdigest()
    extraction_hash = hashlib.sha256(json.dumps(
        {"parser": parser, "pages": pages}, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT revision FROM documents WHERE tenant=? AND id=?", (tenant, doc)).fetchone()
        current = row[0] if row else 0
        if current != expected_revision:
            raise ValueError("stale document publication")
        revision = current + 1
        db.execute("INSERT INTO documents VALUES(?,?,?,?,?,0) ON CONFLICT(tenant,id) DO UPDATE SET "
                   "revision=excluded.revision,source_hash=excluded.source_hash,"
                   "extraction_hash=excluded.extraction_hash,deleted=0",
                   (tenant, doc, revision, source_hash, extraction_hash))
        _delete_passages(db, tenant, doc)
        for page, start, end, text in chunks:
            rowid = db.execute("INSERT INTO passages(tenant,doc,revision,page,start,end,text) VALUES(?,?,?,?,?,?,?)",
                               (tenant, doc, revision, page, start, end, text)).lastrowid
            db.execute("INSERT INTO search_index(rowid,text) VALUES(?,?)", (rowid, text))
    return revision


def _delete_passages(db, tenant, doc):
    db.execute("DELETE FROM search_index WHERE rowid IN (SELECT id FROM passages WHERE tenant=? AND doc=?)",
               (tenant, doc))
    db.execute("DELETE FROM passages WHERE tenant=? AND doc=?", (tenant, doc))


def remove(db, tenant, doc, expected_revision):
    with db:
        db.execute("BEGIN IMMEDIATE")
        changed = db.execute("UPDATE documents SET deleted=1,revision=revision+1 "
                             "WHERE tenant=? AND id=? AND revision=? AND deleted=0",
                             (tenant, doc, expected_revision)).rowcount
        if changed != 1:
            raise ValueError("missing or stale document")
        _delete_passages(db, tenant, doc)


@dataclass(frozen=True)
class Citation:
    passage_id: int
    document: str
    revision: int
    source_hash: str
    page: int
    start: int
    end: int
    quote: str


def search(db, tenant, question, limit=5):
    if type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError("limit must be from 1 through 20")
    words = list(dict.fromkeys(re.findall(r"\w+", question.casefold())))[:12]
    if not words:
        return []
    # Quote literal terms rather than allowing user text to become FTS syntax.
    query = " OR ".join('"' + word + '"' for word in words)
    rows = db.execute("""SELECT p.id,p.doc,p.revision,d.source_hash,p.page,p.start,p.end,p.text
        FROM search_index JOIN passages p ON p.id=search_index.rowid
        JOIN documents d ON d.tenant=p.tenant AND d.id=p.doc
        WHERE search_index MATCH ? AND p.tenant=? AND d.deleted=0 AND d.revision=p.revision
        ORDER BY bm25(search_index),p.id LIMIT ?""", (query, tenant, limit)).fetchall()
    return [Citation(*row) for row in rows]


def citation_is_current(db, tenant, citation):
    row = db.execute("""SELECT p.id,p.doc,p.revision,d.source_hash,p.page,p.start,p.end,p.text
        FROM passages p JOIN documents d ON d.tenant=p.tenant AND d.id=p.doc
        WHERE p.id=? AND p.tenant=? AND d.deleted=0 AND p.revision=d.revision""",
                     (citation.passage_id, tenant)).fetchone()
    return row is not None and Citation(*row) == citation


def answer_return_window(db, tenant, *, opened):
    """Exact fixture grammar only, not natural-language inference.

    Inspect all authorized current passages for the field so a top-k cutoff
    cannot silently discard a conflicting fixture rule.
    """
    if type(opened) is not bool:
        raise ValueError("opened must be a boolean supplied by the application")
    field = "Opened" if opened else "Unopened"
    pattern = re.compile(rf"{field} return window: ([0-9]+) days\.")
    rows = db.execute("""SELECT p.id,p.doc,p.revision,d.source_hash,p.page,p.start,p.end,p.text
        FROM passages p JOIN documents d ON d.tenant=p.tenant AND d.id=p.doc
        WHERE p.tenant=? AND d.deleted=0 AND p.revision=d.revision ORDER BY p.id""", (tenant,)).fetchall()
    matches = [(int(m[1]), Citation(*row)) for row in rows if (m := pattern.fullmatch(row[-1]))]
    values = {value for value, _ in matches}
    if not values:
        return {"status": "insufficient_evidence", "days": None, "citations": []}
    if len(values) != 1:
        return {"status": "conflicting_evidence", "days": None,
                "citations": [asdict(c) for _, c in matches]}
    value = next(iter(values))
    if not 0 <= value <= 365:
        return {"status": "invalid_domain_value", "days": None, "citations": []}
    return {"status": "answered", "days": value, "citations": [asdict(c) for _, c in matches]}


def main():
    db = connect()
    try:
        pages = ["Returns policy\n\nUnopened return window: 30 days.",
                 "Opened return window: 7 days.\n\nInternational damage claims require review."]
        publish(db, "shop-a", "returns", b"synthetic-source-v1", pages, parser="fixture-v1")
        publish(db, "shop-b", "returns", b"private-b", ["Opened return window: 90 days."], parser="fixture-v1")
        print("Retrieved passages:", json.dumps([asdict(c) for c in search(db, "shop-a", "opened returns")], indent=2))
        print("Narrow answer:", json.dumps(answer_return_window(db, "shop-a", opened=True), indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()
