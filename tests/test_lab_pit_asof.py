"""As-of selection (lab.pit.asof): hand cases, an independent reference, truncation invariance.

Acceptance (a) and (b) of DATA-01 at the level of the join: the as-of selection of every bar
at or before a cut is unchanged when everything knowable only after the cut is removed, and
the usual latest-value panel does not have that property.
"""
import unittest

import numpy as np

from lab.pit.asof import asof_index, latest_known
from lab.pit.fixtures import STREAM_TEST, naive_latest_index, random_records, rng
from lab.pit.store import Rows

CAPTURE = "ab" * 32


def rec(obs, known, value=1.0, definition="v1"):
    return {"obs_time": obs, "known_at": known, "value": value, "grade": "synthetic",
            "definition": definition, "capture": CAPTURE}


def reference(records, bar, max_age):
    """The definition, written out naively: (obs_time, known_at) of the supplying record."""
    known = [r for r in records if r["known_at"] <= bar]
    if not known:
        return None
    latest = max(r["obs_time"] for r in known)
    if bar - latest > max_age:
        return None
    vintage = max((r for r in known if r["obs_time"] == latest), key=lambda r: r["known_at"])
    return vintage["obs_time"], vintage["known_at"]


def panel(rows, idx):
    out = np.full(len(idx), np.nan)
    out[idx >= 0] = rows.value[idx[idx >= 0]]
    return out


def same(a, b):
    return bool(np.array_equal(a, b, equal_nan=True))


def cases(n, first_seed=0):
    """Random series with a random calendar, staleness bound and cut."""
    for seed in range(first_seed, first_seed + n):
        g = rng(STREAM_TEST, seed)
        records = random_records(g, CAPTURE, n_obs=int(g.integers(1, 50)), span=int(g.integers(50, 400)),
                                 revise=float(g.random()), null=0.15 * float(g.random()))
        step = int(g.integers(1, 30))
        calendar = np.arange(int(g.integers(0, 40)), 700, step, dtype=np.int64)
        yield records, calendar, int(g.integers(0, 300)), int(g.integers(0, 700))


class HandCaseTest(unittest.TestCase):
    def setUp(self):
        # Observation 10 is released at 12 and revised at 30. Observation 20 is released at 23
        # and withdrawn (published as missing) at 41. Observation 5 only arrives at 35.
        self.records = [rec(10, 12, 1.0), rec(20, 23, 2.0), rec(10, 30, 1.5), rec(5, 35, 0.5), rec(20, 41, None)]
        self.rows = Rows.from_records(self.records)
        self.calendar = np.arange(0, 80, 5, dtype=np.int64)

    def value_at(self, bar, max_age=25):
        return panel(self.rows, asof_index(self.rows.known_at, self.rows.obs_time,
                                           np.array([bar], dtype=np.int64), max_age))[0]

    def test_a_value_enters_exactly_when_it_becomes_knowable(self):
        self.assertTrue(np.isnan(self.value_at(11)))          # late start: nothing is known yet
        self.assertEqual(self.value_at(12), 1.0)              # known_at == bar is knowable
        self.assertEqual(self.value_at(22), 1.0)
        self.assertEqual(self.value_at(23), 2.0)

    def test_a_revision_of_an_older_observation_never_replaces_the_latest_one(self):
        self.assertEqual(self.value_at(30), 2.0)              # 10 was revised; 20 is still the latest
        self.assertEqual(self.value_at(35), 2.0)              # 5 arrived late; it is not the latest
        only_old = Rows.from_records([rec(10, 12, 1.0), rec(10, 30, 1.5)])
        idx = asof_index(only_old.known_at, only_old.obs_time, np.array([29, 30], dtype=np.int64), 25)
        self.assertEqual(panel(only_old, idx).tolist(), [1.0, 1.5])

    def test_a_withdrawn_value_is_missing_and_not_replaced_by_an_earlier_one(self):
        self.assertEqual(self.value_at(40), 2.0)
        self.assertTrue(np.isnan(self.value_at(41)))
        idx = asof_index(self.rows.known_at, self.rows.obs_time, np.array([41], dtype=np.int64), 25)
        self.assertEqual(int(self.rows.known_at[idx[0]]), 41)          # the bar knows that it is missing

    def test_nothing_is_carried_past_max_age(self):
        self.assertEqual(self.value_at(36, max_age=16), 2.0)           # age == max_age is still valid
        self.assertTrue(np.isnan(self.value_at(36, max_age=15)))       # stale: no fallback to 10 or 5
        self.assertEqual(self.value_at(40, max_age=20), 2.0)
        self.assertTrue(np.isnan(self.value_at(40, max_age=19)))
        idx = asof_index(self.rows.known_at, self.rows.obs_time, self.calendar, 25)
        self.assertEqual(idx[self.calendar > 45].tolist(), [-1] * int((self.calendar > 45).sum()))
        self.assertEqual(latest_known(self.rows.known_at, self.rows.obs_time, self.calendar)[-1], 4)

    def test_inputs_are_checked(self):
        k, o, c = self.rows.known_at, self.rows.obs_time, self.calendar
        for call in (lambda: asof_index(k[::-1].copy(), o[::-1].copy(), c, 5),            # unsorted
                     lambda: asof_index(np.array([1, 1], np.int64), np.array([1, 1], np.int64), c, 5),
                     lambda: asof_index(k.astype(float), o, c, 5), lambda: asof_index(k, o[:-1], c, 5),
                     lambda: asof_index(k, o, c.astype(np.int32), 5), lambda: asof_index(k, o, c, -1),
                     lambda: asof_index(k, o, c, 2.5), lambda: asof_index(k, o, c, True)):
            with self.assertRaises(ValueError):
                call()
        empty = np.array([], dtype=np.int64)
        self.assertEqual(asof_index(empty, empty, c, 5).tolist(), [-1] * len(c))
        self.assertEqual(len(asof_index(k, o, empty, 5)), 0)


class PropertyTest(unittest.TestCase):
    def test_the_join_agrees_with_the_written_out_definition(self):
        checked = 0
        for records, calendar, max_age, _ in cases(300):
            rows = Rows.from_records(records)
            idx = asof_index(rows.known_at, rows.obs_time, calendar, max_age)
            got = [None if i < 0 else (int(rows.obs_time[i]), int(rows.known_at[i])) for i in idx]
            self.assertEqual(got, [reference(records, int(bar), max_age) for bar in calendar])
            checked += len(calendar)
        self.assertGreater(checked, 10000)

    def test_removing_what_is_knowable_only_after_a_cut_changes_no_bar_up_to_the_cut(self):
        compared = 0
        for records, calendar, max_age, cut in cases(600, first_seed=1000):
            rows = Rows.from_records(records)
            truncated = rows.known_by(cut)
            self.assertLess(len(truncated), len(rows) + 1)
            upto = calendar <= cut
            full = asof_index(rows.known_at, rows.obs_time, calendar, max_age)
            part = asof_index(truncated.known_at, truncated.obs_time, calendar, max_age)
            # Rows are sorted by knowledge time, so the truncated store is a prefix of the full
            # one and the supplying row must be the very same row.
            np.testing.assert_array_equal(full[upto], part[upto])
            self.assertTrue(same(panel(rows, full)[upto], panel(truncated, part)[upto]))
            compared += int(upto.sum())
        self.assertGreater(compared, 10000)

    def test_the_latest_value_panel_is_rewritten_by_later_knowledge(self):
        """Acceptance (b), join level: the control differs from the as-of panel and fails (a)."""
        differs = fails = fails_with_best_constant_lag = 0
        n = 600
        for records, calendar, max_age, cut in cases(n, first_seed=1000):
            rows = Rows.from_records(records)
            truncated, upto = rows.known_by(cut), calendar <= cut
            # The most favourable constant lag, chosen with hindsight: the longest delay of any
            # first release. It removes the release-lag leak and leaves the revisions.
            obs, first = np.unique(rows.obs_time, return_index=True)
            lag = int((rows.known_at[first] - obs).max())
            for constant, use_lag in ((False, 0), (True, lag)):
                full = panel(rows, naive_latest_index(rows.known_at, rows.obs_time, calendar, max_age + use_lag, use_lag))
                part = panel(truncated, naive_latest_index(truncated.known_at, truncated.obs_time, calendar,
                                                           max_age + use_lag, use_lag))
                broken = not same(full[upto], part[upto])
                if constant:
                    fails_with_best_constant_lag += broken
                else:
                    fails += broken
                    differs += not same(full, panel(rows, asof_index(rows.known_at, rows.obs_time, calendar, max_age)))
        # Fixed seeds, so these are counts of counterexamples, not estimates; one is enough to
        # refute the control. Rates with intervals are reported by lab.pit.selfcheck.
        self.assertGreater(differs, 0)
        self.assertGreater(fails, 0)
        self.assertGreater(fails_with_best_constant_lag, 0)

    def test_planted_revision_and_release_lag_break_the_control_and_not_the_join(self):
        rows = Rows.from_records([rec(10, 12, 1.0), rec(10, 30, 1.5), rec(20, 23, 2.0)])
        calendar = np.array([15, 20, 22], dtype=np.int64)

        def panels(index, cut, **kw):
            part = rows.known_by(cut)
            return (panel(rows, index(rows.known_at, rows.obs_time, calendar, 25, **kw)),
                    panel(part, index(part.known_at, part.obs_time, calendar, 25, **kw)))

        full, part = panels(asof_index, 22)
        self.assertEqual(full.tolist(), [1.0, 1.0, 1.0])
        self.assertEqual(part.tolist(), [1.0, 1.0, 1.0])
        full, part = panels(naive_latest_index, 22)
        self.assertEqual(full.tolist(), [1.5, 2.0, 2.0])       # the revision of 30 and the release of 23
        self.assertEqual(part.tolist(), [1.0, 1.0, 1.0])
        full, part = panels(naive_latest_index, 22, lag=3)     # a constant lag covers the release delay
        self.assertEqual(full.tolist(), [1.5, 1.5, 1.5])       # ... and still serves the revised value
        self.assertEqual(part.tolist(), [1.0, 1.0, 1.0])

    def test_every_cell_is_a_stored_value_of_a_knowable_fresh_record(self):
        for records, calendar, max_age, _ in cases(200, first_seed=2000):
            rows = Rows.from_records(records)
            idx = asof_index(rows.known_at, rows.obs_time, calendar, max_age)
            hit = idx >= 0
            self.assertTrue((rows.known_at[idx[hit]] <= calendar[hit]).all())
            self.assertTrue((calendar[hit] - rows.obs_time[idx[hit]] <= max_age).all())
            stored = {r["value"] for r in records if r["value"] is not None}
            cells = panel(rows, idx)
            self.assertLessEqual(set(cells[~np.isnan(cells)].tolist()), stored)

    def test_bars_before_the_first_knowledge_time_are_empty(self):
        for records, calendar, max_age, _ in cases(200, first_seed=3000):
            rows = Rows.from_records(records)
            idx = asof_index(rows.known_at, rows.obs_time, calendar, max_age)
            self.assertTrue((idx[calendar < rows.known_at.min()] == -1).all())


if __name__ == "__main__":
    unittest.main()
