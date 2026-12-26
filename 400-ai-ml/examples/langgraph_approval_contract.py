"""LangGraph 1.2.18 + langgraph-checkpoint-sqlite 3.1.2.

A simulated approved operation, not a model agent or payment integration.
The parent creates a private temporary directory. Child processes prove that
SQLite checkpoints survive process restart; no network calls are made.
"""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from typing import TypedDict

# Disable inherited tracing for this local fixture before importing the SDK.
os.environ['LANGSMITH_TRACING'] = 'false'
os.environ['LANGCHAIN_TRACING_V2'] = 'false'
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langgraph.checkpoint.sqlite import SqliteSaver


class State(TypedDict, total=False):
    operation: str
    amount_minor: int
    approved: bool
    outcome: str


def ledger(path):
    db = sqlite3.connect(path)
    db.executescript('''
      CREATE TABLE IF NOT EXISTS effects(operation TEXT PRIMARY KEY, amount INTEGER);
      CREATE TABLE IF NOT EXISTS observations(kind TEXT);
    ''')
    return db


def apply_once(path, operation, amount):
    if not isinstance(operation, str) or not operation or type(amount) is not int or not 0 < amount <= 10000:
        raise ValueError('invalid fixture operation')
    db = ledger(path)
    try:
        with db:
            db.execute('BEGIN IMMEDIATE')
            existing = db.execute('SELECT amount FROM effects WHERE operation=?', (operation,)).fetchone()
            if existing:
                if existing[0] != amount:
                    raise ValueError('operation ID reused for different arguments')
                return 'already_applied'
            db.execute('INSERT INTO effects VALUES(?,?)', (operation, amount))
        return 'applied'
    finally:
        db.close()


def graph_for(checkpointer, ledger_path):
    def review(state):
        # Diagnostic counter deliberately illustrates node re-entry. Never place
        # an irreversible business effect before interrupt().
        db = ledger(ledger_path)
        with db:
            db.execute("INSERT INTO observations VALUES('review_entry')")
        db.close()
        decision = interrupt({'operation': state['operation'], 'amount_minor': state['amount_minor']})
        if (not isinstance(decision, dict) or set(decision) != {'operation', 'approved'}
                or decision['operation'] != state['operation'] or type(decision['approved']) is not bool):
            raise ValueError('resume decision must bind to this operation')
        return {'approved': decision['approved']}

    def execute(state):
        return {'outcome': apply_once(ledger_path, state['operation'], state['amount_minor'])}

    builder = StateGraph(State)
    builder.add_node('review', review)
    builder.add_node('execute', execute)
    builder.add_node('reject', lambda state: {'outcome': 'rejected'})
    builder.add_edge(START, 'review')
    builder.add_conditional_edges('review', lambda state: 'execute' if state['approved'] else 'reject')
    builder.add_edge('execute', END)
    builder.add_edge('reject', END)
    return builder.compile(checkpointer=checkpointer)


def child(folder, mode, thread):
    with SqliteSaver.from_conn_string(str(folder / 'checkpoints.sqlite')) as saver:
        graph = graph_for(saver, folder / 'ledger.sqlite')
        config = {'configurable': {'thread_id': thread}, 'recursion_limit': 10}
        if mode == 'begin':
            result = graph.invoke({'operation': thread, 'amount_minor': 700}, config)
            assert result['__interrupt__'][0].value == {'operation': thread, 'amount_minor': 700}
            assert graph.get_state(config).next == ('review',)
        else:
            decision = {'operation': thread, 'approved': mode == 'approve'}
            result = graph.invoke(Command(resume=decision), config)
            assert result['outcome'] == ('applied' if mode == 'approve' else 'rejected')
            assert not graph.get_state(config).next
        print(json.dumps({'mode': mode, 'thread': thread, 'outcome': result.get('outcome', 'paused')}))


def main():
    if len(sys.argv) > 1:
        child(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
        return
    with tempfile.TemporaryDirectory(prefix='tech-approval-contract-') as directory:
        folder = Path(directory)
        for thread, decision in [('accept-1', 'approve'), ('reject-1', 'reject')]:
            for mode in ['begin', decision]:
                subprocess.run([sys.executable, __file__, str(folder), mode, thread], check=True)
        db = ledger(folder / 'ledger.sqlite')
        assert db.execute('SELECT * FROM effects').fetchall() == [('accept-1', 700)]
        assert db.execute('SELECT count(*) FROM observations').fetchone()[0] == 4
        db.close()
        assert apply_once(folder / 'ledger.sqlite', 'accept-1', 700) == 'already_applied'
        try:
            apply_once(folder / 'ledger.sqlite', 'accept-1', 800)
        except ValueError:
            pass
        else:
            raise AssertionError('changed operation must fail')
        print('Restart, node re-entry, rejection, and local idempotency checks passed.')
        print('The resume payload is a trusted fixture, not authentication or a signed approval.')


if __name__ == '__main__':
    main()
