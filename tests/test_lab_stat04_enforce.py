"""STAT-04 P8: a refused trial or family cannot yield a promotion or a reserve verdict.

Three parts. (1) What the engine does at BASE, with no wrapper. (2) The wrapper `lab.stat04_enforce.Guard`
around the unmodified engine. (3) `docs/lab/results/stat04/enforcement.patch`, applied to a copy of `lab/`
in a temporary directory and run there; the repository itself stays unpatched.

The laboratory is the fixture of the engine's own tests (`lab.worlds` world `linear`, seed 7, 2 000 rows):
one synthetic dataset, no rate is estimated. Matrices are fabricated and say so.
"""
import copy
import importlib.util
import inspect
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import campaign as C
    from lab import engine as G
    from lab import inference as I
    from lab import stat04 as A
    from lab import stat04_enforce as X
    from lab import stat04_fixtures as F
    from lab.access import AccessError

NEEDS = "lab statistics need: pip install -r requirements-lab.txt"
ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "docs" / "lab" / "results" / "stat04" / "enforcement.patch"
HOLD = "inference not admitted or admission missing"          # the hold of I1 commit 352506a
VERDICTS = ("replicated", "contradicted")


def codes(answer):
    return sorted({r.split(":")[0] for r in answer["reasons"]})


class Laboratory(unittest.TestCase):
    def laboratory(self, sign=None, evaluate=True):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        ledger, explorer, evaluator, specs = X._laboratory(Path(tmp.name), sign=sign)
        self.addCleanup(ledger.close)
        self.vault = Path(tmp.name) / "vault"
        if evaluate:
            explorer.run_all(specs)
            explorer.evaluate_family("FAM")
        return ledger, explorer, evaluator, specs

    def cell(self, explorer):
        """The family coordinates of the laboratory's family, as the engine ran it."""
        return X.decision_admission(explorer, "FAM", X.Binding())["family"]["coords"]

    def candidates(self, explorer):
        """Trials whose adjusted p-value passes the family level: the ones a decision is about."""
        ev = explorer.ledger.families["FAM"]["evaluation"]
        alpha = explorer.policy["exploration"]["promotion_alpha"]
        return [r["trial_key"] for r in ev["trials"] if r["p_sign_flip"] <= alpha]


@unittest.skipUnless(HAVE, NEEDS)
class BaseEngineTest(Laboratory):
    """What the engine at BASE does about admission, established before anything is wrapped."""

    def test_the_core_reads_no_matrix_and_this_task_did_not_touch_it(self):
        for module in (G, C, I):
            source = inspect.getsource(module)
            for word in ("stat04", "stat02", "admissibility", "load_matrix"):
                self.assertNotIn(word, source, module.__name__)
        self.assertEqual(list(inspect.signature(G.Engine.__init__).parameters), ["self", "ledger", "broker", "policy"])

    def test_admitted_in_a_trial_record_is_run_time_eligibility(self):
        ledger, explorer, _, specs = self.laboratory()
        ds, _ = explorer.broker.dataset(specs[0]["data"]["dataset"])
        seen = set()
        for key in ledger.families["FAM"]["trials"]:
            trial = ledger.trials[key]
            result = trial["result"]["result"]
            described = X.describe_trial(trial["spec"], ds, G.compute(trial["spec"], ds))
            self.assertEqual(result["admitted"], described["eligible"])       # the registry predicate, nothing else
            self.assertEqual(result["admission"], described["reasons"])
            self.assertEqual("not_admitted" in result["flags"], not result["admitted"])
            seen.add(result["admitted"])
            # and for the same trial the validated lookup, with the evidence that exists at BASE, refuses
            self.assertFalse(X.trial_admission(X.Binding(), trial["spec"], ds, G.compute(trial["spec"], ds))["admitted"])
        self.assertEqual(seen, {True, False})

    def test_base_promotes_and_confirms_on_eligibility_alone(self):
        ledger, explorer, evaluator, _ = self.laboratory()
        admission = X.decision_admission(explorer, "FAM", X.Binding())
        self.assertEqual(admission["family"]["status"], "eligible_not_validated")
        self.assertFalse(any(a["admitted"] for a in admission["trials"].values()))
        decision = explorer.decide("FAM")                                    # the unmodified engine, no wrapper
        self.assertGreaterEqual(len(decision["promoted"]), 1)
        self.assertEqual(decision["grade"], "E2")
        for key in decision["promoted"]:                                     # promoted although STAT-04 refuses it
            self.assertIsNotNone(X.refusal(admission, key))
            self.assertIs(ledger.trials[key]["result"]["result"]["admitted"], True)
        candidate = explorer.freeze(decision["promoted"][0])["body"]["candidate"]
        self.assertEqual(evaluator.reserve_check(candidate, self.vault)["outcome"], "replicated")

    def test_the_hold_of_352506a_is_about_the_recorded_flag(self):
        ledger, explorer, _, _ = self.laboratory()
        passing = self.candidates(explorer)
        trials = copy.deepcopy(ledger.trials)
        for i, key in enumerate(passing):
            result = trials[key]["result"]["result"]
            if i % 2:
                result.pop("admitted")
            else:
                result["admitted"] = False
        with X._swapped(ledger, "trials", trials):
            decision = explorer.decide("FAM")
        self.assertEqual(decision["promoted"], [])
        self.assertEqual({h["reason"] for h in decision["held"]}, {HOLD})
        self.assertEqual(len(decision["held"]), len(passing))


@unittest.skipUnless(HAVE, NEEDS)
class GuardTest(Laboratory):
    """The wrapper: through the unmodified engine, a refused admission yields no promotion and no verdict."""

    def unusable(self, explorer):
        """Bindings that must admit nothing, with the first ground the family answer has to name."""
        good = X.fabricated_binding(self.cell(explorer))
        matrix = A.build([F.dump(F.measurement(F.product()))])
        edited = copy.deepcopy(matrix)
        edited["single"]["points"][0]["contribution"]["two_sided"] = "failed"
        stale = dict(matrix_of=good)
        return {"no binding": (None, "matrix_absent"),
                "no matrix": (X.Binding(), "matrix_absent"),
                "an empty matrix": (X.Binding({}), "matrix_malformed"),
                "a missing file": (X.Binding(self.vault / "absent.json"), "matrix_absent"),
                "a void build": (X.Binding(A.build([b"{"])), "matrix_void"),
                "a matrix edited by hand": (X.Binding(edited, F.METHOD, F.CODE, F.PROTOCOL), "matrix_edited"),
                "a matrix of another method": (X.Binding(good.matrix, X.BASE_METHOD_ID, None, F.PROTOCOL),
                                               "stale_method"),
                "a matrix of another code": (X.Binding(good.matrix, X.FABRICATED, "7" * 64, F.PROTOCOL), "stale_code"),
                "a matrix of another protocol": (X.Binding(good.matrix, X.FABRICATED, F.CODE, "d" * 40),
                                                 "stale_protocol"),
                "no protocol declared": (X.Binding(good.matrix, X.FABRICATED, F.CODE), "stale_protocol"),
                "an adapter that fails": (dataclass_replace(good, describe_family=lambda *a: 1 / 0), "not_described"),
                "an object that is not a matrix": (X.Binding(stale), "matrix_malformed")}

    def test_without_a_usable_matrix_nothing_is_promoted_and_nothing_can_be_frozen(self):
        ledger, explorer, _, _ = self.laboratory()
        passing = self.candidates(explorer)
        self.assertGreaterEqual(len(passing), 2)
        before = copy.deepcopy(ledger.trials)
        for name, (binding, ground) in self.unusable(explorer).items():
            with self.subTest(name):
                decision, admission = X.Guard(explorer, binding).decide("FAM")
                self.assertEqual((decision["promoted"], decision["grade"]), ([], None))
                self.assertEqual(sorted(h["trial_key"] for h in decision["held"]), sorted(passing))
                self.assertEqual({h["reason"] for h in decision["held"]}, {HOLD})
                self.assertEqual(admission["family"]["status"], "eligible_not_validated")
                self.assertIn(ground, codes(admission["family"]))
                self.assertEqual(ledger.families["FAM"]["decision"]["promoted"], [])     # the engine recorded it
                for key in passing:
                    with self.assertRaises(ValueError):
                        explorer.freeze(key)
        self.assertEqual(ledger.candidates, {})
        self.assertEqual(ledger.trials, before)                # the wrapper edited no stored record
        self.assertIs(I.REGISTRY["causal_block"], X._BASE)

    def test_a_refused_reserve_check_is_never_a_verdict(self):
        ledger, explorer, evaluator, _ = self.laboratory()
        decision = explorer.decide("FAM")                      # a candidate the unguarded engine promoted
        candidate = explorer.freeze(decision["promoted"][0])["body"]["candidate"]
        bindings = self.unusable(explorer)
        outcomes = []
        for name in ("no matrix", "a void build", "a matrix of another method", "a matrix edited by hand"):
            public, answer = X.Guard(evaluator, bindings[name][0]).reserve_check(candidate, self.vault)
            outcomes.append(public["outcome"])
            self.assertNotIn(public["outcome"], VERDICTS, name)
            if answer is not None:
                self.assertEqual((answer["admitted"], answer["use"]), (False, "one_sided"))
        self.assertEqual(outcomes, ["inconclusive", "inconclusive", "denied", "denied"])   # two looks, then the budget
        self.assertEqual([a["outcome"] for a in ledger.access], outcomes)
        self.assertIs(I.REGISTRY["causal_block"], X._BASE)
        with self.assertRaises(AccessError):                   # the engine's own role rule still applies
            X.Guard(explorer, None).reserve_check(candidate, self.vault)
        self.assertIs(I.REGISTRY["causal_block"], X._BASE)     # restored after an exception as well

    def test_a_validated_family_and_trial_are_promoted_exactly_as_base_promotes(self):
        """Positive control: the refusals above come from the matrix, not from the wrapper."""
        _, plain, _, _ = self.laboratory()
        base = plain.decide("FAM")
        ledger, explorer, evaluator, _ = self.laboratory()
        binding = X.fabricated_binding(self.cell(explorer))
        self.assertIn("fabricated", binding.method_id)
        decision, admission = X.Guard(explorer, binding).decide("FAM")
        self.assertEqual(decision["promoted"], base["promoted"])
        self.assertEqual(decision["held"], base["held"])
        self.assertTrue(admission["family"]["admitted"])
        for key in decision["promoted"]:
            answer = admission["trials"][key]
            self.assertEqual((answer["admitted"], answer["use"]), (True, "two_sided"))     # the grid states no sign
            self.assertTrue(answer["relied_on"])
        candidate = explorer.freeze(decision["promoted"][0])["body"]["candidate"]
        public, answer = X.Guard(evaluator, binding).reserve_check(candidate, self.vault)
        self.assertEqual(public["outcome"], "replicated")
        self.assertEqual((answer["admitted"], answer["use"]), (True, "one_sided"))

    def test_the_family_and_the_trial_are_both_required(self):
        _, explorer, _, _ = self.laboratory()
        cell = self.cell(explorer)
        cases = {"trials validated, family not measured": (X.fabricated_binding(None), "family is eligible_not_validated"),
                 "family validated, trials not measured": (X.fabricated_binding(cell, classes=()), "single test for"),
                 "family validated, another horizon": (X.fabricated_binding(cell, horizon=28), "single test for"),
                 "family validated in another cell": (X.fabricated_binding(dict(cell, bars=cell["bars"] * 4)),
                                                      "family is eligible_not_validated")}
        for name, (binding, fragment) in cases.items():
            with self.subTest(name):
                decision, admission = X.Guard(explorer, binding).decide("FAM")
                self.assertEqual(decision["promoted"], [])
                self.assertEqual({h["reason"] for h in decision["held"]}, {HOLD})
                for key in self.candidates(explorer):
                    self.assertIn(fragment, X.refusal(admission, key))

    def test_two_sided_evidence_promotes_no_directional_hypothesis_and_confirms_nothing(self):
        # a family whose hypotheses state a direction asks for one-sided use
        _, plain, _, _ = self.laboratory(sign="+")
        base = plain.decide("FAM")
        self.assertGreaterEqual(len(base["promoted"]), 1)
        _, explorer, _, _ = self.laboratory(sign="+")
        cell = self.cell(explorer)
        two_only = X.fabricated_binding(cell, one_sided=False)
        decision, admission = X.Guard(explorer, two_only).decide("FAM")
        self.assertEqual(decision["promoted"], [])
        self.assertTrue(admission["family"]["admitted"])
        for key in self.candidates(explorer):
            self.assertEqual((admission["trials"][key]["use"], admission["trials"][key]["admitted"]),
                             ("one_sided", False))
        decision, _ = X.Guard(explorer, X.fabricated_binding(cell, two_sided=False)).decide("FAM")
        self.assertEqual(decision["promoted"], base["promoted"])            # one-sided evidence serves a direction
        # a family without a stated direction is promoted on two-sided evidence, and its reserve check,
        # which is one-sided, is still refused
        ledger, explorer, evaluator, _ = self.laboratory()
        two_only = X.fabricated_binding(self.cell(explorer), one_sided=False)
        decision, _ = X.Guard(explorer, two_only).decide("FAM")
        self.assertGreaterEqual(len(decision["promoted"]), 1)
        candidate = explorer.freeze(decision["promoted"][0])["body"]["candidate"]
        public, answer = X.Guard(evaluator, two_only).reserve_check(candidate, self.vault)
        self.assertEqual(public["outcome"], "inconclusive")
        self.assertEqual((answer["use"], answer["admitted"]), ("one_sided", False))
        self.assertEqual(X.use_of({"hypothesis": {"expected_sign": "-"}}), "one_sided")
        self.assertIsNone(X.use_of({"hypothesis": {"expected_sign": "sideways"}}))
        self.assertIsNone(X.use_of({}))

    def test_trials_run_under_the_guard_are_recorded_as_not_admitted(self):
        ledger, explorer, _, specs = self.laboratory(evaluate=False)
        counts, log = X.Guard(explorer, X.Binding()).run_all(specs)
        self.assertEqual(counts, {"completed": len(specs)})
        self.assertTrue(log and not any(a["admitted"] for a in log))
        for key in ledger.families["FAM"]["trials"]:
            result = ledger.trials[key]["result"]["result"]
            self.assertIs(result["admitted"], False)
            self.assertIn("not_admitted", result["flags"])
            self.assertNotEqual(result["verdict"], "unadjusted_signal")
        explorer.evaluate_family("FAM")
        decision = explorer.decide("FAM")                      # the unmodified engine, no view, no wrapper
        self.assertEqual(decision["promoted"], [])
        self.assertTrue(decision["held"])
        self.assertEqual({h["reason"] for h in decision["held"]}, {HOLD})
        self.assertIs(I.REGISTRY["causal_block"], X._BASE)

    def test_random_matrices_never_promote_a_refused_trial(self):
        """Property: whatever the matrix validates, every promoted trial has a validated family and a
        validated single test for its declared use."""
        _, explorer, _, _ = self.laboratory()
        cell = self.cell(explorer)
        granted = refused = 0
        for seed in range(24):
            g = F.rng("enforcement", seed)
            classes = tuple(c for c in A.CLASSES if g.random() < 0.7)
            binding = X.fabricated_binding(cell if g.random() < 0.7 else None, one_sided=bool(g.random() < 0.5),
                                           two_sided=bool(g.random() < 0.7), classes=classes,
                                           horizon=int(g.choice((7, 7, 7, 28))))
            if g.random() < 0.2:
                binding = dataclass_replace(binding, protocol_commit="e" * 40)
            decision, admission = X.Guard(explorer, binding).decide("FAM")
            for key in decision["promoted"]:
                self.assertIsNone(X.refusal(admission, key), (seed, key))
                self.assertTrue(admission["family"]["admitted"] and admission["trials"][key]["admitted"])
            if not admission["family"]["admitted"]:
                self.assertEqual(decision["promoted"], [])
            granted += bool(decision["promoted"])
            refused += not decision["promoted"]
        self.assertGreater(granted, 0)
        self.assertGreater(refused, 0)

    def test_a_refusal_always_has_a_reason_and_anything_missing_refuses(self):
        for admission in (None, {}, {"family": None}, {"family": {"admitted": True}, "trials": {}},
                          {"family": {"admitted": True}, "trials": {"k": None}},
                          {"family": {"admitted": 1, "reasons": []}, "trials": {"k": {"admitted": True}}},
                          {"family": {"admitted": True, "reasons": []}, "trials": {"k": {"admitted": "yes", "reasons": []}}}):
            self.assertTrue(X.refusal(admission, "k"), admission)
        ok = {"family": {"admitted": True, "reasons": []}, "trials": {"k": {"admitted": True, "reasons": []}}}
        self.assertIsNone(X.refusal(ok, "k"))
        self.assertTrue(X.refusal(ok, "another"))
        check = {"admitted": True, "reasons": []}
        gated = X.reserve_gate(object(), None, None, None, check)            # nothing bound, nothing computable
        self.assertEqual(gated["admitted"], False)
        self.assertTrue(gated["reasons"])
        self.assertEqual(check, {"admitted": True, "reasons": []})


def dataclass_replace(binding, **fields):
    import dataclasses
    return dataclasses.replace(binding, **fields)


def apply_patch(target):
    """Apply enforcement.patch inside `target` with git or patch; False if neither tool exists."""
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(Path(target).parent))
    for command in (["git", "apply", str(PATCH)], ["patch", "-p1", "-s", "-i", str(PATCH)]):
        if shutil.which(command[0]) is None:
            continue
        done = subprocess.run(command, cwd=target, env=env, capture_output=True, text=True)
        if done.returncode == 0:
            return True
        raise AssertionError(f"{command[0]} could not apply the patch: {done.stderr[:500]}")
    return False


@unittest.skipUnless(HAVE, NEEDS)
class PatchTest(unittest.TestCase):
    """The unapplied core patch, exercised on a copy of `lab/` in a temporary directory."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.copy = Path(cls.tmp.name) / "copy"
        shutil.copytree(ROOT / "lab", cls.copy / "lab", ignore=shutil.ignore_patterns("__pycache__"))
        cls.applied = apply_patch(cls.copy)

    def demo(self, mode):
        if not self.applied:
            self.skipTest("neither git nor patch is available to apply enforcement.patch")
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
        done = subprocess.run([sys.executable, "-m", "lab.stat04_enforce", "--demo", mode], cwd=self.copy, env=env,
                              capture_output=True, text=True, timeout=600)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        out = json.loads(done.stdout)
        self.assertTrue(out["patched_engine"])                 # the copy ran, not the repository
        return out

    def test_the_repository_is_not_patched_and_the_patch_touches_two_core_files_only(self):
        text = PATCH.read_text("utf-8")
        self.assertEqual([line.split()[1] for line in text.splitlines() if line.startswith("+++ ")],
                         ["b/lab/campaign.py", "b/lab/engine.py"])
        for name in ("engine.py", "campaign.py"):
            self.assertNotIn("stat04", (ROOT / "lab" / name).read_text("utf-8"))
        added = [line[1:] for line in text.splitlines() if line.startswith("+") and not line.startswith("+++")]
        removed = [line[1:] for line in text.splitlines() if line.startswith("-") and not line.startswith("---")]
        self.assertEqual(len(removed), 1)                      # only the signature of Engine.__init__ changes
        self.assertIn("def __init__(self, ledger, broker, policy=None):", removed[0])
        self.assertLessEqual(len(added), 12)
        for call in ("stat04_enforce.decision_admission(engine, family)", "stat04_enforce.refusal(admission, row[\"trial_key\"])",
                     "stat04_enforce.reserve_gate(self, n, ds, series, check)"):
            self.assertTrue(any(call in line for line in added), call)
        with self.assertRaises(TypeError):                     # at BASE the engine has no admission argument
            X.demonstrate("patched")

    def test_the_patched_engine_promotes_nothing_without_a_binding(self):
        out = self.demo("patched")
        self.assertEqual((out["decision"]["promoted"], out["decision"]["grade"]), (0, None))
        self.assertEqual(list(out["decision"]["held_reasons"]), ["admission refused: family is eligible_not_validated"])
        self.assertGreaterEqual(out["decision"]["held"], 2)
        self.assertTrue(out["reserve"].startswith("no candidate"))

    def test_the_patched_engine_promotes_and_confirms_what_a_matrix_validates(self):
        out = self.demo("patched_fabricated")
        base = X.demonstrate("base")
        self.assertEqual(out["decision"], base["decision"])
        self.assertEqual(out["reserve"], "replicated")

    def test_the_patched_reserve_check_refuses_without_one_sided_admission(self):
        out = self.demo("patched_reserve_refused")
        self.assertGreaterEqual(out["decision"]["promoted"], 1)
        self.assertEqual(out["reserve"], "inconclusive")


if __name__ == "__main__":
    unittest.main()
