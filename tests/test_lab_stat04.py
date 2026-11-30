"""STAT-04: property tests of the admission layer (P1-P7). P8 is in test_lab_stat04_enforce.py.

Every input is fabricated by `lab.stat04_fixtures`; nothing is simulated or measured. Random cases
draw from numpy.random.default_rng([125, stream, seed]) with seeds below 1 000 000.

    python -m unittest tests.test_lab_stat04        # also runs the other test_lab_stat04_* modules
"""
import copy
import importlib.util
import json
import unittest

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import stat04 as A
    from lab import stat04_fixtures as F

NEEDS = "lab statistics need: pip install -r requirements-lab.txt"


def load_tests(loader, tests, pattern):
    """`python -m unittest tests.test_lab_stat04` runs every STAT-04 test module; discovery
    (which passes a pattern) loads each module once on its own."""
    if pattern is None:
        import pkgutil
        import tests as package
        for info in sorted(pkgutil.iter_modules(package.__path__), key=lambda i: i.name):
            if info.name.startswith("test_lab_stat04_"):
                tests.addTests(loader.loadTestsFromName(f"tests.{info.name}"))
    return tests


def valid_doc():
    return F.measurement([F.single(), F.single(rule="r2", cls="price_path", tau=None,
                                               dropped={"flat path": 12, "gap": 3})],
                         [F.family(), F.family(world="w_garch", tier_mix=None)])


def edit(path, value):
    """A mutation: set doc[path...] = value (a callable receives the old value)."""
    def apply(doc):
        node = doc
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = value(node[path[-1]]) if callable(value) else value
    return apply


def drop(path):
    def apply(doc):
        node = doc
        for key in path[:-1]:
            node = node[key]
        del node[path[-1]]
    return apply


S0, F0 = ("single", 0), ("family", 0)
# Every entry breaks exactly one rule of DESIGN.md section 2: (mutation, fragment of the one error expected).
MUTATIONS = {
    "schema": (edit(("schema",), "btc-lab/measurement/2"), "schema is not"),
    "missing top key": (drop(("family",)), "missing key 'family'"),
    "unknown top key": (edit(("note",), "hello"), "unknown key 'note'"),
    "empty method": (edit(("method",), ""), "method is not"),
    "padded method": (edit(("method",), " m "), "method is not"),
    "short code hash": (edit(("code_sha256",), "abc"), "code_sha256 is not"),
    "upper-case code hash": (edit(("code_sha256",), "A" * 64), "code_sha256 is not"),
    "abbreviated commit": (edit(("protocol_commit",), "abc1234"), "protocol_commit is not"),
    "boolean namespace": (edit(("namespace",), True), "namespace is not"),
    "negative namespace": (edit(("namespace",), -1), "namespace is not"),
    "seed block reversed": (edit(("seed_block",), [10, 5]), "seed_block is not"),
    "seed block of three": (edit(("seed_block",), [1, 2, 3]), "seed_block is not"),
    "nominal 0.10": (edit(("nominal",), 0.1), "nominal is not"),
    "nominal as string": (edit(("nominal",), "0.05"), "nominal is not"),
    "single not a list": (edit(("single",), {}), "single is not a list"),
    "record not an object": (edit(S0, [1, 2]), "single[0]: is not an object"),
    "record missing key": (drop(S0 + ("sum_t2",)), "missing key 'sum_t2'"),
    "record unknown key": (edit(S0 + ("note",), 1), "unknown key 'note'"),
    "unknown assigned class": (edit(S0 + ("class_assigned",), "mixed"), "class_assigned"),
    "unknown true class": (edit(S0 + ("class_true",), "mixed"), "class_true"),
    "true_null as integer": (edit(S0 + ("true_null",), 1), "true_null is not a boolean"),
    "empty world": (edit(S0 + ("world",), ""), "world is not"),
    "horizon zero": (edit(S0 + ("horizon",), 0), "horizon is not"),
    "bars as float": (edit(S0 + ("bars",), 1000.0), "bars is not"),
    "bars as boolean": (edit(S0 + ("bars",), True), "bars is not"),
    "tau zero": (edit(S0 + ("tau",), 0.0), "tau is not"),
    "tau negative": (edit(S0 + ("tau",), -3.0), "tau is not"),
    "tau as string": (edit(S0 + ("tau",), "32"), "tau is not"),
    "eligible as float": (edit(S0 + ("eligible",), 3000.0), "eligible is not"),
    "counts do not add up": (edit(S0 + ("seen",), lambda v: v + 1), "seen is not eligible plus"),
    "dropped not counted": (edit(S0 + ("dropped",), {"gap": 5}), "seen is not eligible plus"),
    "negative drop": (edit(("single", 1, "dropped"), {"flat path": 20, "gap": -5}), "dropped['gap'] is not an integer"),
    "empty drop reason": (edit(("single", 1, "dropped"), {"": 15}), "dropped has an invalid key"),
    "more rejections than simulations": (edit(S0 + ("upper",), 3001), "upper exceeds eligible"),
    "negative rejections": (edit(S0 + ("lower",), -1), "lower is not"),
    "sum_t beyond sum_t2": (edit(S0 + ("sum_t",), 1e6), "sum_t squared exceeds"),
    "negative sum_t2": (edit(S0 + ("sum_t2",), -1.0), "sum_t2 is not"),
    "sum_t as string": (edit(S0 + ("sum_t",), "0"), "sum_t is not"),
    "duplicated single record": (lambda d: d["single"].append(copy.deepcopy(d["single"][0])), "repeats the key"),
    "family unknown key": (edit(F0 + ("sides",), [0]), "unknown key 'sides'"),
    "family size zero": (edit(F0 + ("size",), 0), "size is not"),
    "family eligible above seen": (edit(F0 + ("eligible",), lambda v: v + 1), "eligible exceeds seen"),
    "false at 5% above false at 10%": (edit(F0 + ("any_false_05",), lambda v: v + 1000), "any_false_05 <= any_false_10 <= eligible"),
    "false above eligible": (edit(F0 + ("any_false_10",), 10 ** 6), "any_false_05 <= any_false_10 <= eligible"),
    "true member in a null family": (edit(F0 + ("any_true_10",), 3), "true-null family"),
    "admitted beyond size": (edit(F0 + ("admitted_members",), 10 ** 9), "admitted_members exceeds"),
    "class mix off size": (edit(F0 + ("class_mix",), {"exogenous": 47}), "class_mix does not sum"),
    "class mix unknown class": (edit(F0 + ("class_mix",), {"exogenous": 40, "mixed": 8}), "class_mix has an invalid key"),
    "tier mix beyond size": (edit(F0 + ("tier_mix",), {"40": 49}), "tier_mix sums to more"),
    "tier label zero": (edit(F0 + ("tier_mix",), {"0": 48}), "tier_mix has an invalid key"),
    "tier label text": (edit(F0 + ("tier_mix",), {"fast": 48}), "tier_mix has an invalid key"),
    "tier count as float": (edit(F0 + ("tier_mix",), {"40": 48.0}), "tier_mix['40'] is not an integer"),
    "duplicated family record": (lambda d: d["family"].append(copy.deepcopy(d["family"][1])), "repeats the key"),
}


@unittest.skipUnless(HAVE, NEEDS)
class ValidatorTest(unittest.TestCase):
    """P1, input side: a file is used only if every rule of DESIGN.md section 2 holds."""

    def test_a_conforming_file_is_accepted_unchanged(self):
        doc = valid_doc()
        got, errors = A.parse_measurement(F.dump(doc))
        self.assertEqual(errors, [])
        self.assertEqual(got, doc)
        self.assertEqual(A.CLASSES, ("exogenous", "responsive", "price_path"))

    def test_every_single_rule_violation_is_refused(self):
        for name, (mutate, fragment) in MUTATIONS.items():
            with self.subTest(name):
                doc = valid_doc()
                mutate(doc)
                got, errors = A.parse_measurement(json.dumps(doc).encode())
                self.assertIsNone(got)
                self.assertEqual(len(errors), 1, errors)      # the mutation breaks one rule, and that one is named
                self.assertIn(fragment, errors[0])

    def test_non_finite_numbers_and_repeated_keys_are_refused_before_validation(self):
        text = F.dump(valid_doc()).decode()
        self.assertIn('"sum_t": 0.0', text)
        cases = {"NaN": text.replace('"sum_t": 0.0', '"sum_t": NaN', 1),
                 "Infinity": text.replace('"sum_t": 0.0', '"sum_t": Infinity', 1),
                 "overflow": text.replace('"sum_t": 0.0', '"sum_t": 1e999', 1),
                 "repeated key": text.replace('"nominal": 0.05,', '"nominal": 0.05, "nominal": 0.05,', 1),
                 "repeated record key": text.replace('"bars": 1000,', '"bars": 900, "bars": 1000,', 1),
                 "not json": text[:-3], "empty": "", "a list": "[]", "a number": "1"}
        for name, bad in cases.items():
            with self.subTest(name):
                self.assertNotEqual(bad, text)
                got, errors = A.parse_measurement(bad.encode())
                self.assertIsNone(got)
                self.assertTrue(errors)
        self.assertIsNone(A.parse_measurement(b"\xff\xfe{}")[0])                 # not UTF-8
        self.assertIsNone(A.parse_measurement(b"\xef\xbb\xbf" + text.encode())[0])   # byte-order mark
        self.assertIsNone(A.parse_measurement(b"[" * 100000)[0])                 # absurd nesting

    def test_random_damage_never_yields_a_file_that_breaks_an_identity(self):
        """Property: whatever bytes arrive, the parser does not raise, and a document it accepts
        satisfies every identity the builder relies on."""
        raw = F.dump(valid_doc())
        accepted = 0
        for seed in range(400):
            g = F.rng("validator", seed)
            data = bytearray(raw)
            for _ in range(int(g.integers(1, 4))):
                kind, at = int(g.integers(0, 3)), int(g.integers(0, len(data)))
                if kind == 0:
                    data[at] = int(g.integers(0, 256))
                elif kind == 1:
                    del data[at:at + int(g.integers(1, 40))]
                else:
                    data[at:at] = bytes(g.integers(32, 127, int(g.integers(1, 6))).tolist())
            doc, errors = A.parse_measurement(bytes(data))
            self.assertEqual(doc is None, bool(errors))
            if doc is None:
                continue
            accepted += 1
            self.assertEqual(A.validate_measurement(doc), [])
            for r in doc["single"]:
                self.assertEqual(r["seen"], r["eligible"] + sum(r["dropped"].values()))
                self.assertLessEqual(max(r["upper"], r["lower"], r["two_sided"]), r["eligible"])
                self.assertIn(r["class_assigned"], A.CLASSES)
            for r in doc["family"]:
                self.assertEqual(sum(r["class_mix"].values()), r["size"])
                self.assertLessEqual(r["any_false_05"], r["any_false_10"])
        self.assertLess(accepted, 400)

    def test_tier_labels(self):
        for good in ("40", "80", "-1", "1280"):
            self.assertTrue(A.tier_label(good), good)
        for bad in ("0", "-0", "", "040", "4.0", "fast", " 40", "+40", 40, None, "٤٠"):
            self.assertFalse(A.tier_label(bad), repr(bad))


if __name__ == "__main__":
    unittest.main()
