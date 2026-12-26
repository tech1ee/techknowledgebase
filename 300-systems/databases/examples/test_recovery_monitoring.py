from pathlib import Path
import tempfile
import unittest
from archive_file import archive
from monitoring_models import CounterSample, rate, cache_hit_fraction, mean_duration


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        self.source, self.dest = self.root/'source', self.root/'segment'
        self.source.write_bytes(b'original WAL fixture')

    def tearDown(self): self.temp.cleanup()

    def test_publish_complete_bytes(self):
        archive(self.source,self.dest)
        self.assertEqual(self.dest.read_bytes(),self.source.read_bytes())
        self.assertEqual(list(self.root.glob('.wal-*')),[])

    def test_identical_retry_succeeds(self):
        archive(self.source,self.dest); archive(self.source,self.dest)
        self.assertEqual(self.dest.read_bytes(),b'original WAL fixture')

    def test_conflicting_retry_refuses_overwrite(self):
        archive(self.source,self.dest);self.source.write_bytes(b'different')
        with self.assertRaises(RuntimeError):archive(self.source,self.dest)
        self.assertEqual(self.dest.read_bytes(),b'original WAL fixture')
        self.assertEqual(list(self.root.glob('.wal-*')),[])

    def test_missing_source_does_not_publish(self):
        self.source.unlink()
        with self.assertRaises(FileNotFoundError):archive(self.source,self.dest)
        self.assertFalse(self.dest.exists())


class MonitoringTests(unittest.TestCase):
    def test_rate_units(self):
        self.assertEqual(rate(CounterSample(100,10,'A'),CounterSample(160,20,'A')),6)

    def test_counter_reset_is_unknown(self):
        self.assertIsNone(rate(CounterSample(100,10,'A'),CounterSample(5,20,'A')))

    def test_changed_epoch_even_with_larger_value_is_unknown(self):
        self.assertIsNone(rate(CounterSample(100,10,'A'),CounterSample(200,20,'B')))

    def test_zero_activity_is_distinct_from_unknown(self):
        self.assertEqual(rate(CounterSample(100,10,'A'),CounterSample(100,20,'A')),0)

    def test_invalid_samples(self):
        for value in [-1,float('inf'),float('nan')]:
            with self.assertRaises(ValueError):CounterSample(value,0,'A')
        with self.assertRaises(ValueError):rate(CounterSample(1,10,'A'),CounterSample(2,10,'A'))

    def test_cache_ratio_and_no_observations(self):
        self.assertEqual(cache_hit_fraction(90,10),.9)
        self.assertIsNone(cache_hit_fraction(0,0))
        with self.assertRaises(ValueError):cache_hit_fraction(-1,2)

    def test_weighted_mean_not_mean_of_means(self):
        self.assertAlmostEqual(mean_duration([(100,100),(100,1)]),200/101)
        self.assertNotEqual(mean_duration([(100,100),(100,1)]),50.5)
        self.assertIsNone(mean_duration([]))
        with self.assertRaises(ValueError):mean_duration([(1,0)])


if __name__ == '__main__':unittest.main()
