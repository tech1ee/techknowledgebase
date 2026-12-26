import math
import unittest

from rate_limiter_lab import GCRALimiter, TokenBucketLimiter, simulate_boundary_burst


class TestRateLimiterLab(unittest.TestCase):
    def test_fixed_window_allows_double_burst_while_bucket_and_gcra_cap_it(self) -> None:
        summary = simulate_boundary_burst()
        self.assertEqual(summary["fixed_window_admitted_in_1s"], 20)
        self.assertLessEqual(summary["token_bucket_admitted_in_1s"], 11)
        self.assertLessEqual(summary["gcra_admitted_in_1s"], 11)

    def test_token_bucket_weighted_cost_and_refill(self) -> None:
        limiter = TokenBucketLimiter(refill_per_second=2.0, burst_capacity=5.0)
        self.assertTrue(limiter.allow("tenant-a", now=0.0, cost=5.0).allowed)
        denied = limiter.allow("tenant-a", now=0.1, cost=1.0)
        self.assertFalse(denied.allowed)
        self.assertAlmostEqual(denied.retry_after_seconds, 0.4, places=5)
        self.assertTrue(limiter.allow("tenant-a", now=0.5, cost=1.0).allowed)

    def test_token_bucket_out_of_order_timestamp_does_not_double_refill(self) -> None:
        limiter = TokenBucketLimiter(refill_per_second=1.0, burst_capacity=1.0)
        self.assertTrue(limiter.allow("u1", now=10.0).allowed)
        self.assertFalse(limiter.allow("u1", now=5.0).allowed)
        self.assertFalse(limiter.allow("u1", now=10.0).allowed)

    def test_token_bucket_cost_exceeding_capacity_is_permanently_denied(self) -> None:
        limiter = TokenBucketLimiter(refill_per_second=1.0, burst_capacity=5.0)
        denied = limiter.allow("u1", now=0.0, cost=6.0)
        self.assertFalse(denied.allowed)
        self.assertTrue(math.isinf(denied.retry_after_seconds))

    def test_gcra_enforces_smooth_interval_and_retry_after(self) -> None:
        limiter = GCRALimiter(rate_per_second=2.0, burst_capacity=1)
        self.assertTrue(limiter.allow("u1", now=10.0).allowed)
        denied = limiter.allow("u1", now=10.2)
        self.assertFalse(denied.allowed)
        self.assertAlmostEqual(denied.retry_after_seconds, 0.3, places=5)
        self.assertTrue(limiter.allow("u1", now=10.5).allowed)


if __name__ == "__main__":
    unittest.main()
