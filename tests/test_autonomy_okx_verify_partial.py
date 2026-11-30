import unittest
from autonomy_okx_verify import validate_missing,pair_days

class PartialManifestTest(unittest.TestCase):
    def test_explicit_missing_only(self):
        full={"a","b","c","d"}
        stored={"a","b"}
        validate_missing(full,stored,["c","d"])
        for missing in ([],["c"],["c","d","d"],["a","d"],["c","e"]):
            with self.assertRaises(ValueError):
                validate_missing(full,stored,missing)
        with self.assertRaises(ValueError):
            validate_missing(full,stored|{"e"},["c","d"])
        validate_missing(full,full)

    def test_partial_complete_pairs(self):
        items=[dict(id=p+d) for d in ("2026-05-06","2026-05-05")
               for p in ("okx-trades-","okx-candles-")]
        self.assertEqual(pair_days(items,items[:2]),["2026-05-06"])
        with self.assertRaises(ValueError):
            pair_days(items,items[:3])
