"""STAT-04: property tests of the admission layer (P1-P7). P8 is in test_lab_stat04_enforce.py.

Every input is fabricated by `lab.stat04_fixtures`; nothing is simulated or measured. Random cases
draw from numpy.random.default_rng([125, stream, seed]) with seeds below 1 000 000.

    python -m unittest tests.test_lab_stat04        # also runs the other test_lab_stat04_* modules
"""
import copy
import importlib.util
import inspect
import io
import json
import math
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    import numpy as np

    from lab import stat04 as A
    from lab import stat04_fixtures as F
    from lab.canonical import digest, sha256_hex

NEEDS = "lab statistics need: pip install -r requirements-lab.txt"
ROOT = Path(__file__).resolve().parents[1]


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


# -- helpers for matrices and lookups ------------------------------------------------------------------
def built(*docs):
    return A.build([F.dump(d) for d in docs])


def loaded(*docs):
    return A.load_matrix(built(*docs))


def ask(matrix, cls="exogenous", use="one_sided", horizon=7, bars=1500, tau=30.0, method=None, code=None,
        protocol="primary"):
    return A.admission(F.METHOD if method is None else method, F.CODE if code is None else code,
                       {"horizon": horizon, "bars": bars, "tau": tau}, cls, use, matrix,
                       F.PROTOCOL if protocol == "primary" else protocol)


def codes(result):
    return sorted({r.split(":")[0] for r in result["reasons"]})


def rehash(matrix):
    """What a careful hand editor would do after changing a matrix: recompute its hash."""
    matrix["sha256"] = digest({k: v for k, v in matrix.items() if k != "sha256"})
    return matrix


def second(records=(), families=(), **fields):
    """A second file of the same method on its own seed block."""
    fields.setdefault("seed_block", (60_000_000, 60_099_999))
    return F.measurement(records, families, **fields)


KINDS = {"pass": {}, "fail_upper": {"upper": 0.09}, "fail_lower": {"lower": 0.085}, "fail_two": {"two": 0.09},
         "mean": {"mean_t": 0.2}, "short": {"eligible": 1500}, "tiny_fail": {"eligible": 12, "upper": 6, "two": 6}}
BAD = ("fail_upper", "fail_lower", "fail_two", "mean", "short", "tiny_fail")


def random_records(g, share_bad=0.12, worlds=None, tag=""):
    """Fabricated designs scattered over classes, horizons, sample sizes and memories."""
    out = []
    worlds = worlds or F.WORLDS[:int(g.integers(4, 6))]
    for cls in ("exogenous", "responsive", "price_path"):
        for horizon in (7, 28):
            for world in worlds:
                for i in range(int(g.integers(2, 5))):
                    tau = None if cls == "price_path" else float(np.exp(g.uniform(np.log(8.0), np.log(200.0))))
                    for bars in (600, 1100, 2100, 3900):
                        if g.random() < 0.1:
                            continue
                        kind = str(g.choice(BAD)) if g.random() < share_bad else "pass"
                        out.append(F.single(world, f"{tag}{cls}{i}", cls, horizon, bars + int(g.integers(0, 40)), tau,
                                            **KINDS[kind]))
    return out


def random_trials(g, count):
    out = []
    for _ in range(count):
        cls = str(g.choice(A.CLASSES))
        tau = None if cls == "price_path" or g.random() < 0.05 else float(np.exp(g.uniform(np.log(4.0), np.log(400.0))))
        out.append({"cls": cls, "use": str(g.choice(A.USES)), "horizon": int(g.choice((7, 14, 28))),
                    "bars": int(np.exp(g.uniform(np.log(300.0), np.log(8000.0)))), "tau": tau})
    return out


def oracle(points, protocol, cls, use, horizon, bars, tau):
    """DESIGN.md D1-D6 restated independently of lab.stat04, on the judged points of a matrix."""
    near = [p for p in points if p["contribution"] is not None and p["class"] == cls and p["horizon"] == horizon
            and (p["tau"] is None) == (tau is None) and max(p["bars"], bars) <= 2 * min(p["bars"], bars)
            and (tau is None or max(p["tau"], tau) <= 2 * min(p["tau"], tau))]
    if any(p["contribution"][use] in ("failed", "incomplete") for p in near):
        return False
    support = [p for p in near if p["contribution"][use] == "validated" and p["protocol"] == protocol
               and p["reporting"]]
    for sb in (-1, 1):
        for st in ((-1, 1) if tau is not None else (0,)):
            if not any((p["bars"] - bars) * sb >= 0 and (st == 0 or (p["tau"] - tau) * st >= 0) for p in support):
                return False
    return len({p["world"] for p in support}) >= 4


@unittest.skipUnless(HAVE, NEEDS)
class FailClosedTest(unittest.TestCase):
    """P1: absent, unreadable, malformed, incomplete, failed, unmapped or stale input admits nothing."""

    def setUp(self):
        self.doc = F.measurement(F.product())
        self.matrix = built(self.doc)

    def test_a_good_matrix_admits_inside_its_domain_so_the_refusals_below_are_not_vacuous(self):
        got = ask(self.matrix)
        self.assertTrue(got["admitted"], got["reasons"])
        self.assertEqual((got["status"], got["reasons"]), ("validated", []))

    def test_absent_unreadable_and_malformed_matrices_admit_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "matrix.json"
            good.write_bytes(A.dump_matrix(self.matrix))
            self.assertTrue(ask(good)["admitted"])
            self.assertTrue(ask(str(good))["admitted"])
            cases = {"none": None, "missing file": Path(tmp) / "nothing.json", "a directory": Path(tmp),
                     "empty bytes": b"", "not json": b"{", "a list": b"[]", "an empty object": {},
                     "truncated": A.dump_matrix(self.matrix)[:-40], "a number": 3, "a float": 0.5,
                     "a list object": [self.matrix]}
            for name, source in cases.items():
                with self.subTest(name):
                    got = ask(source)
                    self.assertFalse(got["admitted"])
                    self.assertEqual(got["relied_on"], [])
                    self.assertIn(codes(got)[0], ("matrix_absent", "matrix_malformed"))

    def test_one_invalid_file_voids_the_build_and_a_void_matrix_admits_nothing(self):
        bad = copy.deepcopy(self.doc)
        bad["single"][3]["seen"] += 1                       # counts that do not add up, in one record of many
        cases = {"invalid file alone": [F.dump(bad)],
                 "invalid beside valid": [F.dump(self.doc), F.dump(second(bad["single"]))],
                 "garbage beside valid": [F.dump(self.doc), b"not json"],
                 "the same file twice": [F.dump(self.doc), F.dump(self.doc)],
                 "another method": [F.dump(self.doc), F.dump(second(F.product(horizon=28), method="other"))],
                 "another code": [F.dump(self.doc), F.dump(second(F.product(horizon=28), code="f" * 64))],
                 "shared seeds": [F.dump(self.doc), F.dump(second(F.product(horizon=28),
                                                                  seed_block=(50_099_999, 50_200_000)))],
                 "no file": []}
        for name, files in cases.items():
            with self.subTest(name):
                matrix = A.build(files)
                self.assertEqual(matrix["status"], "void")
                self.assertTrue(matrix["errors"])
                self.assertEqual((matrix["single"]["points"], matrix["family"]["records"]), ([], []))
                got = ask(matrix)
                self.assertFalse(got["admitted"])
                self.assertEqual(codes(got), ["matrix_void"])
        self.assertEqual(A.build([], unreadable=1)["status"], "void")
        # shared seeds are harmless in another namespace, and the build then stands
        other = second(F.product(horizon=28), namespace=126, seed_block=(50_000_000, 50_099_999))
        self.assertEqual(A.build([F.dump(self.doc), F.dump(other)])["status"], "built")

    def test_stale_method_code_and_protocol_are_refused_and_each_is_named(self):
        for name, fields, code in (("method", {"method": "another method"}, "stale_method"),
                                   ("code", {"code": "e" * 64}, "stale_code"),
                                   ("protocol", {"protocol": "c" * 40}, "stale_protocol"),
                                   ("no protocol", {"protocol": None}, "stale_protocol"),
                                   ("abbreviated protocol", {"protocol": F.PROTOCOL[:12]}, "stale_protocol"),
                                   ("method of the wrong type", {"method": 5}, "stale_method")):
            with self.subTest(name):
                got = ask(self.matrix, **fields)
                self.assertFalse(got["admitted"])
                self.assertEqual(codes(got), [code])
        got = ask(self.matrix, method="m", code="c", protocol=None)
        self.assertEqual(codes(got), ["stale_code", "stale_method", "stale_protocol"])
        # the seventh argument is required: the six-argument call of the assignment is refused
        six = A.admission(F.METHOD, F.CODE, {"horizon": 7, "bars": 1500, "tau": 30.0}, "exogenous", "one_sided",
                          self.matrix)
        self.assertEqual((six["admitted"], codes(six)), (False, ["stale_protocol"]))

    def test_a_matrix_of_other_rules_or_another_builder_is_stale(self):
        other_builder = copy.deepcopy(self.matrix)
        other_builder["builder"]["sha256"] = "1" * 64
        other_rules = copy.deepcopy(self.matrix)
        other_rules["rules"]["min_worlds"] = 1
        other_bound = copy.deepcopy(self.matrix)
        other_bound["rules"]["bound"] = 0.2
        for name, matrix, code in (("builder", other_builder, "stale_builder"), ("rules", other_rules, "stale_rules"),
                                   ("bound", other_bound, "stale_rules")):
            with self.subTest(name):
                self.assertEqual(codes(ask(matrix)), ["matrix_edited"])       # the hash no longer matches
                self.assertEqual(codes(ask(rehash(matrix))), [code])          # and with a new hash it is stale
        self.assertEqual(self.matrix["builder"]["sha256"],
                         sha256_hex((ROOT / "lab" / "stat04.py").read_bytes().replace(b"\r\n", b"\n")))

    def test_a_matrix_edited_by_hand_admits_nothing_even_with_a_recomputed_hash(self):
        failing = F.measurement(F.product() + [F.single("w_garch", "slow", tau=30.0, bars=1500, upper=0.1)])
        matrix = built(failing)
        self.assertEqual(codes(ask(matrix)), ["blocked"])
        target = next(i for i, p in enumerate(matrix["single"]["points"]) if p["rule"] == "slow")

        def verdict(m):
            m["single"]["points"][target]["contribution"]["one_sided"] = "validated"

        def own(m):
            m["single"]["points"][target]["own"]["one_sided"] = "validated"

        def cells(m):
            for row in m["cells"]["single"][F.PROTOCOL]:
                row["one_sided"] = "validated"

        def remove(m):
            del m["single"]["points"][target]

        def status(m):
            m["status"] = "built "

        def protocol(m):
            m["binding"]["protocol_commits"] = ["c" * 40]

        def nulls(m):
            m["single"]["points"][target]["true_null"] = False

        for name, change in (("verdict", verdict), ("own verdict", own), ("cells", cells), ("removed point", remove),
                             ("status", status), ("protocols", protocol), ("null label", nulls)):
            with self.subTest(name):
                edited = copy.deepcopy(matrix)
                change(edited)
                for hashed in (False, True):
                    got = ask(rehash(edited) if hashed else edited)
                    self.assertFalse(got["admitted"], (name, hashed))
                    self.assertIn(codes(got)[0], ("matrix_edited", "matrix_void"))
        with tempfile.TemporaryDirectory() as tmp:               # the same on a file
            path = Path(tmp) / "matrix.json"
            text = A.dump_matrix(matrix).decode()
            self.assertIn('"one_sided": "failed"', text)
            path.write_text(text.replace('"one_sided": "failed"', '"one_sided": "validated"'), encoding="utf-8")
            self.assertEqual(codes(ask(path)), ["matrix_edited"])

    def test_random_damage_to_a_matrix_file_never_adds_an_admission(self):
        raw = A.dump_matrix(self.matrix)
        trials = random_trials(F.rng("builder", 0), 40)
        trials += [{"cls": "exogenous", "use": use, "horizon": 7, "bars": bars, "tau": tau}
                   for use in A.USES for bars in (700, 1500, 3000) for tau in (15.0, 30.0, 70.0)]
        whole = A.load_matrix(self.matrix)
        before = [ask(whole, **t)["admitted"] for t in trials]
        self.assertIn(True, before)
        for seed in range(60):
            g = F.rng("validator", 10_000 + seed)
            data = bytearray(raw)
            for _ in range(int(g.integers(1, 3))):
                at = int(g.integers(0, len(data)))
                data[at] = int(g.integers(32, 127))
            m = A.load_matrix(bytes(data))
            if m.usable:                                     # only if the content is the same content
                self.assertEqual(A.strict_loads(bytes(data)), self.matrix)
            after = [ask(m, **t)["admitted"] for t in trials]
            self.assertTrue(all(b or not a for a, b in zip(after, before)))

    def test_incomplete_failed_and_unmapped_trials_are_refused(self):
        short = loaded(F.measurement(F.product(eligible=1999)))
        failed = loaded(F.measurement(F.product(upper=0.09)))
        self.assertEqual(codes(ask(short)), ["blocked", "no_support"])
        self.assertEqual(codes(ask(failed)), ["blocked", "no_support"])
        good = A.load_matrix(self.matrix)
        for name, query in (("unmeasured horizon", {"horizon": 14}), ("unmeasured class", {"cls": "responsive"}),
                            ("beyond the sample sizes", {"bars": 9000}), ("no memory coordinate", {"tau": None})):
            with self.subTest(name):
                got = ask(good, **query)
                self.assertFalse(got["admitted"])
                self.assertEqual(codes(got), ["no_support"])

    def test_malformed_questions_are_refused_and_nothing_raises(self):
        good = A.load_matrix(self.matrix)
        for name, query in (("unknown use", {"use": "any"}), ("use of the wrong type", {"use": None}),
                            ("unknown class", {"cls": "mixed"}), ("class of the wrong type", {"cls": ["exogenous"]}),
                            ("bars as float", {"bars": 1500.0}), ("bars as boolean", {"bars": True}),
                            ("bars zero", {"bars": 0}), ("horizon as string", {"horizon": "7"}),
                            ("tau zero", {"tau": 0.0}), ("tau negative", {"tau": -1.0}),
                            ("tau not a number", {"tau": float("nan")}), ("tau infinite", {"tau": float("inf")}),
                            ("tau as boolean", {"tau": True}), ("tau as string", {"tau": "30"})):
            with self.subTest(name):
                got = ask(good, **query)
                self.assertFalse(got["admitted"])
                self.assertIn(codes(got)[0], ("bad_use", "bad_class", "bad_coords"))
                json.dumps(got, allow_nan=False)             # the answer is always a plain record
        for coords in (None, [], {"horizon": 7, "bars": 1500}, {"horizon": 7, "bars": 1500, "tau": 30.0, "world": "w"},
                       "h7", object()):
            got = A.admission(F.METHOD, F.CODE, coords, "exogenous", "one_sided", good, F.PROTOCOL)
            self.assertEqual((got["admitted"], codes(got)), (False, ["bad_coords"]))
        # numpy scalars are numbers, not a reason to refuse
        got = A.admission(F.METHOD, F.CODE, {"horizon": np.int64(7), "bars": np.int32(1500), "tau": np.float64(30.0)},
                          "exogenous", "one_sided", good, F.PROTOCOL)
        self.assertTrue(got["admitted"])
        json.dumps(got, allow_nan=False)

    def test_eligibility_is_required_and_is_never_admission(self):
        good = A.load_matrix(self.matrix)
        result = {"class": "exogenous", "eligible": True, "coords": {"horizon": 7, "bars": 1500, "tau": 30.0}}
        self.assertTrue(A.admit_trial(result, "one_sided", good, F.METHOD, F.CODE, F.PROTOCOL)["admitted"])
        for flag in (False, None, 1, "true"):
            got = A.admit_trial(dict(result, eligible=flag), "one_sided", good, F.METHOD, F.CODE, F.PROTOCOL)
            self.assertEqual((got["admitted"], got["eligible"], codes(got)), (False, False, ["not_eligible"]))
        missing = A.admit_trial({"class": "exogenous", "coords": result["coords"]}, "one_sided", good, F.METHOD,
                                F.CODE, F.PROTOCOL)
        self.assertFalse(missing["admitted"])
        self.assertFalse(A.admit_trial(None, "one_sided", good, F.METHOD, F.CODE, F.PROTOCOL)["admitted"])
        # eligible, and no matrix: still refused
        self.assertFalse(A.admit_trial(result, "one_sided", None, F.METHOD, F.CODE, F.PROTOCOL)["admitted"])


@unittest.skipUnless(HAVE, NEEDS)
class DomainTest(unittest.TestCase):
    """P2: nothing is admitted outside the measured domain; inside, only when surrounded."""

    @classmethod
    def setUpClass(cls):
        cls.m = loaded(F.measurement(F.product() + F.product("price_path", taus=(None,))))

    def test_the_hull_of_the_measured_coordinates_bounds_admission(self):
        # the fabricated design measures bars 600-3900 and memory 12-78 exactly
        for bars, tau, ok in ((600, 12.0, True), (3900, 78.0, True), (600, 78.0, True), (1500, 30.0, True),
                              (599, 12.0, False), (600, 11.99, False), (3901, 78.0, False), (3900, 78.01, False),
                              (2000, 5.0, False), (2000, 500.0, False), (100, 30.0, False), (50_000, 30.0, False)):
            with self.subTest(bars=bars, tau=tau):
                got = ask(self.m, bars=bars, tau=tau)
                self.assertEqual(got["admitted"], ok, got["reasons"])
                if not ok:
                    self.assertTrue(set(codes(got)) <= {"not_bracketed", "no_support", "too_few_worlds"})
        self.assertTrue(ask(self.m, cls="price_path", tau=None, bars=600)["admitted"])
        self.assertFalse(ask(self.m, cls="price_path", tau=None, bars=599)["admitted"])
        self.assertFalse(ask(self.m, cls="price_path", tau=None, bars=3901)["admitted"])

    def test_every_side_must_hold_a_validated_measurement(self):
        base = [F.single(w, f"r{t}", bars=b, tau=t) for w in F.WORLDS for b in (1000, 2000) for t in (20.0, 40.0)]
        self.assertTrue(ask(loaded(F.measurement(base)), bars=1500, tau=30.0)["admitted"])
        for bars, tau, side in ((1000, 20.0, "bars <= 1500 and tau <= 30.0"), (1000, 40.0, "bars <= 1500 and tau >= 30.0"),
                                (2000, 20.0, "bars >= 1500 and tau <= 30.0"), (2000, 40.0, "bars >= 1500 and tau >= 30.0")):
            with self.subTest(missing=side):
                rest = [r for r in base if (r["bars"], r["tau"]) != (bars, tau)]
                got = ask(loaded(F.measurement(rest)), bars=1500, tau=30.0)
                self.assertFalse(got["admitted"])
                self.assertEqual(codes(got), ["not_bracketed"])
                self.assertIn(side, got["reasons"][0])
        # a corner that exists and failed is not a side: it blocks
        rest = [dict(r) if (r["bars"], r["tau"]) != (2000, 40.0) else F.single(r["world"], "r40.0", bars=2000, tau=40.0,
                                                                                 lower=0.09) for r in base]
        self.assertEqual(codes(ask(loaded(F.measurement(rest)), bars=1500, tau=30.0)), ["blocked", "not_bracketed"])

    def test_the_octave_is_exact_at_its_bounds(self):
        ring = [F.single(w, "r", bars=1000, tau=30.0) for w in F.WORLDS]
        for far, tau, blocked in ((2000, 30.0, True), (2001, 30.0, False), (500, 30.0, True), (499, 30.0, False),
                                  (1000, 60.0, True), (1000, 60.01, False), (1000, 15.0, True), (1000, 14.99, False)):
            with self.subTest(bars=far, tau=tau):
                m = loaded(F.measurement(ring + [F.single("w_x", "bad", bars=far, tau=tau, upper=0.1)]))
                got = ask(m, bars=1000, tau=30.0)
                self.assertEqual(got["admitted"], not blocked, got["reasons"])
                self.assertEqual(codes(got), ["blocked"] if blocked else [])
        # the same distance bounds what may support: a ring one octave away brackets, a wider one does not
        for low, high, ok in ((500, 2000, True), (499, 2000, False), (500, 2001, False)):
            m = loaded(F.measurement([F.single(w, "r", bars=b, tau=30.0) for w in F.WORLDS for b in (low, high)]))
            self.assertEqual(ask(m, bars=1000, tau=30.0)["admitted"], ok)

    def test_horizon_is_exact_and_a_missing_memory_is_its_own_domain(self):
        m = loaded(F.measurement(F.product(horizon=7) + F.product(horizon=28)))
        self.assertTrue(ask(m, horizon=7)["admitted"])
        self.assertTrue(ask(m, horizon=28)["admitted"])
        for horizon in (1, 6, 8, 14, 27, 29, 56):
            self.assertEqual(codes(ask(m, horizon=horizon)), ["no_support"])
        self.assertEqual(codes(ask(m, tau=None)), ["no_support"])                    # measured with a memory
        self.assertEqual(codes(ask(self.m, cls="price_path", tau=30.0)), ["no_support"])   # measured without

    def test_four_worlds_are_required(self):
        for count, ok in ((3, False), (4, True), (5, True)):
            m = loaded(F.measurement(F.product(worlds=F.WORLDS[:count])))
            got = ask(m)
            self.assertEqual(got["admitted"], ok)
            self.assertEqual(codes(got), [] if ok else ["too_few_worlds"])
        # many rules of one world are one world
        one = [F.single("w_indep", f"r{i}_{t}", bars=b, tau=t) for i in range(9) for b in (1000, 2000)
               for t in (20.0, 40.0)]
        self.assertEqual(codes(ask(loaded(F.measurement(one)))), ["too_few_worlds"])

    def test_random_trials_agree_with_an_independent_statement_of_the_rule(self):
        admitted = refused = 0
        for seed in range(12):
            g = F.rng("builder", seed)
            matrix = built(F.measurement(random_records(g, share_bad=0.04)))
            m, points = A.load_matrix(matrix), matrix["single"]["points"]
            good = [p for p in points if p["contribution"] is not None]
            for t in random_trials(g, 150):
                got = ask(m, **t)
                expect = oracle(points, F.PROTOCOL, t["cls"], t["use"], t["horizon"], t["bars"], t["tau"])
                self.assertEqual(got["admitted"], expect, (seed, t, got["reasons"]))
                if not got["admitted"]:
                    refused += 1
                    self.assertTrue(got["reasons"])
                    continue
                admitted += 1
                # inside the hull of what was validated for this class, horizon and use
                same = [p for p in good if p["class"] == t["cls"] and p["horizon"] == t["horizon"]
                        and p["contribution"][t["use"]] == "validated"]
                self.assertTrue(min(p["bars"] for p in same) <= t["bars"] <= max(p["bars"] for p in same))
                if t["tau"] is not None:
                    taus = [p["tau"] for p in same if p["tau"] is not None]
                    self.assertTrue(min(taus) <= t["tau"] <= max(taus))
                relied = {p["id"]: p for p in points}
                self.assertTrue(got["relied_on"])
                for pid in got["relied_on"]:
                    self.assertEqual(relied[pid]["contribution"][t["use"]], "validated")
        self.assertGreater(admitted, 100)
        self.assertGreater(refused, 100)


@unittest.skipUnless(HAVE, NEEDS)
class MonotoneTest(unittest.TestCase):
    """P3: evidence is monotone; a cell is the worst case over worlds; the world is not a coordinate."""

    def test_adding_failed_or_incomplete_measurements_never_admits_a_refused_trial(self):
        checked = lost = 0
        for seed in range(30):
            g = F.rng("monotone", seed)
            base = F.measurement(random_records(g, share_bad=0.05))
            trials = random_trials(g, 120)
            base_m = loaded(base)
            before = [ask(base_m, **t)["admitted"] for t in trials]
            extra = []
            for i in range(int(g.integers(1, 8))):
                cls = str(g.choice(("exogenous", "responsive", "price_path")))
                tau = None if cls == "price_path" else float(np.exp(g.uniform(np.log(8.0), np.log(200.0))))
                extra.append(F.single(str(g.choice(F.WORLDS + ("w_new",))), f"added{i}", cls, int(g.choice((7, 28))),
                                      int(np.exp(g.uniform(np.log(400.0), np.log(5000.0)))), tau,
                                      **KINDS[str(g.choice(BAD))]))
            added = second(extra) if seed % 3 else second(extra, protocol=F.FOREIGN, namespace=126)
            if seed % 5 == 0:                                # or a file from tuning seeds
                added = second(extra, seed_block=(1_000_000, 1_099_999))
            more_m = loaded(base, added)
            after = [ask(more_m, **t)["admitted"] for t in trials]
            for b, a in zip(before, after):
                self.assertFalse(a and not b)
                checked += 1
                lost += b and not a
        self.assertGreater(checked, 3000)
        self.assertGreater(lost, 0)                          # the additions did refuse something

    def test_adding_validated_measurements_never_lifts_a_refusal_another_measurement_caused(self):
        def causes(result):                                  # the blocking measurements, without their file index
            return sorted(r.split("(", 1)[1] for r in result["reasons"]
                          if r.startswith("blocked: ") and "(" in r)

        held = gained = 0
        for seed in range(30):
            g = F.rng("monotone", 1000 + seed)
            base = F.measurement(random_records(g, share_bad=0.2))
            trials = random_trials(g, 120)
            base_m = loaded(base)
            before = [ask(base_m, **t) for t in trials]
            added = second(random_records(g, share_bad=0.0, worlds=F.WORLDS + ("w_more",), tag="added_"))
            more_m = loaded(base, added)
            after = [ask(more_m, **t) for t in trials]
            for b, a in zip(before, after):
                if "blocked" in codes(b):
                    self.assertFalse(a["admitted"])
                    self.assertTrue(set(causes(b)) <= set(causes(a)) or len(causes(b)) >= A.MAX_REASONS)
                    held += 1
                gained += a["admitted"] and not b["admitted"]
        self.assertGreater(held, 300)
        self.assertGreater(gained, 0)                        # the additions did support something new

    def test_one_failing_world_among_many_passing_refuses(self):
        worlds = tuple(f"w{i}" for i in range(12))
        passing = F.product(worlds=worlds)
        self.assertTrue(ask(loaded(F.measurement(passing)))["admitted"])
        for kind in BAD:
            with self.subTest(kind):
                one = F.single("w_thirteenth", "the_one", bars=1500, tau=30.0, **KINDS[kind])
                got = ask(loaded(F.measurement(passing + [one])), use="two_sided" if kind == "fail_two" else "one_sided")
                self.assertFalse(got["admitted"])
                self.assertEqual(codes(got), ["blocked"])
                self.assertIn("w_thirteenth/the_one", got["reasons"][0])

    def test_the_world_is_never_a_coordinate(self):
        for fn in (A.admission, A.family_admission, A.admit_trial, A.admit_family):
            self.assertNotIn("world", inspect.signature(fn).parameters)
        # the same failing design refuses the same trial whatever its world is called
        for world in ("w_indep", "w_unknown", "market"):
            bad = F.single(world, "bad", bars=1500, tau=30.0, upper=0.1)
            self.assertEqual(codes(ask(loaded(F.measurement(F.product() + [bad])))), ["blocked"])
        cell = ask(loaded(F.measurement(F.product())))["cell"]
        self.assertEqual(cell, {"class": "exogenous", "horizon": 7, "bars": [750, 3000], "tau": [15.0, 60.0]})

    def test_foreign_and_tuning_files_refuse_and_never_support(self):
        base = F.measurement(F.product(worlds=F.WORLDS[:3]))                       # too few worlds on its own
        self.assertEqual(codes(ask(built(base))), ["too_few_worlds"])
        more = F.product(worlds=("w_a", "w_b"))
        self.assertTrue(ask(built(base, second(more)))["admitted"])                # same protocol, fresh seeds
        self.assertEqual(codes(ask(built(base, second(more, protocol=F.FOREIGN, namespace=126)))), ["too_few_worlds"])
        self.assertEqual(codes(ask(built(base, second(more, seed_block=(1_000_000, 1_099_999))))), ["too_few_worlds"])
        self.assertEqual(codes(ask(built(base, second(more, namespace=127, seed_block=(49_999_999, 50_000_005))))),
                         ["too_few_worlds"])
        # and they block exactly as a primary file does
        full = F.measurement(F.product())
        bad = [F.single("w_attack", "probe", bars=1500, tau=30.0, lower=0.1)]
        for name, added in (("primary", second(bad)), ("foreign", second(bad, protocol=F.FOREIGN, namespace=126)),
                            ("tuning seeds", second(bad, seed_block=(1_000_000, 1_099_999)))):
            with self.subTest(name):
                self.assertEqual(codes(ask(built(full, added))), ["blocked"])
        # asked under the foreign protocol, the primary evidence does not support
        both = built(full, second(more, protocol=F.FOREIGN, namespace=126))
        self.assertFalse(ask(both, protocol=F.FOREIGN)["admitted"])


@unittest.skipUnless(HAVE, NEEDS)
class UsesTest(unittest.TestCase):
    """P4: one declared use per question; neither use answers for the other."""

    def test_two_sided_evidence_never_grants_one_sided_use_and_the_reverse(self):
        skewed = F.product("responsive", lower=0.085, upper=0.02, two=0.05, mean_t=-0.05)   # one tail too heavy
        m = loaded(F.measurement(skewed))
        two, one = ask(m, cls="responsive", use="two_sided"), ask(m, cls="responsive", use="one_sided")
        self.assertTrue(two["admitted"])
        self.assertEqual((one["admitted"], codes(one)), (False, ["blocked", "no_support"]))
        biased = loaded(F.measurement(F.product("responsive", mean_t=-0.15)))            # tails fine, mean t not
        self.assertTrue(ask(biased, cls="responsive", use="two_sided")["admitted"])
        self.assertFalse(ask(biased, cls="responsive", use="one_sided")["admitted"])
        fat = loaded(F.measurement(F.product(two=0.09)))                                 # only the two-sided rate fails
        self.assertTrue(ask(fat, use="one_sided")["admitted"])
        self.assertEqual(codes(ask(fat, use="two_sided")), ["blocked", "no_support"])

    def test_the_answer_records_use_cell_evidence_and_every_reason(self):
        matrix = built(F.measurement(F.product()))
        ok = ask(matrix, use="two_sided")
        self.assertEqual((ok["kind"], ok["use"], ok["status"], ok["class"]), ("single", "two_sided", "validated",
                                                                               "exogenous"))
        self.assertEqual(ok["coords"], {"horizon": 7, "bars": 1500, "tau": 30.0})
        self.assertEqual(ok["cell"]["horizon"], 7)
        self.assertEqual(ok["matrix_sha256"], matrix["sha256"])
        self.assertEqual(ok["binding"], {"method": F.METHOD, "code_sha256": F.CODE, "protocol_commit": F.PROTOCOL})
        points = {p["id"]: p for p in matrix["single"]["points"]}
        near = [p for p in points.values() if 750 <= p["bars"] <= 3000 and 15.0 <= p["tau"] <= 60.0]
        self.assertEqual(ok["relied_on"], sorted(p["id"] for p in near))
        self.assertEqual(len(ok["relied_on"]), 5 * 2 * 2)        # five worlds, two sample sizes, two memories
        no = ask(matrix, use="two_sided", bars=100_000)
        self.assertEqual((no["status"], no["relied_on"], no["use"]), ("refused", [], "two_sided"))
        self.assertIsNotNone(no["cell"])
        self.assertTrue(no["reasons"])
        matrix = built(F.measurement(F.product()))
        for use in ("both", "family", "ONE_SIDED", "", None, 1):
            self.assertEqual(codes(ask(A.load_matrix(matrix), use=use)), ["bad_use"])

    def test_every_refusal_names_all_its_grounds(self):
        records = [F.single(w, "r", bars=b, tau=20.0) for w in F.WORLDS[:2] for b in (1000, 2000)]
        records += [F.single("w_bad", f"bad{i}", bars=1400 + i, tau=31.0, upper=0.1) for i in range(25)]
        got = ask(loaded(F.measurement(records)))
        self.assertEqual(codes(got), ["blocked", "not_bracketed", "too_few_worlds"])
        self.assertEqual(sum(r.startswith("blocked") for r in got["reasons"]), A.MAX_REASONS + 1)
        self.assertIn("5 further", got["reasons"][A.MAX_REASONS])
        self.assertEqual(sum(r.startswith("not_bracketed") for r in got["reasons"]), 2)   # nothing with a longer memory


@unittest.skipUnless(HAVE, NEEDS)
class SimulationTreatmentTest(unittest.TestCase):
    """P6: seen, eligible, dropped and other-class simulations each have one declared treatment."""

    def judged(self, *records):
        return [p["contribution"] for p in built(F.measurement(records))["single"]["points"]]

    def test_the_wilson_bound_and_the_fixed_limits(self):
        z = 1.959963984540054

        def closed_form(k, n):
            p, d = k / n, 1 + z * z / n
            half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
            return (p + z * z / (2 * n)) / d - half, (p + z * z / (2 * n)) / d + half

        for k, n in ((0, 2000), (100, 2000), (150, 3000), (1, 10), (10, 10), (128, 2000), (2000, 2000)):
            for got, want in zip(A.wilson(k, n), closed_form(k, n)):
                self.assertAlmostEqual(got, want, places=12)
        self.assertEqual((A.NOMINAL, A.BOUND, A.BOUND_10, A.MEAN_T, A.MIN_ELIGIBLE, A.LEVEL),
                         (0.05, 0.075, 0.15, 0.1, 2000, 0.95))
        # the largest count that still passes at 2 000 simulations, and the first that does not
        last = max(k for k in range(2001) if closed_form(k, 2000)[1] <= 0.075)
        self.assertEqual(last, 126)                               # 6.3%: its upper bound is 7.45%
        for k, verdict in ((last, "validated"), (last + 1, "failed")):
            for field, use in (("upper", "one_sided"), ("lower", "one_sided"), ("two", "two_sided")):
                got = self.judged(F.single(eligible=2000, **{field: k}))[0]
                self.assertEqual(got[use], verdict, (k, field))
        self.assertEqual(self.judged(F.single(eligible=2000, two=128))[0]["one_sided"], "validated")
        self.assertEqual(self.judged(F.single(eligible=2000, upper=128))[0]["two_sided"], "validated")

    def test_the_mean_t_limit_belongs_to_one_sided_use(self):
        def record(sum_t):
            r = F.single(eligible=3000)
            r.update(sum_t=sum_t, sum_t2=4000.0)
            return r

        for sum_t, verdict in ((300.0, "validated"), (-300.0, "validated"), (300.5, "failed"), (-300.5, "failed"),
                               (0.0, "validated")):
            got = self.judged(record(sum_t))[0]
            self.assertEqual((got["one_sided"], got["two_sided"]), (verdict, "validated"), sum_t)

    def test_two_thousand_eligible_simulations_and_dropped_ones_never_count(self):
        self.assertEqual(self.judged(F.single(eligible=2000))[0]["one_sided"], "validated")
        self.assertEqual(self.judged(F.single(eligible=1999))[0], {"one_sided": "incomplete", "two_sided": "incomplete"})
        # 1 999 eligible and a thousand dropped is still 1 999: a dropped simulation is never a pass
        got = self.judged(F.single(eligible=1999, dropped={"flat path": 700, "gap": 300}))[0]
        self.assertEqual(got, {"one_sided": "incomplete", "two_sided": "incomplete"})
        # drops are neither rejections nor denominators: the verdict does not move with them
        heavy = F.single(eligible=2000, upper=126, dropped={"flat path": 50_000})
        self.assertEqual(self.judged(heavy)[0]["one_sided"], "validated")
        self.assertEqual(built(F.measurement([heavy]))["single"]["points"][0]["seen"], 52_000)
        m = loaded(F.measurement(F.product(eligible=1999, dropped={"flat path": 1001})))
        self.assertEqual(codes(ask(m)), ["blocked", "no_support"])

    def test_evidence_against_counts_at_any_number_and_evidence_for_needs_two_thousand(self):
        for eligible, upper, verdict in ((10, 0, "incomplete"), (10, 1, "incomplete"), (10, 2, "incomplete"),
                                         (10, 3, "failed"), (1999, 100, "incomplete"), (1999, 180, "failed"),
                                         (0, 0, "incomplete")):
            got = self.judged(F.single(eligible=eligible, upper=upper, lower=0, two=0))[0]
            self.assertEqual(got["one_sided"], verdict, (eligible, upper))
            self.assertEqual(got["two_sided"], "incomplete")
        self.assertEqual(self.judged(F.single(eligible=10, upper=0, lower=0, two=3))[0],
                         {"one_sided": "incomplete", "two_sided": "failed"})
        self.assertGreater(A.wilson(3, 10)[0], 0.075)
        self.assertLess(A.wilson(2, 10)[0], 0.075)

    def test_a_few_simulations_given_another_class_neither_block_nor_hide(self):
        host = F.single(rule="r", cls="exogenous", eligible=2990)
        few = F.single(rule="r", cls="responsive", tau=31.0, eligible=10, upper=1, lower=0, two=1)
        self.assertEqual(self.judged(host, few), [{"one_sided": "validated", "two_sided": "validated"},
                                                  {"one_sided": "minority", "two_sided": "minority"}])
        # the neighbourhood of the rare class is not blocked by them, and not supported either
        strays = [F.single(r["world"], r["rule"], "responsive", r["horizon"], r["bars"], r["tau"], eligible=10,
                           upper=1, lower=0, two=1) for r in F.product()]
        m = loaded(F.measurement(F.product(eligible=2990) + strays))
        self.assertTrue(ask(m)["admitted"])
        self.assertEqual(codes(ask(m, cls="responsive")), ["no_support"])
        with_own = loaded(F.measurement(F.product(eligible=2990) + strays + F.product("responsive", worlds=(
            "x1", "x2", "x3", "x4"))))
        self.assertTrue(ask(with_own, cls="responsive")["admitted"])
        # ... but they are in the pooled rate of their design, with their own rejections
        host = F.single(rule="r", eligible=2000, upper=126)
        self.assertEqual(self.judged(host)[0]["one_sided"], "validated")
        loud = F.single(rule="r", cls="responsive", eligible=100, upper=12, lower=0, two=0)
        self.assertLess(A.wilson(12, 100)[0], 0.075)                 # not a demonstrated failure on its own
        self.assertGreater(A.wilson(138, 2100)[1], 0.075)            # but the design as a whole is over the limit
        self.assertEqual([c["one_sided"] for c in self.judged(host, loud)], ["failed", "failed"])
        self.assertEqual([c["two_sided"] for c in self.judged(host, loud)], ["validated", "minority"])
        # ... and if they reject often enough to show it, their own point fails and blocks its class
        shown = F.single(rule="r", cls="responsive", tau=31.0, eligible=10, upper=5, lower=0, two=5)
        self.assertEqual(self.judged(F.single(rule="r", eligible=2990), shown),
                         [{"one_sided": "validated", "two_sided": "validated"},
                          {"one_sided": "failed", "two_sided": "failed"}])
        blocked = loaded(F.measurement(F.product("responsive") + [F.single("w_x", "r", eligible=2990, bars=1500),
                                                                  dict(shown, world="w_x", bars=1500)]))
        self.assertEqual(codes(ask(blocked, cls="responsive", tau=31.0)), ["blocked"])

    def test_a_record_that_failed_alone_does_not_condemn_the_rest_of_its_design(self):
        failed = F.single(rule="r", eligible=3000, upper=0.2)
        few = F.single(rule="r", cls="responsive", eligible=10, upper=1, lower=0, two=0)
        self.assertEqual([c["one_sided"] for c in self.judged(failed, few)], ["failed", "minority"])

    def test_a_design_is_pooled_over_classes_only_and_nothing_else_is_pooled(self):
        halves = [F.single(rule="r", cls="exogenous", eligible=1500), F.single(rule="r", cls="responsive", eligible=1500)]
        self.assertEqual([c["one_sided"] for c in self.judged(*halves)], ["minority", "minority"])
        self.assertEqual(built(F.measurement(halves))["single"]["points"][0]["pool"]["eligible"], 3000)
        # two rules, two worlds, two sample sizes or two horizons are never pooled: each stays short
        for other in ({"rule": "r2"}, {"world": "w_garch"}, {"bars": 1001}, {"horizon": 28}):
            with self.subTest(other):
                pair = [F.single(rule="r", eligible=1500), F.single(**{"rule": "r", "eligible": 1500, **other})]
                self.assertEqual([c["one_sided"] for c in self.judged(*pair)], ["incomplete", "incomplete"])
        # nor are two files: the same design on two seed blocks is two measurements
        matrix = built(F.measurement([F.single(eligible=1500)]), second([F.single(eligible=1500)]))
        self.assertEqual([p["contribution"]["one_sided"] for p in matrix["single"]["points"]],
                         ["incomplete", "incomplete"])

    def test_a_record_that_is_not_a_null_has_no_effect(self):
        effect = F.single("w_effect", "planted", bars=1500, tau=30.0, upper=0.6, two=0.5, mean_t=1.5, true_null=False)
        matrix = built(F.measurement(F.product() + [effect]))
        self.assertEqual(matrix["single"]["points"][-1]["contribution"], None)
        self.assertTrue(ask(matrix)["admitted"])
        self.assertEqual(codes(ask(built(F.measurement([dict(effect, world=w) for w in F.WORLDS])))), ["no_support"])


@unittest.skipUnless(HAVE, NEEDS)
class ReproducibilityTest(unittest.TestCase):
    """P7: the matrix is a function of the file contents and the declared rules, and of nothing else."""

    def setUp(self):
        g = F.rng("builder", 77)
        self.files = [F.dump(F.measurement(random_records(g), [F.family(w) for w in F.WORLDS])),
                      F.dump(second(random_records(g, tag="second_"))),
                      F.dump(second(random_records(g, tag="foreign_"), protocol=F.FOREIGN, namespace=126))]

    def test_rebuilding_gives_identical_bytes_whatever_the_order_of_the_files(self):
        first = A.dump_matrix(A.build(self.files))
        self.assertEqual(first, A.dump_matrix(A.build(list(self.files))))
        self.assertEqual(first, A.dump_matrix(A.build(self.files[::-1])))
        self.assertEqual(first, A.dump_matrix(A.build([self.files[1], self.files[2], self.files[0]])))
        self.assertEqual(A.strict_loads(first), A.build(self.files))
        self.assertTrue(A.load_matrix(first).usable)
        self.assertTrue(first.endswith(b"\n") and b"\r" not in first)

    def test_the_matrix_carries_the_hashes_of_its_inputs_its_builder_and_itself(self):
        matrix = A.build(self.files)
        self.assertEqual([f["sha256"] for f in matrix["inputs"]], sorted(sha256_hex(f) for f in self.files))
        self.assertEqual([f["bytes"] for f in matrix["inputs"]],
                         [len(f) for f in sorted(self.files, key=sha256_hex)])
        self.assertEqual(matrix["builder"], {"module": "lab/stat04.py", "sha256": A.builder_sha256()})
        self.assertEqual(matrix["rules"], A.rules())
        self.assertEqual(matrix["rules"]["id"], "btc-lab/stat04-rules/1")
        self.assertEqual(matrix["sha256"], digest({k: v for k, v in matrix.items() if k != "sha256"}))
        self.assertEqual(matrix["binding"], {"method": F.METHOD, "code_sha256": F.CODE,
                                             "protocol_commits": [F.PROTOCOL, F.FOREIGN]})
        text = A.dump_matrix(matrix).decode()
        for forbidden in ("/tmp", "\\\\", ".json", "2026", "time"):          # no path, no clock
            self.assertNotIn(forbidden, text)

    def test_one_changed_count_changes_the_matrix(self):
        doc = A.strict_loads(self.files[0])
        doc["single"][0]["upper"] += 1
        changed = A.build([F.dump(doc)] + self.files[1:])
        self.assertNotEqual(changed["sha256"], A.build(self.files)["sha256"])
        self.assertNotEqual(changed["inputs"], A.build(self.files)["inputs"])

    def test_the_command_line_builds_assesses_and_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "a").mkdir()
            (tmp / "b").mkdir()
            for i, raw in enumerate(self.files):
                (tmp / "a" / f"m{i}.json").write_bytes(raw)
                (tmp / "b" / f"other_name_{2 - i}.json").write_bytes(raw)      # other names, other order

            def run(*argv):
                out = io.StringIO()
                with redirect_stdout(out), redirect_stderr(io.StringIO()):
                    code = A.main(list(argv))
                return code, json.loads(out.getvalue())

            code, said = run("--build", *[str(tmp / "a" / f"m{i}.json") for i in range(3)], "--out",
                             str(tmp / "one.json"), "--assess", str(tmp / "one.md"))
            self.assertEqual((code, said["status"], said["inputs"]), (0, "built", 3))
            code, said = run("--build", str(tmp / "b" / "*.json"), "--out", str(tmp / "two.json"), "--assess",
                             str(tmp / "two.md"), "--check", str(tmp / "one.json"))
            self.assertEqual((code, said["identical_to_check"]), (0, True))
            self.assertEqual((tmp / "one.json").read_bytes(), (tmp / "two.json").read_bytes())
            self.assertEqual((tmp / "one.json").read_bytes(), A.dump_matrix(A.build(self.files)))
            self.assertEqual((tmp / "one.md").read_bytes(), (tmp / "two.md").read_bytes())
            table = (tmp / "one.md").read_text("utf-8")
            self.assertEqual(table, A.assess(A.build(self.files)))
            self.assertIn("never reported as meeting criterion (b)", table)
            self.assertIn(A.build(self.files)["sha256"], table)
            # a changed input is seen by --check; a void build and an unreadable file exit with 1
            code, said = run("--build", str(tmp / "a" / "m0.json"), "--check", str(tmp / "one.json"))
            self.assertEqual((code, said["identical_to_check"]), (1, False))
            (tmp / "a" / "bad.json").write_text("{", encoding="utf-8")
            code, said = run("--build", str(tmp / "a" / "*.json"), "--out", str(tmp / "void.json"), "--assess",
                             str(tmp / "void.md"))
            self.assertEqual((code, said["status"]), (1, "void"))
            self.assertIn("nothing is admitted", (tmp / "void.md").read_text("utf-8"))
            self.assertEqual(codes(ask(tmp / "void.json")), ["matrix_void"])
            code, said = run("--build", str(tmp / "a" / "m0.json"), str(tmp / "a" / "absent.json"))
            self.assertEqual((code, said["status"]), (1, "void"))

    def test_the_committed_fixtures_are_what_the_generator_writes_and_they_build(self):
        folder = ROOT / "docs" / "lab" / "results" / "stat04" / "fixtures"
        wanted = {name: F.dump(doc) for name, doc in F.fixture_files().items()}
        self.assertEqual(sorted(p.name for p in folder.glob("*.json")), sorted(wanted))
        for name, raw in wanted.items():
            self.assertEqual((folder / name).read_bytes().replace(b"\r\n", b"\n"), raw, name)
        matrix = A.build(list(wanted.values()))
        self.assertEqual(matrix["status"], "built")
        self.assertIn("fabricated", matrix["binding"]["method"])
        m = A.load_matrix(matrix)
        self.assertTrue(ask(m, bars=2500, tau=30.0)["admitted"])
        self.assertIn("blocked", codes(ask(m, bars=700, tau=100.0)))                # the failing corner
        self.assertEqual(codes(ask(m, horizon=28, bars=2500, tau=50.0)), ["blocked"])  # the foreign probe
        self.assertTrue(ask(m, horizon=28, bars=1000, tau=25.0)["admitted"])          # more than an octave from it
        self.assertTrue(ask(m, cls="responsive", use="two_sided")["admitted"])
        self.assertFalse(ask(m, cls="responsive", use="one_sided")["admitted"])


# -- families (P5) ---------------------------------------------------------------------------------------
def fask(matrix, size=48, horizon=7, bars=2400, class_mix=None, tier_mix=None, admitted=None, protocol="primary",
         method=None, code=None):
    coords = {"size": size, "horizon": horizon, "bars": bars, "class_mix": class_mix or {"exogenous": size},
              "tier_mix": {"40": size} if tier_mix is None else tier_mix,
              "admitted": size if admitted is None else admitted}
    return A.family_admission(F.METHOD if method is None else method, F.CODE if code is None else code, coords,
                              matrix, F.PROTOCOL if protocol == "primary" else protocol)


FKINDS = {"pass": {}, "fail05": {"false05": 0.09, "false10": 0.12}, "fail10": {"false05": 0.05, "false10": 0.2},
          "short": {"eligible": 1500}, "tiny_fail": {"eligible": 20, "false05": 8, "false10": 8}}
FBAD = ("fail05", "fail10", "short", "tiny_fail")
SHAPES = ((48, {"40": 48}), (48, {"40": 30, "80": 18}), (12, {"80": 12}), (100, {"40": 60, "-1": 40}))


def random_families(g, share_bad=0.15, worlds=None, tag=""):
    out = []
    for size, tiers in SHAPES:
        for horizon in (7, 28):
            for world in worlds or F.WORLDS:
                if g.random() < 0.1:
                    continue
                kind = str(g.choice(FBAD)) if g.random() < share_bad else "pass"
                out.append(F.family(world, f"{tag}family{size}", size, horizon, 2400 + int(g.integers(0, 60)),
                                    tier_mix=tiers, **FKINDS[kind]))
    return out


def family_trials(g, count):
    out = []
    for _ in range(count):
        size, tiers = SHAPES[int(g.integers(0, len(SHAPES)))]
        if g.random() < 0.2:
            size, tiers = 48, {"80": 48}
        out.append({"size": size, "tier_mix": tiers, "horizon": int(g.choice((7, 14, 28))),
                    "bars": int(g.choice((1500, 2400, 3000, 5000))),
                    "admitted": size if g.random() < 0.8 else size // 3})
    return out


@unittest.skipUnless(HAVE, NEEDS)
class FamilyTest(unittest.TestCase):
    """P5: a family result is evidence only in a validated family-domain cell; otherwise its members
    are eligible, not validated."""

    @classmethod
    def setUpClass(cls):
        cls.matrix = built(F.measurement(F.product(), [F.family(w) for w in F.WORLDS]))
        cls.m = A.load_matrix(cls.matrix)

    def test_a_validated_cell_admits_and_says_what_it_relied_on(self):
        got = fask(self.m)
        self.assertTrue(got["admitted"], got["reasons"])
        self.assertEqual((got["kind"], got["use"], got["status"], got["reasons"]), ("family", "family", "validated", []))
        self.assertEqual(got["cell"], "h7|b11|n5|c4.0.0|t40:4|a4")
        records = {r["id"]: r for r in self.matrix["family"]["records"]}
        self.assertEqual(sorted(records), got["relied_on"])
        self.assertEqual({records[i]["world"] for i in got["relied_on"]}, set(F.WORLDS))
        self.assertEqual(self.matrix["cells"]["family"][F.PROTOCOL][got["cell"]]["status"], "validated")
        json.dumps(got, allow_nan=False)

    def test_every_coordinate_of_the_family_domain_is_enforced(self):
        inside = {"a member more or less": {"size": 40, "class_mix": {"exogenous": 40}, "tier_mix": {"40": 40},
                                            "admitted": 40},
                  "the top of the size octave": {"size": 63, "class_mix": {"exogenous": 63}, "tier_mix": {"40": 63},
                                                 "admitted": 63},
                  "the same sample-size octave": {"bars": 4095}, "its lower end": {"bars": 2048},
                  "a member not admitted": {"admitted": 37}}
        for name, query in inside.items():
            with self.subTest(name):
                self.assertTrue(fask(self.m, **query)["admitted"])
        outside = {"horizon": {"horizon": 28}, "a horizon between": {"horizon": 14},
                   "bars below the octave": {"bars": 2047}, "bars above the octave": {"bars": 4096},
                   "size below the octave": {"size": 31, "class_mix": {"exogenous": 31}, "tier_mix": {"40": 31},
                                             "admitted": 31},
                   "size above the octave": {"size": 64, "class_mix": {"exogenous": 64}, "tier_mix": {"40": 64},
                                             "admitted": 64},
                   "class mix": {"class_mix": {"exogenous": 36, "responsive": 12}},
                   "another class": {"class_mix": {"price_path": 48}},
                   "tier": {"tier_mix": {"80": 48}}, "two tiers": {"tier_mix": {"40": 30, "80": 18}},
                   "a recursive tier": {"tier_mix": {"40": 36, "-1": 12}},
                   "members in no tier": {"tier_mix": {"40": 30}, "admitted": 30},
                   "one member in no tier": {"tier_mix": {"40": 47}, "admitted": 47},
                   "admitted share": {"admitted": 36}, "nobody admitted": {"admitted": 0}}
        for name, query in outside.items():
            with self.subTest(name):
                got = fask(self.m, **query)
                self.assertEqual((got["admitted"], got["status"], got["relied_on"]),
                                 (False, "eligible_not_validated", []))
                self.assertEqual(codes(got), ["no_support"])

    def test_without_a_validated_cell_a_family_is_eligible_not_validated(self):
        cases = {"no matrix": None, "an empty object": {}, "no family measured": built(F.measurement(F.product())),
                 "a void build": A.build([b"{"]),
                 "three worlds": built(F.measurement([], [F.family(w) for w in F.WORLDS[:3]])),
                 "short": built(F.measurement([], [F.family(w, eligible=1999) for w in F.WORLDS])),
                 "failed at 5%": built(F.measurement([], [F.family(w, false05=0.09, false10=0.1) for w in F.WORLDS])),
                 "failed at 10%": built(F.measurement([], [F.family(w, false05=0.04, false10=0.2) for w in F.WORLDS]))}
        for name, matrix in cases.items():
            with self.subTest(name):
                got = fask(matrix)
                self.assertEqual((got["admitted"], got["status"], got["relied_on"]),
                                 (False, "eligible_not_validated", []))
                self.assertTrue(got["reasons"])
        for name, fields, code in (("method", {"method": "other"}, "stale_method"), ("code", {"code": "9" * 64},
                                                                                      "stale_code"),
                                   ("protocol", {"protocol": F.FOREIGN}, "stale_protocol"),
                                   ("no protocol", {"protocol": None}, "stale_protocol")):
            with self.subTest(name):
                self.assertEqual(codes(fask(self.m, **fields)), [code])
        # the single tests of the same matrix are another question and stay answered
        self.assertTrue(ask(self.m)["admitted"])
        self.assertTrue(ask(built(F.measurement(F.product(), [F.family(w, false05=0.2, false10=0.3)
                                                               for w in F.WORLDS])))["admitted"])

    def test_the_family_criterion_at_its_bounds(self):
        last05 = max(k for k in range(2001) if A.wilson(k, 2000)[1] <= 0.075)
        last10 = max(k for k in range(2001) if A.wilson(k, 2000)[1] <= 0.15)
        self.assertEqual((last05, last10), (126, 268))

        def verdict(**fields):
            return built(F.measurement([], [F.family(**fields)]))["family"]["records"][0]["verdict"]

        self.assertEqual(verdict(eligible=2000, false05=last05, false10=last10), "validated")
        self.assertEqual(verdict(eligible=2000, false05=last05 + 1, false10=last10), "failed")
        self.assertEqual(verdict(eligible=2000, false05=last05, false10=last10 + 1), "failed")
        self.assertEqual(verdict(eligible=1999, false05=0, false10=0), "incomplete")
        self.assertEqual(verdict(eligible=1999, seen=90_000, false05=0, false10=0), "incomplete")
        self.assertEqual(verdict(eligible=20, false05=1, false10=2), "incomplete")
        self.assertEqual(verdict(eligible=20, false05=5, false10=5), "failed")       # shown at any number
        self.assertEqual(verdict(eligible=20, false05=1, false10=8), "failed")
        self.assertEqual(verdict(eligible=0, false05=0, false10=0, admitted=0.0), "incomplete")

    def test_one_failing_or_short_world_refuses_the_cell(self):
        worlds = tuple(f"w{i}" for i in range(10))
        passing = [F.family(w) for w in worlds]
        self.assertTrue(fask(built(F.measurement([], passing)))["admitted"])
        for kind in FBAD:
            with self.subTest(kind):
                got = fask(built(F.measurement([], passing + [F.family("w_eleventh", **FKINDS[kind])])))
                self.assertEqual((got["admitted"], codes(got)), (False, ["blocked"]))
                self.assertIn("w_eleventh/grid", got["reasons"][0])
        # in another cell it refuses nothing here
        other = F.family("w_eleventh", horizon=28, false05=0.2, false10=0.3)
        self.assertTrue(fask(built(F.measurement([], passing + [other])))["admitted"])

    def test_a_measurement_without_tier_mix_never_supports_and_blocks_every_tier(self):
        plain = [F.family(w, tier_mix=None) for w in F.WORLDS]                # ICD-G/1 to the letter
        matrix = built(F.measurement([], plain))
        self.assertEqual(matrix["cells"]["family"][F.PROTOCOL], {})
        self.assertEqual({r["cell"] for r in matrix["family"]["records"]}, {"h7|b11|n5|c4.0.0|t?|a4"})
        got = fask(matrix)
        self.assertEqual((got["admitted"], codes(got)), (False, ["family_tier_not_measured", "no_support"]))
        bad = F.family("w_bad", tier_mix=None, false05=0.2, false10=0.3)
        tiered = [F.family(w) for w in F.WORLDS]
        for tiers in ({"40": 48}, {"80": 48}, {"40": 30, "80": 18}):
            got = fask(built(F.measurement([], tiered + [bad])), tier_mix=tiers)
            self.assertIn("blocked", codes(got))
        self.assertTrue(fask(built(F.measurement([], tiered + [dict(bad, horizon=28)])))["admitted"])
        self.assertTrue(fask(built(F.measurement([], tiered + [dict(bad, size=12, class_mix={"exogenous": 12},
                                                                    admitted_members=12 * 2500)])))["admitted"])

    def test_a_family_whose_members_were_refused_is_not_read_as_calibrated(self):
        refused = [F.family(w, admitted=0.0, false05=0, false10=0) for w in F.WORLDS]
        m = loaded(F.measurement([], refused))
        self.assertEqual(codes(fask(m)), ["no_support"])                     # members take part: not this cell
        self.assertEqual(codes(fask(m, admitted=12)), ["no_support"])
        idle = fask(m, admitted=0)
        self.assertTrue(idle["admitted"])                                    # nothing can be promoted in it anyway
        self.assertTrue(idle["cell"].endswith("|a0"))
        partly = loaded(F.measurement([], [F.family(w, admitted=0.3) for w in F.WORLDS]))
        self.assertEqual(codes(fask(partly)), ["no_support"])
        self.assertTrue(fask(partly, admitted=20)["admitted"])               # the same quarter of the members

    def test_families_with_true_members_refuse_and_never_support(self):
        effect = [F.family(w, true_null=False, true05=0.5, true10=0.7) for w in F.WORLDS]
        self.assertEqual({r["verdict"] for r in built(F.measurement([], effect))["family"]["records"]}, {"none"})
        self.assertEqual(codes(fask(built(F.measurement([], effect)))), ["no_support"])
        nulls = [F.family(w, name="null_grid") for w in F.WORLDS]
        self.assertTrue(fask(built(F.measurement([], nulls + effect)))["admitted"])
        short = [F.family("w_power", true_null=False, eligible=500, true05=0.5, true10=0.7)]
        self.assertTrue(fask(built(F.measurement([], nulls + short)))["admitted"])     # 500 searches of power
        leaking = [F.family("w_power", true_null=False, false05=0.1, false10=0.2, true05=0.5, true10=0.7)]
        got = fask(built(F.measurement([], nulls + leaking)))
        self.assertEqual((got["admitted"], codes(got)), (False, ["blocked"]))          # a false promotion is one

    def test_foreign_and_tuning_files_refuse_and_never_support(self):
        three = F.measurement([], [F.family(w) for w in F.WORLDS[:3]])
        more = [F.family(w) for w in ("w_a", "w_b")]
        self.assertTrue(fask(built(three, second([], more)))["admitted"])
        self.assertEqual(codes(fask(built(three, second([], more, protocol=F.FOREIGN, namespace=126)))),
                         ["too_few_worlds"])
        self.assertEqual(codes(fask(built(three, second([], more, seed_block=(2_000_000, 2_000_999))))),
                         ["too_few_worlds"])
        bad = [F.family("w_attack", false05=0.1, false10=0.2)]
        for added in (second([], bad), second([], bad, protocol=F.FOREIGN, namespace=126),
                      second([], bad, seed_block=(2_000_000, 2_000_999))):
            self.assertEqual(codes(fask(built(F.measurement([], [F.family(w) for w in F.WORLDS]), added))), ["blocked"])

    def test_family_evidence_is_monotone(self):
        checked = lost = held = gained = 0
        for seed in range(40):
            g = F.rng("family", seed)
            base = F.measurement([], random_families(g, share_bad=0.08))
            trials = family_trials(g, 60)
            base_m = loaded(base)
            before = [fask(base_m, **t) for t in trials]
            bad = random_families(g, share_bad=1.0, worlds=("w_new1", "w_new2"), tag="bad_")
            if seed % 4 == 0:                                   # some of them without a tier
                bad = [{k: v for k, v in r.items() if k != "tier_mix"} for r in bad]
            added = second([], bad) if seed % 2 else second([], bad, protocol=F.FOREIGN, namespace=126)
            worse = loaded(base, added)
            for t, b in zip(trials, before):
                a = fask(worse, **t)
                self.assertFalse(a["admitted"] and not b["admitted"])
                checked += 1
                lost += b["admitted"] and not a["admitted"]
            good = second([], random_families(g, share_bad=0.0, worlds=("w_more1", "w_more2", "w_more3"), tag="good_"))
            better = loaded(base, good)
            for t, b in zip(trials, before):
                a = fask(better, **t)
                if "blocked" in codes(b):
                    self.assertFalse(a["admitted"])
                    held += 1
                gained += a["admitted"] and not b["admitted"]
        self.assertGreater(checked, 2000)
        self.assertTrue(lost > 0 and held > 100 and gained > 0, (lost, held, gained))

    def test_malformed_family_questions_are_refused_and_nothing_raises(self):
        base = {"size": 48, "horizon": 7, "bars": 2400, "class_mix": {"exogenous": 48}, "tier_mix": {"40": 48},
                "admitted": 48}
        self.assertTrue(A.family_admission(F.METHOD, F.CODE, base, self.m, F.PROTOCOL)["admitted"])
        changes = [{"size": 0}, {"size": 48.0}, {"size": True}, {"horizon": "7"}, {"bars": -5}, {"bars": None},
                   {"class_mix": {"exogenous": 47}}, {"class_mix": {"mixed": 48}}, {"class_mix": [48]},
                   {"class_mix": {"exogenous": 48.0}}, {"class_mix": {"exogenous": 49, "responsive": -1}},
                   {"tier_mix": {"40": 49}}, {"tier_mix": {"0": 48}}, {"tier_mix": {"fast": 48}}, {"tier_mix": None},
                   {"tier_mix": {"40": True}}, {"admitted": 49}, {"admitted": -1}, {"admitted": 4.0},
                   {"admitted": True}, {"horizon": [7, 28]}]
        for change in changes:
            with self.subTest(change):
                got = A.family_admission(F.METHOD, F.CODE, {**base, **change}, self.m, F.PROTOCOL)
                self.assertEqual((got["admitted"], got["status"], codes(got)),
                                 (False, "eligible_not_validated", ["bad_coords"]))
                json.dumps(got, allow_nan=False)
        for coords in (None, [], "family", {k: v for k, v in base.items() if k != "tier_mix"}, {**base, "world": "w"}):
            self.assertEqual(codes(A.family_admission(F.METHOD, F.CODE, coords, self.m, F.PROTOCOL)), ["bad_coords"])

    def test_coordinates_of_a_family_as_an_adapter_reports_it(self):
        rows = ([{"admitted": True, "rule_class": "exogenous", "tier_bars": 40}] * 40
                + [{"admitted": False, "rule_class": "exogenous", "tier_bars": 40}] * 8)
        coords, errors = A.family_coords([7] * 48, 2400, rows)
        self.assertEqual(errors, [])
        self.assertEqual(coords, {"size": 48, "horizon": 7, "bars": 2400, "class_mix": {"exogenous": 48},
                                  "tier_mix": {"40": 48}, "admitted": 40})
        got = A.admit_family([7] * 48, 2400, rows, self.m, F.METHOD, F.CODE, F.PROTOCOL)
        self.assertTrue(got["admitted"])                                     # the quarters of the measured cell
        untiered = rows[:40] + [{"admitted": False, "rule_class": "exogenous", "tier_bars": 0}] * 8
        self.assertEqual(A.family_coords([7] * 48, 2400, untiered)[0]["tier_mix"], {"40": 40})
        got = A.admit_family([7] * 48, 2400, untiered, self.m, F.METHOD, F.CODE, F.PROTOCOL)
        self.assertEqual((got["admitted"], got["cell"]), (False, "h7|b11|n5|c4.0.0|t40:4,none:1|a4"))
        mixed = rows[:24] + [{"admitted": True, "rule_class": "price_path", "tier_bars": -1}] * 24
        coords, _ = A.family_coords([7] * 48, 2400, mixed)
        self.assertEqual((coords["class_mix"], coords["tier_mix"]), ({"exogenous": 24, "price_path": 24},
                                                                     {"40": 24, "-1": 24}))
        self.assertFalse(A.admit_family([7] * 48, 2400, mixed, self.m, F.METHOD, F.CODE, F.PROTOCOL)["admitted"])
        # members of different horizons have no cell in ICD-G/1
        got = A.admit_family([7] * 24 + [28] * 24, 2400, rows, self.m, F.METHOD, F.CODE, F.PROTOCOL)
        self.assertEqual((got["admitted"], got["status"], codes(got)),
                         (False, "eligible_not_validated", ["family_mixed_horizon"]))
        # an eligibility flag that is not exactly true is not an admitted member
        loose = [dict(r, admitted=1) for r in rows]
        self.assertEqual(A.family_coords([7] * 48, 2400, loose)[0]["admitted"], 0)
        for broken in ([], [{"rule_class": "exogenous"}] * 48, None, [None] * 48):
            got = A.admit_family([7] * 48, 2400, broken, self.m, F.METHOD, F.CODE, F.PROTOCOL)
            self.assertEqual((got["admitted"], codes(got)), (False, ["bad_coords"]))
        self.assertFalse(A.admit_family([7] * 48, 2400, rows, None, F.METHOD, F.CODE, F.PROTOCOL)["admitted"])

    def test_the_quantisation_of_the_family_cell(self):
        self.assertEqual([A._band(x) for x in (1, 2, 3, 4, 7, 8, 63, 64, 2047, 2048, 4095)],
                         [0, 1, 1, 2, 2, 3, 5, 6, 10, 11, 11])
        self.assertEqual([A._quarter(p, 48) for p in (0, 1, 12, 13, 24, 25, 36, 37, 48)], [0, 1, 1, 2, 2, 3, 3, 4, 4])
        pattern = A.family_pattern(100, 28, 1000, {"exogenous": 60, "price_path": 40}, {"80": 50, "-1": 40, "40": 0},
                                   150, 400)
        self.assertEqual(pattern, {"horizon": 28, "bars": 9, "size": 6, "classes": "3.0.2",
                                   "tiers": "-1:2,80:2,none:1", "admitted": 2})
        self.assertEqual(A.family_key(pattern), "h28|b9|n6|c3.0.2|t-1:2,80:2,none:1|a2")
        unknown = A.family_pattern(100, 28, 1000, {"exogenous": 100}, None, 0, 0)
        self.assertEqual(A.family_key(unknown), "h28|b9|n6|c4.0.0|t?|a?")


if __name__ == "__main__":
    unittest.main()
