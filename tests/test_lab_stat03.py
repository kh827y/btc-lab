"""STAT-03: seed blocks and the method. Synthetic data only; test seeds are 1-9 999 of block `test`."""
import importlib.util
import unittest

HAVE_LAB = all(importlib.util.find_spec(m) for m in ("numpy", "scipy"))
if HAVE_LAB:
    import numpy as np

    from lab import stat03 as S3


@unittest.skipUnless(HAVE_LAB, "lab dependencies are not installed")
class SeedBlockTest(unittest.TestCase):
    def test_blocks_are_disjoint_and_ordered(self):
        spans = sorted(S3.BLOCKS.values())
        for (_, last), (first, _) in zip(spans, spans[1:]):
            self.assertLess(last, first)
        for first, last in spans:
            self.assertLessEqual(first, last)

    def test_blocks_respect_the_ranges_of_the_batch(self):
        for name, (first, last) in S3.BLOCKS.items():
            if name == "test":
                self.assertTrue(0 <= first and last <= 999_999)
            elif name.startswith("tune"):
                self.assertTrue(1_000_000 <= first and last <= 49_999_999)
            else:
                self.assertTrue(name.startswith("report") and first >= 50_000_000)

    def test_block_of_names_every_declared_seed_and_nothing_else(self):
        self.assertEqual(S3.block_of(5), "test")
        self.assertEqual(S3.block_of(2_000_000), "tune_suite")
        self.assertEqual(S3.block_of(50_000_000), "report_suite")
        self.assertIsNone(S3.block_of(5_000_000))
        self.assertIsNone(S3.block_of(53_000_000))

    def test_streams_are_distinct_and_seeded_in_namespace_124(self):
        self.assertEqual(S3.NAMESPACE, 124)
        self.assertEqual(len(set(S3.STREAMS.values())), len(S3.STREAMS))
        a = S3.rng("randomise", 7).random(4)
        b = np.random.default_rng([124, S3.STREAMS["randomise"], 7]).random(4)
        self.assertTrue(np.array_equal(a, b))
        self.assertFalse(np.array_equal(a, S3.rng("family", 7).random(4)))

    def test_world_seed_is_outside_every_earlier_range(self):
        self.assertEqual(S3.world_seed(0), 124_000_000_000)
        self.assertEqual(S3.world_seed(50_000_000), 124_050_000_000)
        self.assertGreater(S3.world_seed(0), 121_999_999)       # above every STAT-02 seed
        self.assertLess(S3.world_seed(999_999_999), 2 ** 52)    # below the protected seeds of lab.markets
        with self.assertRaises(ValueError):
            S3.world_seed(10 ** 9)


if __name__ == "__main__":
    unittest.main()
