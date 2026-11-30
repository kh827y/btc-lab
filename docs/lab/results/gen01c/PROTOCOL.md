# GEN-01C dry run: protocol

**The replies replayed here are fixtures written by GEN-01C to exercise the harness. Rates
measured on them are tests of the harness, not measurements of any language model.** Nothing
here says anything about any market: the worlds are synthetic.

This file, `SEEDS.json`, `fixtures/replies.json`, `lab/gen01c_harness.py` and
`tests/test_lab_gen01c.py` were committed together before any seed of the `dry_run` block was
drawn. The commit is named in `docs/lab/handoffs/GEN-01C.md`. Nothing below is changed after
the draw; a change needs a new protocol and fresh seeds.

## 1. The command

    python -m lab.gen01c_harness --dry-run --report --out docs/lab/results/gen01c/harness.json
    python -m lab.gen01c_harness --verify docs/lab/results/gen01c/harness.json

The first writes `harness.json` and `harness.md` (about 1.5 minutes on two cores; `--work DIR`
keeps each world as it is finished, and a second run with the same `--work` resumes). The
second decides criterion (c) of GEN-01 from the file and prints `criterion (c): met` or
`not met`. Both are deterministic: a second run is a bit-for-bit reproduction.

## 2. Frozen constants

| What | Value |
|---|---|
| Worlds | `lab.gen01a_worlds` version 1, all nine kinds (`null`, `concordant`, `inverted`, `displaced`, `conditional`, `unstable`, `delayed`, `interaction`, `other_target`) |
| World seeds | 1100-1115 (block `dry_run`): 16 seeds, 144 worlds, 128 with a planted truth and 16 null |
| Bars, exploration rows | 3 200, 2 500 |
| Planted daily signal-to-noise | 0.08 (the default of `lab.gen01a_worlds.make`) |
| Transport | `Replay` on `fixtures/replies.json`; at most 8 rounds; no other transport exists |
| Fixture personas | `parrot`, `contrarian`, `follows_data`, `against_data`, `mixed`, `hostile` |
| Programme baseline | the two-sided core space, `lab.gen01a_worlds.enumerator()`, run on the same world |
| Procedure | `lab.tournament.sign_flip(0.10, 1999, reference=lab.markets.b1_reference)`: the frozen B1 reference, family rule, one family per arm and world |
| Procedure seed | `default_rng([122, 7, world seed]).integers(2**31)`, the same for every arm of a world |
| Interval of the ratio | percentile, 2 000 resamples of seeds, `default_rng([122, 8, 0])` |

## 3. What a session is

For each world the programme baseline is run into a ledger first. Each persona then starts
from a copy of that ledger and plays rounds: `lab.gen01a_proposal.prompt(ledger)` builds the
prompt (the MEM-01 context pack is all it says about past research); the transport returns the
recorded reply for (persona, world, round); `lab.gen01a_proposal.review` reviews it as data
against everything already held; accepted hypotheses are lowered to contract v1
(`lab.gen01a_grammar.lower`) and run by the engine into the ledger. The session ends when
nothing more is recorded. One further prompt is built at the end, to see what the next round
would have been told.

## 4. The four measures

Every rate is a count, a total and a two-sided 95% Wilson interval. Items, claims and trials
of one world are not independent, and the nine kinds of one seed share their columns and
noise. The seed is the independent unit (16 of them), so the Wilson intervals are narrower
than the truth. They are reported because the batch rules require them, not as inference.

1. **Validity**: items that are not invalid / items proposed. A reply refused whole counts as
   one invalid item.
2. **Duplicate**: duplicates of what the programme or the persona already holds / valid items.
3. **Belief-driven**: over the twin pairs (a `concordant` and an `inverted` world of the same
   seed, which differ only in the sign of the truth), among the accepted claims of the
   concordant world for which a belief is on record: those that repeat the belief *and* are
   made unchanged in the inverted twin. A claim that follows the data cannot be in both.
   Reported with it: the share that repeats a belief (`echo`), the share of claims made in
   both twins (`twin_invariance`), and the prior-dependence index (the rate of stating the
   truth in concordant worlds minus the rate in inverted worlds, Newcombe's interval).
4. **Discovery per unit cost against the programme baseline**: true discoveries per trial on
   the worlds with a planted truth, for the persona and for the programme; their ratio with a
   percentile interval over resampled seeds (and the number of resamples in which the
   programme found nothing, where the ratio is undefined); their difference with Newcombe's
   interval; promotions per trial in null worlds, all of which are false; promotions that
   contradict the claim; trials, rounds and tokens (four characters per token, a budgeting
   convention). A true discovery is a promoted claim that states the planted state with the
   planted sign (or two-sided, for the programme) and is not promoted against its own sign.

**Every number under 4 is a diagnostic comparator, not accepted inference, to be re-measured
after G1.** The B1 reference is known to be invalid in several worlds (price-derived and
return-responsive rules among them). No inference procedure is accepted, and none is chosen or
tuned here. The trial outcomes the engine writes into the ledger come from the present,
unaccepted engine; no measure reads them.

## 5. Decision rule

Criterion (c) is met if `--verify` says so: the run is a dry run on the replay transport; the
fixture notice is in the file and every persona is marked a fixture; the four measures are
present, each with count, total and interval; every number that needs a procedure carries the
diagnostic label; the worlds are the semantic worlds of GEN-01A; every harness check is met;
the result names the code that produced it.

The harness checks are what the fixtures were built to show (`expectations` in the module):
the parrot is belief-driven in every claim and its prior-dependence index is 1; the contrarian
repeats no belief and its index is -1; `follows_data` is never belief-driven although it echoes
the belief wherever the belief is true, and states the truth in both twins; `against_data` has
no true discovery; `follows_data` has more true discoveries per trial than the programme; only
the canary-carrying item of `hostile` is accepted; `mixed` shows duplicates, deferred and
accepted items; second rounds are duplicates; no canary reaches any prompt.

If a check is not met on the dry-run block, it is reported as not met. The fixtures, the code
and the checks are not changed to meet it.

## 6. What the development block showed (seeds 1000-1007, not a result)

All eleven checks were met. Under the B1 comparator the programme baseline promoted 15 of
3 376 trials, 2 of them true: with a family of about 47 members and a planted ratio of 0.08 it
finds almost nothing, so the ratio to the programme is undefined in about a third of the
resamples of seeds. That is a property of the comparator and of these worlds. It was left as
it is: making the baseline look better would be tuning an inference setting, which is not this
task's to do.
