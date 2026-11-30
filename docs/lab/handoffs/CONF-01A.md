# CONF-01A handoff — power, confirmation economics and evidence limits

Preparatory deliverable for CONF-01 (theory and simulation half, mainly M1). **Not CONF-01
acceptance.** Synthetic and analytical results only, random namespace 123. Policy v6 stays
active. Nothing here authorises real-outcome research, activates a policy, queries a reserve,
decides a zone allocation, recommends a trading strategy or establishes any relationship in
the Bitcoin market.

- Branch: `dev/conf-01a`
- Base: `ae7d4a48b77e48ad3d60336eb93e073562b41d65` (`integration/lab-foundation`, I1)
- Dependency SHAs: none beyond the base. The frozen B1 reference
  (`lab/markets/b1_reference.py`) and the I1 statistic (`lab/inference.py`) of the base are
  used as diagnostic comparators only.
- Status: **all four milestones of this assignment are complete.** What remains is CONF-01
  itself (§6).

## 1. Milestones

| # | Content | Commit |
|---|---|---|
| 1 | Analytical module, synthetic worlds, experiment runner, tests, seed and tuning-rule declaration. No tuning or reporting seed used | `11090b9` |
| 2 | Tuning suite on tuning seeds; sequential settings frozen in `lab/conf01a_choice.py` | `17ae923` |
| 3 | Reporting suite on reporting seeds; analytical tables; rendered tables; literature and assumption register | `657113e` |
| 4 | Written report, final handoff | the tip of the branch (reported with the delivery) |

## 2. Files (all inside the assigned ownership)

| File | Content |
|---|---|
| `lab/conf01a.py` | Formulas and numerical integrals: power, effective sample size, multiplicity, discovery and replication economics, evidence ladder, reserve allocation, alpha spending, mixture e-values, economic translation, triage |
| `lab/conf01a_worlds.py` | Synthetic worlds, streams `[123, stream, seed]`, declared seed blocks |
| `lab/conf01a_sim.py` | Experiments `size_power`, `comparators`, `search`, `sequential`, `risk`; suites `smoke`, `tune`, `check`, `report`; the declaration writer |
| `lab/conf01a_choice.py` | Sequential settings frozen after tuning |
| `lab/conf01a_tables.py` | Analytical tables as JSON; rendering of all tables to markdown; `--compact` |
| `tests/test_lab_conf01a.py`, `tests/test_lab_conf01a_sim.py`, `tests/test_lab_conf01a_tables.py` | 71 tests |
| `docs/lab/results/conf01a/declaration.json` | Seed blocks, offsets, grids, simulation counts, tuning rule; committed before any experiment |
| `docs/lab/results/conf01a/tuning.json` | 63 candidate sequential settings on tuning seeds and the selection |
| `docs/lab/results/conf01a/report.json` | Every experiment on reporting seeds |
| `docs/lab/results/conf01a/analytic.json` | 26 analytical tables |
| `docs/lab/results/conf01a/tables.md` | All tables, rendered (A1–A26 analytical, B1–B12 simulation) |
| `docs/lab/results/conf01a/REPORT.md` | The analysis: findings, the six parts of the assignment, what depends on STAT-02, recommendations, limits |
| `docs/lab/results/conf01a/REFERENCES.md` | 61 references (8 checked, the rest marked as from memory) and 26 registered assumptions |

No shared core file, policy, journal, registry or protected-zone configuration was modified.

## 3. Seeds

| Block | Declared | Used |
|---|---|---|
| test | 0–999 | development and permanent tests; never reported |
| tune | 10 000–19 999 | tuning suite: 15 000–17 999. Dry run `check` (pipeline validation, output not committed, nothing chosen from it): 10 000–10 199, 14 000–14 019, 15 000–15 399, 19 000–19 199 |
| report | 50 000–99 999 | `size_power` 50 000–51 999, `comparators` 50 000–50 499 (the same worlds, on purpose), `search` 60 000–60 299, `sequential` 70 000–73 999, `risk` 80 000–81 999 |

The declaration was committed in `11090b9` before any tuning or reporting seed was touched.
The only tuned objects are the settings of the sequential designs, chosen by the rule in
`declaration.json`. No result of the reporting suite changed any setting, and no acceptance
criterion of any task was weakened. The code hash of the simulation modules
(`988756cdd081dd54…`) is identical in `declaration.json`, `tuning.json` and `report.json`.

## 4. Exact commands and their results

    pip install -r requirements-lab.txt
    python -m unittest tests.test_lab_conf01a tests.test_lab_conf01a_sim tests.test_lab_conf01a_tables
    python -m lab.conf01a_sim --declare --out docs/lab/results/conf01a/declaration.json
    python -m lab.conf01a_sim --suite tune --out docs/lab/results/conf01a/tuning.json
    python -m lab.conf01a_sim --suite report --out docs/lab/results/conf01a/report.json
    python -m lab.conf01a_tables --compact docs/lab/results/conf01a/report.json
    python -m lab.conf01a_tables --analytic docs/lab/results/conf01a/analytic.json
    python -m lab.conf01a_tables --render docs/lab/results/conf01a --out docs/lab/results/conf01a/tables.md

| Command | Result |
|---|---|
| Task tests (three files) | 71 tests, all pass, none skipped, about 25 s |
| `python -m unittest discover -s tests` | 866 tests: 862 pass, 1 skip, **3 fail**. The three failures are in files this task does not own and fail identically on a clean checkout of the base commit: `test_lab_adaptive.ValidationSplitTest.test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided`, `test_lab_markets_effects.TruthLabelTest.test_i1_candidate_positive_control_still_requires_power`, `test_lab_memory_acceptance.AcceptanceWorldsTest.test_campaign_split_on_one_world`. They were not investigated or touched |
| Tuning suite | 18 s on two cores; 3 000 null and 1 000 alternative simulations per cell |
| Reporting suite | 1 138 s on two cores |
| Analytical tables | 22 s, no random number |

Environment: Linux, Python 3.12.3, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0. Windows and
the local Docker runner were not exercised. `python -m lab demo` was not re-run (no core file
changed).

## 5. Main results

Details, tables and marks (analytical / simulated / quoted / judgment) are in `REPORT.md`.

1. Expected z = timing Sharpe × √years. Minimum detectable timing Sharpe at 80% power: 0.79 on
   ten years, 1.46 on the 2.9-year reserve, 2.49 on one prospective year. In investor terms the
   ten-year limit is a break-even drift of 45% a year.
2. Rows are not observations: naive overlapping tests reject a true null in 12–42%; under
   hidden drift regimes a persistent rule's variance is inflated 1.3–3.0 times (formula and
   simulation agree within 5%).
3. Higher frequency helps for risk targets and fast signals (4–50 times the information), not
   for drift, slow states, regimes or rare events.
4. A search of 1 000 raises the detectable Sharpe to 1.44, of a million to 1.91 (4.2 with
   twelve batches). Under a valid family-wise test PPV stays high and power collapses; PPV
   falls only if true relationships are a fixed handful (17% / 50% / 80% at a million for priors
   of 1% / 5% / 20%).
5. Promoted true candidates of plausible size are reported at three times their size and
   replicate in a third of cases; the likelihood ratio of one reserve replication is 4–16.
6. For searched families the reserve share that maximises "found and replicated" is about a
   quarter, close to the proposed boundary on 2014 domains. Domains from 2020 on cannot support
   a search under any allocation.
7. Thirty reserve answers at 5% allow 1.5 expected false replications; a level budget and a
   pooled first query are proposed. A pooled test gains only when θ·√(m / (1 + (m − 1)·r̄)) > 1.
8. Alpha spending on a batch statistic did not hold its level under drift regimes with a slow
   signal (6.7–7.2%); the self-normalised mixture did in all six null worlds at half the power.
9. A volatility state is detectable within one to two years at horizons up to 28 bars with a
   continuous target; not at 90 bars, and not with a binary drawdown target.

## 6. Remaining (CONF-01 after the statistical core is accepted)

`REPORT.md` §10 lists nine concrete steps. In short: re-run `size_power` and `comparators`
with the accepted statistic on fresh reporting seeds and publish efficiencies against the
analytical bound; measure the evidence ladder on BENCH-01 tournament worlds for priors of 1%,
5% and 20%; re-measure the reserve economics on the accepted reserve statistic and present
`REPORT.md` §6.6 to the owner for FD-7; define and measure the pooled composite; validate
alpha spending with annual looks and the self-normalised mixture on the accepted block
statistic, including the regime world with ρ = 0.98 that failed here; build selection-corrected
estimates (target: the measured exaggeration of 1.5–3.2 going to about 1); design the risk
track on continuous targets. Not started here and out of scope: the confirmation engine, the
prospective engine, ICD-D record kinds, any evaluator hook.

`REPORT.md` §9 separates what can be quoted now (tables A1–A26 with their assumptions; B1, B5,
B12) from what must be re-measured on the accepted core (B2–B4, B6–B10).

## 7. Assumptions

Twenty-six registered assumptions with the place each is used and the direction of failure:
`REFERENCES.md` §2. The ones that matter most: 3% daily volatility and the drift-regime
stress of STAT-01 are planning values, not estimates; signals are exogenous AR(1) processes,
so nothing applies to price-derived rules; effects move the next bar's return only; every
individual test is assumed valid in the PPV and ladder tables; the activation date
(2026-12-01) is a planning value, not a decision.

## 8. Honest notes

- The first launch of the reporting suite was killed by the tool's ten-minute limit before it
  wrote any file. Only its timing lines were seen. It was relaunched from the start with the
  same code, settings and seeds; `report.json` is the output of that single complete run.
- The dry run `check` on tuning seeds was made after the tuning suite and before the reporting
  suite to validate the pipeline and the table renderer. Its numbers chose nothing.
- `report.json` was rewritten without indentation after the run (`--compact`, 10 MB to 6 MB);
  the content was compared and is identical.
- `lab/conf01a_tables.py` was edited after the reporting run (formatting, triage examples, the
  compact option). It is outside the simulation hash; `analytic.json` and `tables.md` were
  regenerated and carry its hash.
- The O'Brien–Fleming family did not meet the declared tuning criterion (worst null rate 174
  of 3 000 against a limit of 173.9) and is reported with the fallback setting the rule
  prescribes. On reporting seeds the fixed-horizon and alpha-spending settings exceeded their
  level in the regime world with a slow signal. Neither was retuned.
- The 20%-prior rows of the search experiment contain ten independent true signals whose
  combined strength is far outside the planning range; they are kept as declared and marked as
  a stress case.
- Web search was used only to check bibliographic details of eight references. No market data
  was fetched, read or analysed.
- Not verified: anything on real data; price-derived rules; effect mechanisms other than a
  linear next-bar effect; skewed targets in sequential designs; a volatility-weighted
  statistic; Windows; the Docker runner.

## 9. Open questions

1. Does a volatility-weighted or likelihood-based statistic recover part of the information
   bound under volatility clustering? It is the one direction in which the power tables may be
   pessimistic (STAT-02).
2. How many batches will the accepted statistic form on a reserve-sized sample, and what share
   of slow-rule trials will it admit? Reserve power depends on it more than on anything else
   here (47–82% admitted and 6–11 batches for the I1 statistic in table B6).
3. Is the share of true hypotheses stable as generators produce more of them? The PPV at scale
   turns on this and cannot be learned from history.
4. How many distinct regimes and independent episodes does the real history contain for each
   question? Inputs to `triage`, to be supplied by registered descriptive work, not by this
   task.
5. Owner inputs: the activation date, the plausible range of effect sizes and the triage
   thresholds are proposals.

## 10. Disagreements with PLAN-01

Listed with numbers in `REPORT.md` §11: the PPV statement of §9.1 item 7 holds only when
prior × K × power is below the family-wise level; the pooled stream is stronger than a single
candidate only under the condition of result 7; "confirmable within months" for risk states
holds at horizons up to a week; the reserve is about 1 065 bars, not 700, at an activation at
the end of 2026; alpha spending must wait for the accepted block statistic; reserve budgets
are better stated as levels than as counts.

## 11. Next step

Wait for STAT-02 to deliver an accepted inference core. Then start CONF-01 from the integration
SHA that contains it, replace the B1-style batch statistic in `lab/conf01a_sim.py` by the
accepted one (in new CONF-01 files, not by editing these), re-run the power, search and
sequential experiments on reporting seeds outside the ranges of §3, and put the re-measured
`REPORT.md` §6.6 before the owner for decision FD-7.
