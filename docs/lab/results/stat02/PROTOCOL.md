# STAT-02 reporting protocol

Declared and committed before any reporting seed was evaluated. Synthetic data only; nothing
here is evidence about a market.

## 1. What is evaluated

The candidate is `lab.stat02` at the commit that adds this file (`code_sha256` is written into
the result). Its constants were chosen on tuning seeds only (`tuning_v1.json`,
`tuning_v2.json`, `experiments/`): `Q_MIN = 6`, `Q_FAMILY = 12`, single-test batch rule
`("stress", 0.01, 0.10)`, family batch rule `("stress", 0.01, 0.05)`, `LADDER = 2`,
`ENERGY = True`, `MARGIN = 1`, response screen of STAT-01 (`RESPONSE_CORR = 0.1`,
`RESPONSE_LAGS = 6`) used for the class of a rule and not as an exclusion.

| Label in results | Method |
|---|---|
| `s2` | `block_test`: causal centring, direct batch design, no return-driven exclusion. Single tests of exogenous and responsive rules |
| `flip` | `recursive_flip` with 99 paths and the bar-level statistic. Single tests of price-path rules |
| `tier` / `lab.stat02:pipeline` | `family_test` with the defaults above |
| `b1` / `baseline` | Frozen B1 numerical reference |
| `i1` / `i1_candidate` | STAT-01 as integrated at `ae7d4a4` |
| `cbt`, `wb` | Diagnostics: causal centring with B1 batches; within-batch centring |

Positive-control cell only, to attribute the loss of power to its causes:
`pipeline_b1batch`, `pipeline_c10`, `pipeline_common`, `pipeline_screen`,
`pipeline_common_screen`, `pipeline_dual`.

## 2. Seeds

Namespace 121. Existing allocations were checked before choosing: 101–107 belong to wave 1
(`lab/adaptive.py` uses 106 000 000 and 106 500 000, `lab/decision.py` 104 000 000 and
104 500 000), `lab.sizemap` used 10 000–12 999, 50 000–52 999, 200 000–202 999 and
300 000–302 999, `lab.markets` uses 0–199 999 and protected seeds above 2^52, the probes
50 000–83 000 and 400 000–400 149. Namespaces 122 and 123 are reserved for GEN-01A and CONF-01A.

| Range | Use |
|---|---|
| 121 000 000 – 121 159 999 | Tuning, sections of `lab.stat02_run.PLAN` (10 000 per section) |
| 121 200 000 – 121 254 999 | Tuning, tournament cells (2 500 per cell) |
| 121 490 000 – 121 496 999 | Tuning, exploratory scripts in `experiments/` (1 000 per script) |
| 121 000 001 – 121 000 199 | Unit tests (inside the tuning range; never reporting seeds) |
| 121 500 000 – 121 599 999 | **Spent, not used.** A smoke run of the reporting suite (20 simulations per section) touched the first seeds of this block before this protocol was committed. Only timings were read; its output was deleted. The reporting range was moved so that no reported number comes from a seed that had been run before |
| 121 600 000 – 121 759 999 | **Reporting**, sections of `PLAN` |
| 121 800 000 – 121 854 999 | **Reporting**, tournament cells |

New worlds (`lab.stat02_worlds`) and the sign changes of `recursive_flip` draw from
`[121, stream, seed]`. Existing generators keep their own streams and take the integer seeds
above. Oracle worlds of the tournament (`lab.markets` block `oracle`) estimate population truth
and are never scored. After the run the reporting ranges are spent for acceptance.

## 3. Run

    python -m lab.stat02_run --suite report --workers 2 --out docs/lab/results/stat02/report.json
    python -m lab.stat02_matrix docs/lab/results/stat02/report.json \
        --out docs/lab/results/stat02/admissibility.json --assess docs/lab/results/stat02/assessment.json

| Section | Worlds | Rules | Simulations |
|---|---|---|---|
| `map` | 7 null worlds of `lab.stress_worlds` | 21 rules × 4 horizons × 4 sample sizes | 3 000 |
| `map_weak` | `weak`, `endo` (`lab.stat02_worlds`) | raw and z90 rule on every column × 4 horizons × 4 sample sizes | 3 000 |
| `map_market` | `market` without and with regime drift | `market_class` rules, 700 and 2 500 rows | 3 000 |
| `power` | `lab.worlds` `linear`, signal-to-noise 0, 0.06, 0.12 | f2 raw and z90 × 4 horizons × 4 sample sizes | 2 000 |
| `flip`, `flip_endo`, `flip_lab`, `flip_market` | `indep`, `garch`; `endo`; `null_garch`; `market` | 4 price rules × horizons 7, 28, 90 × 700 and 2 500 rows | 2 000 |
| `flip_power` | `ar`, `drift400` (price rules are true there) | same | 300 |
| `family_null` | 6 null worlds of `lab.worlds` | grid of 102, 2 500 rows | 2 000 |
| `family_power` | 8 effect worlds × signal-to-noise 0.06, 0.12 | grid of 102 | 500 |
| `family_slow_level`, `family_slow_grid` | 7 probe-B settings | level family of 48; grid of 102 | 2 000 |
| `family_map` | 7 stress nulls, 700 and 2 500 rows | all feature rules of the stress map | 2 000 |
| `family_flip` | `indep`, `garch` | price rules beside exogenous and responsive ones; recursive tier with 199 paths | 1 000 |
| `family_resp` | `weak`, `endo`, 700 and 2 500 rows | every rule of the world | 2 000 |
| tournament | positive control, effects at Sharpe 0.2–1.0, market nulls, probe-B traps and controls, decoys | `market_grid`, `market_level` and exogenous variants | 500 (effects, decoys), 2 000 (nulls) |

## 4. Criteria (unchanged from PLAN-01 and STAT-01)

1. **Single tests.** For every admitted cell, at least 2 000 eligible simulations, the upper end
   of the two-sided 95% Wilson interval of each one-sided 5% rejection rate at most 7.5%, and
   an absolute mean null t of at most 0.1. For `flip` the t is the observed statistic
   standardised by its simulated null law.
2. **Families.** Upper Wilson bound of the any-false rate at most 7.5% at a nominal 5% and at
   most 15% at 10%, on at least 2 000 simulations.
3. **Power.** At least 90% of B1: one-sided 5% rejection of the planted direction for single
   tests (64 cells at signal-to-noise 0.06 and 0.12); any-true at 10% for families.
4. **Positive control.** A true claim in more than 80% of the worlds of `effect/linear@3` at
   the pipeline's own level (the requirement of `tests/test_lab_markets_effects.py`), on 500
   fresh worlds, reported with its interval.

Admission, conditional rejection (given eligible) and unconditional rejection (eligible and
rejected, over usable) are reported separately for every method. A method that admits less
is not credited with the rejections it avoids.

## 5. Decisions fixed in advance

- The admissibility matrix is built by `lab.stat02_matrix.build` from this run, by observable
  coordinates, as the worst case over worlds. A cell that fails, lacks 2 000 eligible
  simulations or was measured in too few worlds is not admitted. Nothing is retuned after the
  run and no cell is re-run.
- Criterion 1 is the `one_sided` status of a cell. The `two_sided` status (upper Wilson bound of
  the two-sided 5% rate at most 7.5%) is reported as a separate use. It is a proposal of this
  task and is never counted as meeting criterion 1.
- A validated cell passed on the seeds that also defined it. It is a claim for the
  coordinator's independent seeds, not a confirmed one.

## 6. Expectations written down before the run (from tuning)

- Exogenous rules: `s2` holds criterion 1 except near the eligibility limit.
- Responsive rules: `s2` is skewed. One tail is expected near 6–7% and the mean t between
  −0.05 and −0.2 for contemporaneous, delayed and cumulative responses, worse under asymmetric
  returns. Many responsive cells are expected to fail criterion 1 and to pass the two-sided
  status. No method tried on tuning seeds repairs this at an acceptable cost
  (`experiments/hall.py`, `wbq.py`, `resp.py`).
- Price-path rules: `flip` is expected near nominal in symmetric worlds and up to about 6.5%
  in one tail in the asymmetric world `endo`.
- Criterion 3 is expected to fail at 700 and 1 200 rows: causal centring alone costs 7–13% of
  the power of B1 there (17 of 64 tuning cells below 90%).
- Criterion 4 is expected to hold for `pipeline` (183 of 200 tuning worlds) and to fail for
  `i1_candidate` and for every variant with the screen (0 of 200).

## 7. Deviations

None at the time of commit. Any deviation is recorded in `docs/lab/handoffs/STAT-02.md`.
