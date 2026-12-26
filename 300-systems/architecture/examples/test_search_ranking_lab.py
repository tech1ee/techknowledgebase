import unittest
from search_ranking_lab import analyze,term_score,rank,page,ndcg
class Ranking(unittest.TestCase):
    def test_declared_analyzer_not_stemmer(self):self.assertEqual(analyze('Running C++ E-104'),['running','c','e','104'])
    def test_rare_term_has_more_weight(self):self.assertGreater(term_score(1,1,10,5,5),term_score(1,9,10,5,5))
    def test_frequency_saturates(self):self.assertLess(term_score(2,1,10,5,5),2*term_score(1,1,10,5,5))
    def test_length_normalization(self):self.assertGreater(term_score(1,1,10,5,10),term_score(1,1,10,20,10))
    def test_zero_b_removes_length_effect(self):self.assertEqual(term_score(1,1,10,5,10,b=0),term_score(1,1,10,20,10,b=0))
    def test_absent_term_zero(self):self.assertEqual(term_score(0,1,10,5,5),0);self.assertEqual(term_score(0,1,10,0,5,b=1),0)
    def test_invalid_counts_and_parameters(self):
        for args in [(-1,1,10,5,5),(1,11,10,5,5),(1,1,0,5,5),(1,1,10,5,float('nan'))]:
            with self.subTest(args=args),self.assertRaises(ValueError):term_score(*args)
    def test_worked_query_order(self):
        docs={'a':'the quick brown fox jumps','b':'quick brown rabbits jump over lazy cats today','c':'the fox is quick and smart'};self.assertEqual([x[0] for x in rank(docs,'quick fox')],['a','c','b'])
    def test_eligibility_before_limit(self):self.assertEqual(rank({'a':'fox','b':'fox fox'},'fox',eligible={'a'})[0][0],'a')
    def test_empty_and_no_match(self):self.assertEqual(rank({},'fox'),[]);self.assertEqual(rank({'a':''},'fox'),[]);self.assertEqual(rank({'a':'fox'},'other'),[])
    def test_deterministic_tie_breaker(self):self.assertEqual([x[0] for x in rank({'z':'fox','a':'fox'},'fox')],['a','z'])
    def test_ndcg_rewards_relevant_first(self):self.assertGreater(ndcg(['a','b'],{'a':3,'b':1},2),ndcg(['b','a'],{'a':3,'b':1},2))
    def test_ndcg_ideal_is_one(self):self.assertEqual(ndcg(['a','b'],{'a':3,'b':1},2),1)
    def test_unjudged_is_zero_in_declared_metric(self):self.assertEqual(ndcg(['unknown'],{'a':3},1),0)
    def test_no_positive_truth_separate(self):
        with self.assertRaises(ValueError):ndcg(['a'],{'a':0},1)
    def test_duplicate_ranked_identity_refused(self):
        with self.assertRaises(ValueError):ndcg(['a','a'],{'a':3},2)
    def test_fixed_snapshot_pages_cover_once(self):
        rows=[('a',2.),('b',2.),('c',1.)];one,cursor=page(rows,2);two,end=page(rows,2,cursor);self.assertEqual(one+two,rows);self.assertIsNone(end)
    def test_wrong_snapshot_cursor_rejected(self):
        with self.assertRaises(ValueError):page([('a',2.)],1,('a',1.))
if __name__=='__main__':unittest.main()
