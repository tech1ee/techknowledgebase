import itertools
import unittest
from rate_limit_models import FixedWindow,SlidingLog,WeightedWindow,TokenBucket,StartShaper


class RateTests(unittest.TestCase):
    def test_fixed_boundary_allows_twice_limit(self):
        b=FixedWindow(3,60)
        self.assertTrue(all(b.admit(59.9).allowed for _ in range(3)))
        self.assertFalse(b.admit(59.9).allowed)
        self.assertTrue(all(b.admit(60).allowed for _ in range(3)))

    def test_sliding_keeps_boundary_burst_out(self):
        b=SlidingLog(3,60)
        for _ in range(3):self.assertTrue(b.admit(59.9).allowed)
        self.assertFalse(b.admit(60).allowed)
        self.assertAlmostEqual(b.admit(60).retry_after,59.9)

    def test_exact_left_endpoint_expires(self):
        b=SlidingLog(1,60);self.assertTrue(b.admit(0).allowed)
        self.assertFalse(b.admit(59.999).allowed);self.assertTrue(b.admit(60).allowed)

    def test_identical_timestamps_remain_distinct(self):
        b=SlidingLog(3,60)
        for _ in range(3):self.assertTrue(b.admit(0).allowed)
        self.assertEqual(len(b.accepted),3);self.assertFalse(b.admit(0).allowed)

    def test_rejected_work_does_not_extend_exact_log(self):
        b=SlidingLog(1,60);b.admit(0)
        for t in range(1,60):self.assertFalse(b.admit(t).allowed)
        self.assertEqual(len(b.accepted),1);self.assertTrue(b.admit(60).allowed)

    def test_weighted_estimate_can_under_count_a_burst(self):
        b=WeightedWindow(100,60)
        for _ in range(100):self.assertTrue(b.admit(59)[0])
        self.assertEqual(sum(b.admit(90)[0] for _ in range(51)),50)
        # All original 100 remain in (30,90], plus 50 newly admitted.

    def test_weighted_estimate_can_over_count_expired_burst(self):
        b=WeightedWindow(100,60)
        for _ in range(100):b.admit(1)
        allowed,estimate=b.admit(90)
        self.assertTrue(allowed);self.assertEqual(estimate,50)
        # Actual previous-window contribution is zero at t=90.

    def test_weighted_gap_and_candidate_cost(self):
        b=WeightedWindow(1,60);b.admit(59)
        self.assertFalse(b.admit(90)[0])  # 0.5 existing + 1 candidate > 1.
        self.assertEqual(b.admit(180),(True,0))

    def test_bucket_burst_fraction_and_cost(self):
        b=TokenBucket(2,3)
        self.assertTrue(b.admit(0,2).allowed);self.assertFalse(b.admit(0,2).allowed)
        self.assertAlmostEqual(b.admit(.25,2).retry_after,.25)
        self.assertTrue(b.admit(.5,2).allowed)

    def test_bucket_idle_caps_at_capacity(self):
        b=TokenBucket(2,3);self.assertTrue(b.admit(100,3).allowed)
        self.assertFalse(b.admit(100).allowed)

    def test_impossible_cost_and_invalid_values(self):
        b=TokenBucket(1,2)
        for x in [0,-1,float('inf'),float('nan'),3]:
            with self.assertRaises(ValueError):b.admit(0,x)
        for factory in [lambda:FixedWindow(0,60),lambda:SlidingLog(1,0),lambda:TokenBucket(0,2),lambda:StartShaper(1,0,1)]:
            with self.assertRaises(ValueError):factory()

    def test_backwards_time_is_rejected(self):
        for b in [FixedWindow(1,60),SlidingLog(1,60),WeightedWindow(1,60),TokenBucket(1,2)]:
            b.admit(2)
            with self.assertRaises(ValueError):b.admit(1)

    def test_token_envelope_exhaustive_histories(self):
        # Every five-step arrival history with 0..3 unit requests at each step.
        for counts in itertools.product(range(4),repeat=5):
            b=TokenBucket(1,2);accepted=[]
            for t,n in enumerate(counts):
                accepted.extend(t for _ in range(n) if b.admit(t).allowed)
            for lo in range(5):
                for hi in range(lo,5):
                    self.assertLessEqual(sum(lo<=t<=hi for t in accepted),2+(hi-lo))

    def test_shaper_separates_starts_and_bounds_waiting(self):
        b=StartShaper(2,2,10)
        self.assertEqual([b.reserve(0) for _ in range(4)],[0,.5,1,None])
        self.assertEqual(b.reserve(.5),1.5)

    def test_shaper_rejects_excessive_wait(self):
        b=StartShaper(1,10,.5)
        self.assertEqual(b.reserve(0),0);self.assertIsNone(b.reserve(0))

    def test_independent_budgets_and_static_rights(self):
        local=[TokenBucket(1,5) for _ in range(3)]
        self.assertEqual(sum(b.admit(0).allowed for b in local for _ in range(5)),15)
        rights=[2,2,1]
        self.assertEqual(sum(rights),5)
        self.assertLessEqual(sum(min(100,r) for r in rights),5)


if __name__=='__main__':unittest.main()
