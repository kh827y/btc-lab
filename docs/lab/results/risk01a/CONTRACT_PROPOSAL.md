# RISK-01A — proposal for contract v2: risk-forecast comparisons

A written proposal for CORE-02 and CONF-01. Nothing here changes `lab/spec.py`, the engine or
the ledger, and no method named below is admitted by being proposed. Numbers and statuses are
those of `REPORT.md` and `tables.md` in this directory (synthetic worlds only).

## 1. Why a separate object

A risk forecast is not a position. A timing spec says when to hold; a risk-forecast comparison
says that one frozen forecaster of a future risk quantity scores better than a simple
reference. DEC-01 (`docs/lab/DECISION_EVALUATION.md` §8.2) already asks for "forecast specs"
as a separate kind; this proposal fills that row for the three risk targets of CORE-02 item 1.

Three results of this task shape the object:

1. A score is only meaningful for the functional it elicits, so the forecast form and the score
   are one choice, not two (REPORT §2).
2. By the criterion as written the comparison holds its level in no cell. Judged on the tail
   that would claim a better candidate, it does so only against an adaptive, score-calibrated
   reference and, apart from 21 cells, only for a feature that is stationary or causally
   standardised; so the reference policy and the feature class are part of the identity of the
   comparison, not reporting detail (REPORT §5, tables T1 and T2).
3. The valid tests differ by horizon and sample size, and nearly half of the cells have no
   valid test even on the smaller domain; so admission is per cell and a spec outside an
   admitted cell must be refused, not approximated (tables T2, T5).

## 2. What works today inside contract v1

Under v1 the object travels in `extensions["RISK-01A"]`, which the engine ignores: `compute_id`
is unchanged and `spec_id` changes (tested with the block below on
`lab/examples/conditional_rule.json`). A v1 spec carrying it is a record of intent only: the
engine computes none of it.

```json
"extensions": {"RISK-01A": {
  "schema": "btc-lab/risk-forecast/0",
  "status": "proposal",
  "target": {"kind": "realised_variance", "horizon": 28, "execution_lag": 0, "price": "close",
             "units": "log"},
  "forecast": {"form": "mean", "candidate": "<spec or plugin digest>", "frozen_at_bar": 1000,
               "feature_class": "standardised", "feature_transform": {"op": "zscore", "w": 90}},
  "score": "qlike",
  "reference": {"set": ["uncond", "roll28", "roll90", "roll365", "ewma94", "ewma97", "garch", "har"],
                "calibration": "score", "refit_every": 365,
                "selection": "lowest mean score on history, fixed at the freeze"},
  "comparison": {"statistic": "mean_score_difference", "side": "candidate_better", "level": 0.05,
                 "test": "<method id>", "bars": 700, "decision_step": 1,
                 "minimum_useful_effect": {"unit": "qlike_ratio", "value": 0.95},
                 "power_at_minimum_effect": "<from the admitted table>"}
}}
```

## 3. Proposed objects for contract v2

### 3.1 Targets (additive to `forward_log_return`, `forward_min_return`)

| `target.kind` | Label of decision bar t (entry at close t + L, horizon h) | Notes |
|---|---|---|
| `realised_variance` | Sum of squared daily log returns over bars t+L+1 .. t+L+h | `units: "log"`. Realised volatility is its square root per bar; quantile and event forecasts carry over unchanged, a mean forecast does not (state which is meant). |
| `forward_max_drawdown` | Largest log fall from a close to a later close among closes t+L .. t+L+h | Non-negative; the entry close counts as a peak. |
| `forward_min_return` | Existing label, unchanged | Listed because its forecast forms below are new. May be positive. |

Reference implementations with tests: `lab.risk01a.realised_variance`, `max_drawdown`,
`forward_min` (the last is checked against `lab.engine.target`). Every label matures h + L bars
after the decision; the existing maturity rule applies.

### 3.2 Forecast forms and the scores allowed for each

| `forecast.form` | Meaning | Scores allowed | Refuse |
|---|---|---|---|
| `mean` | Conditional mean of the label (variance target only) | `qlike` | `mse_log` on a `mean` forecast: it elicits another functional |
| `mean_log` | Conditional mean of the log label (variance target only) | `mse_log` | `qlike` |
| `quantile` | One quantile at a stated level | `pinball` at that level | any other level |
| `probability` | Probability that the label is beyond a threshold | `brier`, `log` | a threshold not fixed before the first scored bar; probabilities of 0 or 1 under `log` |
| `quantile_grid` | Quantiles at a stated list of levels | `crps_grid` (twice the mean pinball loss) | grids that differ between candidate and reference |

A spec states the form; the validator derives the admissible scores and rejects the rest. An
event threshold is a number in the spec (or a rule evaluated on data strictly before the
freeze); "the top quintile of the evaluation sample" is not a threshold.

### 3.3 Reference policy

- `reference.set`: names from a registry of simple references with fixed definitions
  (`lab.risk01a` holds one candidate registry: unconditional, rolling, exponentially weighted,
  GARCH(1,1), daily HAR, Gaussian-implied and filtered-empirical quantiles).
- `reference.calibration: "score"`: each reference is rescaled causally to the functional of
  the score (REPORT §3.2). Without it a candidate can "win" by a constant.
- `reference.selection`: one of `"fixed:<name>"`, `"history_best"` (lowest mean score on data
  before the freeze), `"all"` (the candidate must beat every reference; the comparison record
  then holds one result per reference and the claim is the weakest of them).
- A non-adaptive reference alone (`uncond`, `emp`) is refused for a claim about a feature: on
  such a reference a slow feature is rewarded for tracking the level of volatility.

### 3.4 Feature class

`forecast.feature_class`: `"stationary"`, `"standardised"` (a causal trailing transform with a
stated window) or `"raw_persistent"`. The class is declared, and checked by a causal screen
that CORE-02 or STAT-04 would have to define (this task measured the classes; it did not build
a screen). `raw_persistent` is refused for confirmation.

### 3.5 Comparison record (the evidence)

One record per comparison, in the body of an existing record kind; no new ledger kind is
requested (ICD-D).

```json
{"kind": "risk_forecast_comparison", "schema": "btc-lab/risk-comparison/0",
 "spec_digest": "...", "target": "...", "form": "...", "score": "...", "horizon": 28,
 "bars": 700, "decisions": 672, "first_bar": 1000, "last_label_bar": 1699,
 "reference": {"name": "c:garch", "selected_by": "history_best", "history_mean_score": 0.231},
 "mean_score": {"candidate": 0.224, "reference": 0.231},
 "mean_difference": 0.007, "relative": {"unit": "qlike_ratio", "value": 0.970},
 "test": {"method": "<METHOD_ID>", "t": 1.9, "critical": 2.774, "side": "upper",
          "reject": false, "computed": true, "refusal": null},
 "admission": {"cell": ["rv/qlike", 28, 700, "<METHOD_ID>", "standardised", "history_best"],
               "status": "looked up by the caller in admissibility.json"},
 "series_digest": "sha256 of the per-decision table"}
```

The per-decision table (decision bar, maturity bar, both forecasts, label, both losses) is
stored beside the record and hashed into it, so that any admitted test can be recomputed.
A method reports `computed` and `refusal` only; it never declares a cell admitted (ICD-H).

## 4. What a preregistration of one comparison must fix

Before the first scored bar exists:

1. Target, horizon, execution lag, price column and units.
2. Forecast form, level or grid, and for an event the threshold as a number.
3. The candidate, frozen: transforms, coefficients, the digest of its code; no refit inside the
   evaluation window unless the refit rule itself is frozen.
4. Feature class and the causal transform that puts the feature in it.
5. Reference set, calibration, refit schedule and selection rule; the selected reference and
   its history score once the freeze is made.
6. The score, the test with every constant, the one-sided direction, the level.
7. The number of bars and the decision step; no look before that number (sequential designs
   are CONF-01's and are not covered here).
8. The minimum useful effect in the unit of the score (QLIKE ratio, R² gain of log variance,
   relative pinball gain) and the power at that effect from an admitted table; a comparison
   whose power is inadequate is not opened (policy v6 already says so for confirmatory work).
9. One primary comparison. Other horizons, scores and references are secondary and are named
   as such; a family needs its own error control.
10. What counts as a refusal (too few independent windows, a constant loss difference) and
    that a refusal is "no evidence", never a pass.
11. Data and code versions.

## 5. Methods that need an admissibility status before use

Each of these is a measured candidate here and nothing more. Admission is STAT-04's lookup,
keyed at least by (target, score, horizon, bars, test, feature class, reference policy).

| Method | Where measured | What this task found (reporting run; not an admission) |
|---|---|---|
| Batch-means t test on a loss difference, four batches of at least 2h bars | T2, `bm4` | Not valid by the criterion as written. Upper-tail reading: 16 of 280 cells over every feature, 128 over stationary or standardised features (20 failed, 132 incomplete). Refused below 9h bars |
| Fixed-b Bartlett test, bandwidth half the sample | T2, `fb05` | Same status; 15 of 280 and 105 of 280 (96 failed, 79 incomplete) |
| Non-overlapping-window t test | T2, `sub` | 2 and 53 of 280; fails with raw persistent features |
| QLIKE regrouped over realisation bars, then fixed-b or batch means | T2, `pb_fb02`, `pb_bm4` | 0 of 20 over every feature; 11 and 16 of 20 over stationary or standardised features. Often the most powerful valid test for QLIKE (T4) |
| Diebold–Mariano with the Harvey–Leybourne–Newbold correction | T2, `hln` | 0 and 11 of 280: **refuse** for overlapping risk losses |
| Bartlett long-run variance with normal critical values | T2, `nw3` | 0 of 280 in either domain: **refuse** |
| Martingale-difference statistic on the regrouped series | T2, `pb_iid` | 0 of 20: **refuse** |
| Score calibration of a reference | T3, REPORT §3.2 | Decides which reference is best in 6 of 6 null worlds for at least one score; needs its own truncation test in the core |
| Gaussian-implied and filtered-empirical quantile references | T3 | Best distribution reference in 515 of 528 entries; definitions only |
| Quantile-grid CRPS and grid probabilities with the 0.025/0.975 tail rule | REPORT §2, §5.4 | A convention; other grids are other scores. The tail rule makes event comparisons uncomputable when the event leaves the grid |
| Frozen nested candidate (slope on history) | T4, REPORT §6.1 | A construction for power tables, not a recommended model; a weak true signal makes it worse than the reference |

Every status above is conditional on the coordinator's reading of criterion (a) for nested
candidates and on a causal screen for the feature class; by the criterion as written no method
of this task is valid in any cell.

Not requested: a new ledger record kind, a new search mode, or any change to `decide`.

## 6. Open points for CORE-02, STAT-04 and CONF-01

1. Whether the comparison is computed inside the engine or stays a pure function applied to a
   per-decision table that the engine writes. The second needs the smaller core change.
2. A causal screen for the feature class (§3.4). Without it the class is a declaration.
3. The admissibility key needs the feature class and the reference policy; ICD-G has no field
   for either. A measurement file for this track would need `extensions` or two more
   coordinates.
4. Execution lag above zero, decision steps above one and intraday bars were not measured.
5. Sequential looks at a growing comparison are out of scope here and would change every size.
