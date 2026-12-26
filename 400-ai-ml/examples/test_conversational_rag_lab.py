import unittest
from conversational_rag_lab import connect, create_session, ask, rrf, pack
from document_qa_lab import publish, search, remove, Citation, citation_is_current


class ChatTests(unittest.TestCase):
    def setUp(self):
        self.db = connect()
        publish(self.db, 'a', 'p', b'a', ['Unopened return window: 30 days.\n\nOpened return window: 7 days.'], parser='v1')
        publish(self.db, 'b', 'secret', b'b', ['Private return window: 90 days.'], parser='v1')
        self.session = create_session(self.db, 'alice', 'a')

    def tearDown(self):
        self.db.close()

    def ask(self, question='return', revision=0, request='r', **kwargs):
        return ask(self.db, 'alice', 'a', self.session, request, question, revision, **kwargs)

    def test_followup_is_rewritten_and_retrieved(self):
        self.ask()
        result = self.ask('What about opened items?', 1, 'r2')
        self.assertEqual(result['standalone'], 'opened return window')
        self.assertEqual(result['citations'][0]['quote'], 'Opened return window: 7 days.')

    def test_missing_antecedent_requires_clarification(self):
        self.assertEqual(self.ask('What about opened items?')['status'], 'clarification_required')

    def test_principal_and_tenant_isolation(self):
        for actor, tenant in [('mallory', 'a'), ('alice', 'b')]:
            with self.assertRaises(PermissionError):
                ask(self.db, actor, tenant, self.session, 'r', 'return', 0)
        self.assertTrue(all(c['document'] == 'p' for c in self.ask()['citations']))

    def test_stale_turn_rejected_before_rewrite(self):
        self.ask()
        with self.assertRaises(ValueError):
            self.ask(request='new', rewrite=lambda *_: self.fail('must not run'))

    def test_duplicate_request_is_snapshot_not_new_turn(self):
        first = self.ask()
        remove(self.db, 'a', 'p', 1)
        self.assertEqual(first, self.ask(rewrite=lambda *_: self.fail('must not run')))
        self.assertFalse(citation_is_current(self.db, 'a', Citation(**first['citations'][0])))
        self.assertEqual(self.ask(revision=1, request='new')['status'], 'insufficient_evidence')

    def test_request_id_cannot_change_question(self):
        self.ask()
        with self.assertRaises(ValueError):
            self.ask('different')

    def test_context_budget_does_not_truncate_quotes(self):
        citations = search(self.db, 'a', 'return')
        self.assertEqual(pack(citations, 1), [])
        self.assertEqual(pack(citations, 2000), citations)
        self.assertEqual(self.ask(max_characters=1)['status'], 'insufficient_evidence')

    def test_history_is_bounded_and_session_local(self):
        seen = []
        for n in range(6):
            self.ask('return', n, str(n), rewrite=lambda q, h: seen.append(h) or q)
        self.assertEqual([len(h) for h in seen], [0, 1, 2, 3, 4, 4])
        other = create_session(self.db, 'alice', 'a')
        self.assertEqual(ask(self.db, 'alice', 'a', other, 'r', 'What about opened items?', 0)['status'], 'clarification_required')

    def test_rewrite_failure_does_not_commit(self):
        for rewrite in [lambda *_: '', lambda *_: 'x' * 1001, lambda *_: 123]:
            with self.assertRaises(ValueError):
                self.ask(rewrite=rewrite)
        self.assertEqual(self.ask()['revision'], 1)

    def test_rrf_uses_ranks_and_deduplicates_each_list(self):
        self.assertEqual(rrf([['a', 'b'], ['b', 'c']])[0], 'b')
        self.assertEqual(rrf([['a', 'a', 'b'], ['b']]), rrf([['a', 'b'], ['b']]))
        self.assertEqual(rrf([['b'], ['a']]), ['a', 'b'])
        with self.assertRaises(ValueError):
            rrf([], 0)


if __name__ == '__main__':
    unittest.main()
