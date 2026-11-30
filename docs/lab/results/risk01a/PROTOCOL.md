# RISK-01A protocol — frozen before the reporting run

This file, the code and `choice.json` are committed together as milestone M2. No reporting seed
(namespace 128, seeds 50 000 000 and above) was drawn before that commit. After it: no retuning,
no rerun of a cell, no change of the decision rule or of the scripts that apply it. Anything
corrected with reporting results in view is labelled "post hoc, not binding" in the report and
would need a new protocol and fresh seeds to count.

Synthetic worlds only. Nothing here is a statement about a market, and no method is accepted
by this protocol.

## 1. Identity

| Item | Value |
|---|---|
| BASE | `95514f61bb82d6013dbfe18a4655c6a8d494901f` |
| Seed declaration committed in | `32f1a73` (M1), before any tuning draw |
| Simulation code (`lab/risk01a.py`, `lab/risk01a_worlds.py`, `lab/risk01a_sim.py`) | sha256 `cbe1ae192ad869a31fefd0cc0fc1423d69b97dd3f26d8350ce7e592d1df9bbdb` |
| Decision and table script (`lab/risk01a_tables.py`) | sha256 `cddb5de45984712faa0a47a36ab1e51155a03ef4bb60a10d5301d1f388f1e060` |
| `choice.json` (references and tests chosen on tuning seeds) | sha256 `b029ba962a2e14115c73fe751607c2c35df66b7b3a4b1cce8805ba748d7e4923` |
| `refs.json` / `tuning.json` | sha256 `f887039e3c0015ffa3f090b451090fb194b40291572d03c757acb849f2b21d97` / `5beb637855b96daa4673e4f641a332941ab002b7079fcfa5e6cc7d5c303ff0ee` |

`report.json` records the code and choice hashes it was produced with; `decisions.json` records
the hash of the table script and of `report.json`.

## 2. Reporting command, cells and counts

    python -m lab.risk01a_sim --suite report --out docs/lab/results/risk01a/report.json
    python -m lab.risk01a_tables --render docs/lab/results/risk01a --out docs/lab/results/risk01a/tables.md

Run once. The runner writes partial state to `data/risk-01a/work/report.partial.npz` and resumes
from it; chunks are merged in a fixed order, so an interrupted and resumed run gives the same
file as an uninterrupted one. The number of sessions is recorded in `report.json` and disclosed.

| Cells | Simulations each | Seeds |
|---|---|---|
| Null worlds `const`, `garch_t`, `regime`, `breaks`, `leverage`, `decline` | 2 100 | 50 000 000 + 100 000·lane + i, lanes 0–5 |
| Alternatives `signal:k0.2`, `signal:k0.4`, `signal:k0.8`, `volstate:acc1`, `volstate:acc0.75` | 1 000 | lanes 6–10 |
| CONF-01A comparison `ratio1:acc1`, `ratio1.5:acc1`, `ratio1.5:acc0.75` | 2 000 | lanes 20–22 |

One simulation is one path of 1 000 history bars and 2 500 prospective bars. Sample sizes 365,
700, 1 065, 1 500 and 2 500 are the first n prospective bars of the same path; a sample of n
bars has n − h decisions with a complete label. Horizons 7, 28, 56, 90.

## 3. What is computed

**Targets** (decision at the close of bar t, label over bars t+1 .. t+h, log units): realised
variance (sum of squared daily log returns), maximum drawdown (largest peak-to-later-trough
fall, the entry close being a peak), forward minimum return (the engine's `forward_min_return`
with execution lag 0).

**Target/score pairs (14).** `rv/mse_log`, `rv/qlike`; and for each of `rv`, `mdd`, `min`:
`pinball` at the risk-tail level (0.90, 0.90, 0.10), `brier` and `log` for the event beyond a
threshold fixed at the forecast origin (the 0.80, 0.80, 0.20 quantile of the history labels),
`crps` as twice the mean pinball loss over the 19 levels 0.05 .. 0.95. Event probabilities come
from the 19-level grid by linear interpolation, with 0.025 and 0.975 outside the grid.

**References.** Variance: `uncond`, `roll28`, `roll90`, `roll365`, `ewma94`, `ewma97`, `garch`
(GARCH(1,1), Gaussian QML by `arch` 9.0.0, refitted every 365 bars), `har` (direct h-bar
regression on the last day, 7-day and 28-day mean squared return, refitted every 365 bars,
floored at a tenth of the unconditional forecast). Each also calibrated to the score
(`c:<name>`): times the expanding mean of past label/forecast for QLIKE, plus the expanding
mean of past log errors for squared log error. Distributions: `emp`, `emp365`, `imp:<name>`
(scale implied by the variance reference times constant-volatility Gaussian quantiles),
`fhs:<name>` (that scale times expanding empirical quantiles of past standardised labels,
refreshed every 56 bars). The reference of a comparison is the best one of its world, target/score
and horizon as frozen in `choice.json` from suite `refs` (lowest mean score at 2 500 bars).

**Features in null worlds**, independent of the price by construction: `x_ar98` (AR(1), 0.98),
`x_ar999` (AR(1), 0.999), `x_trend` (AR(1) 0.9 plus a linear trend of random sign with unit
variance over the path), `x_ar999_z90`, `x_trend_z90` (the lab's trailing 90-bar z-score of
the two). Domain `d1` = `x_ar98`, `x_ar999_z90`, `x_trend_z90`.

**Modes.**
- `sym_best`: forecasts reference·exp(+c·z) ("candidate") against reference·exp(−c·z), c = 0.05
  on the log-variance scale (half of it on drawdown and minimum-return scales). Because z and
  −z have the same law and are independent of prices, the two have the same expected score:
  an exact null in both tails.
- `nest_best`: candidate = reference·exp(g·(z − m)); g is the least-squares slope of the log
  ratio label/reference on the feature over history windows complete at the origin, m the
  feature mean there; both frozen. Under the null the candidate cannot be better in
  expectation, so only the upper tail is a false positive.
- `sym_stress`: `sym_best` on the non-adaptive reference (`uncond`; `emp` for distributions),
  raw features only.

**Loss difference** d = loss(reference side) − loss(candidate side); the upper tail favours the
candidate. **Tests reported** (chosen in §5): ``hln`, `sub`, `nw3`, `fb05`, `bm4``; for `rv/qlike` also, after the exact
regrouping of the loss difference over realisation bars, ``iid`, `fb02`, `bm4`` (reported as `pb_<name>`).
Definitions are in `lab.risk01a.score_tests`; one-sided 5% in each tail.

**Alternatives.** `signal`: log variance = persistent base + κ·x(t−1), κ = 0.2, 0.4, 0.8;
`volstate`: the two-state world of CONF-01A's risk experiment, volatility ratio 1.5, mean state
length 60 bars, signal exact or 75% accurate. The candidate is `nest_best` on the informative
feature. Detection = upper-tail rejection.

**CONF-01A result 9.** Independent implementation of the comparison behind it on this task's
seeds: one-sided Welch test on non-overlapping h-bar windows of the log realised variance, and
of the indicator that the price falls by one h-bar standard deviation inside the window, by the
signal at the start of the window; at least 12 windows.

## 4. Decision rules

**Simulations that are not computed.** A test refuses a simulation by design (too few batches
or windows: fewer than 4) or numerically (constant loss difference, non-positive variance
estimate, non-finite statistic). Refused simulations are excluded from the numerator and the
denominator of every rate and from the mean; they are never counted as non-rejections. A cell
is complete only with at least 2 000 computed simulations. There is no classifier in this task,
so no simulation can be misclassified.

**Criterion (a).** Per (target/score, horizon, bars, test), over the null cells (world × feature
× mode):
- a rate passes when the upper end of its two-sided 95% Wilson interval is at most 0.075; the
  mean passes when |mean t| ≤ 0.1;
- reading `strict`: every `sym_best` and `nest_best` cell passes both one-sided rates and the
  mean; reading `upper`: `sym_best` as before, `nest_best` on the upper rate only; reading
  `stress`: the `sym_stress` cells, both rates and the mean;
- a reading is `valid` when every cell is complete and passes, `failed` when a complete cell
  violates, `incomplete` otherwise;
- each reading is computed over all five features (the criterion as written) and over domain
  `d1` (suffix `_d1`). A combination is called valid without qualification only under `strict`
  over all features. `upper`, and every `_d1` result, are reported as what they are: a different
  reading of the criterion (open question in the handoff) and a smaller domain outside which
  use is refused.
- every combination is written to `combinations.csv` with its readings, the worst cell and its
  bound; none is omitted.

**Criterion (b).** `tables.md` opens with the VAL-01 mechanism: for every target/score and test,
the largest one-sided rate over the cells {`regime`, `breaks`, `decline`} × {`x_ar999`,
`x_trend`}, all horizons and sample sizes, first on the non-adaptive reference, then on the
best reference.

**Criterion (c).** `power.csv` holds every alternative cell × combination with detections,
computed simulations and Wilson interval; `tables.md` shows, per cell, target/score, horizon and
sample size, the valid test with the highest detection rate (reading `upper`, all features; if
none, domain `d1`, marked †; if none, "no valid test"). Power of tests that are not valid is in
the CSV with their status and is not used for any statement.

**Criterion (d).** `tables.md` T3 gives, per world, target/score and horizon, the mean score at
2 500 bars of the frozen reference, of the best reference on the reporting paths, and of the
non-adaptive reference. Comparisons always use the frozen one.

**Size of an improvement.** At 2 500 bars, ratios of means over paths: QLIKE ratio
(candidate/reference); gain in out-of-sample R² of log variance, the R² being 1 − MSE/MSE of
the calibrated unconditional reference; relative pinball gain.

**Confirmable.** For an alternative cell, target/score, horizon and sample size, with the best
valid test: `confirmable` when the lower Wilson bound of the detection rate is at least 0.80,
`not confirmable` when the upper bound is below 0.50, otherwise `marginal`. One, two and three
years are 365, 700 and 1 065 bars. This is a reporting convention, not an acceptance criterion.

**CONF-01A result 9.** The re-measured rates are reported next to CONF-01A's with the same
verdict words; no threshold beyond those above is introduced.

## 5. What tuning decided (tuning seeds only)

- Suite `refs` (200 paths per cell, seeds 1 000 000–2 000 199): the best reference per world,
  target/score and horizon; in `choice.json`.
- Suite `tune` (600 paths per null world, seeds 10 000 000–10 500 599): share of null entries
  passing the rule of reading `upper`, per candidate test. Chosen by the declared rule (largest
  share; members within 0.02 tie and the first listed wins):

| test | passing entries | entries | share | reported |
|---|---|---|---|---|
| bm12 | 7746 | 16800 | 0.4611 | no |
| bm12h1 | 7604 | 16800 | 0.4526 | no |
| bm4 | 10389 | 16800 | 0.6184 | yes |
| bm8 | 8590 | 16800 | 0.5113 | no |
| fb02 | 10449 | 16800 | 0.6220 | no |
| fb05 | 10896 | 16800 | 0.6486 | yes |
| fb10 | 10181 | 16800 | 0.6060 | no |
| hln | 5781 | 16800 | 0.3441 | yes |
| nw1 | 3195 | 16800 | 0.1902 | no |
| nw3 | 3585 | 16800 | 0.2134 | yes |
| pb_bm12 | 666 | 1200 | 0.5550 | no |
| pb_bm4 | 800 | 1200 | 0.6667 | yes |
| pb_bm8 | 708 | 1200 | 0.5900 | no |
| pb_fb02 | 809 | 1200 | 0.6742 | yes |
| pb_fb05 | 815 | 1200 | 0.6792 | no |
| pb_fb10 | 742 | 1200 | 0.6183 | no |
| pb_iid | 227 | 1200 | 0.1892 | yes |
| sub | 8596 | 16800 | 0.5117 | yes |

Tests not chosen stay in `tuning.json` with their counts and are not run on reporting seeds.

## 6. Known limits, stated before the run

- Sample sizes share paths, so cells of different n are dependent; each is a valid marginal.
- GARCH and HAR are fitted on the history for the bars before the origin (in sample there);
  those bars are never scored, but they calibrate `fhs` quantiles, score calibration and the
  nested coefficient, as a real study would.
- 2 100 simulations leave a margin of 100 for refusals. A cell with more refusals is
  incomplete, whatever its rates.
- With about 60–90 null cells per combination, a test of exact size 5% fails some cell by
  chance in a noticeable share of combinations. The criterion is applied as written.
- A trending or near-unit-root feature is a null only over the ensemble (random sign). Given
  its path, a reference whose error has a persistent level makes one side of the symmetric pair
  truly better in that sample. Rejections in those cells are reported as failures of the
  comparison design, which is what criterion (b) asks about.
- Execution lag 0 only. Daily bars only. One tilt size. No sequential design (out of scope).
