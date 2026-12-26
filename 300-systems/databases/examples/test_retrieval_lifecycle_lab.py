from pathlib import Path
from dataclasses import replace
import tempfile,unittest
from retrieval_lifecycle_lab import Corpus,recall_at_k,rrf

class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'corpus.db';self.c=Corpus(self.path);self.c.space('a',2,'encoder-a,chunker-v1,cosine')
    def tearDown(self):self.tmp.cleanup()
    def seed(self,tenant='t',doc='one',vec=(1.,0.)):
        self.c.put(tenant,doc,'original');job=self.c.job(tenant,doc,'a');self.c.publish(job,vec);return job
    def activate(self):self.c.activate('t','a')
    def test_query_returns_current_source_text(self):self.seed();self.activate();self.assertEqual(self.c.query('t','a',[1.,0.],1),[('one','original',1.)])
    def test_revision_change_immediately_hides_old_embedding(self):
        self.seed();self.activate();self.c.put('t','one','new');self.assertEqual(self.c.query('t','a',[1.,0.],1),[])
    def test_late_old_embedding_cannot_publish(self):
        job=self.seed();self.c.put('t','one','new');self.assertFalse(self.c.publish(job,[0.,1.]))
    def test_revocation_hides_already_published_vector(self):
        self.seed();self.activate();self.c.put('t','one','original',allowed=False);self.assertEqual(self.c.query('t','a',[1.,0.],1),[])
    def test_revocation_refuses_pending_job(self):
        self.c.put('t','one','x');job=self.c.job('t','one','a');self.c.put('t','one','x',allowed=False);self.assertFalse(self.c.publish(job,[1.,0.]))
    def test_deleted_source_cannot_be_resurrected_by_old_job(self):
        job=self.seed();self.activate();self.c.put('t','one','',deleted=True);self.assertFalse(self.c.publish(job,[1.,0.]));self.assertEqual(self.c.query('t','a',[1.,0.],1),[])
    def test_job_hash_mismatch_refused(self):
        job=self.seed();self.assertFalse(self.c.publish(replace(job,content_hash='wrong'),[1.,0.]))
    def test_duplicate_unchanged_publish_is_safe(self):job=self.seed();self.assertTrue(self.c.publish(job,[1.,0.]))
    def test_conflicting_job_output_requires_new_generation(self):
        job=self.seed()
        with self.assertRaises(ValueError):self.c.publish(job,[0.,1.])
    def test_missing_document_job_refused(self):
        with self.assertRaises(KeyError):self.c.job('t','missing','a')
    def test_bad_vector_refused(self):
        job=self.seed()
        for v in [[1.],[0.,0.],[float('nan'),1.],[float('inf'),1.],[True,0.]]:
            with self.subTest(v=v),self.assertRaises(ValueError):self.c.publish(job,v)
    def test_same_dimension_different_recipe_not_compatible(self):
        self.seed();self.activate();self.c.space('b',2,'different-encoder')
        with self.assertRaises(ValueError):self.c.query('t','b',[1.,0.],1)
    def test_generation_activation_requires_current_coverage(self):
        self.seed();self.activate();self.c.space('b',2,'different-encoder')
        with self.assertRaises(ValueError):self.c.activate('t','b',expected='a')
    def test_generation_switch_and_old_query_refusal(self):
        self.seed();self.activate();self.c.space('b',2,'different-encoder');self.c.publish(self.c.job('t','one','b'),[0.,1.]);self.c.activate('t','b',expected='a')
        self.assertEqual(self.c.query('t','b',[0.,1.],1)[0][0],'one')
        with self.assertRaises(ValueError):self.c.query('t','a',[1.,0.],1)
    def test_stale_route_compare_and_swap_refused(self):
        self.seed();self.activate()
        with self.assertRaises(ValueError):self.c.activate('t','a',expected=None)
    def test_space_recipe_is_immutable(self):
        with self.assertRaises(ValueError):self.c.space('a',2,'changed')
    def test_restart_preserves_route_and_revision(self):
        self.seed();self.activate();self.assertEqual(Corpus(self.path).query('t','a',[1.,0.],1)[0][0],'one')
    def test_filter_precedes_limit(self):
        self.seed('other','foreign',[1.,0.]);self.seed('t','visible',[.8,.2]);self.activate();self.assertEqual(self.c.query('t','a',[1.,0.],1)[0][0],'visible')
    def test_ties_have_stable_identity_order(self):
        self.seed(doc='z');self.seed(doc='a');self.activate();self.assertEqual([r[0] for r in self.c.query('t','a',[1.,0.],2)],['a','z'])
    def test_invalid_k_refused(self):
        self.seed();self.activate()
        with self.assertRaises(ValueError):self.c.query('t','a',[1.,0.],0)

class Ranking(unittest.TestCase):
    def test_recall_uses_eligible_truth_not_global_truth(self):self.assertEqual(recall_at_k(['visible'],['foreign']),0)
    def test_duplicate_candidates_do_not_inflate_recall(self):self.assertEqual(recall_at_k(['a','b'],['a','a']),.5)
    def test_empty_truth_reported_separately(self):
        with self.assertRaises(ValueError):recall_at_k([],[])
    def test_rrf_deduplicates_union_and_ignores_score_scales(self):self.assertEqual(rrf([['a','b'],['b','c']]),['b','a','c'])
    def test_rrf_rejects_duplicate_in_one_branch(self):
        with self.assertRaises(ValueError):rrf([['a','a']])
    def test_rrf_validates_constant(self):
        with self.assertRaises(ValueError):rrf([['a']],0)
if __name__=='__main__':unittest.main()
