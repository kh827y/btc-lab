# STAT-03 handoff — inference method

Branch `dev/stat-03`, created from BASE `95514f61bb82d6013dbfe18a4655c6a8d494901f` (verified with
`git rev-parse HEAD` before the first change). Single agent, no subagents, synthetic data only.
Policy v6 stays active; nothing here authorises research on real outcomes, and a green synthetic
result is not market evidence. Draft pull request: #71 into `integration/p1-prep`.

**State: M1–M4 done. The candidate, its protocol and the reporting plan are frozen. The
reporting run (M5) is in progress or still to be run; until `report.json` says
`complete: true` and the assessment is committed, no acceptance criterion has been measured and
nothing below may be read as a validated method.**

## Milestones

| Milestone | State | Commit |
|---|---|---|
| Seed declaration, before any draw | done | `d4684fa` |
| M1 baseline: environment, full suite, STAT-02 tests, declared STAT-02 tuning cells reproduced | done | `a953ed3` |
| M2 methods for items 1–3 on tuning seeds | done: experiments e01–e13 and the tuning suite, recorded in `TUNING.md` | `8f9fae0` (work in `56014d8`, `62bc217`, `9adc707`, `66e400e`) |
| M3 family test and power on tuning seeds | done (`TUNING.md` section 3) | `ccfc578` |
| M4 candidate frozen: code, `PROTOCOL.md`, reporting plan | done, before any reporting seed | `cd6303c` (`cd6303cbcc08a51f96e36d17afa8c5abdcbe5d86`); `report.json` records it as `protocol_commit` |
| M5 reporting run, `measurements.json`, assessment | started 30 Nov 2026 23:28 UTC; **not complete**. First invocation: 78 of 148 units, then killed at 02:56 UTC on 1 Dec when the sandbox was suspended at the end of a session turn (no unit was lost: the unit in progress is computed again from its first seed). Resumed at 07:41 UTC by the same command from the saved units. The partial `report.json` (`complete: false`) is committed as a checkpoint only; it has not been assessed and nothing was read from it but the unit count and the invocations | checkpoints: `665ac1c` (73 units), `b7ed70a` (74), the commit after it (78) |
| M6 `REPORT.md` checked against the result files | not started (`INTEGRATION.md` is written) | |

## Acceptance criteria

| Criterion | Result | Met |
|---|---|---|
| (b) single tests | not measured on reporting seeds | not met (no measurement) |
| (c) families | not measured on reporting seeds | not met (no measurement) |
| (d) power, positive control under R1 and R2 | not measured on reporting seeds | not met (no measurement) |
| (e) missing price bar | unit tests of `tests/test_lab_stat03.py` (a batch trial changes locally, a price-path trial fails loudly) | tests pass; not a measurement |
| (f) tuning and reporting seeds disjoint and listed | blocks in `SEEDS.md`, checked by tests; ranges below and in `PROTOCOL.md` section 2 | holds |

What tuning seeds showed is in `TUNING.md`; none of it decides a criterion.

## The frozen candidate (`METHOD_ID` `stat03/45b5838ef7e0`)

- **Class of a rule** (`lab.stat03.classify`): the classes of STAT-02, and a rule STAT-02 calls
  exogenous is scanned for a response of the signal, of the eligibility mask or of a raw input to
  the return, to its size or to its sign at lags 0–59 and over windows of up to 320 bars.
- **Exogenous and responsive rules** (`batch_test`): the batch t-test of STAT-02 on rescaled
  weights (tranche weight over the root of the exponentially weighted mean of its own earlier
  squares, over the causal volatility of the return, re-centred by the mean of the earlier
  rescaled weights). One statistic for both classes, so an undetected response meets a statistic
  built for responses.
- **Price-path rules** (`recursive_test`): the same per-bar terms, judged against 99 price paths
  with randomly flipped signs of the demeaned returns and the rule recomputed on each; a path on
  which the rule has no test is replaced by a further draw (up to 4 × 99).
- **Families** (`family_test`): the tiered sign-flip test of STAT-02, unchanged, on the per-bar
  terms above.
- **Adapter** `lab/stat03_engine.py` (ICD-H): `METHOD_ID`, `classify`, `single_test`,
  `family_evaluation`. It reports eligibility only and reads no matrix.

Known limits at the freeze, not repaired:

1. **Item 3 is not solved by a new randomisation.** The price-path test still assumes that the
   conditional law of a return is symmetric. Five alternatives without that assumption were
   measured on tuning seeds and rejected (`TUNING.md`); the rescaled statistic reduces the
   distortion. Failures in `endo` are expected.
2. **Slow responsive rules.** A rule is eligible on the paths where its weights switched often,
   and there its mean t is far from zero (e03, e07). Such cells are expected to fail or to stay
   below 2 000 eligible simulations.
3. **Weak responses** (strength 0.1) are detected in part of the datasets only, so those rules
   are split between two classes and many of their records will be incomplete.

## Files

| File | Content |
|---|---|
| `lab/stat03.py` | seed blocks and streams; classifier scan; causal variance; rescaled weights; batch test; randomisation schemes; recursive test; family test; tournament pipelines |
| `lab/stat03_engine.py` | ICD-H adapter |
| `lab/stat03_worlds.py` | worlds with recorded truth: `resp`, `respa` (response panel), `skew`, `lev`, `svjump` |
| `lab/stat03_run.py` | `--baseline`, suites `tune` / `smoke` / `report` (resumable), `--assess` |
| `lab/stat03_assess.py` | decision rule of every criterion; writes `measurements.json` (ICD-G), `assessment.json`, `assessment.md` |
| `tests/test_lab_stat03.py` | 53 tests |
| `docs/lab/results/stat03/SEEDS.md` | seed declaration (`d4684fa`) |
| `docs/lab/results/stat03/PROTOCOL.md` | frozen protocol: method, seeds, units, decision rules, expectations |
| `docs/lab/results/stat03/TUNING.md` | experiments, rejected approaches, decision rule for the price-path scheme, tuning suite |
| `docs/lab/results/stat03/INTEGRATION.md` | what an integration would have to change; interface notes |
| `docs/lab/results/stat03/baseline.json` | M1 reproduction |
| `docs/lab/results/stat03/tuning.json`, `tuning_path.json`, `tuning*_assessment.*` | tuning suite (code `3812a408…`, commit `9adc707`) |
| `docs/lab/results/stat03/experiments/` | `e01`–`e13` with their outputs |

## Seeds (namespace 124)

| Range (in-namespace) | Use | State |
|---|---|---|
| 1–9 999 | unit tests | used |
| 100 000–100 005; inside 200 000–699 999 | development and `--suite smoke` | used |
| 1 010 000–1 010 399, 1 020 000–1 020 399, 1 030 000–1 030 399, 1 040 000–1 041 999, 1 050 000–1 050 299, 1 060 000–1 060 999, 1 070 000–1 070 999, 1 080 000–1 080 599, 1 090 000–1 090 299, 1 110 000–1 110 999 (run stopped, no output), 1 120 000–1 120 999 | `e01`–`e12` (block `tune_scratch`) | spent |
| 2 000 000–2 360 249 (the first 75–300 seeds of each 20 000-block), 4 000 000–4 210 049 (the first 50–150 of each 10 000-block) | tuning suite; exact ranges in `tuning.json` and `tuning_path.json` (`units[*].seeds`) | spent |
| 50 000 000–50 479 999 and 52 000 000–52 219 999 (the first 300–2 600 seeds of each block) | reporting suite; exact ranges in `report.json` | being spent by M5; spent once drawn, never to be drawn again |
| 121 020 000–121 020 599, 121 030 000–121 030 999, 121 060 000–121 060 399 (namespace 121) | M1 reproduction, decides nothing | were spent before this task |

## Commands, results, runtimes

| Command | Result | Runtime (two cores) |
|---|---|---|
| `python -m unittest discover -s tests` at BASE | 970 tests: 967 pass, 2 fail, 1 skipped; exactly the baseline of COMMON.md section 2 | 344 s |
| `python -m lab.stat03_run --baseline --out docs/lab/results/stat03/baseline.json` | 19 194 of 19 215 shared numbers equal to `docs/lab/results/stat02/tuning_v1.json`; the 21 others are `methods.flip.sum_q`, which STAT-02 itself redefined between `d7c3007` and its freeze `b56df2a` | 312 s |
| `python -m unittest tests.test_lab_stat02 tests.test_lab_stat03` at the freeze | 94 tests (41 + 53), all pass, none skipped | 31 s |
| tuning suite (`TUNING.md` section 3) | `tuning_path.json`, `tuning.json`, both complete | 73 min and about 75 min |
| `python -m lab.stat03_run --suite smoke --scale 0.01 --out data/stat-03/work/smoke.json`, then `--assess` | the whole reporting plan on test seeds: 148 units complete; the three assessment files are written | 14 min |
| experiments `e01`–`e13` | outputs in `experiments/`; conclusions in `TUNING.md` | 1 s to 35 min each |

The full suite has not been run again since M1; it is run before the final commit.

## Deviations and disclosures

1. **Comparison rule of the M1 reproduction** was changed to field level after the first result
   had been seen, and the exception for `methods.flip.sum_q` was added after the field-level
   result had been seen (`baseline.json`: `reproduced: false`,
   `reproduced_except_redefined: true`). The reproduction decides nothing.
2. **Interrupted runs.** The M1 reproduction was killed once by a tool time limit and resumed
   from saved sections. Both parts of the tuning suite were interrupted once (a tool time limit
   after two minutes; a stop while the sandbox was throttled) and resumed; the result files list
   every invocation. `e11` was stopped at the same time and not repeated.
3. Exploratory script `e05` was run twice with other schemes on the same tuning seeds; both
   outputs are kept.
4. **Code changed between the tuning suite and the freeze** without changing the method:
   classifier results are remembered per dataset (10 units of a smoke run compared record by
   record with the earlier code: equal), `METHOD_ID` version 1 → 2, and the reporting plan was
   trimmed and given its supplements (`TUNING.md`, end of section 3). The frozen code itself was
   run on test seeds only (`--suite smoke`), never on a tuning seed.
5. **The sandbox throttled the CPU for a while** (four workers received about 0.7 cores).
   Runtimes measured then are marked.

## Not verified

Windows; `python -m lab demo`; the full suite at the current head; anything on a reporting seed
until M5 is complete.

## Requests and questions for the coordinator

1. `docs/lab/results/stat02/tuning_v1.json` and `tuning_v2.json` were not produced by the frozen
   STAT-02 code, so a reproduction of committed tuning numbers can only be field by field. No
   change requested.
2. Interface proposals (not adopted): `INTEGRATION.md` section 5.

## Next step

Run or resume `python -m lab.stat03_run --suite report --out docs/lab/results/stat03/report.json`
(resumable from the partial `report.json` alone; about twelve to thirteen hours on two cores),
then `python -m lab.stat03_run --assess docs/lab/results/stat03/report.json`, write `REPORT.md`
from the assessment files, run `python -m unittest discover -s tests`, and bring this file and
the pull request up to date. Nothing may be retuned and no unit may be run again.
