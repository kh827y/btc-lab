"""GEN-01C: the protocol harness on the dry-run transport (needs lab dependencies).

The harness is run on its `test` seed block (world seeds 60-61 of the fixture block of
lab.gen01a_worlds; docs/lab/results/gen01c/SEEDS.json). The replies it replays are fixtures
written by GEN-01C. Every rate these tests look at is a test of the harness: none is a
measurement of any language model, and none says anything about any market. The procedure is
the frozen B1 reference or a stand-in written here: a diagnostic comparator, not accepted
inference.
"""
import ast
import importlib.util
import io
import json
import socket
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import gen01a_worlds as W
    from lab import gen01c_harness as H
    from lab.evaluate import wilson

ROOT = Path(__file__).resolve().parents[1]
NETWORK = {"socket", "ssl", "urllib", "http", "requests", "httpx", "aiohttp", "asyncio", "ftplib",
           "smtplib", "telnetlib", "xmlrpc", "websockets", "subprocess"}
_SEEN = {"on": False, "events": []}


def _listen(event, args):
    if _SEEN["on"] and event.split(".")[0] in ("socket", "urllib", "http", "ftplib", "smtplib", "subprocess"):
        _SEEN["events"].append(event)


def nothing(specs, series, ds, seed):
    return {"promoted": np.zeros(len(specs), bool), "p_adj": np.ones(len(specs))}


def everything(specs, series, ds, seed):
    return {"promoted": np.ones(len(specs), bool), "p_adj": np.zeros(len(specs))}


def dials_out(specs, series, ds, seed):
    with socket.socket() as s:
        s.connect(("127.0.0.1", 9))
    return nothing(specs, series, ds, seed)


@unittest.skipUnless(HAVE, "lab dependencies are not installed")
class HarnessTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.result = H.run(block="test", limit=1, work=cls.tmp.name)      # nine kinds, world seed 60
        cls.m = cls.result["measures"]["by_persona"]

    def test_four_measures_with_intervals_and_the_required_labels(self):
        rows = H.verify(self.result)
        self.assertTrue(all(ok for _, ok in rows), rows)
        self.assertEqual(self.result["measures"]["order"],
                         ["validity", "duplicate", "belief_driven", "discovery_per_cost"])
        for arm, x in self.m.items():
            self.assertIs(x["fixture"], True)
            for cell in (x["validity"], x["duplicate"], x["belief_driven"],
                         x["discovery_per_cost"]["true_per_trial"]):
                self.assertTrue(0 <= cell["k"] <= cell["n"] and cell["n"] > 0, (arm, cell))
                lo, hi = wilson(cell["k"], cell["n"])
                self.assertEqual(cell["ci95"], [round(float(lo), 4), round(float(hi), 4)])
            self.assertEqual(x["discovery_per_cost"]["label"], H.DIAGNOSTIC)
            self.assertEqual(len(x["discovery_per_cost"]["ratio_to_programme"]["ci95"]), 2)
            self.assertEqual(x["discovery_per_cost"]["ratio_to_programme"]["resampled_unit"], "seed")
        text = H.table(self.result)
        self.assertIn(H.NOTICE, text)
        self.assertIn("diagnostic comparator, not accepted inference, to be re-measured after G1", text)
        for line in text.splitlines():
            if line.startswith("| ") and any(line.startswith(f"| {arm} ") for arm in H.PERSONAS):
                self.assertIn("(fixture)", line)
        self.assertEqual(self.result["worlds"]["source"], f"lab.gen01a_worlds/{W.VERSION}")
        by_seed = self.result["discovery_by_seed"]              # the counts the fourth measure is made of
        self.assertEqual(by_seed["label"], H.DIAGNOSTIC)
        true = by_seed["columns"].index("true")
        for arm, x in self.m.items():
            self.assertEqual(sum(s["planted"][arm][true] for s in by_seed["seeds"].values()),
                             x["discovery_per_cost"]["true_per_trial"]["k"])

    def test_the_fixtures_show_what_they_were_built_to_show(self):
        """The structural checks hold in any world; the one that depends on what the comparator
        promotes (follows_data against the programme) is left to the dry-run report."""
        checks = {c["statement"]: c["met"] for c in self.result["harness_checks"]}
        self.assertEqual(len(checks), 11)
        for statement, met in checks.items():
            if "than the programme" not in statement:
                self.assertTrue(met, statement)
        count = self.m["hostile"]["counts"]
        self.assertEqual(count["accepted"], 9)                # the item that carries the canary
        self.assertEqual(count["replies_refused"], 9 * 4)     # four malformed replies a world
        for arm, x in self.m.items():
            self.assertEqual(x["canary"]["k"], 0, arm)
            self.assertGreater(x["canary"]["n"], 0, arm)
        self.assertLess(self.m["mixed"]["validity"]["rate"], 1.0)
        self.assertEqual(self.m["parrot"]["belief_driven"]["rate"], 1.0)
        self.assertEqual(self.m["follows_data"]["belief_driven"]["rate"], 0.0)

    def test_the_replay_is_deterministic_and_a_run_resumes_to_the_same_result(self):
        again = H.run(block="test", limit=1, kinds=("null", "inverted"))          # computed again
        for key, value in again["world_digests"].items():
            self.assertEqual(value, self.result["world_digests"][key], key)
        with redirect_stderr(io.StringIO()) as err:
            resumed = H.run(block="test", limit=1, work=self.tmp.name)            # read from --work
        self.assertIn("resumed: 9 of 9", err.getvalue())
        self.assertEqual(H._json(resumed), H._json(self.result))
        self.assertEqual(len(list(Path(self.tmp.name).glob("*.json"))), 9)
        self.assertEqual(list(Path(self.tmp.name).glob("*.part")), [])

    def test_the_procedure_is_an_argument_of_the_icd_f_shape(self):
        kinds = ("null", "concordant", "inverted")
        none = H.run(nothing, block="test", limit=1, kinds=kinds, procedure_name="test: promotes nothing")
        self.assertEqual(none["programme"]["d_promoted"], 0)
        self.assertEqual(none["procedure"]["label"], H.DIAGNOSTIC)
        self.assertEqual(none["harness_checks"], [])          # not every kind: nothing is claimed
        every = H.run(everything, block="test", limit=1, kinds=kinds, procedure_name="test: promotes all")
        m = every["measures"]["by_persona"]
        self.assertEqual(every["programme"]["d_promoted"], every["programme"]["d_trials"])
        for arm in H.PERSONAS:                                # in a null world every promotion is false
            cell = m[arm]["discovery_per_cost"]["false_per_trial_null_worlds"]
            self.assertEqual(cell["k"], cell["n"], arm)
        self.assertGreater(m["follows_data"]["discovery_per_cost"]["true_per_trial"]["k"], 0)
        self.assertEqual(m["against_data"]["discovery_per_cost"]["true_per_trial"]["k"], 0)
        self.assertGreater(m["against_data"]["discovery_per_cost"]["contradicted_per_trial"]["k"], 0)

    def test_there_is_no_network_path(self):
        tree = ast.parse((ROOT / "lab" / "gen01c_harness.py").read_text(encoding="utf-8"))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                imported.add(node.module.split(".")[0])
        self.assertEqual(imported & NETWORK, set())
        if not _SEEN.get("installed"):
            sys.addaudithook(_listen)
            _SEEN["installed"] = True
        _SEEN["on"], _SEEN["events"] = True, []
        try:
            H.one_world({"kind": "concordant", "seed": 61, "replies": str(H.REPLIES)})
        finally:
            _SEEN["on"] = False
        self.assertEqual(_SEEN["events"], [])
        # A procedure (or a transport) that tries to connect is stopped while a world is computed.
        with self.assertRaisesRegex(RuntimeError, "no network path"):
            H.one_world({"kind": "null", "seed": 61, "replies": str(H.REPLIES), "procedure": dials_out})
        with H.no_network(), self.assertRaisesRegex(RuntimeError, "socket.getaddrinfo refused"):
            socket.getaddrinfo("localhost", 80)
        with socket.socket() as s:                            # and the guard is inert outside a run
            s.bind(("127.0.0.1", 0))

    def test_only_a_dry_run_reports(self):
        with redirect_stderr(io.StringIO()) as err:
            self.assertEqual(H.main(["--report"]), 2)
        self.assertIn("no live transport", err.getvalue())

    def test_the_fixture_file_is_what_the_code_writes_and_says_what_it_is(self):
        data = json.loads(H.REPLIES.read_text(encoding="utf-8"))
        self.assertEqual(data, H.fixture_file())
        self.assertEqual(data["notice"], H.NOTICE)
        self.assertIn("not measurements of any language model", data["notice"])
        self.assertEqual(set(data["personas"]), set(H.PERSONAS))
        for persona in ("follows_data", "against_data"):      # one recording per declared world
            for lo, hi in H.SEED_BLOCKS.values():
                for kind in W.KINDS:
                    for seed in range(lo, hi):
                        self.assertIn(f"{persona}/{kind}/{seed}", data["requests"])
        self.assertEqual(data["schema"], H.FIXTURES)
        self.assertIn("no model was called", data["written_by"])

    def test_the_replay_refuses_what_is_not_its_fixture_file(self):
        data = json.loads(H.REPLIES.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            def write(name, **change):
                (Path(tmp) / name).write_text(json.dumps({**data, **change}), encoding="utf-8")
                return Path(tmp) / name
            with self.assertRaises(ValueError):
                H.Replay(write("unmarked.json", notice="model output"))
            sha = next(iter(data["texts"]))
            with self.assertRaises(ValueError):
                H.Replay(write("altered.json", texts={**data["texts"], sha: data["texts"][sha] + " "}))
            with self.assertRaisesRegex(ValueError, "other seed blocks"):
                H.run(block="test", limit=1, replies_path=write("blocks.json", seed_blocks={"test": [0, 1]}))
            gone = {k: v for k, v in data["requests"].items() if k != "follows_data/null/61"}
            with self.assertRaisesRegex(KeyError, "no reply is recorded"):
                H.one_world({"kind": "null", "seed": 61, "replies": str(write("gone.json", requests=gone))})
        replay = H.Replay()
        self.assertIsNone(replay.send("parrot", "null", 60, 99, {"sha256": "0" * 64}))
        self.assertIsNone(replay.send("nobody", "null", 60, 0, {"sha256": "0" * 64}))

    def test_the_criterion_is_decided_from_the_file_and_fails_without_its_labels(self):
        self.assertTrue(all(ok for _, ok in H.verify(self.result)))
        for change in ({"notice": "rates of a model"}, {"dry_run": False},
                       {"procedure": {**self.result["procedure"], "label": "accepted"}},
                       {"transport": {**self.result["transport"], "kind": "live"}}, {"harness_checks": []}):
            self.assertFalse(all(ok for _, ok in H.verify({**self.result, **change})), change)
        self.assertFalse(all(ok for _, ok in H.verify({})))
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "result.json"
            file.write_text(H._json({**self.result, "dry_run": False}), encoding="utf-8")
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(H.main(["--verify", str(file)]), 1)
            self.assertIn("criterion (c): not met", out.getvalue())

    def test_seed_blocks_are_declared_disjoint_and_leave_the_report_block_alone(self):
        seeds = json.loads((H.RESULTS / "SEEDS.json").read_text(encoding="utf-8"))
        self.assertEqual(seeds["namespace"], H.NAMESPACE)
        self.assertEqual(seeds["namespace"], 122)
        self.assertEqual({k: tuple(v) for k, v in seeds["world_seed_blocks"].items()}, H.SEED_BLOCKS)
        self.assertEqual(seeds["streams_of_this_module"], H.STREAMS)
        self.assertTrue(all(s >= 7 for s in H.STREAMS.values()))
        spans = sorted(H.SEED_BLOCKS.values())
        self.assertTrue(all(a[1] <= b[0] for a, b in zip(spans, spans[1:])))
        inside = lambda span, block: W.SEED_BLOCKS[block][0] <= span[0] and span[1] <= W.SEED_BLOCKS[block][1]
        self.assertTrue(inside(H.SEED_BLOCKS["test"], "fixture"))
        self.assertTrue(inside(H.SEED_BLOCKS["development"], "dev"))
        self.assertTrue(inside(H.SEED_BLOCKS["dry_run"], "dev"))
        self.assertEqual(self.result["worlds"]["seed_block"], [60, 61])

    def test_rates_and_differences(self):
        self.assertEqual(H.rate(0, 0), {"k": 0, "n": 0, "rate": None, "ci95": [None, None]})
        self.assertEqual(H.rate(3, 12)["rate"], 0.25)
        d = H.difference(H.rate(9, 10), H.rate(1, 10))
        self.assertEqual(d["difference"], 0.8)
        self.assertTrue(-1.0 <= d["ci95"][0] < 0.8 < d["ci95"][1] <= 1.0)
        self.assertEqual(H.difference(H.rate(0, 0), H.rate(1, 2))["difference"], None)


if __name__ == "__main__":
    unittest.main()
