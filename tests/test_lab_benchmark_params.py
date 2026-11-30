"""R-02A: exploration rows, reserve rows, horizons and family as arguments of lab.benchmark.run.

Synthetic worlds only. These tests establish three things about the harness: with default
arguments it still returns the report it returned before the arguments existed, any other
configuration is written into the report, and an impossible one is refused before a world is
generated. They measure nothing. No rate computed here is a result, and none is asserted.
"""
import contextlib
import importlib.util
import io
import json
import math
import unittest
import warnings
from unittest import mock

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import benchmark as B
    from lab import engine as G
    from lab import policy as P
    from lab import search, worlds
    from lab.__main__ import main
    from lab.canonical import digest
    from lab.spec import compute_id, lookback_rows, maturity_rows, normalize

NEEDS = "lab statistics need: pip install -r requirements-lab.txt"
# What lab.benchmark.run(**PINNED_CALL) returned at BASE 95514f6, the commit before the arguments
# existed, without elapsed_s. Regenerate only together with a deliberate change of the default
# results: json.dumps(report, sort_keys=True, separators=(",", ":")).
PINNED_CALL = {"suite": "dev", "sims": 3, "kinds": ("null_garch", "linear"), "betas": (0.12,)}
PINNED = json.loads("""
{"alpha":0.05,"benchmark":"btc-lab/benchmark/1","bootstrap_reps":399,
"cells":{"linear@0.12":{"procedures":{"bootstrap_max_t":{"any_false":{"ci95":[5.551115123125783e-17,
0.5614970317550454],"k":0,"n":3,"rate":0.0},"any_true":{"ci95":[0.2076596008020477,
0.9385080552796037],"k":2,"n":3,"rate":0.6666666666666666},"mean_false":0.0},
"by_hac":{"any_false":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,"n":3,"rate":0.0},
"any_true":{"ci95":[0.06149194472039621,0.7923403991979522],"k":1,"n":3,
"rate":0.3333333333333333},"mean_false":0.0},
"holm_batch":{"any_false":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,"n":3,
"rate":0.0},"any_true":{"ci95":[0.06149194472039621,0.7923403991979522],"k":1,"n":3,
"rate":0.3333333333333333},"mean_false":0.0},
"holm_hac":{"any_false":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,"n":3,
"rate":0.0},"any_true":{"ci95":[0.2076596008020477,0.9385080552796037],"k":2,"n":3,
"rate":0.6666666666666666},"mean_false":0.0},"naive_hac":{"any_false":{"ci95":[0.4385029682449546,
1.0],"k":3,"n":3,"rate":1.0},"any_true":{"ci95":[0.4385029682449546,1.0],"k":3,"n":3,"rate":1.0},
"mean_false":5.333333333333333},"naive_iid":{"any_false":{"ci95":[0.4385029682449546,1.0],"k":3,
"n":3,"rate":1.0},"any_true":{"ci95":[0.4385029682449546,1.0],"k":3,"n":3,"rate":1.0},
"mean_false":37.666666666666664},"shift_null":{"any_false":{"ci95":[5.551115123125783e-17,
0.5614970317550454],"k":0,"n":3,"rate":0.0},"any_true":{"ci95":[0.2076596008020477,
0.9385080552796037],"k":2,"n":3,"rate":0.6666666666666666},"mean_false":0.0},
"sign_flip":{"any_false":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,"n":3,
"rate":0.0},"any_true":{"ci95":[0.06149194472039621,0.7923403991979522],"k":1,"n":3,
"rate":0.3333333333333333},"mean_false":0.0},
"sign_flip_at_0.10":{"any_false":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,"n":3,
"rate":0.0},"any_true":{"ci95":[0.06149194472039621,0.7923403991979522],"k":1,"n":3,
"rate":0.3333333333333333},"mean_false":0.0},
"sign_flip_per_decision":{"any_false":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,
"n":3,"rate":0.0},"any_true":{"ci95":[0.06149194472039621,0.7923403991979522],"k":1,"n":3,
"rate":0.3333333333333333},"mean_false":0.0},
"wild_per_bar":{"any_false":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,"n":3,
"rate":0.0},"any_true":{"ci95":[0.4385029682449546,1.0],"k":3,"n":3,"rate":1.0},
"mean_false":0.0}},"reserve":{"all_winners":{"contradicted":{"ci95":[5.551115123125783e-17,
0.5614970317550454],"k":0,"n":3,"rate":0.0},"inconclusive":{"ci95":[0.06149194472039621,
0.7923403991979522],"k":1,"n":3,"rate":0.3333333333333333},
"median_explore_estimate":0.0064049637028345385,"median_reserve_estimate":0.00639865025284256,
"n":3,"replicated":{"ci95":[0.2076596008020477,0.9385080552796037],"k":2,"n":3,
"rate":0.6666666666666666}},"promoted_true":{"contradicted":{"ci95":[0.0,0.7934506856227626],
"k":0,"n":1,"rate":0.0},"inconclusive":{"ci95":[0.0,0.7934506856227626],"k":0,"n":1,"rate":0.0},
"median_explore_estimate":0.009158574737884595,"median_reserve_estimate":0.00639865025284256,
"n":1,"replicated":{"ci95":[0.20654931437723745,1.0],"k":1,"n":1,"rate":1.0}}},"sims":3,
"single_test_size":{"batch_means_t":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,
"n":3,"rate":0.0},"hac_normal":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,"n":3,
"rate":0.0},"iid":{"ci95":[0.4385029682449546,1.0],"k":3,"n":3,"rate":1.0}},
"winner_abs_t_median":3.4533547897492944},
"null_garch@0":{"procedures":{"bootstrap_max_t":{"any_false":{"ci95":[0.06149194472039621,
0.7923403991979522],"k":1,"n":3,"rate":0.3333333333333333},
"any_true":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,"n":3,"rate":0.0},
"mean_false":0.3333333333333333},"by_hac":{"any_false":{"ci95":[5.551115123125783e-17,
0.5614970317550454],"k":0,"n":3,"rate":0.0},"any_true":{"ci95":[5.551115123125783e-17,
0.5614970317550454],"k":0,"n":3,"rate":0.0},"mean_false":0.0},
"holm_batch":{"any_false":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,"n":3,
"rate":0.0},"any_true":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,"n":3,"rate":0.0},
"mean_false":0.0},"holm_hac":{"any_false":{"ci95":[5.551115123125783e-17,0.5614970317550454],
"k":0,"n":3,"rate":0.0},"any_true":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,"n":3,
"rate":0.0},"mean_false":0.0},"naive_hac":{"any_false":{"ci95":[0.4385029682449546,1.0],"k":3,
"n":3,"rate":1.0},"any_true":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,"n":3,
"rate":0.0},"mean_false":5.666666666666667},"naive_iid":{"any_false":{"ci95":[0.4385029682449546,
1.0],"k":3,"n":3,"rate":1.0},"any_true":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,
"n":3,"rate":0.0},"mean_false":39.0},"shift_null":{"any_false":{"ci95":[5.551115123125783e-17,
0.5614970317550454],"k":0,"n":3,"rate":0.0},"any_true":{"ci95":[5.551115123125783e-17,
0.5614970317550454],"k":0,"n":3,"rate":0.0},"mean_false":0.0},
"sign_flip":{"any_false":{"ci95":[0.06149194472039621,0.7923403991979522],"k":1,"n":3,
"rate":0.3333333333333333},"any_true":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,
"n":3,"rate":0.0},"mean_false":0.3333333333333333},
"sign_flip_at_0.10":{"any_false":{"ci95":[0.06149194472039621,0.7923403991979522],"k":1,"n":3,
"rate":0.3333333333333333},"any_true":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,
"n":3,"rate":0.0},"mean_false":0.3333333333333333},
"sign_flip_per_decision":{"any_false":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,
"n":3,"rate":0.0},"any_true":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,"n":3,
"rate":0.0},"mean_false":0.0},"wild_per_bar":{"any_false":{"ci95":[5.551115123125783e-17,
0.5614970317550454],"k":0,"n":3,"rate":0.0},"any_true":{"ci95":[5.551115123125783e-17,
0.5614970317550454],"k":0,"n":3,"rate":0.0},"mean_false":0.0}},
"reserve":{"all_winners":{"contradicted":{"ci95":[0.06149194472039621,0.7923403991979522],"k":1,
"n":3,"rate":0.3333333333333333},"inconclusive":{"ci95":[0.2076596008020477,0.9385080552796037],
"k":2,"n":3,"rate":0.6666666666666666},"median_explore_estimate":0.005398057373553709,
"median_reserve_estimate":-0.0031071811988616542,"n":3,
"replicated":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,"n":3,"rate":0.0}},
"promoted_false":{"contradicted":{"ci95":[0.20654931437723745,1.0],"k":1,"n":1,"rate":1.0},
"inconclusive":{"ci95":[0.0,0.7934506856227626],"k":0,"n":1,"rate":0.0},
"median_explore_estimate":0.0034530130929478213,"median_reserve_estimate":-0.00397561104901056,
"n":1,"replicated":{"ci95":[0.0,0.7934506856227626],"k":0,"n":1,"rate":0.0}}},"sims":3,
"single_test_size":{"batch_means_t":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,
"n":3,"rate":0.0},"hac_normal":{"ci95":[5.551115123125783e-17,0.5614970317550454],"k":0,"n":3,
"rate":0.0},"iid":{"ci95":[0.4385029682449546,1.0],"k":3,"n":3,"rate":1.0}},
"winner_abs_t_median":2.3865201897509385}},
"compute_fingerprint":"7b0b9050087b98b6517e08e1a1cfa9ed6cb3bdc90e8dd6682c114210fcc653a7",
"family_size":102,"generator":"grid-v1","rows_explore":2500,"rows_reserve":700,"suite":"dev",
"surrogates":199,"worlds_version":1}
""")
SMALL = {"suite": "dev", "sims": 1, "kinds": ("null_iid",), "reps": 19, "surrogates": 19}


def plain(report):
    """The report as its JSON reader sees it, without the one field that is a clock reading."""
    out = json.loads(json.dumps(report))
    out.pop("elapsed_s")
    return out


def differences(got, want, path="report"):
    """Where two reports differ: keys, text and counts exactly, floats to a relative 1e-9.

    The tolerance covers the last bits of sums and medians, which depend on the processor and
    the numerical library; every count, and so every rate and interval, is compared exactly.
    """
    if isinstance(want, dict) and isinstance(got, dict):
        out = [f"{path}: keys {sorted(set(got) ^ set(want))}"] if set(got) != set(want) else []
        return out + [d for k in sorted(set(got) & set(want))
                      for d in differences(got[k], want[k], f"{path}.{k}")]
    if isinstance(want, list) and isinstance(got, list) and len(got) == len(want):
        return [d for i, (g, w) in enumerate(zip(got, want))
                for d in differences(g, w, f"{path}[{i}]")]
    if type(want) is float and type(got) is float:
        return [] if math.isclose(got, want, rel_tol=1e-9, abs_tol=1e-15) \
            else [f"{path}: {got!r} != {want!r}"]
    return [] if type(got) is type(want) and got == want else [f"{path}: {got!r} != {want!r}"]


def quiet(argv):
    """Run the command line with its output captured; returns what it printed."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        main(argv)
    return out.getvalue()


@unittest.skipUnless(HAVE, NEEDS)
class DefaultIdentityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.one = plain(B.run(**PINNED_CALL))
        with warnings.catch_warnings():
            # Python 3.12 warns when a process that has run threaded numerical code forks.
            warnings.simplefilter("ignore", DeprecationWarning)
            cls.two = plain(B.run(**PINNED_CALL, workers=2))

    def test_default_report_is_the_report_from_before_the_arguments_existed(self):
        if P.compute_fingerprint() != PINNED["compute_fingerprint"]:
            self.skipTest("the compute path changed after the pinned report was produced: "
                          "regenerate PINNED in tests/test_lab_benchmark_params.py")
        for workers, report in ((1, self.one), (2, self.two)):
            self.assertEqual(differences(report, PINNED), [], f"workers={workers}")

    def test_default_report_has_the_old_keys_and_no_configuration_block(self):
        self.assertEqual(set(self.one), set(PINNED))
        self.assertNotIn("configuration", self.one)
        self.assertEqual((self.one["rows_explore"], self.one["rows_reserve"],
                          self.one["family_size"], self.one["generator"]),
                         (2500, 700, 102, search.GRID_VERSION))

    def test_number_of_workers_does_not_change_the_report(self):
        self.assertEqual(self.one, self.two)

    def test_defaults_written_out_are_the_default(self):
        explicit = B.run(**PINNED_CALL, rows_explore=2500, rows_reserve=700, horizons=[7, 28],
                         family="grid", family_size=102)
        self.assertEqual(plain(explicit), self.one)

    def test_task_without_the_new_field_is_the_default_world(self):
        old = ("null_garch", 1000, 0.0, 99, 49)
        self.assertEqual(B.one_world(old), B.one_world(old + (B._DEFAULT,)))
        self.assertEqual(B._DEFAULT, (B.N_EXPLORE, B.N_TOTAL, (7, 28), "grid", None))

    def test_same_rules_through_the_other_generator_give_the_same_cells(self):
        # One tier of the windows family is the grid under another name: the parametrised path
        # must reproduce every number of the default path and still be recorded as different.
        report = plain(B.run(**PINNED_CALL, family="windows", family_size=102))
        self.assertEqual(report["cells"], self.one["cells"])
        self.assertNotEqual(report["generator"], self.one["generator"])
        self.assertEqual(report["configuration"]["windows"], [90])

    def test_compute_fingerprint_does_not_cover_the_benchmark(self):
        self.assertNotIn("benchmark.py", P.COMPUTE_PATH)
        self.assertEqual(self.one["compute_fingerprint"], P.compute_fingerprint())


@unittest.skipUnless(HAVE, NEEDS)
class ConfigurationRecordTest(unittest.TestCase):
    def test_non_default_configuration_is_recorded_completely(self):
        with mock.patch.object(worlds, "make_world", wraps=worlds.make_world) as made:
            report = B.run(**SMALL, rows_explore=700, rows_reserve=500, horizons=(7, 56))
        # Same generator and stream as every other world: only the length differs.
        made.assert_called_once_with("null_iid", 1000, 1200, 0.0)
        self.assertEqual((report["rows_explore"], report["rows_reserve"], report["family_size"],
                          report["generator"]), (700, 500, 102, search.GRID_VERSION))
        specs = B.grid_specs((7, 56))
        self.assertEqual(report["configuration"], {
            "rows_explore": 700, "rows_reserve": 500, "horizons": [7, 56], "family": "grid",
            "family_size": 102, "generator": search.GRID_VERSION,
            "family_sha256": digest(specs), "single_test": "f3 z90>0 h56",
            "reserve_labels": {"7": 69, "56": 6}, "reserve_labels_needed": 8})
        self.assertEqual(sorted({n["target"]["horizon"] for n in specs}), [7, 56])
        self.assertEqual(report["cells"]["null_iid@0"]["sims"], 1)
        json.dumps(report)

    def test_two_configurations_never_share_a_description(self):
        seen = {}
        for kw in ({}, {"rows_explore": 700}, {"rows_explore": 1200}, {"rows_reserve": 900},
                   {"horizons": (56, 90)}, {"horizons": (28, 7)}, {"horizons": (7, 28, 56, 90)},
                   {"family": "windows", "family_size": 102},
                   {"family": "windows", "family_size": 1020}):
            args = {"rows_explore": 2500, "rows_reserve": 700, "horizons": (7, 28),
                    "family": "grid", "family_size": None, "surrogates": 199, **kw}
            setup, described = B._configure(**args)
            self.assertEqual(setup == B._DEFAULT, not kw)
            seen.setdefault(json.dumps(described, sort_keys=True), []).append(kw)
        self.assertEqual([len(v) for v in seen.values()], [1] * 9)

    def test_each_missing_configuration_runs_end_to_end_and_names_itself(self):
        # Items 1-3 of "Validation not run" in docs/lab/HANDOFF.md, one world each. The cells are
        # checked for presence only.
        for kw, expect in (
                ({"horizons": (56, 90)}, {"horizons": [56, 90], "single_test": "f3 z90>0 h90"}),
                ({"rows_explore": 700}, {"rows_explore": 700, "rows_reserve": 700}),
                ({"rows_explore": 1200}, {"rows_explore": 1200, "rows_reserve": 700}),
                ({"family": "windows", "family_size": 1020},
                 {"family": "windows", "family_size": 1020,
                  "generator": f"{B.WINDOWS_VERSION}+{search.GRID_VERSION}"})):
            with self.subTest(kw):
                report = B.run(**SMALL, **kw)
                recorded = report["configuration"]
                self.assertEqual({k: recorded[k] for k in expect}, expect)
                self.assertEqual(report["family_size"], recorded["family_size"])
                self.assertEqual(set(report["cells"]["null_iid@0"]["procedures"]),
                                 set(B.PROCEDURES))

    def test_reserve_that_cannot_conclude_is_allowed_and_visible(self):
        # 700 reserve rows hold five non-overlapping 90-bar labels and a reserve check needs
        # eight, so the check is inconclusive by construction. That is a fact about the sample,
        # recorded in the report, and not an invalid argument.
        _, described = B._configure(2500, 700, (56, 90), "grid", None, 199)
        self.assertEqual((described["reserve_labels"], described["reserve_labels_needed"]),
                         ({"56": 10, "90": 5}, B.RESERVE_LABELS))
        spec = next(n for n in B.grid_specs((56, 90)) if n["title"] == "f3 z90>0 h90")
        ds, _ = worlds.make_world("null_iid", 1000, 3200, 0.0)
        self.assertEqual(B.reserve_outcome(spec, ds, 1.0, 0.05), ("inconclusive", 0.0))


@unittest.skipUnless(HAVE, NEEDS)
class FamilyTest(unittest.TestCase):
    def test_default_family_is_the_grid_and_is_built_once(self):
        grid = B.grid_specs()
        self.assertIs(B.grid_specs((7, 28), "grid", None), grid)
        self.assertIs(B.grid_specs([7, 28]), grid)
        self.assertEqual([compute_id(n) for n in grid],
                         [compute_id(normalize(s)) for s in search.grid("BENCH", "world")])

    def test_windows_family_repeats_the_grid_without_repeating_a_rule(self):
        grid, wide = B.grid_specs(), B.grid_specs((7, 28), "windows", 1020)
        self.assertEqual((len(wide), len({n["title"] for n in wide}),
                          len({compute_id(n) for n in wide})), (1020, 1020, 1020))
        self.assertEqual([compute_id(n) for n in wide[:102]], [compute_id(n) for n in grid])
        full = B.grid_specs((7, 28), "windows", 102 * len(B.WINDOWS))
        self.assertEqual(len({compute_id(n) for n in full}), 1224)
        for tier in range(len(B.WINDOWS)):
            block = full[102 * tier:102 * (tier + 1)]
            self.assertEqual({n["extensions"]["window"] for n in block}, {B.WINDOWS[tier]})
            # A tier keeps what the truth labels read: variant and sources, rule for rule.
            self.assertEqual([(n["extensions"]["variant"], n["extensions"]["sources"],
                               n["target"]["horizon"]) for n in block],
                             [(n["extensions"]["variant"], n["extensions"]["sources"],
                               n["target"]["horizon"]) for n in grid])
        self.assertEqual({n["provenance"]["generator"] for n in full},
                         {f"{B.WINDOWS_VERSION}+{search.GRID_VERSION}"})
        self.assertEqual(max(lookback_rows(n) for n in full), 169 + 10)

    def test_windows_tier_renames_and_recomputes_every_rule(self):
        tier = B.grid_specs((7, 28), "windows", 306)[204:]             # the 120-row tier
        by = {n["title"]: n for n in tier}
        self.assertEqual([t for t in by if t.startswith("f3 ") and t.endswith(" h7")],
                         ["f3 z120>0 h7", "f3 z40>0 h7", "f3 rank120>0.8 h7", "f3 |z120|>1 h7",
                          "f3 z120 lag10>0 h7", "f3 z120>0 in regime h7"])
        self.assertEqual(by["f3 z40>0 h7"]["features"][0]["transforms"], [{"op": "zscore", "w": 40}])
        self.assertEqual(by["f3 z120 lag10>0 h7"]["features"][0]["transforms"],
                         [{"op": "zscore", "w": 120}, {"op": "lag", "k": 10}])
        self.assertEqual([f["transforms"] for f in by["f2*f4 z120 product>0 h28"]["features"]],
                         [[{"op": "zscore", "w": 120}]] * 2)
        self.assertIn("f3 z120>0 h7 is related", by["f3 z120>0 h7"]["hypothesis"]["statement"])
        linear = {"sources": ["f2"], "effect": "linear"}
        self.assertEqual(B.label(by["f2 z120>0 h7"], linear), "true")
        self.assertEqual(B.label(by["f2 |z120|>1 h7"], linear), "false")
        self.assertEqual(B.label(by["f0 rank120>0.8 h7"], {"sources": ["f0"], "effect": "ushape"}),
                         "ambiguous")
        self.assertEqual(B.label(by["f2*f4 z120 product>0 h28"],
                                 {"sources": ["f2", "f4"], "effect": "interaction"}), "true")

    def test_horizons_reach_every_rule_and_the_single_test(self):
        specs = B.grid_specs((56, 90), "windows", 204)
        self.assertEqual([sum(n["target"]["horizon"] == h for n in specs) for h in (56, 90)],
                         [102, 102])
        self.assertEqual(sum(n["title"] == B._single((56, 90)) for n in specs), 1)
        self.assertEqual(B._single(B.HORIZONS), "f3 z90>0 h28")


@unittest.skipUnless(HAVE, NEEDS)
class ValidationTest(unittest.TestCase):
    def refused(self, message, **kw):
        """run() raises ValueError with this message and generates no world."""
        with mock.patch.object(worlds, "make_world") as made:
            with self.assertRaisesRegex(ValueError, message):
                B.run(**{**SMALL, **kw})
        made.assert_not_called()

    def test_horizon_longer_than_the_reserve_can_mature(self):
        # A reserve decision needs a purge of one maturity (91 rows at 90 bars) before it and
        # its own maturity after it: 183 rows hold exactly one.
        self.refused("horizon 90 cannot mature in rows_reserve=182", rows_reserve=182,
                     horizons=(7, 90))
        self.refused("horizon 28 cannot mature", rows_reserve=58)
        setup, described = B._configure(2500, 183, (7, 90), "grid", None, 19)
        self.assertEqual((setup[1], described["reserve_labels"]), (2683, {"7": 23, "90": 0}))

    def test_formula_for_reserve_rows_is_the_engines(self):
        ds, _ = worlds.make_world("null_iid", 1000, 2500 + 183, 0.0)
        spec = next(n for n in B.grid_specs((7, 90)) if n["title"] == "f3 z90>0 h90")
        valid = G.compute(spec, ds)["valid"][2500 + maturity_rows(spec):]
        self.assertEqual(int(valid.sum()), 1)

    def test_fewer_exploration_rows_than_the_longest_window_needs(self):
        # Longest reach in the grid: a 90-row z-score (89) lagged 10, then 29 rows for a 28-bar
        # label, then the 100 decisions below which a rule is not tested.
        self.refused("rows_explore=227 is too short for 'f0 z90 lag10>0 h28'.*228 rows",
                     rows_explore=227)
        self.refused("rows_explore=289 is too short for 'f0 z90 lag10>0 h90'", rows_explore=289,
                     horizons=(90,))
        self.refused("rows_explore=287 is too short for 'f0 z150 lag10>0 h28'",
                     rows_explore=287, family="windows", family_size=1020)
        self.refused("rows_explore must be a positive integer", rows_explore=0)
        self.refused("rows_explore must be a positive integer", rows_explore=700.0)
        self.refused("rows_reserve must be a positive integer", rows_reserve=True)

    def test_formula_for_exploration_rows_is_the_engines(self):
        spec = next(n for n in B.grid_specs() if n["title"] == "f0 z90 lag10>0 h28")
        self.assertEqual((lookback_rows(spec), maturity_rows(spec)), (99, 29))
        ds, _ = worlds.make_world("null_iid", 1000, 228 + 700, 0.0)
        self.assertEqual(int(G.compute(spec, B._head(ds, 228))["valid"].sum()), B.MIN_ROWS)

    def test_exploration_rows_too_few_for_the_circular_shifts(self):
        # shift_null draws its surrogates without replacement among the 397 - 2 * 99 shifts that
        # stay 99 rows from either end of 397 returns: one row fewer leaves 198 for 199 draws.
        self.refused("rows_explore=397 is too short for 199 circular shifts.*398 rows",
                     rows_explore=397, surrogates=199)
        report = B.run(**{**SMALL, "surrogates": 199}, rows_explore=398)
        self.assertEqual(report["surrogates"], 199)

    def test_empty_family(self):
        self.refused("empty family", horizons=())
        self.refused("empty family", family="windows", family_size=0)
        self.refused("empty family", family="windows")

    def test_family_that_does_not_exist(self):
        self.refused("unknown family 'lattice'", family="lattice")
        self.refused("unknown family", family=[{"title": "a spec"}])
        self.refused("whole tiers of 102 configurations.*up to 1224; 1000 is not one",
                     family="windows", family_size=1000)
        self.refused("whole tiers", family="windows", family_size=1326)
        self.refused("whole tiers of 51 configurations.*up to 612; 100 is not one",
                     family="windows", family_size=100, horizons=(7,))
        self.refused("the grid family has 102 configurations", family_size=1020)
        self.refused("family_size must be an integer", family="windows", family_size="1020")

    def test_horizons_that_are_not_a_set_of_bars(self):
        self.refused("distinct positive integers", horizons=(7, 7))
        self.refused("distinct positive integers", horizons=(0, 28))
        self.refused("distinct positive integers", horizons=(7.0, 28))

    def test_smallest_accepted_configuration_runs(self):
        # The limits above are the real ones: one row more than refused completes a world.
        report = B.run(**{**SMALL, "kinds": ("null_iid", "linear")}, betas=(0.12,),
                       rows_explore=228, rows_reserve=59)
        self.assertEqual(report["configuration"]["reserve_labels"], {"7": 6, "28": 0})
        self.assertEqual(set(report["cells"]), {"null_iid@0", "linear@0.12"})


@unittest.skipUnless(HAVE, NEEDS)
class CommandLineTest(unittest.TestCase):
    def test_benchmark_without_new_options_makes_the_old_call(self):
        with mock.patch.object(B, "run", return_value={"cells": {}}) as run:
            quiet(["benchmark", "--sims", "5", "--null-sims", "7", "--kinds", "null_iid",
                   "--workers", "2"])
        run.assert_called_once_with("dev", 5, 7, ["null_iid"], key=None, workers=2)

    def test_new_options_reach_run(self):
        with mock.patch.object(B, "run", return_value={"cells": {}}) as run:
            quiet(["benchmark", "--rows-explore", "700", "--rows-reserve", "910", "--horizons",
                   "56", "90", "--family", "windows", "--family-size", "1020"])
        run.assert_called_once_with("dev", 200, None, None, key=None, workers=1,
                                    rows_explore=700, rows_reserve=910, horizons=[56, 90],
                                    family="windows", family_size=1020)

    def test_command_line_report_names_its_configuration(self):
        printed = json.loads(quiet(["benchmark", "--sims", "1", "--kinds", "null_iid",
                                    "--rows-explore", "1200"]))
        self.assertEqual(printed["configuration"]["rows_explore"], 1200)

    def test_invalid_configuration_fails_on_the_command_line(self):
        with self.assertRaisesRegex(ValueError, "cannot mature"):
            quiet(["benchmark", "--sims", "1", "--rows-reserve", "40"])

    def test_other_subcommands_do_not_take_the_new_options(self):
        for argv in (["adaptive", "--rows-explore", "700"], ["centring", "--horizons", "56"],
                     ["adaptive", "--family", "windows"]):
            with self.assertRaises(SystemExit):
                quiet(argv)
        with mock.patch.object(B, "adaptive_experiment", return_value={}) as adaptive:
            quiet(["adaptive", "--sims", "3"])
        adaptive.assert_called_once_with(3, workers=1, suite="dev", key=None)


if __name__ == "__main__":
    unittest.main()
