"""Authenticated-context fixture: conversational retrieval with exact quotations.

No language model. Principal and tenant are trusted server inputs in this lab.
SQLite is in memory; character budgets are not model token budgets.
"""
from dataclasses import asdict
import json
import sqlite3
import uuid
from document_qa_lab import connect as document_store, publish, search, citation_is_current


def connect():
    db = document_store()
    db.executescript('''
      CREATE TABLE sessions(id TEXT PRIMARY KEY, principal TEXT, tenant TEXT, revision INTEGER);
      CREATE TABLE turns(session TEXT, request_id TEXT, question TEXT, standalone TEXT,
        result TEXT, revision INTEGER, PRIMARY KEY(session,request_id),
        FOREIGN KEY(session) REFERENCES sessions(id));
    ''')
    return db


def create_session(db, principal, tenant):
    if not principal or not tenant:
        raise ValueError('trusted identity is required')
    key = str(uuid.uuid4())
    with db:
        db.execute('INSERT INTO sessions VALUES(?,?,?,0)', (key, principal, tenant))
    return key


def rewrite_fixture(question, history):
    """Only two fixed follow-up forms, not a general coreference model."""
    normalized = question.casefold().strip().rstrip('?')
    if normalized in {'what about opened items', 'what about unopened items'}:
        if not history or 'return' not in history[-1].casefold():
            return None
        return ('unopened' if 'unopened' in normalized else 'opened') + ' return window'
    return question


def pack(citations, max_characters):
    if type(max_characters) is not int or max_characters < 1:
        raise ValueError('positive character budget required')
    selected, used = [], 0
    for citation in citations:
        # Charge the full serialized evidence record, not only its text.
        size = len(json.dumps(asdict(citation), ensure_ascii=False))
        if size <= max_characters - used:
            selected.append(citation)
            used += size
    return selected


def rrf(rankings, constant=60):
    if type(constant) is not int or constant < 1:
        raise ValueError('positive rank constant required')
    scores = {}
    for ranking in rankings:
        for rank, item in enumerate(dict.fromkeys(ranking), 1):
            scores[item] = scores.get(item, 0.0) + 1 / (constant + rank)
    return sorted(scores, key=lambda item: (-scores[item], item))


def ask(db, principal, tenant, session, request_id, question, expected_revision,
        *, rewrite=rewrite_fixture, max_characters=2000):
    if not isinstance(question, str) or not question.strip() or len(question) > 1000:
        raise ValueError('question must contain 1 through 1000 characters')
    if not isinstance(request_id, str) or not 1 <= len(request_id) <= 100:
        raise ValueError('request identifier required')
    if type(expected_revision) is not int or expected_revision < 0:
        raise ValueError('nonnegative session revision required')
    row = db.execute('SELECT principal,tenant,revision FROM sessions WHERE id=?', (session,)).fetchone()
    if row is None or row[:2] != (principal, tenant):
        raise PermissionError('session unavailable')
    prior = db.execute('SELECT question,result FROM turns WHERE session=? AND request_id=?',
                       (session, request_id)).fetchone()
    if prior:
        if prior[0] != question:
            raise ValueError('request ID reused for a different question')
        # Historical response snapshot: not a claim that old citations remain current.
        return json.loads(prior[1])
    if row[2] != expected_revision:
        raise ValueError('stale session revision')
    history = [r[0] for r in db.execute(
        'SELECT standalone FROM turns WHERE session=? ORDER BY revision DESC LIMIT 4',
        (session,)).fetchall()][::-1]
    standalone = rewrite(question, tuple(history))
    if standalone is not None and (not isinstance(standalone, str) or not standalone.strip()
                                   or len(standalone) > 1000):
        raise ValueError('invalid query rewrite')
    citations = pack(search(db, tenant, standalone), max_characters) if standalone else []
    result = {'status': 'clarification_required' if standalone is None else
              ('retrieved_quotes' if citations else 'insufficient_evidence'),
              'question': question, 'standalone': standalone,
              'citations': [asdict(c) for c in citations],
              'revision': expected_revision + 1}
    # Search and commit are synchronous on this owned connection. This transaction
    # checks both conversation freshness and citation freshness before publication.
    with db:
        db.execute('BEGIN IMMEDIATE')
        if not all(citation_is_current(db, tenant, c) for c in citations):
            raise ValueError('evidence changed before publication')
        changed = db.execute('UPDATE sessions SET revision=revision+1 WHERE id=? AND revision=?',
                             (session, expected_revision)).rowcount
        if changed != 1:
            raise ValueError('stale session publication')
        db.execute('INSERT INTO turns VALUES(?,?,?,?,?,?)',
                   (session, request_id, question, standalone or '', json.dumps(result), result['revision']))
    return result


def main():
    db = connect()
    try:
        publish(db, 'shop-a', 'policy', b'synthetic-policy-v1',
                ['Unopened return window: 30 days.\n\nOpened return window: 7 days.'], parser='fixture-v1')
        session = create_session(db, 'alice', 'shop-a')
        for n, question in enumerate(['What is the return window?', 'What about opened items?']):
            print(json.dumps(ask(db, 'alice', 'shop-a', session, str(n), question, n), indent=2))
        print('These are retrieved quotations, not generated or semantically verified answers.')
    finally:
        db.close()


if __name__ == '__main__':
    main()
