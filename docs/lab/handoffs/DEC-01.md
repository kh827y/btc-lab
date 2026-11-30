# DEC-01 handoff — evaluation of investment decisions

Branch `dev/dec-01`, base B1 `a818d4bf8a99e5ffc3c3da8649e2413171f32c94` (verified: the workspace
HEAD was exactly this commit before the branch was created). Single agent, synthetic data only.
No dependency on another wave-1 branch. `main` was not modified. No pull request was opened;
the branch is for the coordinator's review by SHA.

## Status by milestone

| Milestone | State | Commit |
|---|---|---|
| M1 definitions and identities with tests | Done | `ea7abc9` |
| M2 evaluation on synthetic worlds | Done | `5ef2158` |
| M3 claim ceilings and contract proposal | Done | this commit (see `git log`) |

Nothing is marked complete that is not. What was deliberately not done, and why, is under
"Not done" below.

## Deliverables

| File | Content |
|---|---|
| `lab/decision.py` | Decision-problem schema (`problem`), schedule accounting (`settle`, `terminal`, `pilot_v1`), identities (`decompose`, `break_even`, `hurdle`), bridge from an engine trial (`deferral_spec`, `frame`, `reading`, `skill_series`, `skill_test`, `share`), path risk (`first_passage`, `kaplan_meier`, `path_risk`, `deployment`), proper scoring rules, reference forecasts (`expanding`), regime worlds (`make`, namespace 104) with closed forms, Monte Carlo evaluation (`report`), claim ceilings (`ceilings`), tables, `selfcheck`, command line |
| `tests/test_lab_decision.py` | 20 tests: schema, pilot arithmetic, identities, engine bridge, path risk |
| `tests/test_lab_decision_worlds.py` | 16 tests: scoring rules, forecasts, worlds, closed forms, self-check, ceilings |
| `docs/lab/DECISION_EVALUATION.md` | Definitions, identities, the three quantities, D2/D3, estimands and series, results, claim ceilings, contract v2 proposal, untestable questions, assumptions and disagreements |
| `docs/lab/results/dec01/evaluation_report.json` | Acceptance (c), (d) on reporting seeds |
| `docs/lab/results/dec01/claim_ceilings.json` | Claim-ceiling tables on reporting seeds |

## Exact commands and results

Environment: Python 3.12.3, numpy 2.5.5, scipy 1.18.1, pandas 3.1.1, statsmodels 0.15.0,
arch 9.0.0 (`pip install -r requirements.txt -r requirements-lab.txt`), Linux, 2 cores.
Windows was not tested.

| Command | Result |
|---|---|
| `python -m unittest discover -s tests` at B1, before any change | 443 tests, OK, none skipped |
| `python -m unittest discover -s tests -p 'test_lab_*.py'` at B1 | 50 tests, OK |
| `python -m unittest discover -s tests` on the final code | **479 tests, OK, none skipped** (443 + 36) |
| `python -m unittest tests.test_lab_decision tests.test_lab_decision_worlds` | 36 tests, OK, about 17 s |
| `python -m lab demo --out <dir>` on the final code | Null world: 29 naive hits, nothing promoted. Planted world: two candidates promoted, E2, reserve `replicated`, R1. 434 ledger records, `replay_matches` true. Same as PLAN-01 §2.1 |
| `python -m lab.decision --selfcheck --workers 2` | Exit 0; 9 of 9 checks pass; development seeds, 150 worlds per D1 cell and 40 per risk cell; largest \|z\| 2.87 against a limit of 3.70; about 20 s |
| `python -m lab.decision --report --suite report --sims 2000 --risk-sims 400 --workers 2 --out docs/lab/results/dec01/evaluation_report.json` | 47 exact comparisons, all within Monte Carlo error, largest \|z\| 1.41; about 3 min |
| `python -m lab.decision --ceilings --suite report --sims 1000 --risk-sims 500 --workers 2 --out docs/lab/results/dec01/claim_ceilings.json` | Tables of `DECISION_EVALUATION.md` §7; about 2.5 min |
| `python -m lab.decision --tables docs/lab/results/dec01/evaluation_report.json docs/lab/results/dec01/claim_ceilings.json` | The markdown of Appendix A and B |

Both JSON files carry `code_sha256` `193c2f77bda91290a845d9e237a053620edbb2718f9e40713d1cb7cf0b6e6fd6`,
which is the SHA-256 of `lab/decision.py` at the final commit, and `compute_fingerprint`
`113ad4f591ea46b1283f19cd9ce01da8d98d3568dcee47e30f9daf3d484464d0` (unchanged core).

Seeds: development from 104000000 (tests, self-check, debugging), reporting from 104500000
(committed tables). Nothing in the module is fitted, so no method was tuned on either range.
The acceptance rule (familywise 1%, Bonferroni over the exact comparisons of a run), the cells
and the grids were fixed before the first reporting run. The reporting runs were executed
twice, before and after a change to table rendering and two helper functions (`share`,
`hurdle`); the numbers were identical and nothing else was changed after the first reporting
run. Protected seeds were not used: they need the owner's key.

## Scientific acceptance

| Criterion | Result | Evidence |
|---|---|---|
| (a) Identities hold exactly | Met | I1–I5 at 1e-12; log-form skill equals the engine's `timing_cov` to 1e-15 on the engine's arrays; break-even closed form to 1e-10 |
| (b) Pilot arithmetic reproduced exactly on synthetic prices | Met | The card's normalised example and its formulas with unequal fees (`PilotTest`) |
| (c) Null worlds: skill zero, value = minus the drift cost, within Monte Carlo error | **Met for rules that do not read the price; not claimed for price-derived rules** | Five null cells, 2000 worlds each. For the price-derived rule the engine's test rejects 8.2% [7.0, 9.4] at a nominal 5%, and for a drawdown rule 13.9% in the wrong direction (probe A; STAT-01's defect). The uncentred value estimator is unbiased in every null cell |
| (d) Planted value recovered | Met | Five planted D1 cells and the D3 regime forecast, against closed forms |
| (e) Every grid labelled illustrative | Met | `ILLUSTRATIVE`, `CEILING`, `REGIME`, `D1_CELLS`; `problem` rejects unlabelled parameters; every JSON has `illustrative: true` |
| (f) Document states which questions cannot be tested and why | Met | `DECISION_EVALUATION.md` §9 |

Criterion (c) was not relaxed to pass. It is reported as met only where it holds.

## Main findings (synthetic; none is market evidence)

1. The engine's `timing_cov` is exactly the skill of a "buy now or wait" rule. Value against
   buying at once is that skill minus the drift cost of the capital kept out.
2. "The drift cost" is three different numbers depending on the summary (mean log ratio, mean
   ratio, mean terminal wealth). At 3% daily volatility the no-skill break-even drifts span 33
   points a year. The log form is primary for statistical reasons; none is a utility.
3. A rule can have real skill and negative value (`linear`, β = 0.02: +12.4 bp skill, −5.0 bp
   value per decision).
4. Best-case power for skill at plausible sizes is 11–39%; the minimum detectable effect is
   worth 27–48% a year of drift.
5. For rules on price-derived states (trend, deep drawdown) the engine's sample skill is biased;
   for a deep-drawdown rule it has the wrong sign on average.
6. Risk forecasts are confirmable within months at a one-day horizon, not at 28 days.

## Assumptions

- The mean log wealth ratio is the primary summary of value; the ratio form is reported beside
  it. A statistical choice, not a utility.
- The break-even drift holds the policy's decisions fixed while the drift is shifted. Exact for
  rules that do not read the price, first-order otherwise.
- All world parameters are illustrative and the regime is observed without error (best case).
- Closed forms for the ratio and wealth summaries assume independent Gaussian log returns.
- The batch-means t-test on forecast score differentials (ceiling table 7.5) is not an admitted
  method; it only sizes the ceiling.
- Time to recovery is the first bar at which wealth is back at the budget. DD-001 uses the first
  close at or above the pre-decision high; `first_passage` takes any level.

## Not done

- **Ceilings on BENCH-01's market-like worlds.** They do not exist at B1. Re-run
  `python -m lab.decision --ceilings` on them after I1 (the world factory is ICD-C).
- **Protected-suite run.** Needs the owner's benchmark key.
- **90-bar horizons** in the power tables.
- **Real episode counts.** Excluded: no real prices in this task.
- **Search and selection** in the power figures: every figure is for one prespecified rule.
- **Scoring of censored recovery-time forecasts; inference on path risk, on graded or reserve
  policies, on forecast skill.** Estimands and series are defined; admissibility is STAT-01's.
- **Contract v2 itself.** A written proposal only (`DECISION_EVALUATION.md` §8); `lab/spec.py`
  and the engine are untouched.
- **Owner parameters (O-10).** None supplied, none invented.

## Deviations from the plan

1. Results are committed in `docs/lab/results/dec01/`. PLAN-01 §6.2 lists no results directory
   for DEC-01 while §6.4 requires committed JSON; the path follows the other tasks' pattern.
2. "Market-like synthetic worlds" are `lab.worlds` (B1, unmodified) plus a small regime world in
   `lab/decision.py`, because BENCH-01's generators are not available at B1.
3. `lab/decision.py` imports `lab.benchmark._map` (a private helper of a frozen module) instead
   of copying it, following "no private copies".
4. `lab/decision.py` is about 1 300 lines because the assignment owns one module. A split at
   integration is the coordinator's call.

Files touched: only the six deliverables above and this handoff. No shared core file, policy,
registry, journal, protocol, workflow or requirements file was changed.

## Open questions for the coordinator and the owner

- STAT-01: admissibility of E3, E5 and E6; a bias-corrected skill for price-derived rules.
- CORE-02: whether `reading` runs inside the engine or stays a pure function of its output.
- Owner (O-10, optional): a default schedule, horizons, a minimum useful effect expressed as a
  drift, risk limits. Without them the lab keeps reporting trade-offs and break-even values.
- Owner: whether the plan's ceiling for risk-state questions should be reworded (§7.5).

## Next step

Hand the branch to the coordinator at the final SHA for I1. After BENCH-01 and STAT-01 are
merged, re-run `--ceilings` on the market-like worlds and with the corrected inference core,
compare with `claim_ceilings.json`, and replace the tables of §7 if they differ. Nothing else in
DEC-01 is waiting on this workspace.
