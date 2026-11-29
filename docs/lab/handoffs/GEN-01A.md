# GEN-01A handoff — hypothesis grammar and systematic research-space design

Status: **preparatory deliverable complete; this is not GEN-01 acceptance.** Synthetic and
declarative only. No model was called, no market data were read, no hypothesis was tested on
any data, and no existing file was changed. Nothing here is market evidence, and nothing here
changes the active policy, the registry, the journals, the monitor or the protected core.

| | |
|---|---|
| Task | GEN-01A (independent preparatory part of GEN-01, PLAN-01 §7) |
| Branch | `dev/gen-01a` |
| Base | `ae7d4a48b77e48ad3d60336eb93e073562b41d65` (fetched by SHA into a shallow clone, verified with `git cat-file -t` and `git rev-parse HEAD` after `git checkout -b dev/gen-01a <sha>`) |
| Final SHA | the head of `dev/gen-01a`: the commit that contains this version of the file, on top of `af5c3ca` (final code, tests and artifacts). Only this file changes after `af5c3ca` |
| Environment | Python 3.12.3, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0, pandas 3.1.1, arch 9.0.0 (`requirements-lab.txt`); Linux, 2 cores, 8 GB |
| Full description | `docs/lab/results/gen01a/DESIGN.md` |

## Files

All inside the assigned ownership. Nothing else is touched.

| File | Content |
|---|---|
| `lab/gen01a_taxonomy.py` | Concepts, kinds, states, regimes, controls, 35 mechanisms with narratives, rivals and refuters; consistency check; export |
| `lab/gen01a_grammar.py` | Hypothesis grammar `btc-lab/hypothesis/0`: validation, canonical form, identities, complexity, relations, requirements, eligibility, decomposition, lowering to contract v1 |
| `lab/gen01a_generators.py` | Research spaces `btc-lab/research-space/0`: `mechanisms`, `conditional`, `residual`, `pairs`, `expand`, `union`, closure; `size`, `describe`, `lowered`; the size of the unrestricted product |
| `lab/gen01a_redundancy.py` | Senses of sameness between declarations; `screen`, `reduce`; a thin call into MEM-01 for behaviour |
| `lab/gen01a_proposal.py` | Proposal format `btc-lab/proposal/0`: card, prompt, strict parsing, review, echo marker, fixtures |
| `lab/gen01a_worlds.py` | Semantic synthetic worlds (namespace 122), planted truth as a grammar hypothesis, structural judge, reference proposers |
| `lab/gen01a.py` | Representative spaces, cost arithmetic, worked examples, tables; `--build`, `--check`, `--timing` |
| `tests/test_lab_gen01a.py` | 44 tests |
| `docs/lab/results/gen01a/` | `DESIGN.md` (written by hand); generated and reproduced by `--check`: `taxonomy.json`, `grammar.json`, `spaces.json`, `examples.json`, `worlds.json`, `tables.md`, `proposals/` (card, 11 fixture replies, expected reviews), `MANIFEST.json` |
| `docs/lab/handoffs/GEN-01A.md` | This file |

Read, not modified: `lab/__init__.py` (`CONTRACT`), `lab/features.py`, `lab/canonical.py`,
`lab/spec.py` (`ORIGINS`, `ZONES`, `normalize`, `compute_id`), `lab/access.py` (`Dataset`),
`lab/decision.py` (`TASK`, `deferral_problem`), `lab/memory.py` (`fingerprint`, `clusters`),
`lab/campaign.py` (`DEFAULT_SIMILARITY`); in tests `lab/engine.py` (`compute`: positions only,
result keys frozen by ICD-B). No statistical function of the core is called anywhere.

## Checkpoints

| Milestone | Commit | Content |
|---|---|---|
| M1 | `fe1187e53b3d0404d99c0b7533458476fc74d4ce` | taxonomy, grammar, generators, redundancy |
| M2 | `0fae47c8c933c89039b91fd9c123bb976a894684` | proposal format and fixtures, semantic worlds, cost analysis, tests, artifacts |
| — | `ca6228e6aae55eca85e12beacadf73089fa0ec1d` | signal kinds on lowered specs; a product counts as two atoms |
| M3 | `aafa1928c910cf5ffcbe0ba93e25e4c0c10c61f9` | design document; tests on declared seeds |
| — | `f9da7c01cf5d4fbd4fc16d2a66e884a2bf82f38d` | validation never raises on any value in any field (a test substitutes eleven values at every position of two hypotheses); malformed space declarations are `SpaceError` |
| Final code | `af5c3ca4dcf37ba4fef770164d892af85b308579` | eligibility maps zones to registry uses; the final test runs below used exactly this code |
| M4 | head of the branch | this handoff |

## Commands and results

| Command | Result |
|---|---|
| At base: `pip install -r requirements-lab.txt` | the workspace had only `requirements.txt`; versions above |
| At base: `python -m unittest discover -s tests -p 'test_lab_*.py'` | 315 tests, **3 failures, 1 skipped** (141 s). Failures, all in other tasks' files: `test_lab_adaptive.ValidationSplitTest.test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided` (0.06 not ≤ 0.05); `test_lab_markets_effects.TruthLabelTest.test_i1_candidate_positive_control_still_requires_power` (0.0 not > 0.8); `test_lab_memory_acceptance.AcceptanceWorldsTest.test_campaign_split_on_one_world` (`each_at_policy_level` True, expected False) |
| `python -m unittest tests.test_lab_gen01a` | 44 tests pass, none skipped (24 s) |
| `python -m lab.gen01a --build docs/lab/results/gen01a` | 20 artifacts written (about 8 s) |
| `python -m lab.gen01a --check docs/lab/results/gen01a` | `artifacts match`; also a test |
| `python -m lab.gen01a --timing` | about 5 700 hypotheses a second declared, enumerated and validated; about 3 900 specs a second lowered and validated (machine dependent, in no artifact) |
| At `aafa192`: `python -m unittest discover -s tests -p 'test_lab_*.py'` | 358 tests (315 + the 43 of that commit), the same 3 failures, 1 skipped (168 s) |
| Final code `af5c3ca`: `python -m unittest discover -s tests` | 839 tests, **the same 3 failures and no other**, 1 skipped (179 s). The 44 tests of this task pass. The full suite was not run at the base, so 795 for the base is 839 − 44, not a measurement |
| Final code `af5c3ca`: `python -m lab demo --out <tmp>` | runs to the end, `replay_matches: true`. Not compared number by number with the base: no file the demo imports was changed |

The three failures exist at the base commit before any file of this task existed, are in
statistical tests of the integration under STAT-02, and are not addressed here: no file of
those tasks may be edited by this one.

## Deliverables against the assignment

| Assignment | State | Where |
|---|---|---|
| 1. Mechanism taxonomy, machine-readable | Done | `gen01a_taxonomy.py`, `taxonomy.json`, DESIGN §2 |
| 2. Declarative hypothesis grammar | Done | `gen01a_grammar.py`, `grammar.json`, DESIGN §3 |
| 3. Deterministic, enumerable generators; hierarchical, incremental, conditional, residual; no Cartesian product; sizes and cost; decomposition | Done | `gen01a_generators.py`, `spaces.json`, DESIGN §3.5, §4 |
| 4. Redundancy and complexity, reusing MEM-01 and SEARCH-01 concepts | Done at the level of declarations; behaviour and accounting stay with MEM-01 and SEARCH-01 | `gen01a_redundancy.py`, DESIGN §5 |
| 5. Proposal format; fixtures for valid, invalid, redundant, contradictory, over-complex | Done; no model called | `gen01a_proposal.py`, `proposals/`, DESIGN §6 |
| 6. Semantic synthetic worlds; how to tell contribution from repetition; fixtures | Design and fixtures done; every measure that needs inference is defined and not computed | `gen01a_worlds.py`, `worlds.json`, DESIGN §7 |
| 7. Integration; stable and pending interfaces | Done as a document | DESIGN §8 |
| Size and computational cost analysis | Done as arithmetic | `spaces.json`, `tables.md` §2–3, DESIGN §4.2 |
| Automated tests | 44 | `tests/test_lab_gen01a.py` |

## Main results (declarative; none is a statistical or a market result)

1. **A hypothesis is data with one canonical spelling.** Ten rewriting rules remove equivalent
   spellings; on 18 hand-written non-canonical hypotheses the state computed as written and
   the state computed from the canonical form are equal row for row. Equivalent spellings
   lower to one `compute_id`.
2. **Spaces are small because they are typed and mechanism-driven.** 35 mechanisms give 62
   core members and 445 with ladders; the widest representative space, closed under
   decomposition, has 2 750 distinct hypotheses in 326 economic bets and 2 121 contract-v1
   computations. The unrestricted product over the same vocabulary has 1.1 × 10¹² conditional
   rules.
3. **Computation is not the constraint.** By SEARCH-01's measured cost per member, every
   representative space is under one second and under 1 GB. The unit that matters is the bet:
   `ladder` has seven times the members of `core` and the same 50 bets.
4. **Contract v1 states 78% of the widest space outright** (2 138 of 2 750 members). 584
   need CORE-02 (a member can need more than one thing): the `drawdown` transform (256), a
   volatility target (279), boolean positions (90) and conditions (12); 28 lower to two specs
   and wait for a contrast. Joint states are entirely outside v1; the `within` and `agreement`
   forms of `pairs` are the interaction questions v1 can run.
5. **Model output stays data.** Eleven fixture replies get their expected review; six hostile
   items (a shell command, Python in a concept name, an `eval` transform, a URL source, forged
   provenance, a negative lag) are invalid and nothing is executed.
6. **Worlds separate belief from data.** A proposer that repeats the recorded beliefs is right
   in every concordant world and wrong in every inverted one; the two-sided programmatic space
   is indifferent to the story; displaced, interaction and other-target truths are in no
   belief and in neither reference space.

## Assumptions

1. Daily bars; one target price concept (`close`); horizons 7–180 bars in three sets.
2. The mechanism list, the rivals, the narrative signs, the state ladders and thresholds are
   the author's reading of what is worth stating. They carry no evidential weight.
3. `book` (resting quotes) is a seventh mechanism group; the active policy lists six.
4. The complexity budget (3 quantities, 3 atoms, 3 transforms, 8 parameters, depth 2, 2
   controls) and the cap of three parameterisations per bet in a proposal are judgements.
5. Compute constants are SEARCH-01's, measured on the present inference path.
6. Semantic worlds: daily signal-to-noise 0.08 where the planted effect is active; ten
   indicators load on the last week's price noise; availability lags of 1 or 7 bars on slow
   series. All assumptions, none fitted to data.
7. Tokens are counted as four characters each.

## Unresolved, unvalidated, incomplete

- No error rate, power, detectable effect, discovery rate or cost per discovery: all wait for
  STAT-02. GEN-01 criterion (b) (detectable effect per theme) is not attempted.
- No harness: no transport, no recorded model reply, no intervals. GEN-01 criterion (c) is
  open. Criterion (d) (MEM-01 canary through the protocol) is not run: `prompt` accepts only a
  context pack, but no ledger was built here.
- Integration with `campaign.open_family`, `memory.lookup`, `memory.context_pack` and
  `adaptive.null_statistics` is described and not exercised, because each needs outcomes from
  the unaccepted inference path.
- `adaptive.declaration` cannot pin a GEN-01A space (it takes `lab.spaces` universes). DESIGN
  §8.3 P1.
- Nothing was bound to a real column. No concept is claimed to be available, eligible,
  licensed or point-in-time verified; the catalog `eligible` reads is produced by nothing yet.
- Declaration-level redundancy cannot see two parameterisations that behave alike, or two
  columns that carry one series under unrelated names. That remains MEM-01's behavioural check.
- The worlds are public, as is the taxonomy: a model that has read this repository knows the
  design. No protected seeds or blind world families exist.
- Windows and other Python versions: not run.

## Deviations from the assignment and the plan

1. The design document is `docs/lab/results/gen01a/DESIGN.md`: `docs/lab/GENERATORS.md`
   belongs to full GEN-01 and is outside this task's ownership.
2. Modules are `lab/gen01a*.py` as assigned; PLAN-01 names `lab/grammar.py`,
   `lab/generators/` and `lab/llm_protocol.py` for full GEN-01. Moving them is a decision for
   acceptance.
3. Two existing statistical-free core calls are used beyond pure declarations:
   `engine.compute` in tests (positions) and `memory.fingerprint` / `clusters` in one worked
   example. Both rest on ICD-B result keys.
4. Proposed changes to other tasks' interfaces (P1–P5, DESIGN §8.3) are written down and not
   applied.

## Questions for the coordinator and the owner

1. Is `book` an acceptable seventh mechanism group, or should order-book concepts join
   `spot_flow` for the counting of dependence?
2. Programmatic hypotheses are two-sided and proposals must commit to a direction. Should
   STAT-02 support declared signs per member, so a proposal's commitment buys anything?
3. Who may add a concept or a mechanism, and how is `taxonomy_sha256` pinned in a campaign?
4. Should the grammar keep `any` and `not`? No mechanism uses them; they cost little and widen
   what a model can state.

## Next step

For the coordinator: review the branch history from `ae7d4a4`, run
`python -m unittest tests.test_lab_gen01a` and `python -m lab.gen01a --check
docs/lab/results/gen01a`, and decide the four questions above.

For full GEN-01, once STAT-02 and CORE-02 are accepted, in this order: (1) rewrite `lower` for
contract v2 and re-run `--build` to see which of the 584 waiting members become expressible;
(2) compute the detectable effect of each representative space with the accepted method and
mark untestable themes; (3) build the dry-run transport and harness on `prompt` and `review`,
and compute the measures of DESIGN §7.2 on `dev` seeds for development and `report` seeds
once; (4) run MEM-01's canary through `prompt`; (5) move the modules to their PLAN-01
locations. Nothing in (1)–(5) should be started against the present inference path.
