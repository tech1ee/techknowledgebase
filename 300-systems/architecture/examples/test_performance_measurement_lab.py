import unittest
from performance_measurement_lab import *


class PerformanceMeasurementTests(unittest.TestCase):
    def test_nearest_rank_convention(self):
        self.assertEqual(nearest_rank([5, 1, 4, 2, 3], .5), 3)
        self.assertEqual(nearest_rank([5, 1, 4, 2, 3], .99), 5)

    def test_percentile_does_not_mutate_input(self):
        values = [3, 1, 2]
        nearest_rank(values, .5)
        self.assertEqual(values, [3, 1, 2])

    def test_percentile_boundaries_and_generator(self):
        self.assertEqual(nearest_rank((v for v in [0, 10]), 1), 10)
        self.assertEqual(nearest_rank([0], .01), 0)

    def test_empty_or_invalid_quantiles_refused(self):
        for values, q in [([], .5), ([1], 0), ([1], 1.1), ([1], float('nan')), ([1], True)]:
            with self.subTest(values=values, q=q), self.assertRaises(ValueError):
                nearest_rank(values, q)

    def test_invalid_samples_refused(self):
        for value in [-1, float('nan'), float('inf'), True, '1']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                nearest_rank([value], .5)

    def test_average_of_percentiles_is_not_combined_percentile(self):
        a, b = [1] * 99 + [1000], [100] * 100
        average = (nearest_rank(a, .99) + nearest_rank(b, .99)) / 2
        self.assertEqual(average, 50.5)
        self.assertEqual(nearest_rank(a + b, .99), 100)

    def test_small_sample_p99_is_max_under_this_convention(self):
        self.assertEqual(nearest_rank(range(10), .99), 9)

    def test_little_units(self):
        self.assertEqual(little_average(200, .25), 50)
        self.assertEqual(little_average(0, .25), 0)

    def test_little_rejects_invalid_input(self):
        for pair in [(-1, 2), (1, -2), (float('inf'), 1), (1, True)]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                little_average(*pair)

    def test_amdahl_fixed_work(self):
        self.assertAlmostEqual(amdahl(.9, 10), 1 / .19)
        self.assertEqual(amdahl(0, 10), 1)
        self.assertEqual(amdahl(1, 10), 10)

    def test_amdahl_small_target(self):
        self.assertAlmostEqual(amdahl(.1, 10), 1 / .91)
        self.assertLess(amdahl(.1, 10), 1.1)

    def test_amdahl_invalid_inputs(self):
        for pair in [(1.1, 2), (-.1, 2), (.5, 0), (.5, float('inf')), (True, 2)]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                amdahl(*pair)

    def test_mm1_response_includes_service(self):
        self.assertEqual(mm1_response(0, 100), .01)
        self.assertAlmostEqual(mm1_response(80, 100), .05)
        self.assertAlmostEqual(mm1_response(95, 100), .2)
        self.assertAlmostEqual(mm1_response(99, 100), 1)

    def test_mm1_instability_refused(self):
        for pair in [(100, 100), (101, 100), (0, 0), (-1, 100)]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                mm1_response(*pair)

    def test_usl_linear_and_contention_cases(self):
        self.assertEqual(usl(8, 0, 0), 8)
        self.assertEqual(usl(8, 1, 0), 1)
        self.assertEqual(usl(1, .3, .1), 1)

    def test_usl_coherency_can_reduce_capacity(self):
        self.assertLess(usl(32, .02, .01), usl(8, .02, .01))

    def test_usl_invalid_parameters(self):
        for args in [(0, 0, 0), (True, 0, 0), (1, -1, 0), (1, 0, float('nan'))]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                usl(*args)

    def test_independent_fanout_tail(self):
        self.assertAlmostEqual(at_least_one_slow(.01, 100), .6339676587)
        self.assertEqual(at_least_one_slow(.5, 0), 0)
        self.assertEqual(at_least_one_slow(1, 2), 1)

    def test_fanout_invalid_parameters(self):
        for pair in [(1.1, 1), (-1, 1), (.5, -1), (.5, True)]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                at_least_one_slow(*pair)

    def test_budget_inclusive_bytes_and_validation(self):
        self.assertTrue(artifact_budget(1024, 1024))
        self.assertFalse(artifact_budget(1025, 1024))
        for pair in [(-1, 1), (1, -1), (True, 1), (1.5, 2)]:
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                artifact_budget(*pair)


if __name__ == '__main__': unittest.main()
