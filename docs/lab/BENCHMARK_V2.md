# Benchmark v2: market-like worlds and the whole-pipeline tournament (BENCH-01)

**Status.** Development instrument for PLAN-01 wave 1, built from baseline B1
`a818d4bf8a99e5ffc3c3da8649e2413171f32c94`. Synthetic data only. Nothing here is fitted to, or
evaluated on, market data, and nothing here activates a research policy or authorises work on
real outcomes. A score in this document describes how a lab configuration behaves on worlds
whose truth is known. It is not evidence about the Bitcoin market.

This document is written milestone by milestone. Sections marked *pending* describe work that
is not in the repository yet; `docs/lab/handoffs/BENCH-01.md` states exactly what exists.

| Milestone | Content | State |
|---|---|---|
| M1 | Interfaces (§2), trap worlds (§3.1), harness, acceptance criteria fixed in advance (§6) | done |
| M2 | Market generator, feature classes, parameter file, stylized-fact tests (§3.2–3.4) | done |
| M3 | Effect library, decoys, full development suite and results (§3.5, §3.6, §7) | pending |
| M4 | Governance: protected seeds, evaluation budget, blind world families (§8) | pending |

## 1. What the instrument is for

`docs/lab/BENCHMARK.md` measures statistical procedures on one fixed search over simple worlds.
PLAN-01 §2.3 showed that those worlds flatter the method: the engine misjudges rules computed
from the price (probe A) and slow level rules in long drift regimes (probe B), and v1 has no
cell in which either can happen. Benchmark v2 adds what v1 lacks:

1. **Trap worlds** on which the B1 engine is known to fail. A benchmark the present engine
   passes on these cells is defective.
2. **Market-like worlds** with long regimes, long-memory volatility, jumps, a leverage effect
   and feature classes that mirror real panels.
3. **Planted effects in decision units** (ideal Sharpe ratio 0.2–1.0), each verified by an
   oracle rule.
4. **Decoys** for any `Dataset`: surrogate returns for given features, surrogate features for
   given returns.
5. **A tournament** that scores a whole pipeline, not one statistic.
6. **Governance** for a protected suite.

It defines no inference method. The `baseline` pipeline is the unmodified B1 engine; its
compute fingerprint is `113ad4f591ea46b1…`, the fingerprint of `docs/lab/benchmark_dev.json`.

## 2. Interfaces

### 2.1 ICD-C: worlds

```python
lab.markets.make(kind, seed, n=3200, **params) -> (Dataset, truth)
```

`Dataset` is `lab.access.Dataset` unchanged. `truth` holds at least `kind`, `beta`, `effect`,
`sources`, as `lab.worlds.make_world` does, and in addition:

| Key | Meaning |
|---|---|
| `sharpe` | Ideal annual Sharpe ratio of the planted effect; 0 in a null world |
| `null_columns` | Columns that carry no information about future returns, by construction |
| `entangled` | Columns related to future returns although nothing was planted on them (for example price-derived columns in a world with drift regimes). A claim that uses one is excluded from both the false and the true count |
| `hidden` | Arrays a judge needs and a pipeline must never receive: `planted_mean` (planted part of the conditional mean of each bar's return), `regime`, `vol` |
| `params` | The resolved parameters of the world |

A world is deterministic in `(VERSION, kind, seed, n, params)`. Generators seed with
`[103, stream, seed]`; the stream table `lab.markets._STREAM` is frozen and a new component
takes the next free number. `lab/worlds.py` and its streams are not touched.

A world module written by someone else joins the tournament by exposing the same `make`; a
cell names it in `world["module"]` (§4). This is how the coordinator registers STAT-01's stress
nulls at I1 and how a blind party's world families are run (§8). BENCH-01 imports neither.

### 2.2 ICD-F: procedure

```python
procedure(specs, series, ds, seed) -> {"promoted": bool[K], "p_adj": float[K]}
```

- `specs`: K normalised contract-v1 specs, a complete fixed family.
- `series`: `engine.compute(spec, ds)` for each of them.
- `ds`: the exploration rows; `seed`: the only source of randomness the procedure may use.
- `promoted[k]`: the procedure's decision at its own level. `p_adj[k]`: its adjusted p-value;
  the tournament also reads it at 0.05 and 0.10 so that procedures are compared at equal
  nominal levels.
- Optional `stat: float[K]`, a signed statistic. Its sign is the direction of the claim.

Two procedures are implemented in `lab/tournament.py`, both by calling the frozen ICD-B
functions and nothing else: `sign_flip(alpha, reps)` is the family rule exactly as
`lab.benchmark.one_world` applies it; `batch_t(alpha)` is the engine's rule for one
prespecified hypothesis (`trial_statistics`, `reserve_check`).

### 2.3 ICD-F: pipeline

```python
run(dataset, budget, seed) -> list of {"compute_id", "grade", "claimed_effect", ...}
```

A pipeline is everything between a dataset and a list of graded claims: generator, search,
promotion, reporting.

| Argument | Content |
|---|---|
| `dataset` | The rows the pipeline may use. The tournament passes exploration rows only; it never passes `truth` |
| `budget["trials"]` | The most hypotheses the pipeline may compute |
| `budget["family"]` | `None`, or a declared list of normalised specs. When given, the pipeline judges exactly these hypotheses and its own generator is bypassed. This is how a known defect is pinned to the rules that trigger it |
| `budget["mode"]` | `"family"`: one search with multiplicity accounting. `"single"`: every hypothesis is its own prespecified test, as in a reserve check |
| `seed` | The only source of randomness |

One record per hypothesis the pipeline evaluated:

| Key | Required | Meaning |
|---|---|---|
| `compute_id` | yes | `lab.spec.compute_id` of the hypothesis |
| `grade` | yes | `None` for "tested, nothing claimed"; any other value is a claim. `baseline` uses `E2` for a family promotion and `E1` for a single-test rejection |
| `claimed_effect` | yes | The pipeline's estimate of the timing covariance: the mean over evaluated decisions of (position − mean position) × (forward log return over the horizon − its mean), in log-return units. This is the engine's `timing_cov`. The estimand is fixed so that claims can be compared with the truth |
| `direction` | no | +1 or −1, the direction of the claim. Defaults to the sign of `claimed_effect` |
| `p_adj` | no | Adjusted p-value; lets the tournament report at 0.05 and 0.10 as well as at the pipeline's own threshold |
| `claimed_ci95` | no | Reported 95% interval for `claimed_effect`; scored for coverage |
| `spec` | when `budget["family"]` is `None` | The normalised spec, so that the tournament can compute the truth of a hypothesis it did not declare |

A pipeline that includes a reserve step carves the reserve out of the rows it is given and
reports the result as another grade; the tournament scores every grade it sees. Returning
tested hypotheses with grade `None` gives the tournament its denominators.

`lab.tournament.family_pipeline(name, version, family_rule, single_rule, generator)` builds a
pipeline from two procedures and a generator. `baseline` is
`family_pipeline("baseline", "b1", sign_flip(0.10), batch_t(0.10))` with the `lab.search.grid`
generator: promotion at the proposed policy threshold of 0.10, a one-sided 5% test in each
tail for a single hypothesis. A pipeline defined elsewhere is run with
`--pipeline package.module:attribute`.

## 3. Worlds

### 3.1 Trap worlds (`lab/markets/traps.py`)

Both are null by construction for the rule families they are paired with. Every claim on them
is false.

| Kind | Design | Rule family | Defect of the B1 engine |
|---|---|---|---|
| `trap_price` | Constant expected return, GARCH(1,1) volatility, Student-t(5) shocks: the law of `lab.worlds` `null_garch`. The price is the only column | `price`: trend (close above its 200-bar mean), momentum (90-bar return positive), two dip rules (close in the lowest quarter of its 365-bar range; 30-bar return below −15%), horizons 7, 28, 90 | Probe A. Positions are centred by their full-sample mean, which for a return-driven rule is correlated with the sample's total return. Dip rules are judged favourable and trend rules unfavourable far more often than the nominal 5% per tail |
| `trap_slow` | Expected return ±`drift` a day in regimes of mean length `regime_len`; six AR(1) features of persistence `rho`, unrelated to anything; GARCH volatility | `level`: raw level above 0 and above 1, 365-bar z-score, 730-bar rank on each feature, horizons 28 and 90 (48 configurations) | Probe B. Slow features align with the few regimes by chance and batches are not independent. The family test promotes in up to 40% of null worlds |

Each trap has cells in which the defect must **not** appear, so that a failure is attributed
to its cause and not to the harness: `trap_slow` without drift (control), and the lab's own
90-bar-standardised grid on the trap world (control). One probe-B row, fast features with
100-bar regimes, measured 7.0% in the probe: above nominal and below the failure standard. It
is reported without an expectation (boundary).

The trap worlds reimplement the designs of `docs/lab/plan01/probes.py` on BENCH-01's own
random streams, so their seeds are ones nobody has tuned on. Two further cells run probe A on
the probe's own worlds and seeds (`lab.worlds` `null_garch`, seeds 50000 upward) and must
reproduce the committed counts exactly; that shows the harness measures what the probe
measured.

### 3.2 Market generator (`lab/markets/process.py`)

`make("market", seed, n, **overrides)`. Daily bars; a burn-in of 2 010 bars is simulated and
dropped, so every state is stationary at the first row.

| Component | Construction | Why |
|---|---|---|
| Regimes | A latent two-state process with geometric durations of mean `regime_len` (550 bars) and a random initial state. The expected return is `drift + regime_drift × regime`. `regime_drift` is **0 by default** | With drift regimes returns are predictable from the price itself. The default null world must be the null the lab's inference assumes; the regime world is a separate, explicitly different cell (§3.3) |
| Volatility | Log-volatility is the sum of three AR(1) components with time constants 4, 40 and 400 bars (variance shares 0.2, 0.4, 0.4), standard deviation 0.5. The normalisation is exact, so the unconditional variance is the stated one | A GARCH(1,1) forgets within months. Three scales give the slow, hyperbolic-looking decay of the autocorrelation of absolute returns |
| Leverage effect | Yesterday's return shock enters every volatility component with weight −0.4 | Negative returns raise later volatility |
| Jumps | With probability 0.8% a day a jump N(−2%, 10%) is added, mean-compensated | Crash and squeeze days that a diffusion does not produce |
| Shocks | Gaussian; heavy tails come from stochastic volatility and jumps | Keeps every moment finite and the normalisation exact |

Volatility is a function of past shocks only, so it is independent of the current shock and
the generator is vectorised. Each component has its own random stream: a null world and its
regime or planted twin with the same seed share noise, volatility and features.

### 3.3 Feature classes

| Column | Class | Construction | Null when returns are unpredictable | Null with drift regimes |
|---|---|---|---|---|
| `flow` | Flow-like, contemporaneous feedback | AR(1), persistence 0.8; its shock is correlated 0.5 with the same day's return shock | yes | yes |
| `lev` | Leverage-like, responds to past returns | AR(1), persistence 0.97; 70% of its shock is yesterday's standardised return | yes | **no** (entangled) |
| `val` | Slow valuation-like | Log price minus its own exponential average over 365 bars | yes | **no** |
| `slow` | Slow, exogenous | AR(1), persistence 0.995 | yes | yes |
| `macro` | Macro-like, publication lag | Monthly step series (30 bars), first print, stamped on its reference month with `availability_lag` 43 = 29 + 14, which makes the engine see each value from the 14th bar after month end and not before | yes | yes |
| `macro_r1` | Macro-like, revised | The same months after one revision, `availability_lag` 73 | yes | yes |
| `event` | Sparse events | Independent 0/1, 2% of bars | yes | yes |
| `late` | Late-starting series | AR(1), missing for the first 40% of the sample | yes | yes |
| `brk` | Definition break | AR(1) whose scale (×2.5) and level (+1.5) change at mid-sample | yes | yes |
| `rvol` | Price-derived volatility | Log of trailing 30-bar realised volatility | yes | **no** |
| `regime` | Observable trend state | +1 when the close is above its 200-bar mean, else −1. Read by the grid's regime-conditional variants | yes | **no** |
| `close` | Price | Rules computed from it (trend, momentum, dip) are price-derived | yes | **no** |

"Null" means: carries no information about future returns by construction. In a world with
drift regimes the price-derived and return-driven columns are genuinely predictive (trend
following works there), so a claim on them is neither a false nor a planted discovery; they
are listed in `truth["entangled"]` and such claims are excluded from both counts. Cells with
drift regimes therefore declare families on the exogenous columns only.

The true latent regime is **not** a column. `lab.worlds` exposes its regime as a feature; no
real panel contains one, so here the only regime information a pipeline gets is the
price-derived trend state. `trap_slow` keeps the v1 convention because it reproduces probe B.

Revisions are represented under the frozen `Dataset` interface as two honestly declared
columns. The revised-history error (final values served with the first-release lag) is not
built here: PLAN-01 assigns revision worlds to DATA-01.

### 3.4 Parameter file and stylized-fact targets (`lab/markets/params_v1.json`)

The file holds the process and feature parameters, and a list of targets, each with a
statistic, a band `[low, high]`, `basis` and `reasoning`. **Every target is an assumption.**
`status` is `assumed` and `calibrated_to` is `null`. None of the values was measured on market
data; where a band cites the literature it cites a qualitative stylized fact, not a number for
Bitcoin.

A later calibration, if the owner approves the use of exploration-zone data for it, fills the
same file: measured intervals replace `low`/`high`, `basis` becomes `measured`,
`calibrated_to` records the snapshot hash, `process` is refitted on the tuning seed block
only, and `lab.markets.VERSION` is raised so that old and new worlds are never confused.

| Target | Band | Reasoning (abridged) |
|---|---|---|
| Daily volatility | 0.027–0.033 | 3%, as `lab.worlds`, so v1 and v2 effects are comparable |
| Days with a move above 9% | 1.0–2.2% | Heavy tails; Gaussian 0.27%, v1's Student-t(5) about 1.2% |
| Days with a move above 15% | 0.05–0.5% | Jump days between once in five years and twice a year |
| Lag-1 autocorrelation of returns | ±0.03 | Linearly unpredictable in the null world |
| Lag-1 autocorrelation of absolute returns | 0.15–0.40 | Volatility clustering (Cont 2001) |
| Lag-250 autocorrelation of absolute returns | 0.02–0.15 | Long memory (Ding, Granger and Engle 1993) |
| Ratio of lag-100 to lag-10 of the same | 0.25–0.80 | Slow decay; GARCH(1,1) at 0.98 gives 0.16 |
| Leverage: mean corr(return, later absolute return), lags 1–10 | −0.10 to −0.02 | Cont 2001; sign disputed for Bitcoin, parameter can be zero |
| Mean regime length (regime world) | 495–605 bars | PLAN-01 §11.2, midpoint of 400–700 |
| Bull minus bear mean daily return (regime world) | 0.54–0.66% | PLAN-01 §11.2, ±0.3% a day |
| 3 200-bar paths with a drawdown above 70% (regime world) | 60–100% | Regimes of that size must produce cycle-scale drawdowns |
| Twelve feature-structure targets | see file | Feedback, response to past returns, persistence, step rate, revision size, event rate, late start, break size, and that none of them makes returns predictable |

Statistics are computed from sums pooled over independent paths (60 paths of 20 000 rows for
dependence, 400 paths of 3 200 rows for drawdowns), with a delete-one-path jackknife interval.

**Tuning record.** The bands were written first. The process parameters were then derived on
paper (the closed-form autocorrelation of absolute returns of a log-normal volatility model,
and the exact variance normalisation) and measured once on the tuning block: all 23 targets
were inside their bands with intervals inside as well, so no parameter was changed after
looking at output. On the same statistic the v1 `null_garch` world gives a lag-250
autocorrelation of 0.003 [−0.001, 0.007] against 0.050 [0.044, 0.055] here (tuning block).

### 3.5–3.6 Effect library, decoys

*Pending (M3).*

## 4. Cells, suites and seeds

A cell is a world description, the number of exploration rows handed to the pipeline, a
declared rule family or none, a mode, a number of simulations and, where one exists, the
committed number it is compared with.

| Group | Purpose |
|---|---|
| `equiv` | The 22 cells of the committed v1 benchmark: same worlds, seeds, family and statistic |
| `probe` | Probe A on the probe's own worlds and seeds |
| `trap` | Cells the B1 engine is expected to fail |
| `control` | Cells next to a trap in which the defect must be absent |
| `boundary` | A cell between the two, reported without an expectation |
| later | market nulls, planted effects, decoys (M3) |

| Seed block | Seeds | Use |
|---|---|---|
| `tune` | 0–999 | Smoke runs, unit tests, and every choice made while looking at output |
| `dev` | 1000–99 999 | Every committed table. Public, so a method tuned on it can overfit it |
| `oracle` | 100 000–199 999 | Worlds that estimate population truth; never scored |
| `protected` | above 2^52, derived from the owner's key | §8 |

Cells of the `equiv` and `probe` groups are pinned to the seeds of the files they reproduce
(1000 upward in `lab.worlds`, 50000 upward for the probes). `--suite tune` runs the remaining
cells on the tuning block.

## 5. Scores

Every rate is reported as `{rate, ci95, k, n}` with a 95% Wilson interval for the Monte Carlo
error and its simulation count.

**Family cells**, at the pipeline's own threshold (`own`) and at nominal 0.05 and 0.10:

- `any_false`: share of searches with at least one false claim (false-candidate rate), also
  split by claimed direction;
- `any_true`: share of searches with at least one true claim (true-discovery rate; cells are
  indexed by planted Sharpe ratio);
- `mean_false`, `mean_true`: claims per search;
- `top_claim`: whether the strongest claim of a search is true or false;
- `calibration`: for true claims and for false claims, the median claimed effect, the median
  true effect on the same rows, the ratio of claimed to true effect with a seeded bootstrap
  interval, and how often the reported 95% interval covers the truth.

**Single cells**, per rule: the share of worlds in which a true null is rejected as
favourable, as unfavourable (one-sided 5% each), and two-sided at 5%. Two-sided rejection
alone hides the defect of probe A, in which probability moves from one tail to the other.

**Truth.** In a null world every claim is false. In a planted world the truth of a rule is its
*capture*: the uncentred correlation between the rule's per-bar holdings and the planted
conditional mean, which is the share of the ideal Sharpe ratio the rule would earn. Capture is
averaged over 100 oracle worlds of the same cell, because a rule on an unrelated persistent
feature has a sizeable capture on any single path by chance, and calling that a true discovery
would reward exactly the error the tournament exists to count. A claim is `true` when the
expected capture in the claimed direction is at least 0.10, `false` when it is below 0.05 or
has the wrong sign, and `weak` (counted as neither) in between. The thresholds are stated in
every report and the per-cell number of true hypotheses is reported. Cells of the `equiv`
group use the v1 truth table (`lab.benchmark.label`) instead, because they must reproduce v1.

**Cost.** Worlds, hypotheses evaluated, CPU seconds and elapsed time, reported beside the
scores and never inside the hash of the scores.

**Determinism.** `scores_sha256` is the hash of all scores and checks. It depends on the cell
definitions, the seeds and the code, and not on the number of workers. A report also carries
`code_sha256` (the files listed in `lab.tournament.CODE_PATH`) and the engine's compute
fingerprint.

## 6. Acceptance criteria, fixed before the development run

These were written and committed at M1, before any cell was run on development seeds. They
are evaluated by `lab.tournament.checks` and stored in the result file under `checks`, each
with its criterion, the observed and reference numbers and `pass`. A check that fails stays in
the file.

**(a) The B1 engine fails the trap cells at rates consistent with probes A and B.**

- *Exact.* On the probe's own worlds and seeds (`probe/A/…`) every count of
  `probes_result.json` is reproduced: favourable and unfavourable rejections of all usable
  rules at 700 and 2 500 rows.
- *Detected.* A cell fails when the lower 95% bound of a false-claim rate exceeds 1.5 × its
  nominal level: for a single cell, some rule's one-sided rate above 7.5%; for a family cell,
  `any_false` at 0.05 above 7.5%. This is the failure standard PLAN-01 sets for VAL-01. Every
  `trap` cell must fail and every `control` cell must not.
- *Consistent.* Every rate that has a committed probe counterpart (all usable price rules in
  both tails at both sample sizes; the level family and the grid at 0.05 and 0.10 on every
  probe-B row) is compared with it by a two-proportion z statistic. All comparisons form one
  family with a 1% overall two-sided error (Bonferroni): with m comparisons the criterion is
  |z| ≤ Φ⁻¹(1 − 0.01/2m).

**(b) On cells equivalent to the committed benchmark the B1 engine reproduces its documented
rates.** All 22 cells are run with the committed seeds and simulation counts. `any_false` and
`any_true` at 0.05 and 0.10 must equal the counts of `sign_flip` and `sign_flip_at_0.10` in
`docs/lab/benchmark_dev.json` exactly. A unit test checks the same equality world by world
against `lab.benchmark.one_world`.

**(c) Generated paths meet each stated stylized-fact target within a tested tolerance.** Each
target in the parameter file has a band `[low, high]`, set before the generator was tuned.
Parameters are tuned on the `tune` block only. On `dev` seeds the pooled estimate must lie in
the band. The result file gives the estimate with its 95% interval and marks a target
`marginal` when the estimate is inside and the interval crosses a bound.

**(d) The realised strength of every planted effect is verified by an oracle rule.** For each
effect type and each of the Sharpe ratios 0.2, 0.5 and 1.0, the oracle rule (a position equal
to the planted conditional mean, held one bar, evaluated through `engine.compute`) is run on
`dev` worlds. Its pooled annualised Sharpe ratio must be within 0.05 of the specification,
with a 95% interval no wider than ±0.04.

**(e) Scores carry intervals and are deterministic in the seed.** Every rate has an interval
and a count. Two runs of the same cells with different numbers of workers give the same
`scores_sha256` (unit test), and `python -m lab.tournament --suite dev --pipeline baseline
--check <committed file>` reproduces the committed scores.

**(f) The compute cost of a full development run is stated** in the result file (`cost`) and
in §7.

## 7. Results

*Pending (M3). No development-seed cell had been run when §6 was committed.*

## 8. Governance

*Pending (M4).*

## 9. Assumptions, unsupported methods, incomplete cells

*Maintained in `docs/lab/handoffs/BENCH-01.md` until M3; summarised here with the results.*

## 10. Reproduction

```
pip install -r requirements-lab.txt
python -m unittest discover -s tests
python -m lab.tournament --suite tune --pipeline baseline --cells trap control --scale 0.3 --workers 2
python -m lab.markets.stylized --suite tune
```
