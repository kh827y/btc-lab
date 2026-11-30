"""STAT-04: the STAT-02 conversion exercise. Spent seeds, builder designed afterwards, not binding.

The converter turns STAT-02's committed `report.json` into ICD-G files so that the builder runs on a
realistic input. Nothing here is a measurement of this task and nothing here decides anything; the tests
check that the conversion is faithful, labelled and reproducible.
"""
import importlib.util
import json
import unittest
from collections import Counter
from pathlib import Path

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import stat02_matrix as M2
    from lab import stat04 as A
    from lab import stat04_convert as V
    from lab import stat04_enforce as X

NEEDS = "lab statistics need: pip install -r requirements-lab.txt"
ROOT = Path(__file__).resolve().parents[1]
STAT02 = ROOT / "docs" / "lab" / "results" / "stat02"
EXERCISE = ROOT / "docs" / "lab" / "results" / "stat04" / "stat02_exercise"


def text(path):
    return path.read_bytes().replace(b"\r\n", b"\n")


@unittest.skipUnless(HAVE, NEEDS)
class ConversionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((STAT02 / "report.json").read_text("utf-8"))
        cls.docs, cls.notes = V.convert(cls.report)
        cls.matrix = A.build([V.dump(doc) for doc in cls.docs.values()])
        cls.m = A.load_matrix(cls.matrix)

    def test_the_committed_files_are_what_the_converter_and_the_builder_write(self):
        self.assertEqual(sorted(p.name for p in EXERCISE.glob("stat02_*.json")), sorted(self.docs))
        for name, doc in self.docs.items():
            self.assertEqual(text(EXERCISE / name), V.dump(doc), name)
        rows = V.family_table(self.report)
        notes = json.loads((EXERCISE / "conversion_notes.json").read_text("utf-8"))
        self.assertEqual(notes, json.loads(json.dumps(dict(self.notes, family_table=rows))))
        theirs = json.loads((STAT02 / "admissibility.json").read_text("utf-8"))
        self.assertEqual(text(EXERCISE / "assessment_not_binding.md").decode(), A.assess(self.matrix))
        self.assertEqual(text(EXERCISE / "tables_not_binding.md").decode(),
                         V.tables(self.matrix, theirs, self.notes, rows))
        self.assertIn(self.matrix["sha256"], text(EXERCISE / "tables_not_binding.md").decode())
        self.assertIn(A.builder_sha256(), text(EXERCISE / "assessment_not_binding.md").decode())

    def test_every_converted_file_is_valid_labelled_and_on_its_own_spent_seed_block(self):
        self.assertEqual(self.matrix["status"], "built")
        self.assertEqual(len(self.docs), 7)
        blocks = []
        for name, doc in self.docs.items():
            got, errors = A.parse_measurement(V.dump(doc))
            self.assertEqual(errors, [], name)
            self.assertEqual(got, doc)
            self.assertIn("spent seeds, builder designed afterwards, not binding", doc["method"])
            self.assertEqual((doc["namespace"], doc["code_sha256"], doc["family"]),
                             (121, self.report["code_sha256"], []))
            self.assertTrue(121_600_000 <= doc["seed_block"][0] <= doc["seed_block"][1] <= 121_759_999)
            blocks.append(tuple(doc["seed_block"]))
        blocks.sort()
        self.assertTrue(all(a[1] < b[0] for a, b in zip(blocks, blocks[1:])))
        for path in (EXERCISE / "assessment_not_binding.md", EXERCISE / "tables_not_binding.md"):
            self.assertIn("not binding", text(path).decode())

    def test_every_simulation_of_the_report_is_counted_once(self):
        for section in M2.SINGLE:
            sec, doc = self.report["sections"][section], self.docs[f"stat02_{section}.json"]
            seen, counts = Counter(), Counter()
            for r in doc["single"]:
                seen[(r["world"], r["rule"], r["horizon"], r["bars"])] += r["seen"]
                if r["class_assigned"] != "price_path":
                    counts.update(eligible=r["eligible"], upper=r["upper"], lower=r["lower"], two=r["two_sided"])
                else:
                    self.assertEqual((r["eligible"], r["tau"], list(r["dropped"])[0]), (0, None, V.NOT_RUN))
            self.assertEqual(set(seen.values()), {sec["sims"]})         # every design accounts for every simulation
            self.assertEqual(len(seen), len(sec["cells"]))
            want = Counter()
            for cell in sec["cells"].values():
                for cls, v in cell.get("by_class", {}).items():
                    if cls != "price_path":
                        want.update(eligible=v[1], upper=v[3], lower=v[4], two=v[5])
            self.assertEqual(counts, want, section)
        for section in M2.FLIP:
            sec, doc = self.report["sections"][section], self.docs[f"stat02_{section}.json"]
            self.assertEqual({r["seen"] for r in doc["single"]}, {sec["sims"]})
            self.assertEqual(sum(r["eligible"] for r in doc["single"]),
                             sum(c["methods"]["flip"][1] for c in sec["cells"].values()))

    def test_complete_measurements_are_judged_as_stat02_judged_them(self):
        """The criteria are the same numbers: where STAT-02's builder had 2 000 eligible simulations of one
        class, this builder's own verdict of that record equals `lab.stat02_matrix.judge`."""
        def shape(world, rule, horizon, cls, eligible, one, two):
            return world, rule, horizon, cls, eligible, one, two

        theirs = Counter(shape(m["world"], m["rule"], m["horizon"], m["class"], m["eligible"], m["one_sided"],
                               m["two_sided"]) for m in M2.measurements(self.report))
        mine = Counter()
        for p in self.matrix["single"]["points"]:
            if p["own"] is None or p["eligible"] == 0:        # not a null, or nothing eligible (STAT-02 skips both)
                continue
            own = {use: "incomplete" if p["eligible"] < A.MIN_ELIGIBLE else p["own"][use] for use in A.USES}
            mine[shape(p["world"], p["rule"], p["horizon"], p["class"], p["eligible"], own["one_sided"],
                       own["two_sided"])] += 1
        self.assertEqual(mine, theirs)
        passed = Counter(k[3] for k, n in mine.items() for _ in range(n) if k[5] == "validated")
        self.assertEqual(passed, {"exogenous": 1247, "responsive": 268, "price_path": 29})   # STAT-02 handoff

    def test_the_exercise_matrix_answers_for_no_real_method(self):
        protocol = V.PROTOCOL_COMMIT
        row = next(r for r in self.matrix["cells"]["single"][protocol] if r["one_sided"] == "validated")
        coords = {"horizon": row["horizon"], "bars": row["bars"], "tau": row["tau"]}
        labelled = A.admission(V.METHOD, self.report["code_sha256"], coords, row["class"], "one_sided", self.m, protocol)
        self.assertTrue(labelled["admitted"])                  # the builder works on the realistic file
        self.assertIn("not binding", labelled["binding"]["method"])
        for method in (X.BASE_METHOD_ID, "lab.stat02", "stat02-candidate", "lab.stat02:pipeline", ""):
            got = A.admission(method, self.report["code_sha256"], coords, row["class"], "one_sided", self.m, protocol)
            self.assertEqual((got["admitted"], got["reasons"][0].split(":")[0]), (False, "stale_method"))
        binding = X.Binding(self.m, protocol_commit=protocol)  # the engine's own method: refused
        self.assertFalse(A.admit_trial({"class": row["class"], "eligible": True, "coords": coords}, "one_sided",
                                       binding.matrix, binding.method_id, binding.code(), protocol)["admitted"])
        family = A.family_admission(V.METHOD, self.report["code_sha256"],
                                    {"size": 102, "horizon": 7, "bars": 2400, "class_mix": {"exogenous": 102},
                                     "tier_mix": {"40": 102}, "admitted": 102}, self.m, protocol)
        self.assertEqual((family["admitted"], family["status"]), (False, "eligible_not_validated"))

    def test_family_cells_are_reported_and_not_written(self):
        rows = V.family_table(self.report)
        self.assertEqual(len(rows), self.notes["family_cells_not_convertible"])
        self.assertEqual(self.matrix["family"]["records"], [])
        for r in rows:
            n = r["searches"]
            passes = A.wilson(r["any_false_05"], n)[1] <= 0.075 and A.wilson(r["any_false_10"], n)[1] <= 0.15
            if n >= 2000:
                self.assertEqual(r["c3"] == "validated", passes, r)
            else:
                self.assertNotEqual(r["c3"], "validated", r)


if __name__ == "__main__":
    unittest.main()
