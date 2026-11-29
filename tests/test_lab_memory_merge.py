"""MEM-01: merging per-worker ledger shards into the evaluator ledger. Synthetic worlds only."""
import itertools
import unittest

try:
    from test_lab_memory import HAVE, Lab, WHO
except ImportError:                                   # run as tests.test_lab_memory_merge
    from tests.test_lab_memory import HAVE, Lab, WHO

if HAVE:
    from lab import campaign as C
    from lab import engine as G
    from lab import search
    from lab.access import Broker
    from lab.ledger import Ledger, LedgerError
    from lab import memory as M
    from lab.ledger_merge import CONFLICT, merge, merge_all, state_digest
    from lab.ledger_tools import summary

FEATURES = ("f1", "f2", "f5")


def clock(day):
    """Deterministic timestamps; one day per ledger keeps genesis records, hence shard ids, distinct."""
    state = {"n": 0}

    def tick():
        state["n"] += 1
        return f"2026-11-{day:02d}T00:00:00.{state['n']:06d}Z"
    return tick


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class MergeTest(Lab):
    def setUp(self):
        super().setUp()
        self.ds_id = self.world("linear", beta=0.2)
        self.specs = search.grid("F", self.ds_id, FEATURES, (7,))
        self.days = itertools.count(1)

    def declare(self, engine, title="one universe"):
        return C.open_family(engine, "F", title, "q?", WHO, "fixed", self.specs)

    def shard(self, name, specs, title="one universe", checks=0):
        """A worker ledger: declares the family, computes a slice, optionally spends reserve looks."""
        path = self.root / f"{name}.jsonl"
        with Ledger(path, fsync=False, clock=clock(next(self.days))) as ledger:
            worker = G.Engine(ledger, Broker(self.root / "explore", "explore"))
            self.declare(worker, title)
            worker.run_all(specs)
            if checks:
                key = self.screen(worker, "F")["promoted"][0]
                candidate = worker.freeze(key)["body"]["candidate"]
                judge = G.Engine(ledger, Broker(self.root / "protected", "evaluate"))
                for _ in range(checks):
                    judge.reserve_check(candidate, self.root / f"vault-{name}")
        return path

    def target(self, name, declare=True):
        explorer, evaluator = self.engines(f"{name}.jsonl", clock(next(self.days)))
        if declare:
            self.declare(explorer)
        return explorer, evaluator

    def three(self):
        s = self.specs                                 # 21 computations, five computed twice
        return [self.shard("s1", s[:10]), self.shard("s2", s[7:16]), self.shard("s3", s[14:])]

    def test_state_is_independent_of_shard_order_and_equals_one_ledger(self):
        shards = self.three()
        single, _ = self.target("single")
        single.run_all(self.specs)
        reference = (single.evaluate_family("F")["trials"], C.decide(single, "F")["promoted"])
        self.assertTrue(reference[1])
        digests = set()
        for i, order in enumerate(itertools.permutations(shards)):
            explorer, _ = self.target(f"t{i}")
            reports = [merge(explorer.ledger, p) for p in order]
            self.assertEqual((sum(r["trials"]["new"] for r in reports),
                              sum(r["trials"]["duplicate"] for r in reports),
                              sum(len(r["conflicts"]) + len(r["violations"]) for r in reports),
                              {r["families"]["matched"] for r in reports}), (21, 5, 0, {1}))
            digests.add(state_digest(explorer.ledger))
            head = explorer.ledger.head()
            again = [merge(explorer.ledger, p) for p in order]          # idempotent
            self.assertEqual({(r["status"], r["appended"]) for r in again}, {("already_merged", 0)})
            self.assertEqual(explorer.ledger.head(), head)
            self.assertEqual(explorer.ledger.family_counts("F")["completed"], 21)
            self.assertEqual((explorer.evaluate_family("F")["trials"],
                              C.decide(explorer, "F")["promoted"]), reference)
            explorer.ledger.verify()
        self.assertEqual(len(digests), 1)
        self.assertEqual(digests, {state_digest(single.ledger)})

    def test_canonical_merge_writes_the_same_bytes_for_any_argument_order(self):
        shards, out = self.three(), []
        for name, order in (("a", shards), ("b", shards[::-1])):
            ledger = Ledger(self.root / f"{name}.jsonl", fsync=False, clock=clock(20))
            self.addCleanup(ledger.close)
            self.declare(G.Engine(ledger, Broker(self.root / "explore", "explore")))
            merge_all(ledger, order)
            out.append((self.root / f"{name}.jsonl").read_bytes())
        self.assertEqual(out[0], out[1])

    def forged(self, name, source, result_sha256="f" * 64, complete=True):
        """A shard holding the first trial of `source`, optionally with another result."""
        records = Ledger(source, writer=False).records()
        start = next(r["body"] for r in records if r["kind"] == "trial_reserved")
        done = next(r["body"] for r in records if r["kind"] == "trial_completed")
        path = self.root / f"{name}.jsonl"
        with Ledger(path, fsync=False, clock=clock(next(self.days))) as ledger:
            ledger.append("family_opened", records[1]["body"])
            ledger.append("trial_reserved", start)
            if complete:
                ledger.append("trial_completed", {**done, "result_sha256": result_sha256})
        return path, start["trial_key"], done

    def test_conflicting_results_are_reported_and_never_resolved_by_arrival(self):
        honest = self.shard("s1", self.specs[:10])
        other, key, done = self.forged("x", honest)
        same, _, _ = self.forged("y", honest, done["result_sha256"])
        digests = set()
        for i, order in enumerate(itertools.permutations([honest, other, same])):
            explorer, _ = self.target(f"t{i}")
            reports = [merge(explorer.ledger, p) for p in order]
            clashes = [c for r in reports for c in r["conflicts"]]
            self.assertEqual(clashes, [{"trial_key": key, "results":
                                        sorted(["f" * 64, done["result_sha256"]])}])
            trial = explorer.ledger.trial(key)
            self.assertEqual((trial["state"], trial["result"]["errors"]), ("invalid", [CONFLICT]))
            self.assertEqual(explorer.ledger.family_counts("F")["completed"], 9)
            digests.add(state_digest(explorer.ledger))
        self.assertEqual(len(digests), 1)

    def test_family_declared_only_in_a_shard_or_twice_differently_is_not_quantified(self):
        explorer, _ = self.target("undeclared", declare=False)
        report = merge(explorer.ledger, self.shard("all", self.specs))
        self.assertEqual(report["families"], {"matched": 0, "unverified": 1, "conflict": 0})
        self.assertEqual(explorer.ledger.families["F"]["body"]["guard"]["status"], "unverified")
        decision = self.screen(explorer, "F")
        self.assertEqual(decision["promoted"], [])
        self.assertTrue(decision["held"] and all("declaration not verified" in h["reason"]
                                                 for h in decision["held"]))
        declared, _ = self.target("declared")
        merge(declared.ledger, self.shard("s1", self.specs))
        clash = merge(declared.ledger, self.shard("s2", self.specs, title="another question"))
        self.assertEqual((clash["families"]["conflict"], len(clash["conflicts"])), (1, 1))
        blocked = self.screen(declared, "F")
        self.assertEqual(blocked["promoted"], [])
        self.assertTrue(all("declared this family differently" in h["reason"]
                            for h in blocked["held"]))

    def test_grown_shard_is_merged_from_where_it_stopped_and_a_rewritten_one_is_refused(self):
        honest = self.shard("s1", self.specs[:10])
        path, key, done = self.forged("grow", honest, complete=False)
        explorer, _ = self.target("main")
        first = merge(explorer.ledger, path)
        self.assertEqual((first["trials"]["new"], explorer.ledger.interrupted()), (1, [key]))
        before = path.read_bytes()
        with Ledger(path, fsync=False, clock=clock(next(self.days))) as ledger:
            ledger.append("trial_completed", done)
        second = merge(explorer.ledger, path)
        self.assertEqual((second["source"]["from_record"], second["trials"]["upgraded"],
                          explorer.ledger.interrupted(), explorer.ledger.trial(key)["state"]),
                         (first["source"]["records"], 1, [], "completed"))
        self.assertEqual(len(explorer.ledger.records("trial_resumed")), 1)
        path.write_bytes(before)                           # the shard is rewritten after a merge
        with Ledger(path, fsync=False, clock=clock(next(self.days))) as ledger:
            ledger.append("trial_failed", {"trial_key": key, "family": "F", "error": "X"})
            ledger.append("replay", {"trial_key": key, "match": False})
        with self.assertRaises(LedgerError):
            merge(explorer.ledger, path)
        with self.assertRaises(LedgerError):
            merge(explorer.ledger, self.root / "main.jsonl")

    def test_reserve_budget_is_not_multiplied_by_shards(self):
        limit = 2                                       # policy: reserve queries per concept
        # Honest use: two workers compute the same candidate; one ledger holds the budget.
        explorer, evaluator = self.target("main")
        for p in (self.shard("s1", self.specs), self.shard("s2", self.specs)):
            self.assertEqual(merge(explorer.ledger, p)["violations"], [])
        key = self.screen(explorer, "F")["promoted"][0]
        candidate = explorer.freeze(key)["body"]["candidate"]
        outcomes = [evaluator.reserve_check(candidate, self.root / "vault")["outcome"]
                    for _ in range(4)]
        self.assertEqual((outcomes[limit:], explorer.ledger.reserve_queries(1)),
                         (["denied", "denied"], limit))
        # Misuse: each shard spent the whole budget on its own. The looks cannot be undone; the
        # merge counts all of them, reports them, and the evaluator ledger grants no more.
        explorer, evaluator = self.target("other")
        reports = [merge(explorer.ledger, self.shard(n, self.specs, checks=limit))
                   for n in ("w1", "w2")]
        self.assertEqual([len(r["violations"]) for r in reports], [limit, limit])
        self.assertEqual([r["not_replayed"]["candidate_frozen"] for r in reports], [1, 1])
        self.assertEqual(explorer.ledger.candidates, {})        # nothing frozen with authority
        key = self.screen(explorer, "F")["promoted"][0]
        candidate = explorer.freeze(key)["body"]["candidate"]
        self.assertEqual(explorer.ledger.reserve_queries(1), 2 * limit)
        self.assertEqual(evaluator.reserve_check(candidate, self.root / "vault2")["outcome"],
                         "denied")
        self.assertFalse((self.root / "vault2").exists())

    def test_owner_summary_reports_guard_campaigns_and_merges_without_results(self):
        honest = self.shard("s1", self.specs[:10])
        other, _, _ = self.forged("x", honest)
        path = self.root / "owner.jsonl"
        with Ledger(path, fsync=False, clock=clock(next(self.days))) as ledger:
            engine = G.Engine(ledger, Broker(self.root / "explore", "explore"))
            C.open_campaign(ledger, "CAMP", "t", "q?", {"families": 1, "trials": 3,
                                                        "promotion_alpha": 0.05})
            self.declare(engine)
            engine.open_family("C1", "in a campaign", "q?", WHO, "fixed",
                               self.renamed(self.specs[:3], "C1", step=2), campaign="CAMP",
                               alpha=0.05)
            late = self.renamed(self.specs[:2], "LATE")
            merge(ledger, self.shard("s2", self.specs[10:]))
            engine.open_family("LATE", "after the outcomes", "q?", WHO, "fixed", late)
            M.close_family(ledger, "LATE", "abandoned", "Declared too late to be quantified.")
        report = summary(path)
        self.assertEqual({f: (v["guard"], v["campaign"]) for f, v in report["families"].items()},
                         {"F": ("clean", None), "C1": ("clean", "CAMP"),
                          "LATE": ("exposed", None)})
        self.assertEqual((report["campaigns"]["CAMP"]["alpha_allocated"],
                          report["campaigns"]["CAMP"]["trials_declared"],
                          report["merges"], report["closed_families"]),
                         (0.05, 3, {"shards": 1, "trial_conflicts": 0, "family_conflicts": 0,
                                    "violations": 0}, ["LATE"]))
        self.assertNotIn("timing_cov", str(report))


if __name__ == "__main__":
    unittest.main()
