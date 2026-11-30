# VAL-01B handoff

Task: blind adversarial review of the candidate inference and the G1 cross-check harness (P1).
Branch `dev/val-01b` from BASE `95514f61bb82d6013dbfe18a4655c6a8d494901f`
(`integration/p1-prep`). Draft pull request #73 into `integration/p1-prep`. Synthetic data only.

**State at this commit: M1 and M2 complete; the reporting run of part B (M3) is in progress;
the review (M4) is not written yet.** This file is updated at every milestone.

## 1. Milestones

| Milestone | Commit | Content |
|---|---|---|
| M1 freeze | `e54988e` | adapters, decision rule (`decide.py`, `PROTOCOL.md`), seed declaration (`seeds.json`), harness, tests; no reporting seed evaluated |
| M1 positive control | `492f1da` | `crosscheck_b1.json`: B1 reference on fresh seeds |
| part B tuning | `d3402c6`, `15c7b7d`, `1dc6214` | attack worlds, tuning scan round 1 (`tuning.json`) |
| part B freeze | `8307272` | `PROTOCOL_ATTACKS.md`, the 82 reporting cells, `tuning2.json`; no reporting seed of part B evaluated |
| M2 | `72ff732` | `crosscheck.json`: B1, I1 and STAT-02 on the same worlds |
| M3 | pending | `result.json`, `failure_worlds.json`, `measurements.json` |
| M4 | pending | `docs/lab/reviews/VAL-01B.md`, final handoff |

## 2. Acceptance criteria

| Criterion | Numbers | Result |
|---|---|---|
| (a) the harness reproduces VAL-01's failures on B1 within Monte Carlo error on fresh seeds, or each discrepancy is explained | 233 of 237 failure records fail again by the committed rule (lower 95% Wilson bound above 1.5 x nominal on 2 000 or more simulations); 237 of 237 fresh rates are within Monte Carlo error of VAL-01's (largest \|z\| 2.24, limit 3.71; 7 records beyond 1.96 where 12 are expected by chance). The four that do not fail again are inconclusive, not clear: fresh rates 7.6–8.5% against 8.6–9.0%, intervals straddling 7.5% | met |
| (b) every VAL-01 failure class has a status for each of the three systems, decided by the committed rule | 237 records x 3 systems, all 12 classes, no record left unrun; `decide.py` recomputes every status with 0 disagreements | met |
| (c) every attack class of part B has a result; each success meets the standard of evidence | reporting run in progress | pending |
| (d) one command reruns the whole cross-check against a new ICD-H module and a new matrix | `python validation/val01b/run.py --cross-check --system <dotted module> --matrix <file> --out <file>`; exercised by `test_icd_h_module_with_raw_coordinates_and_no_admission_of_its_own` and `test_dotted_module_loader_gives_the_same_answers` on development seeds. Not run on reporting seeds for a second module (none exists at BASE) | met for the mechanism; no second candidate to run |
| (e) nothing outside "Owns" differs from BASE | `git diff --name-only BASE..HEAD` lists only `validation/val01b/` and this file (section 9) | met |

## 3. Cross-check statuses (part A)

`validation/val01b/crosscheck.json`, 999 records. Statuses only; whether gate G1 is met is the
coordinator's decision.

| System | breaks_admitted | holds | inconclusive | refused | not_applicable |
|---|---|---|---|---|---|
| `b1` (positive control; every judged trial counts as admitted) | 249 | 46 | 16 | 9 | 13 |
| `i1` (runtime eligibility only; no validated admission exists) | 0 | 0 | 0 | 320 | 13 |
| `stat02` (declared matrix) | 0 | 0 | 12 | 308 | 13 |

- `stat02`: no VAL-01 failure world and no BENCH-01 trap cell breaks an admitted cell. Nothing
  `holds` either: the twelve records with any admitted simulation have 1 to 1 163 of them
  (fewer than 2 000), with rates of 0–0.8%; they are `inconclusive` by the rule.
- `i1`: every record is `refused` because I1 has no validated admission. Its eligible tier fails
  the 1.5 x bound in one record: `B.len700.rho0.999/level48/any_at_0_05`, 212 of 2 200 (9.6%,
  95% interval 8.5–10.9%).
- The 13 `not_applicable` records (post-hoc family 3, plugins 6, pipeline 4) stay open for other
  tasks; on B1 all 13 fail again.

## 4. Files

Everything is under `validation/val01b/` (see its `README.md`), plus this file.

## 5. Seeds of namespace 126

Declared in `validation/val01b/seeds.json` before use. Used so far, and spent:

| Range | Use |
|---|---|
| 0–99 999 | unit tests (seeds 0–100 used) |
| 100 000–599 999 | development of the cross-check (`run.py --cross-check --dev`, cell i at 100 000 + 10 000 i, at most 100 seeds per cell) |
| 600 000–999 999 | development of the attacks (probes at 600 000–600 299; `run.py --attacks --dev`, at most 100 seeds per cell) |
| 1 000 000–5 220 399 | tuning round 1, 212 cells, 400 or 1 000 seeds per cell at 1 000 000 + 20 000 j |
| 5 240 000–5 980 599 | tuning round 2, 38 cells, 600 seeds per cell |
| 50 000 000–50 491 999 | **reporting, cross-check**: 50 cells, cell i at 50 000 000 + 10 000 i |
| 60 000 000–61 502 399 | **reporting, attacks**: 76 null cells at 60 000 000 + 20 000 j (run in progress) |
| 70 000 000–70 101 999 | **reporting, lost power**: 6 planted cells |
| 80 000 000–99 999 999 | not drawn; reserve for a second protocol |

## 6. Commands, results and runtimes (two workers, Linux, Python 3.12.3)

| Command | Result | Runtime |
|---|---|---|
| `python -m unittest discover -s tests` at BASE | 970 tests: 967 pass, 2 fail, 1 skipped; the failures and the skip are the three named in COMMON.md | 236 s |
| `python -m unittest validation.val01b.test_val01b` | 29 tests, OK | 8 s |
| `python validation/val01b/run.py --cross-check --system b1 --out validation/val01b/crosscheck_b1.json` | 333 records | 2 713 s after a restart (section 7) |
| `python validation/val01b/run.py --attacks --tune --system stat02,b1 --out validation/val01b/tuning.json` | 212 cells, tuning seeds | 3 590 s |
| `python validation/val01b/run.py --attacks --tune --cells t2. --system stat02,b1 --out validation/val01b/tuning2.json` | 38 cells, tuning seeds | 1 573 s (shared the two cores with the cross-check) |
| `python validation/val01b/run.py --cross-check --system all --out validation/val01b/crosscheck.json` | 999 records | 6 055 s (B1 chunks reused; 26 minutes of it shared with tuning round 2) |
| `python validation/val01b/decide.py validation/val01b/crosscheck.json` | 999 records, 0 disagreements with the committed rule | 1 s |

## 7. Interruptions, deviations, assumptions

Interruptions:

- The first run of the B1 positive control was started in the foreground of the tool and killed by
  its two-minute limit after 266 of 2 550 chunks. It was restarted detached and resumed from the
  finished chunks (cells `A.*` complete, 26 of 44 chunks of `B.len400.rho0.995`). No chunk was run
  twice and no cell was re-drawn; a chunk is a fixed range of seeds.

Deviations:

- `PROTOCOL.md` section 5 prints the Bonferroni limit of the positive control as 3.70; the code
  uses the exact normal quantile 3.706. No record is near it.
- Unit tests before commit `6c258bd` built a few comparison worlds directly from VAL-01's and
  BENCH-01's generators without switching the namespace: namespace 102 seeds 3, 41, 42 and 50–61,
  namespace 103 seed 3. They decided nothing and no number in any result file comes from them.
  The tests now draw from namespace 126 only.
- `tuning.json` was written in full (7.8 MB) and reduced to its counts by
  `summarize.py compact` before it was committed; `tuning2.json` was written compact.

Assumptions (all in `PROTOCOL.md`):

- The B1 reference has no admission, so every trial it judges counts as admitted. That makes B1's
  `breaks_admitted` the reappearance of a VAL-01 failure, not a statement about gate G1.
- A family member is validated when `family_evaluation` admits it at run time and its own
  single-trial cell is validated for its use; `family_evaluation` itself consults no matrix.
- For `stat02` the statistic of a price-path trial is not computed where no validated cell could
  admit it (999 recomputations per trial), except in the first 40 simulations of a cell.

## 8. Not verified, open, requests

To be completed with M4.

## 9. `git diff --name-only BASE..HEAD`

To be pasted at the final commit.
