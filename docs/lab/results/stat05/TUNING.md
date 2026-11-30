# STAT-05 tuning record (M2)

Synthetic data only. Everything in this file was measured on tuning or development seeds of
namespace 129 (`SEEDS.md`). No reporting seed was drawn before the protocol commit. Rates on 150 –
400 simulations per cell decide nothing about the acceptance criteria; they were used to choose the
design that `PROTOCOL.md` freezes. Rejected variants are kept here with their numbers.

Files: `tuning_v1.json` (first pass, code of `324fb8f`, stopped by its time budget with 10 of 18
units done), `tuning_v2.json` (second pass, code of `90e36a3`, code hash `0640c6f7248e`, complete,
1 732 s on two cores), `assessment_tune.json` (the decision rules of `lab.stat05_assess` applied to
the second pass; every record is "incomplete" by construction because no cell has 2 000
simulations), `experiments/` (development and paired experiments).

    python -m lab.stat05_run --suite tune --out docs/lab/results/stat05/tuning_v2.json
    python -m lab.stat05_run --assess docs/lab/results/stat05/tuning_v2.json
    python docs/lab/results/stat05/view_null.py docs/lab/results/stat05/tuning_v2.json map own
    python docs/lab/results/stat05/power_pooled.py docs/lab/results/stat05/tuning_v2.json power

(the two view scripts need the repository root on `PYTHONPATH`).

## 1. What was chosen

`own`: the returns are held fixed, a column is randomised only when at least 95% of its innovation
variance is its own (not explained by current and past returns), and only rules that
`lab.stat02.classify` assigns to class `exogenous` are judged. Everything else is refused with
`eligible: false`. Statistic: per-bar timing covariance over its own realised variation; 99
surrogate columns for a single test and 99 surrogate datasets for a family (single-step maximum
statistic).

## 2. Variants measured and set aside

True-null single tests, one-sided 5% rejection in percent (upper / lower), horizons and rules
pooled, by the class the classifier assigned; `m` is the pooled mean of the standardised statistic.
Second pass, 200 simulations per cell.

| Variant | What differs | World, rows | Exogenous | Responsive |
|---|---|---|---|---|
| `hold` | a responsive column keeps its fitted response to returns; only the remainder is randomised | garch 700 | 3.8 / 4.4 | 4.4 / 3.8 |
| | | garch 2500 | 4.3 / 5.4 | 3.8 / 4.8 |
| | | drift400 700 | 5.1 / 3.9 | 4.2 / **16.8**, m −0.56 |
| | | drift400 2500 | 4.2 / 4.5 | 0.6 / **59.4**, m −2.37 |
| | | market 700 | 4.1 / 3.9 | 5.9 / 5.3 |
| | | market 2500 | 4.5 / 4.4 | 6.4 / 5.5 |
| `hold_slow` | `hold` plus slow two-sided sums of returns in the response, innovations projected | garch 2500 | 4.8 / 3.7 | 4.4 / 4.6 |
| | | drift400 700 | 5.6 / 5.4 | 6.4 / 5.2 |
| | | drift400 2500 | 4.5 / 4.6 | **9.1** / 3.6, m +0.21 |
| `own_corr` | `own` with the plain correlation statistic | drift400 2500 | 5.1 / 4.6 | refused |
| `own_causal` | `own` with causally centred positions and labels | drift400 2500 | 4.9 / 4.9 | refused |
| `own` (chosen) | | garch 700 / 2500 | 5.1 / 4.8, 5.0 / 5.0 | refused |
| | | drift400 700 / 2500 | 5.6 / 4.8, 5.5 / 4.7 | refused |
| | | drift1400 700 / 2500 | 4.8 / 4.4, 5.2 / 4.9 | refused |
| | | market 700 / 2500 | 5.3 / 3.6, 5.1 / 5.2 | refused |
| | | market with hidden drift 700 / 2500 | 5.2 / 4.5, 4.0 / 5.5 | refused |
| | | weak 700 / 2500 | 4.4 / 4.6, 5.6 / 4.3 | refused |
| | | endo 700 / 2500 | 5.1 / 5.4, 4.2 / 4.8 | refused |

Reading:

- `hold` is near nominal for responsive rules while the response to the return shock is all that
  ties column and returns together, and fails under a hidden drift regime: the fitted response
  absorbs the shock but not the drift, so the remainder of a column that follows the return shock
  is not exchangeable in sign given the realised path. First pass, 199 surrogates: 71 – 73% in the
  lower tail under `drift400` at 2 500 rows. This is the same conflict STAT-01 and STAT-02 met, in
  another form: conditioning on the returns removes the dependence on the return law but not the
  dependence between a responsive feature and a drift the feature cannot see.
- `hold_slow` (slow sums of earlier and later returns as regressors) repairs most of it and is
  still 9.1% in the upper tail at 2 500 rows with a mean statistic of +0.21, above the limit of
  criterion (b). It was not developed further.
- First pass only: `holdk` (half of the first-order persistence correction), `holdc`, `ownc`
  (causal statistic) and `plain` (no response model at all) are in `tuning_v1.json`; none removed
  the drift failure of responsive rules.
- `own_corr` and `own_causal` have null rates like `own`; they lose power (below).

Power, one-sided 5% rejection of the planted direction as a ratio to B1 (unconditional: refused
simulations count as not rejected), 400 simulations per cell:

| Signal, rows | B1 | `own` | `own_corr` | `own_causal` | I1 | STAT-02 |
|---|---|---|---|---|---|---|
| 0.06, 700 | 17.9% | 0.939 | 0.930 | 0.824 | 0.705 | 0.738 |
| 0.06, 1200 | 24.3% | 0.885 | | | 0.812 | 0.840 |
| 0.06, 2500 | 36.5% | 0.938 | 0.934 | 0.919 | 0.921 | 0.911 |
| 0.06, 4000 | 47.2% | 0.976 | | | 0.968 | 0.961 |
| 0.12, 700 | 35.8% | 0.905 | 0.911 | 0.826 | 0.739 | 0.790 |
| 0.12, 1200 | 47.9% | 0.932 | | | 0.868 | 0.894 |
| 0.12, 2500 | 68.7% | 0.956 | 0.963 | 0.937 | 0.952 | 0.951 |
| 0.12, 4000 | 80.6% | 0.982 | | | 0.989 | 0.984 |

(`own_corr` and `own_causal` ran on their own section and seeds, where B1 was 18.3%, 37.1%, 36.0%
and 67.7%.) Single cells at or above 0.9 of B1 by `power_pooled.py`: `own` 48 of 64, I1 29,
STAT-02 32. The committed assessment (`lab.stat05_assess`, the count that decides) gives 47 of 64
for `own`; the difference of one cell between the two scripts was not traced. The expected
outcome of criterion (d) on reporting seeds is therefore "not met in every cell", with the loss
quantified.

Surrogate count (development seeds, 700 rows): 0.924 of B1 with 99 surrogates against 0.939 with
199 (`experiments/dev2/p3_reps*.txt`). 99 was kept so that the reporting plan fits two cores.

## 3. Families (second pass, 150 searches per cell, any false promotion at 5% / 10%)

| Cell | `own` upper | `own` lower | `own` two-sided | B1 two-sided | STAT-02 tier two-sided |
|---|---|---|---|---|---|
| null_garch, grid | 5 / 14 | 6 / 14 | 6 / 12 | 7 / 17 | 5 / 11 |
| null_drift, grid | 4 / 14 | 8 / 18 | 5 / 12 | 10 / 18 | 11 / 18 |
| garch, stress map | 3 / 10 | 7 / 9 | 7 / 10 | 14 / 19 | 7 / 15 |
| drift400, stress map | 10 / 17 | 8 / 14 | 12 / 18 | 22 / 32 | 7 / 14 |
| weak columns | 8 / 16 | 9 / 19 | 7 / 16 | 10 / 18 | 7 / 13 |
| slow regime 400, ρ 0.995 | 8 / 16 | 6 / 14 | 8 / 15 | 34 / 48 | 1 / 1 of 3 eligible |
| market grid | 11 / 21 | 12 / 18 | 9 / 24 | 12 / 21 | 8 / 15 |
| `hold`: null_feedback, grid | 3 / 11 | 5 / 14 | 5 / 12 | | |
| `hold`: drift400, stress map | 2 / 7 | 8 / 24 | 7 / 11 | | |

Counts out of 150. Nominal is 7.5 and 15. Nothing here can meet or fail criterion (c); the market
grid and the drift stress map are the cells to watch on reporting seeds.

Family power (`linear`, signal 0.12, 2 500 rows, 100 searches): a true member promoted at 5% in 87
(upper) and 81 (two-sided) searches.

## 4. Positive control (tournament cell `effect/linear@3`, 100 worlds, tuning seeds)

| Pipeline | Worlds with a true claim at 10% | Worlds with a false claim at 10% |
|---|---|---|
| B1 (`baseline`) | 94 | 11 |
| I1 (`i1_candidate`) | 0 | 14 |
| STAT-02 (`lab.stat02:pipeline`) | 93 | 7 |
| `own`, two-sided family | 0 | 12 |
| `own`, upper claims only | 0 | 12 |
| `hold`, two-sided family | 95 | 10 |
| `hold`, upper claims only | 97 | 11 |

The planted cell of the BENCH-01 market world sits on the column `flow`, which responds to the
return shock; all 66 rules of the declared family that use it or another responsive column are
class `responsive` and are refused by `own`. The chosen method therefore cannot find the positive
control by construction, and `hold` finds it but is not valid under a hidden drift. This is the
expected "not met" of criterion (d) on reporting seeds and is not tuned away.

## 5. Changes between the passes

Decided on tuning and development seeds only, before the second pass (`64894be`, `90e36a3`):
responsive columns refused instead of held; a break of level or scale of a column gets its own
constant on each side; the per-bar statistic on one scale for every member, so that a family needs
no pilot draws; 99 instead of 199 surrogates; a thinner rule set of the stress map. After the
second pass nothing in the method was changed.
