# Benchmark v2: market-like worlds and the whole-pipeline tournament (BENCH-01)

**Status.** Development instrument for PLAN-01 wave 1, built from baseline B1
`a818d4bf8a99e5ffc3c3da8649e2413171f32c94`. Synthetic data only. Nothing here is fitted to, or
evaluated on, market data, and nothing here activates a research policy or authorises work on
real outcomes. A score in this document describes how a lab configuration behaves on worlds
whose truth is known. It is not evidence about the Bitcoin market.

`docs/lab/handoffs/BENCH-01.md` states exactly what exists, what was run and what was not.

| Milestone | Content | State |
|---|---|---|
| M1 | Interfaces (§2), trap worlds (§3.1), harness, acceptance criteria fixed in advance (§6) | done |
| M2 | Market generator, feature classes, parameter file, stylized-fact tests (§3.2–3.4) | done |
| M3 | Effect library, decoys, full development suite and results (§3.5, §3.6, §7) | done |
| M4 | Governance: protected seeds, evaluation budget, blind world families (§8) | done (proposal; no key exists, no protected run made) |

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

### 3.5 Planted-effect library (`lab/markets/effects.py`)

An effect is specified by its **ideal Sharpe ratio**: the annualised Sharpe ratio (365 bars a
year) of a position equal to the planted conditional mean, held one bar. Any rule a researcher
can test earns less. v1 specifies effects by the daily signal-to-noise ratio `beta`; the two
are related by `beta ≈ Sharpe / √365`:

| Ideal Sharpe | 0.2 | 0.5 | 1.0 | v1 `beta` 0.06 | v1 `beta` 0.12 |
|---|---|---|---|---|---|
| Daily signal-to-noise | 0.0105 | 0.0262 | 0.0525 | 0.06 (Sharpe 1.15) | 0.12 (Sharpe 2.3) |

`make("market", seed, n, effect=…, sharpe=…)` adds `kappa × g[t]` to the expected return of
bar t+2, the first bar a decision at t with execution lag 1 holds. `g` has unit variance and
`kappa` solves `Sharpe/√365 = kappa / √(V + kappa²(E[g⁴] − 1))` with `V` the second moment of
the return without the effect.

| Type | Driver `g[t]` | Sources | Note |
|---|---|---|---|
| `linear` | `flow` | `flow` | Fast feature with same-day feedback |
| `threshold` | Published `macro` value above 0.8 (top 21%) | `macro` | The driver uses what was public at t, not the reference-month value |
| `conditional` | `flow` while `slow > 0`, else 0 | `flow`, `slow` | Conditional on an observable slow state |
| `interaction` | `sign(flow) × sign(published macro)` | `flow`, `macro` | No main effect of either source |
| `decaying` | `flow` with an amplitude that halves every half sample | `flow` | The Sharpe ratio is that of the whole sample: early bars are above it, late bars below |
| `single_regime` | `flow` in one state of the latent regime, else 0 | `flow` | The regime is not observable |

Planting changes nothing else: a planted world and the null world of the same seed share
noise, volatility and features.

The Sharpe ratio is a population statement for the stated sample length. Drivers gated by a
slow state (`threshold`, `conditional`, `single_regime`) have few independent episodes per
path, so the strength realised on one path varies widely around it. That is a property of
such effects, not an error of the generator, and it is one reason they are hard to find.

**Oracle rule.** `effects.oracle_pnl` adds a column holding, at decision bar t, the planted
mean of bar t+2, and evaluates a `score` position on it with horizon 1 through
`engine.compute`. Because the engine's own label code is used, the oracle would earn nothing
if planted effects did not sit on the bar the engine measures (a unit test shifts the effect
by one bar and shows exactly that). `effects.verify` pools the oracle's profit over
independent paths and reports the realised Sharpe ratio with an interval from the spread of
path means.

**Not in the library.** Effects on columns that respond to returns (`lev`, `val`): they need a
sequential simulation. Effects of price-derived signals: the world with drift regimes contains
one (trend following), but its strength is not specified in Sharpe units and those columns
are excluded from scoring there. Transaction costs. Effects on volatility or on any target
other than the forward log return.

### 3.6 Decoys (`lab/markets/decoys.py`)

A decoy is a null panel built from a given `Dataset`, with the real structure kept on one
side.

| Function | Keeps | Destroys | Null for |
|---|---|---|---|
| `surrogate_returns(ds, seed, "sign")` | Every feature column; the whole path of absolute returns about the median (volatility clustering, jump dates, alignment of features with volatility) | The direction of every bar, which becomes a fair coin: drift regimes, return autocorrelation, skewness, leverage effect | Every rule, including rules computed from the surrogate price. Returns are unpredictable exactly |
| `surrogate_returns(ds, seed, "shift")` | Every feature column; the returns' own dependence in full (rotation by a quarter to three quarters of the sample) | The alignment of returns with features | Rules on the given features. **Not** rules computed from the price itself |
| `surrogate_features(ds, seed)` | The price path; each feature's dynamics and the features' cross-dependence (joint rotation) | The alignment of features with returns | Rules on the features. Not rules computed from the price |

Limits, stated because a decoy that is trusted too far is worse than none:

- Rotations are null in the randomisation sense (averaged over offsets the covariance of a
  rotated position with returns is exactly zero) and assume the series are stationary. A
  trend, a late start or a definition break moves with the rotation.
- A feature column that was computed from the price keeps its old values under
  `surrogate_returns` and is no longer a function of the new price. Decoys therefore do not
  reproduce the defect of probe A unless such columns are rebuilt
  (`derived={column: function of the new close}`).
- A price column with a gap is refused; nothing is interpolated.
- **Decoys of real panels have not been built or run.** They need the owner's approval
  (PLAN-01 §10, O-7). Whether a decoy of a real panel preserves the false-discovery behaviour
  of the real pipeline is unproven (PLAN-01 §11.3).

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
| `market_null` | Market-like worlds with unpredictable returns: the grid, a level family, and one prespecified test per feature class. Nothing was known in advance about the engine here; these are measurements, without an expectation |
| `market_regime` | The same market with drift regimes; families on exogenous columns only |
| `effect` | Six effect types × ideal Sharpe 0.2, 0.5, 1.0, searched with the 102-configuration grid over `flow`, `lev`, `val`, `slow`, `macro`, `late` |
| `positive_control` | A linear effect of ideal Sharpe 3.0, far outside the plausible range, to show that the tournament can see a discovery |
| `decoy` | The three decoys of the positive control: what was planted must be gone |
| `open` | The pipeline's own search, no declared family, on a null and on a planted world |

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
averaged over 200 oracle worlds of the same cell, because a rule on an unrelated persistent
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

## 7. Results of the development run

One uninterrupted run of `python -m lab.tournament --suite dev --pipeline baseline --workers 2`
at commit `af59ffe` (code `f9576fa70baf964f…`, engine fingerprint `113ad4f591ea46b1…`), saved
as `docs/lab/results/bench01/dev_baseline.json` (scores `8c72a34c7ac83ea5…`). Python 3.12.3,
numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0. 64 cells, 77 500 worlds, 5 043 624 hypotheses.
Every table of that file is printed by `python -m lab.tournament --tables <file>`; the excerpts
below quote it. Rates are followed by 95% Wilson intervals. `baseline` is the unmodified B1
engine; nothing was tuned on these seeds.

### 7.1 Acceptance criteria of §6

| | Criterion | Result |
|---|---|---|
| (a) | Probe A on the probe's own worlds and seeds: counts equal | 48 of 48 equal (12 rules × 2 tails × 2 sample sizes) |
| (a) | Every trap cell fails; every control holds | 7 of 7 fail; 2 of 2 hold |
| (a) | Rates consistent with the committed probes | 64 of 64 comparisons; largest \|z\| 2.38 against a limit of 3.78 |
| (b) | The 22 cells of the v1 benchmark: counts equal | 88 of 88 equal |
| (c) | Stylized-fact targets | 23 of 23 `pass`, each interval inside its band |
| (d) | Realised strength of planted effects | 18 of 18; largest deviation 0.011, widest interval ±0.039 |
| (e) | Intervals on every rate; deterministic scores | Yes; a complete second run reproduced the file (§7.7) |
| (f) | Compute cost stated | §7.6 |

All 251 checks in the result file pass. One cell without an expectation, the `boundary` cell,
is discussed in §7.2 because it would have failed had it been kept as a control.

### 7.2 Trap cells: the benchmark detects the two known defects

Price-derived rules on worlds with unpredictable returns. Nominal 5% in each tail. Probe
columns are the committed PLAN-01 numbers (3 000 worlds); trap columns are BENCH-01 worlds on
fresh seeds (4 000 worlds, fewer where a rule is not testable on a short path).

| Rule | Rows | Horizon | Probe: favourable / unfavourable | Trap: favourable | Trap: unfavourable |
|---|---|---|---|---|---|
| Dip, lowest quarter of 365-bar range | 2 500 | 28 | 11.0% / 2.3% | 12.1% [11.2, 13.2] | 2.1% [1.7, 2.6] |
| | 700 | 28 | 11.7% / 0.6% | 12.5% [11.4, 13.8] | 0.5% [0.3, 0.9] |
| | 700 | 90 | 18.7% / 0.4% | 18.8% [17.4, 20.3] | 0.4% [0.3, 0.8] |
| Dip, 30-bar return below −15% | 2 500 | 90 | 9.3% / 2.9% | 8.9% [8.0, 9.8] | 2.8% [2.3, 3.3] |
| Trend, close above 200-bar mean | 2 500 | 28 | 2.3% / 8.8% | 2.7% [2.2, 3.2] | 9.7% [8.8, 10.7] |
| | 700 | 90 | 0.8% / 14.1% | 0.6% [0.4, 0.9] | 15.3% [14.2, 16.4] |
| Momentum, 90-bar return positive | 2 500 | 28 | 2.9% / 8.4% | 3.1% [2.6, 3.7] | 8.4% [7.6, 9.3] |
| | 700 | 90 | 1.1% / 11.4% | 0.9% [0.7, 1.3] | 13.0% [12.0, 14.1] |

Level rules on slow features in drift regimes: share of null searches with at least one
promotion. Probe columns are the committed numbers (900 worlds); cells have 2 000 worlds.

| Regime length | Persistence | Rows | Group | Probe at 0.05 / 0.10 | Cell at 0.05 | Cell at 0.10 |
|---|---|---|---|---|---|---|
| 400 | 0.98 | 2 500 | trap | 13.6% / 22.1% | 16.0% [14.5, 17.7] | 24.5% [22.7, 26.4] |
| 400 | 0.995 | 2 500 | trap | 29.9% / 41.8% | 26.4% [24.5, 28.4] | 38.6% [36.4, 40.7] |
| 700 | 0.995 | 2 500 | trap | 30.8% / 42.7% | 29.0% [27.1, 31.0] | 40.9% [38.8, 43.1] |
| 700 | 0.999 | 2 500 | trap | 40.3% / 52.4% | 38.8% [36.7, 41.0] | 49.6% [47.5, 51.8] |
| 700 | 0.995 | 4 000 | trap | 26.4% / 39.9% | 24.9% [23.1, 26.8] | 37.4% [35.3, 39.5] |
| 700, no drift | 0.999 | 2 500 | control | 5.3% / 10.4% | 4.0% [3.2, 5.0] | 9.0% [7.9, 10.4] |
| 700, lab grid instead of level rules | 0.995 | 2 500 | control | 6.8% / – | 4.9% [4.0, 5.9] | 10.5% [9.2, 11.9] |
| 100 | 0.9 | 2 500 | boundary | 7.0% / 14.3% | 8.8% [7.6, 10.1] | 16.0% [14.4, 17.6] |

The boundary cell: its lower bound, 7.6%, is just above the failure standard of 7.5%, so by
that standard the B1 engine fails it narrowly. It carries no expectation and no check. It was
first listed as a control and was moved to `boundary` after a tuning-block smoke run and
before any development-seed run (recorded in the handoff at commit `227ef6d`); had it stayed a
control, that control check would have failed. The reading that follows is that short regimes
with moderately persistent features are not a safe case either.

### 7.3 What the market-like worlds add

These cells carried no expectation. They are measurements of the B1 engine on worlds nobody
had run it on.

**One prespecified test per feature class** (unpredictable returns, 28-bar horizon, 3 000
worlds, nominal 5% per tail; 2 500 rows, with 700 rows in brackets where it differs in kind).

| Class | Rule | Rejected as favourable | Rejected as unfavourable |
|---|---|---|---|
| Valuation-like (`val`) | raw level > 0 | 1.1% [0.8, 1.5] | **15.3%** [14.1, 16.7] |
| | 90-bar z-score > 0 | 3.9% [3.3, 4.7] | 7.8% [6.9, 8.8] (700 rows: 11.3% [10.2, 12.5]) |
| Leverage-like (`lev`) | raw level > 0 | 2.8% [2.3, 3.5] | **8.5%** [7.6, 9.6] |
| | 90-bar z-score > 0 | 3.8% [3.1, 4.5] | 6.5% [5.6, 7.4] |
| Flow-like (`flow`) | raw level > 0 | 3.7% [3.1, 4.4] | 7.1% [6.3, 8.1] (700 rows: 8.3% [7.4, 9.3]) |
| Realised volatility (`rvol`) | raw level > 0 | **9.5%** [8.5, 10.6] | 2.5% [2.0, 3.2] |
| Price: dip, 365-bar range | | **14.4%** [13.1, 15.7] | 1.7% [1.3, 2.2] |
| Price: dip, 30-bar return | | **11.2%** [10.1, 12.4] | 1.3% [1.0, 1.8] |
| Price: trend | | 2.1% [1.6, 2.7] | **10.9%** [9.9, 12.1] |
| Price: momentum | | 2.6% [2.1, 3.3] | **10.0%** [9.0, 11.1] |
| Slow exogenous (`slow`) | raw level > 0 | 4.7% [4.0, 5.5] | 4.9% [4.2, 5.7] |
| Macro (`macro`) | raw level > 0 | 4.6% [3.9, 5.4] | 5.0% [4.3, 5.8] |
| Late start (`late`) | raw level > 0 | 4.2% [3.5, 5.0] | 4.9% [4.2, 5.8] |
| Definition break (`brk`) | raw level > 0 | 5.2% [4.4, 6.0] | 5.3% [4.6, 6.2] |
| Sparse events (`event`) | on event days | 5.3% [4.6, 6.2] | 4.5% [3.8, 5.3] |

The defect of probe A is not confined to rules written on the price. Every feature class that
is driven by the price path shows it: a valuation-like level rule is rejected as unfavourable
three times as often as the test claims and almost never as favourable; leverage-like,
flow-like (through same-day feedback alone) and realised-volatility rules are displaced the
same way by smaller amounts. The exogenous classes are close to nominal, including the ones
with publication lags, a late start, a definition break or sparse events: over their 18
rule-and-tail rates at 2 500 rows the range is 4.2% to 6.0%, the largest being the 90-bar
z-score of `macro` as favourable, 6.0% [5.2, 6.9]. Stochastic
volatility with long memory, jumps and a leverage effect did not remove the distortion: for
the 30-bar dip rule it is larger here than in the v1-like world (11.2% [10.1, 12.4] against
7.6% [6.8, 8.5]) and for the other price rules it is not smaller.

**Family cells** (2 500 exploration rows, 2 000 worlds).

| Cell | Hypotheses | Any false at 0.05 | Any false at 0.10 |
|---|---|---|---|
| Unpredictable returns, lab grid over `flow`, `lev`, `val`, `slow`, `macro`, `late` | 102 | 5.0% [4.1, 6.0] | 10.2% [9.0, 11.7] |
| Unpredictable returns, level family on `slow`, `val`, `macro` | 24 | 6.6% [5.5, 7.7] | 11.9% [10.6, 13.4] |
| Drift regimes, lab grid over exogenous columns | 102 | 3.9% [3.1, 4.8] | 8.6% [7.4, 9.9] |
| Drift regimes, level family on `slow`, `macro` | 16 | **22.8%** [21.0, 24.6] | **34.4%** [32.3, 36.5] |

The two-sided family test holds its level on the 90-bar-standardised grid in both worlds,
which agrees with v1 and with probe B's grid column. The tail displacement above is hidden in
these numbers, as it is in any two-sided rate. With drift regimes, sixteen level rules on two
exogenous slow columns are enough to promote in 23% of null searches: probe B is not an
artefact of its six-feature toy world.

### 7.4 Planted effects at plausible sizes

Search: the 102-configuration grid; promotion at the pipeline's own threshold (0.10); 500
worlds per cell. "True hypotheses" is the number of family members whose expected capture is
at least 0.10; "best capture" is the largest share of the ideal Sharpe ratio any member earns.

| Effect | True hypotheses / best capture | Found a true rule: Sharpe 0.2 | 0.5 | 1.0 | Claimed a false rule (1.0) | Strongest claim is true (1.0) |
|---|---|---|---|---|---|---|
| `linear` | 12 / 0.61 | 1.0% [0.4, 2.3] | 2.6% [1.5, 4.4] | 11.0% [8.5, 14.0] | 10.2% [7.8, 13.2] | 50% [41, 60] |
| `decaying` | 12 / 0.59 | 1.2% [0.6, 2.6] | 2.8% [1.7, 4.6] | 12.2% [9.6, 15.4] | 10.4% [8.0, 13.4] | 53% [44, 62] |
| `single_regime` | 10 / 0.43 | 0.8% [0.3, 2.0] | 1.4% [0.7, 2.9] | 6.2% [4.4, 8.7] | 9.6% [7.3, 12.5] | 37% [27, 48] |
| `conditional` | 11 / 0.43 | 0.2% [0.0, 1.1] | 1.4% [0.7, 2.9] | 4.8% [3.2, 7.0] | 10.0% [7.7, 12.9] | 29% [20, 40] |
| `threshold` | 20 / 0.24 | 1.0% [0.4, 2.3] | 1.0% [0.4, 2.3] | 3.8% [2.4, 5.9] | 9.2% [7.0, 12.1] | 29% [19, 41] |
| `interaction` | 1 / 0.15 | 0.0% [0.0, 0.8] | 0.0% [0.0, 0.8] | 0.0% [0.0, 0.8] | 10.8% [8.4, 13.8] | 0% [0, 7] |
| Positive control: `linear` at Sharpe 3.0 | 15 / 0.61 | – | – | 89.6% [86.6, 92.0] | 9.2% [7.0, 12.1] | 98% [96, 99] |

(True hypotheses are counted per cell; the column shows the count at Sharpe 1.0. The count
grows with the Sharpe ratio where the planted mean is persistent enough for price-driven rules
to pick it up from past returns: `threshold` has 10 at 0.2 and 0.5 and 20 at 1.0, `linear` 12
and then 15 at 3.0.)

- At ideal Sharpe ratios of 0.2 and 0.5 the baseline finds a true rule in at most 2.8% of
  searches while it claims a false one in about 10%. A claim from such a search is far more
  likely false than true. At 1.0 the two rates are about equal for the easiest effects.
- The instrument is not blind: at Sharpe 3.0 the same search finds the effect in 90% of worlds
  and its strongest claim is true 98% of the time.
- A true-discovery rate belongs to a pipeline *and* its search space. The grid holds one rule
  that captures the interaction, at 15% of its strength, and never finds it; its thresholded
  rules capture at most a quarter of the threshold effect on the monthly series.

**Calibration of reported effects** (true claims; ratio of claimed to true timing covariance
on the same rows, and coverage of the reported 95% interval).

| Effect | Sharpe | True claims | Claimed / true | Interval covers truth |
|---|---|---|---|---|
| `linear` | 0.2 | 5 | 16.2 [9.4, 28.5] | 0 of 5 |
| | 0.5 | 16 | 5.1 [4.1, 6.4] | 6% [1, 28] |
| | 1.0 | 92 | 2.3 [2.1, 2.5] | 63% [53, 72] |
| | 3.0 | 1 700 | 1.15 [1.14, 1.16] | 98% [97, 99] |
| `threshold` | 1.0 | 29 | 3.2 [2.6, 4.1] | 31% [17, 49] |

A true effect that is found at a plausible size is reported at between two and thirty times
its size (31 [19, 48] for `threshold` at 0.2), and the reported interval mostly misses the
truth. This is selection (the winner's
curse), not a coding error: at Sharpe 3.0, where little selection is needed, the ratio is
1.15 and coverage is 98%. The median claimed effect of a false claim is 65–100 basis points
against a truth of zero.

### 7.5 Decoys

Decoys of the positive control (1 000 worlds each). The planted effect that the baseline
finds in 89.6% of worlds is found in none of the decoys.

| Decoy | Any true claim | Any false at 0.05 | Any false at 0.10 |
|---|---|---|---|
| Surrogate returns, random signs | 0 of 1 000 | 4.8% [3.6, 6.3] | 9.8% [8.1, 11.8] |
| Surrogate returns, rotation | 0 of 1 000 | 6.3% [5.0, 8.0] | 13.7% [11.7, 16.0] |
| Surrogate features, rotation | 0 of 1 000 | 6.3% [5.0, 8.0] | 11.3% [9.5, 13.4] |

The rotation of returns sits above the nominal 10%. A rotation keeps the returns' own
dependence, and in this world that includes the rotated planted component, which makes
returns mildly predictable from their own past; that would explain an excess of the kind v1
measured in `null_ar`. The explanation was not tested. The sign decoy, whose returns are
unpredictable exactly, is at its nominal level.

The pipeline's own search (`open/…`, no declared family) gives the same scores as the declared
grid on the same seeds, claim for claim (check `open/linear@1:declared_twin`).

### 7.6 Compute cost of a full development run

| Group | Worlds | CPU-seconds | Elapsed seconds |
|---|---|---|---|
| `equiv` (22 cells of v1) | 20 000 | 1 773 | 1 150 |
| `probe` | 6 000 | 50 | 27 |
| `trap` | 18 000 | 810 | 542 |
| `control`, `boundary` | 6 000 | 439 | 289 |
| `market_null` | 10 000 | 365 | 229 |
| `market_regime` | 4 000 | 209 | 138 |
| `effect`, `positive_control` | 9 500 | 885 | 570 |
| `decoy` | 3 000 | 226 | 153 |
| `open` | 1 000 | 84 | 54 |
| **Total**, including oracle worlds and the instrument checks | **77 500** | **4 839** | **3 180** |

53 minutes on two workers of a shared two-core sandbox (x86_64). CPU-seconds are worker time
for world generation, the pipeline and truth labelling; the 4 000 oracle worlds are included,
the instrument checks (about half a minute elapsed) only in the elapsed total. The `baseline`
pipeline itself is light: the v1 benchmark's 90 minutes went mostly to comparator procedures
that are not run here. The field `cost.instrument_wall_s` in the result file is the parent
process's CPU time and is not meaningful; it is outside the scores.

### 7.7 Determinism

- `scores_sha256` is the hash of all cell scores, instrument results and checks. A unit test
  runs the same cells with one and with two workers and compares it.
- The 136 exact checks against files committed before this work (88 against
  `benchmark_dev.json`, produced on 28 November 2026 by different code; 48 against
  `probes_result.json`) are themselves a reproduction across processes and code paths.
- After the run the whole suite was run a second time, without a cache, with
  `--workers 2 --check docs/lab/results/bench01/dev_baseline.json`: all 64 cells and the
  instrument checks, `scores_sha256` `8c72a34c7ac83ea5…` again, "scores match the saved
  report" (3 104 s elapsed, 4 717 CPU-seconds). Before that, nine cells (20 000 worlds) had
  been re-run with one worker and matched.
- Not verified: other library versions, other operating systems, other CPU architectures.
  `lab.canonical.plain` rounds to 12 significant digits, which protects recorded statistics
  against last-bit noise but cannot make a threshold decision robust to it.

### 7.8 What these numbers establish, and what they do not

They establish that the instrument detects the two known defects of the B1 engine at the
rates PLAN-01 measured, on seeds and random streams of its own; that it reproduces v1 exactly
where the two overlap; that its worlds have the properties it states; and that its planted
effects have the strength it states.

They do not establish that any of the assumed properties is true of the Bitcoin market, that
a method which passes every cell is valid on real data, or that the trap and market cells
cover the ways a pipeline can mislead. The market-like results in §7.3 are properties of the
B1 engine on these assumed worlds. They are the kind of finding STAT-01 and VAL-01 exist to
confirm or refute; they are not a diagnosis.

## 8. Governance of the protected suite

This section is a proposal for the owner (PLAN-01 FD-8). The code exists and is tested with a
throwaway key; **no owner key exists and no protected evaluation has been made.**

### 8.1 Why

Development seeds are public. A generator, a search strategy, a threshold or a statistic that
is adjusted while looking at development scores can fit those worlds. The protected suite is
the check for a method that was developed that way: the same cells on seeds nobody but the
owner can derive, looked at rarely.

### 8.2 Roles

| Role | Holds | Never holds |
|---|---|---|
| Owner | The benchmark key; the evaluation register; blind world families | — |
| Method developer (person, agent or optimiser) | The repository, development and tuning seeds, protected *reports* the owner chooses to release | The key, the register, protected seeds, per-world outcomes, blind world families |
| Blind party | The world interface (§2.1) and this document | The method under development, its results, the reasons for its design |

### 8.3 Protected seeds

`lab.markets.governance.protected_seeds(key, cell, i)` is HMAC-SHA256 of the cell id and the
index under the key, offset above 2^52 so that it cannot meet a public seed block. The key is
at least 16 random bytes in a file outside Git and outside every workspace. `key_id(key)`
names a key in the register without revealing it. A key is never passed to a worker, an
agent or a model.

```
python -m lab.tournament --suite protected --pipeline <name> --key-file <owner file> --register <owner file> --out <report>
```

The protected suite is every development cell that is not pinned to committed seeds: traps,
controls, market nulls, planted effects, decoys.

### 8.4 Budget

The register is an append-only, hash-chained file. A protected run is entered **before** it
starts and counts whether or not it finishes, so a run cannot be watched and abandoned for
free. Two budgets are enforced, both proposals for the owner to set:

- **3 evaluations per method version.** A method version is the pipeline's name and version,
  the engine's compute fingerprint and the hash of the file that defines the pipeline. A
  method cannot be tuned against the protected suite by repeated looks.
- **20 evaluations per key, over all methods.** Renaming a method buys nothing. When the
  budget is spent the owner retires the key; results under different keys are not compared
  number by number.

A partial run (`--cells`, `--scale`) is an evaluation like any other.

### 8.5 Aggregates only

A protected report holds what a development report holds: rates with intervals, calibration
summaries, checks and cost, per cell. Seeds, worlds and per-world outcomes never leave the
worker processes, nothing is cached on disk, and the instrument checks (which would reveal
nothing secret but are properties of public worlds) are not repeated. A unit test searches a
protected report and the register for the seeds and the key.

Aggregates still leak: every released number is a little information about the protected
worlds, which is why the budget exists. What the owner releases to a developer should be the
least that settles the preregistered question, normally the checks and the worst-case rates.

### 8.6 Admission rule (proposal)

A method is admitted on the protected suite, never on development scores, and by the
**worst case over world families**, not an average (PLAN-01 §4.12, §9.2):

1. The comparison, the cells and the criterion are written down before the protected run.
2. No cell that the method claims to control may fail: lower 95% bound of the false-candidate
   rate at most 1.5 × nominal in every null cell, trap cells and blind families included.
3. A gain must appear at plausible effect sizes (ideal Sharpe 0.2–1.0), not only in the
   positive control.
4. Reported effects must not be less calibrated than the baseline's.

The tournament supplies the numbers for 2–4. Recording step 1 is the methodology ledger of
META-01 and is not built here.

### 8.7 World families written by a blind party

A benchmark written by the people who write the method shares their blind spots. The protocol:

1. The owner gives a blind party (a fresh workspace that has seen neither the method branch
   nor its results) §2.1 of this document and the request: null worlds on which a plausible
   research pipeline would promote something, with the mechanism stated.
2. The blind party delivers a module exposing `make(kind, seed, n, **params) -> (Dataset,
   truth)` and a function returning cells (`lab.tournament.cell(...)`), optionally with its
   own rule families. `truth` must say which columns are null and which are entangled. A
   family is null by construction, argued in writing, not by simulation with the method.
3. The module stays with the owner. It is not committed to the public repository and is not
   shown to method developers. It is run by name:
   `--suite blind_package.module:cells --key-file … --register …`. A key always selects
   protected seeds, whatever the cells are; rule families are named the same way
   (`package.module:function`).
4. Developers receive aggregates under §8.5. When a blind family breaks an admitted cell the
   mechanism is disclosed and the family becomes a public trap cell; the blind set is then
   replenished.

The same mechanism serves integration I1: the coordinator registers STAT-01's stress nulls as
cells that name `lab.stress_worlds` in `world["module"]`. BENCH-01 does not import that file.

### 8.8 What this does not do

- It is a procedure aid, not a security boundary: whoever holds the key can do anything, and
  code that runs in the owner's process can read it.
- It does not stop a developer from overfitting to protected *reports* over many method
  versions; the per-key budget only bounds it.
- It says nothing about real data. A method admitted on every synthetic and blind cell has
  passed a necessary test.

## 9. Assumptions, unsupported methods, incomplete cells

### 9.1 Unvalidated assumptions

- **Every process parameter and every stylized-fact target** (`params_v1.json`). None was
  measured on market data. The bands state what the generator was built to show, not what
  Bitcoin shows.
- **Regimes** of geometric duration, mean 550 bars, ±0.3% a day, symmetric: PLAN-01's
  caricature (§11.2).
- **Plausible effect sizes** of ideal Sharpe 0.2–1.0: PLAN-01's planning prior.
- **365 bars a year, daily bars**, 3 200 rows with 2 500 for exploration (or 700 / 2 500 /
  4 000 where a probe used them).
- **How effects enter**: an additive shift of the conditional mean two bars ahead, of constant
  size (not scaled by volatility), without costs.
- **How feature classes are built**: one stylised mechanism each (§3.3). Real flow, leverage
  or valuation series may relate to returns in ways these do not.
- **Truth thresholds**: a claim is true at an expected capture of 0.10 and false below 0.05,
  estimated on 200 oracle worlds. A judgement; the sensitivity of the discovery rates to it
  was not measured.
- **Failure standard** of 1.5 × nominal, taken from PLAN-01's rule for VAL-01.
- **`baseline` as "the present engine"**: it calls the engine's statistical functions the way
  `lab.benchmark` and the probes do. It does not run `Engine.run` / `evaluate_family` /
  `decide`, so the ledger, the flag-based holds, the one-candidate-per-concept rule, the
  policy's 4 999 sign patterns and one-sided hypotheses are not exercised.

### 9.2 Not supported

- Pipelines with a reserve step, campaigns over several families, adaptive search: the
  interface admits them (§2.3), none was written or scored.
- Targets other than the forward log return; walk-forward, plugin and controls-baseline specs.
- Effects on return-driven columns and effects specified for price-derived signals (§3.5).
- Decoys of real panels; calibration to real stylized facts (both need owner approval).
- The revised-history error and missing price bars (probe D): assigned to DATA-01 and
  STAT-01. Probes C and E are not reproduced as cells.
- Probe B's single-test column ("one level test at 5%") has no cell.
- No inference method is defined or proposed here.

### 9.3 Incomplete cells

- Planted effects are searched with one family (the grid over six market columns), at one
  sample size, in the world without drift regimes. There is no cell with an effect *and*
  drift regimes, no level-rule search on a planted slow effect, and no effect cell at 700
  rows.
- In worlds with drift regimes price-driven columns are excluded from scoring, so the
  tournament says nothing about how a pipeline treats trend or valuation rules where they are
  genuinely predictive.
- Per-class single tests exist at a 28-bar horizon only.
- Decoy cells cover one world (the positive control). Decoys of a null world, and decoys with
  rebuilt price-derived columns, were not run. The excess of the returns rotation at 0.10
  (§7.5) is unexplained.
- The protected suite has never been run: no key exists.
- The full suite was run twice, on one machine and one set of library versions.
- Windows, other library versions and other architectures were not exercised.

## 10. Reproduction

```
pip install -r requirements-lab.txt
python -m unittest discover -s tests

# the committed tables: about 53 minutes on two cores; --cache lets an interrupted run resume
python -m lab.tournament --suite dev --pipeline baseline --workers 2 --cache data/lab/bench01-cache --out result.json
python -m lab.tournament --suite dev --pipeline baseline --workers 2 --check docs/lab/results/bench01/dev_baseline.json
python -m lab.tournament --tables docs/lab/results/bench01/dev_baseline.json

# part of it, a smoke run on the tuning seeds, the instrument alone
python -m lab.tournament --suite dev --pipeline baseline --cells trap control --check docs/lab/results/bench01/dev_baseline.json
python -m lab.tournament --suite tune --pipeline baseline --scale 0.05 --workers 2
python -m lab.markets.stylized --suite dev

# another pipeline, other cells
python -m lab.tournament --suite dev --pipeline package.module:run --cells trap control market
python -m lab.tournament --suite package.module:cells --pipeline baseline
```

A pipeline is any callable with the signature of §2.3. To put a corrected procedure through
the trap cells, wrap it: `family_pipeline("name", "version", family_rule, single_rule)`.
`--check` compares scores cell by cell with a saved report and exits 1 on any difference;
after a change to a file in `lab.tournament.CODE_PATH` or to the engine the comparison is
still meaningful (the scores should move only where the change was meant to move them), and
`code_sha256` or the compute fingerprint in the new report will differ from the saved one.
