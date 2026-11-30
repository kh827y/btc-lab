import unittest
from autonomy_okx_verify import pair_days
class PairTest(unittest.TestCase):
    def test_sorted_pairs(self):
        items=[dict(id=p+d) for d in ("2026-10-31","2026-09-01") for p in ("okx-trades-","okx-candles-")]
        self.assertEqual(pair_days(items,items),["2026-09-01","2026-10-31"])
        with self.assertRaises(ValueError):
            pair_days(items,items[:-1])
        with self.assertRaises(ValueError):
            pair_days(items+[items[0]],items)
