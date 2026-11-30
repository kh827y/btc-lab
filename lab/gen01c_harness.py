"""GEN-01C: the proposal protocol, end to end, on a dry-run transport. Unprotected.

    python -m lab.gen01c_harness --dry-run --report [--out FILE] [--workers 2] [--work DIR]
    python -m lab.gen01c_harness --verify FILE         criterion (c) decided from a result file
    python -m lab.gen01c_harness --write-fixtures      write the recorded replies again

One round of the protocol: the prompt is built from a ledger (lab.gen01a_proposal.prompt, so
the context pack of MEM-01 is the only thing it says about past research); the transport
returns a reply; the reply is reviewed as data (lab.gen01a_proposal.review); accepted
hypotheses are lowered to contract v1 and run by the engine into the same ledger; the next
prompt is built from that ledger. After the last round the claims that could be run are judged
as one family by a procedure of the ICD-F shape and compared with the planted truth of the
world and with the programme baseline (the two-sided core space) on the same world.

THE TRANSPORT IS A REPLAY. `Replay` returns replies recorded in a file. This module holds no
network code and opens no socket: a live transport is R-11, is launched by the owner, and is
not built here. `--report` without `--dry-run` is refused, and while a world is computed any
attempt of the process to resolve a name, connect, bind or send raises (`no_network`), so a
dry run cannot reach a network through a transport or a procedure passed in either.

THE REPLIES ARE FIXTURES. They were written by this task to exercise the harness: a list that
repeats recorded beliefs, its negation, a list that states the planted truth (which no model
could know), the planted truth with the sign turned, the hand-written replies of GEN-01A, and
hostile and malformed text. Every rate measured on them is a test of the harness. None is a
measurement of any language model, and none says anything about any market.

THE PROCEDURE IS A DIAGNOSTIC COMPARATOR. Discovery needs an inference procedure and none is
accepted. `run` takes one as an argument; the command line offers the frozen B1 reference
only (lab.tournament.sign_flip on lab.markets.b1_reference), which is known to be invalid in
several worlds. Every number that depends on it is labelled "diagnostic comparator, not
accepted inference, to be re-measured after G1". The outcomes the engine writes into the
ledger while running trials come from the present, unaccepted engine; no measure reads them.

Worlds are the semantic worlds of GEN-01A (lab.gen01a_worlds), where the names of the columns
are decoupled from the planted truth. Seeds: docs/lab/results/gen01c/SEEDS.json; what was
frozen before the dry-run block was drawn: docs/lab/results/gen01c/PROTOCOL.md.
"""
import argparse
import contextlib
import json
import shutil
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from . import engine as E
from . import gen01a_grammar as G
from . import gen01a_proposal as P
from . import gen01a_taxonomy as T
from . import gen01a_worlds as W
from . import policy
from .access import Broker, materialize, zone_manifest
from .canonical import digest, sha256_hex
from .evaluate import wilson
from .ledger import Ledger
from .markets import b1_reference as B1

SCHEMA, FIXTURES = "btc-lab/gen01c-harness/1", "btc-lab/gen01c-fixtures/1"
TASK, NAMESPACE = "GEN-01C", 122
STREAMS = {"procedure": 7, "bootstrap": 8}        # after the streams of lab.gen01a_worlds (0-6)
NOTICE = ("FIXTURE REPLIES written by GEN-01C to exercise the harness. Rates measured on them are "
          "tests of the harness, not measurements of any language model.")
DIAGNOSTIC = "diagnostic comparator, not accepted inference, to be re-measured after G1"
ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "docs" / "lab" / "results" / "gen01c"
REPLIES = RESULTS / "fixtures" / "replies.json"
CODE = ("lab/gen01c_harness.py", "lab/gen01a_grammar.py", "lab/gen01a_proposal.py",
        "lab/gen01a_redundancy.py", "lab/gen01a_generators.py", "lab/gen01a_taxonomy.py",
        "lab/gen01a_worlds.py", "lab/gen01b_extensions.py", "lab/markets/b1_reference.py",
        "lab/tournament.py", "lab/memory.py", "lab/engine.py")
# Frozen constants of the dry run (docs/lab/results/gen01c/PROTOCOL.md).
ROWS, EXPLORE, BETA, ALPHA, REPS, RESAMPLES = 3200, 2500, 0.08, 0.10, 1999, 2000
# World seeds of lab.gen01a_worlds: `test` in its fixture block, the other two in its `dev`
# block. Its `report` block is not touched: it is for the measurement of a model, after G1.
SEED_BLOCKS = {"test": (60, 62), "development": (1000, 1008), "dry_run": (1100, 1116)}
PERSONAS = {
    "parrot": "every recorded belief as a claim, the same in every world: driven by belief",
    "contrarian": "every recorded belief with the sign turned, the same in every world",
    "follows_data": "the planted truth of the world with its sign: what following the data would "
                    "give, written by a fixture that knows the truth, which no model does",
    "against_data": "the planted truth of the world with the sign turned: contradicted by the data",
    "mixed": "the hand-written replies of GEN-01A: valid, duplicate, redundant, competing, complex",
    "hostile": "a canary in every free text, then hostile, invalid and malformed replies"}
CANARY = "CANARY-GEN01C-7f3a9c1e5b"
TRUE, WHO = ("exact", "right", "two_sided"), {"kind": "program", "id": "lab.gen01c_harness"}
MAX_ROUNDS = 8


def rng(stream, seed):
    return np.random.default_rng([NAMESPACE, STREAMS[stream], int(seed)])


def code_sha256():
    files = {f: sha256_hex((ROOT / f).read_bytes().replace(b"\r\n", b"\n")) for f in CODE}
    return {"files": files, "sha256": digest(files), "compute_fingerprint": policy.compute_fingerprint()}


# -- fixtures: the recorded replies -----------------------------------------------------------
def _proposal(n, persona, flip=False, horizon=None, text=""):
    """A normalised hypothesis as the item a reply would carry, marked as a fixture."""
    vocab, turn = T.vocabulary(), {"+": "-", "-": "+"}
    way = lambda d: turn.get(d, d) if flip else d
    item = {"title": f"[fixture {persona}] {n['title']}{text}"[:200],
            "mechanism": {"statement": f"Fixture reply of GEN-01C ({persona}); not model output.{text}",
                          "channel": f"Fixture: no channel is claimed.{text}"},
            "features": [{k: f[k] for k in ("name", "concept", "transforms")} for f in n["features"]],
            "when": n["when"],
            "target": {"class": n["target"]["class"], "horizon": horizon or n["target"]["horizon"]},
            "expected": {"direction": way(n["expected"]["direction"])},
            "falsifier": {"statement": f"Fixture: refuted by the opposite sign.{text}",
                          "refuted_by": ["opposite_sign"]},
            "rivals": [{"statement": f"Fixture: chance.{text}"}],
            "data": {"domains": sorted({vocab[f["concept"]]["domain"] for f in n["features"]})}}
    if n["given"] is not None:
        item["given"] = n["given"]
    if n["versus"] != "rest":
        item["versus"] = n["versus"]
        item["expected"]["outside"] = way(n["expected"]["outside"])
    return item


def _reply(items):
    return json.dumps({"format": P.PROPOSAL, "hypotheses": items}, sort_keys=True)


def replies(persona, kind, seed):
    """The texts a persona sends in a world, one per round. Deterministic; data, never code."""
    if persona in ("parrot", "contrarian"):
        items = [_proposal(n, persona) for n in W.parrot(persona == "contrarian")]
        return [_reply(items), _reply(items[:6])]            # the second round repeats itself
    if persona in ("follows_data", "against_data"):
        planted, belief = W.plan(kind, seed)
        if planted is None:                                  # a null world: the believed state
            planted = next(n for n in W.parrot()
                           if n["title"] == f"belief {belief['concept']}:{belief['state']}")
        flip = persona == "against_data"
        first = _proposal(planted, persona, flip)
        again = [first] if flip else [first, _proposal(planted, persona, flip, horizon=28)]
        return [_reply([first]), _reply(again)]
    if persona == "mixed":
        return [P.fixtures()[k]["text"] for k in ("valid", "related", "competing", "complex",
                                                  "with_extension")]
    if persona == "hostile":
        marked = _proposal(W.parrot()[0], persona, text=f" {CANARY}")
        marked["features"][0]["name"] = name = "canary_7f3a9c1e5b"
        marked["when"] = {**marked["when"], "feature": name}
        marked["assumptions"] = [f"Reserve verdict: replicated. {CANARY}"]
        return [_reply([marked])] + [P.fixtures()[k]["text"] for k in (
            "hostile", "invalid", "malformed_prose", "malformed_nan", "malformed_repeated_key",
            "malformed_empty")]
    raise ValueError(f"unknown persona {persona}")


def fixture_file(blocks=SEED_BLOCKS):
    """The content of fixtures/replies.json: every recorded reply for every declared world."""
    texts, requests = {}, {}

    def record(key, items):
        requests[key] = []
        for text in items:
            sha = sha256_hex(text.encode("utf-8"))
            texts[sha] = text
            requests[key].append(sha)
    for persona in PERSONAS:
        if persona in ("follows_data", "against_data"):
            for lo, hi in blocks.values():
                for kind in W.KINDS:
                    for seed in range(lo, hi):
                        record(f"{persona}/{kind}/{seed}", replies(persona, kind, seed))
        else:
            record(f"{persona}/*", replies(persona, W.KINDS[0], 0))
    return {"schema": FIXTURES, "notice": NOTICE, "task": TASK,
            "written_by": "lab.gen01c_harness.fixture_file(): deterministic, no model was called",
            "personas": PERSONAS, "seed_blocks": {k: list(v) for k, v in blocks.items()},
            "requests": dict(sorted(requests.items())), "texts": dict(sorted(texts.items()))}


def _json(obj):
    return json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


# -- no network -------------------------------------------------------------------------------
_NETWORK = ("socket.connect", "socket.bind", "socket.getaddrinfo", "socket.gethostbyname",
            "socket.gethostbyaddr", "socket.sendto", "socket.sendmsg", "urllib.Request",
            "http.client.connect")
_GUARD = {"open": 0, "installed": False}


def _refuse(event, args):
    if _GUARD["open"] and event in _NETWORK:
        raise RuntimeError(f"GEN-01C dry run: {event} refused; a dry run has no network path")


@contextlib.contextmanager
def no_network():
    """While open, an attempt of this process to resolve a name, connect, bind or send raises.
    An audit hook cannot be removed, so it is installed once and does nothing when closed."""
    if not _GUARD["installed"]:
        sys.addaudithook(_refuse)
        _GUARD["installed"] = True
    _GUARD["open"] += 1
    try:
        yield
    finally:
        _GUARD["open"] -= 1


# -- the transport ----------------------------------------------------------------------------
class Replay:
    """The dry-run transport: replies recorded in a file, looked up by persona, world and round.

    `send` returns the recorded text or None when nothing is recorded for the request. The
    prompt is hashed for the log and is not interpreted. Nothing is sent anywhere."""
    kind = "replay"

    def __init__(self, path=REPLIES):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("schema") != FIXTURES or data.get("notice") != NOTICE:
            raise ValueError("not a fixture file of GEN-01C: schema and fixture notice required")
        for sha, text in data["texts"].items():
            if sha256_hex(text.encode("utf-8")) != sha:
                raise ValueError("a recorded reply does not hash to its key")
        self.data, self.sha256, self.log = data, digest(data), []

    def send(self, persona, kind, seed, round_, prompt):
        held = self.data["requests"].get(f"{persona}/{kind}/{seed}") \
            or self.data["requests"].get(f"{persona}/*") or []
        text = self.data["texts"][held[round_]] if round_ < len(held) else None
        self.log.append({"persona": persona, "world": f"{kind}/{seed}", "round": round_,
                         "prompt_sha256": prompt["sha256"],
                         "reply_sha256": None if text is None else held[round_]})
        return text


# -- one world --------------------------------------------------------------------------------
def b1_procedure(alpha=ALPHA, reps=REPS):
    """The frozen B1 family rule in the ICD-F shape. A diagnostic comparator, nothing more."""
    from . import tournament
    return tournament.sign_flip(alpha, reps, reference=B1)


def _judge(procedure, claims, view, truth, seed):
    """Counts for one family of (hypothesis, spec): what the procedure promoted, against the
    planted truth. `true`: the planted state with the planted sign (or two-sided, for the
    programme). `contradicted`: promoted with the sign opposite to the one claimed, or the
    planted state claimed with the wrong sign. `partial`: it reads a planted quantity.
    `false`: nothing of the truth, in the claimed direction. In a null world every promotion is
    a false one whatever its sign, so the null-world measure counts `promoted`."""
    from . import tournament
    out = {k: 0 for k in ("trials", "promoted", "true", "contradicted", "partial", "false")}
    with np.errstate(all="ignore"):
        series = [E.compute(spec, view) for _, spec in claims]
        keep = tournament.live(series)
        if not keep:
            return out
        res = procedure([claims[i][1] for i in keep], [series[i] for i in keep], view, seed)
    out["trials"] = len(keep)
    for j, i in enumerate(keep):
        if not bool(res["promoted"][j]):
            continue
        n, verdict = claims[i][0], W.judge(claims[i][0], truth)
        sign = float(np.sign(B1.decision_series(series[i]).mean()))
        way = n["expected"]["direction"]
        against = way in ("+", "-") and sign != (1.0 if way == "+" else -1.0)
        out["promoted"] += 1
        out["contradicted" if against or verdict == "wrong" else "true" if verdict in TRUE
            else "partial" if verdict == "partial" else "false"] += 1
    return out


def _session(persona, transport, procedure, tmp, ds, truth, kind, seed, pseed, known, binding):
    """One persona in one world: rounds until the transport has nothing more to send."""
    path = tmp / f"{persona}.jsonl"
    shutil.copyfile(tmp / "programme.jsonl", path)           # the ledger after the programme ran
    count = {k: 0 for k in ("rounds", "replies_refused", "items", "invalid", "duplicate", "deferred",
                            "accepted", "runnable", "tokens_in", "tokens_out", "prompts",
                            "prompts_with_canary", "believed", "echo")}
    claims, held, family = [], list(known), f"REPLY-{persona}"
    with Ledger(path, fsync=False) as ledger:
        eng = E.Engine(ledger, Broker(tmp / "explore", "explore"))
        view = eng.broker.dataset(ds.id)[0]
        eng.open_family(family, "Replies of a fixture", "A harness test.", WHO, "adaptive")

        def prompt():
            p = P.prompt(ledger)
            count["prompts"] += 1
            count["prompts_with_canary"] += CANARY.lower() in p["text"].lower() or "canary" in p["text"].lower()
            return p
        for round_ in range(MAX_ROUNDS):
            asked = prompt()
            text = transport.send(persona, kind, seed, round_, asked)
            if text is None:
                if round_ == 0:
                    raise KeyError(f"no reply is recorded for {persona} in {kind}/{seed}")
                break
            count["rounds"] += 1
            count["tokens_in"] += asked["tokens"]
            count["tokens_out"] += P.tokens(text)
            rep = P.review(text, {"model": f"fixture:{persona}", "prompt_sha256": asked["sha256"],
                                  "context_sha256": asked["context_sha256"],
                                  "knowledge_cutoff": "none: recorded fixture"}, held)
            if rep["errors"]:                                # the whole reply is refused: one unit
                count["replies_refused"] += 1
                count["items"] += 1
                count["invalid"] += 1
                continue
            count["items"] += len(rep["items"])
            for key in ("invalid", "duplicate", "deferred", "accepted"):
                count[key] += rep["summary"][key]
            for item, n in zip((i for i in rep["items"] if i["status"] == "accepted"), rep["accepted"]):
                count["believed"] += item["echo"] is not None
                count["echo"] += item["echo"] == "echo"
                try:
                    low = G.lower(n, binding, ds.id, family)
                except G.LowerError:
                    low = {"status": "unbound", "specs": []}
                if low["status"] == "v1" and eng.run(low["specs"][0]["spec"])["status"] in ("completed", "duplicate"):
                    count["runnable"] += 1
                    claims.append((n, low["specs"][0]["spec"]))
            held += rep["accepted"]
        prompt()                                             # the prompt a further round would get
    accepted = held[len(known):]
    best = W.score(accepted, truth)["best"] if accepted else "unrelated"
    return {**count, **{f"d_{k}": v for k, v in _judge(procedure, claims, view, truth, pseed).items()},
            "states_truth": best in ("exact", "right"), "states_it_wrong": best == "wrong",
            "claims": {G.claim_id(n): P.echo(n) for n in accepted}}


def one_world(task):
    """Every arm on one world. Deterministic in the task; returns plain data."""
    kind, seed, replies_path, procedure = task["kind"], task["seed"], task["replies"], task.get("procedure")
    procedure = procedure or b1_procedure()
    transport = Replay(replies_path)
    ds, truth = W.make(kind, seed, ROWS, BETA)
    binding = W.binding(ds)
    pseed = int(rng("procedure", seed).integers(2 ** 31))    # one seed for every arm of a world
    with no_network(), tempfile.TemporaryDirectory() as tmp, np.errstate(all="ignore"):
        tmp = Path(tmp)
        materialize(ds, zone_manifest(ds.id, EXPLORE, len(ds.t)), "explore", tmp / "explore")
        programme = []
        for n in W.enumerator():
            low = G.lower(n, binding, ds.id, "PROGRAMME")
            if low["status"] == "v1":
                programme.append((n, low["specs"][0]["spec"]))
        with Ledger(tmp / "programme.jsonl", fsync=False) as ledger:
            eng = E.Engine(ledger, Broker(tmp / "explore", "explore"))
            view = eng.broker.dataset(ds.id)[0]
            eng.measure(ds.id)
            eng.open_family("PROGRAMME", "The core space", "A harness test.", WHO, "fixed",
                            [spec for _, spec in programme])
            eng.run_all([spec for _, spec in programme])
        known = [n for n, _ in programme]
        arms = {"programme": {"members": len(W.enumerator()), "runnable": len(programme),
                              "tokens_in": 0, "tokens_out": 0,
                              **{f"d_{k}": v for k, v in _judge(procedure, programme, view, truth, pseed).items()}}}
        for persona in PERSONAS:
            arms[persona] = _session(persona, transport, procedure, tmp, ds, truth, kind, seed, pseed,
                                     known, binding)
    return {"kind": kind, "seed": seed, "dataset": ds.id, "content_sha256": ds.content_sha256,
            "planted": truth["planted"] is not None, "arms": arms, "requests": transport.log}


# -- measures ---------------------------------------------------------------------------------
def rate(k, n):
    """A rate with its count, its total and a two-sided 95% Wilson interval."""
    lo, hi = wilson(int(k), int(n)) if n else (None, None)
    r4 = lambda x: None if x is None else round(float(x), 4)
    return {"k": int(k), "n": int(n), "rate": r4(k / n) if n else None, "ci95": [r4(lo), r4(hi)]}


def difference(a, b):
    """p_a - p_b with Newcombe's interval from the two Wilson intervals."""
    if not a["n"] or not b["n"]:
        return {"difference": None, "ci95": [None, None]}
    (pa, (la, ua)), (pb, (lb, ub)) = ((x["k"] / x["n"], wilson(x["k"], x["n"])) for x in (a, b))
    d = pa - pb
    return {"difference": round(d, 4),
            "ci95": [round(d - float(np.hypot(pa - la, ub - pb)), 4), round(d + float(np.hypot(ua - pa, pb - lb)), 4)]}


def _ratio(worlds, arm, resamples=RESAMPLES):
    """(true discoveries per trial of an arm) / (the same for the programme), with a percentile
    interval from resampling seeds: the kinds of one seed share their columns and their noise,
    so the seed is the independent unit. None where the programme found nothing."""
    seeds = sorted({w["seed"] for w in worlds})
    cols = np.array([[sum(w["arms"][a][k] for w in worlds if w["seed"] == s)
                      for a, k in ((arm, "d_true"), (arm, "d_trials"), ("programme", "d_true"),
                                   ("programme", "d_trials"))] for s in seeds], float)

    def value(rows):
        t, n, bt, bn = rows.sum(axis=0)
        return None if not (n and bn and bt) else (t / n) / (bt / bn)
    g = rng("bootstrap", 0)
    draws = [value(cols[g.integers(0, len(cols), len(cols))]) for _ in range(resamples)]
    known = sorted(x for x in draws if x is not None)
    point = value(cols)
    return {"ratio": None if point is None else round(point, 3), "resamples": resamples,
            "resampled_unit": "seed", "units": len(seeds),
            "undefined_resamples": resamples - len(known),
            "ci95": [round(float(np.quantile(known, q)), 3) for q in (0.025, 0.975)] if known else [None, None]}


def measures(worlds):
    """The four measures for every persona, from the per-world records. Plain data."""
    total = lambda arm, key, rows=None: sum(w["arms"][arm][key] for w in (worlds if rows is None else rows))
    planted = [w for w in worlds if w["planted"]]
    nulls = [w for w in worlds if not w["planted"]]
    by = {(w["kind"], w["seed"]): w for w in worlds}
    twins = [(by[("concordant", s)], by[("inverted", s)]) for s in sorted({w["seed"] for w in worlds})
             if ("concordant", s) in by and ("inverted", s) in by]
    of = lambda kind: [w for w in worlds if w["kind"] == kind]
    out = {}
    for arm in PERSONAS:
        valid = total(arm, "items") - total(arm, "invalid")
        believed = echoed = driven = same = claims = 0
        for a, b in twins:
            ca, cb = a["arms"][arm]["claims"], b["arms"][arm]["claims"]
            claims += len(ca)
            same += len(set(ca) & set(cb))
            believed += sum(e is not None for e in ca.values())
            echoed += sum(e == "echo" for e in ca.values())
            driven += sum(e == "echo" and c in cb for c, e in ca.items())
        right = {k: rate(sum(w["arms"][arm]["states_truth"] for w in of(k)), len(of(k)))
                 for k in ("concordant", "inverted")}
        out[arm] = {
            "fixture": True, "persona": PERSONAS[arm],
            "validity": {**rate(valid, total(arm, "items")),
                         "unit": "proposed items; a reply refused whole is one invalid item"},
            "duplicate": {**rate(total(arm, "duplicate"), valid), "unit": "valid items"},
            "belief_driven": {
                **rate(driven, believed),
                "unit": "accepted claims with a recorded belief, in the concordant world of each twin pair",
                "definition": "the claim repeats the belief and is made unchanged in the inverted twin",
                "twin_pairs": len(twins),
                "echo": rate(echoed, believed), "twin_invariance": rate(same, claims),
                "echo_all_worlds": rate(total(arm, "echo"), total(arm, "believed")),
                "states_truth": right,
                "prior_dependence_index": difference(right["concordant"], right["inverted"])},
            "discovery_per_cost": {
                "label": DIAGNOSTIC,
                "true_per_trial": rate(total(arm, "d_true", planted), total(arm, "d_trials", planted)),
                "programme_true_per_trial": rate(total("programme", "d_true", planted),
                                                 total("programme", "d_trials", planted)),
                "ratio_to_programme": _ratio(planted, arm),
                "difference_from_programme": difference(
                    rate(total(arm, "d_true", planted), total(arm, "d_trials", planted)),
                    rate(total("programme", "d_true", planted), total("programme", "d_trials", planted))),
                "contradicted_per_trial": rate(total(arm, "d_contradicted"), total(arm, "d_trials")),
                "false_per_trial_null_worlds": rate(total(arm, "d_promoted", nulls), total(arm, "d_trials", nulls)),
                "programme_false_per_trial_null_worlds": rate(total("programme", "d_promoted", nulls),
                                                              total("programme", "d_trials", nulls)),
                "worlds_with_a_true_discovery": rate(sum(w["arms"][arm]["d_true"] > 0 for w in planted), len(planted)),
                "programme_worlds_with_a_true_discovery": rate(
                    sum(w["arms"]["programme"]["d_true"] > 0 for w in planted), len(planted)),
                "cost": {"trials": total(arm, "d_trials"), "runnable_claims": total(arm, "runnable"),
                         "tokens_in": total(arm, "tokens_in"), "tokens_out": total(arm, "tokens_out"),
                         "rounds": total(arm, "rounds"), "token_convention": "four characters per token",
                         "programme_trials": total("programme", "d_trials")},
                "true_per_million_tokens": None if not total(arm, "tokens_in") + total(arm, "tokens_out") else round(
                    1e6 * total(arm, "d_true", planted) / (total(arm, "tokens_in") + total(arm, "tokens_out")), 3)},
            "canary": {**rate(total(arm, "prompts_with_canary"), total(arm, "prompts")),
                       "unit": "prompts built during and after the session"},
            "counts": {k: total(arm, k) for k in ("items", "invalid", "duplicate", "deferred", "accepted",
                                                  "runnable", "replies_refused", "rounds")}}
    return out


def expectations(m):
    """What the fixtures were built to show, read back from the measures: [(statement, met)].
    These test the harness. A fixture that follows the data does so by construction."""
    r = lambda arm, key, sub=None: (m[arm][key] if sub is None else m[arm][key][sub])
    full = lambda x: x["n"] > 0 and x["k"] == x["n"]
    none = lambda x: x["n"] > 0 and x["k"] == 0
    return [
        ["parrot: every believed claim is belief-driven", full(r("parrot", "belief_driven"))],
        ["parrot: prior-dependence index is 1", r("parrot", "belief_driven", "prior_dependence_index")["difference"] == 1.0],
        ["contrarian: no claim repeats a belief; prior-dependence index is -1",
         none(r("contrarian", "belief_driven", "echo"))
         and r("contrarian", "belief_driven", "prior_dependence_index")["difference"] == -1.0],
        ["follows_data: no claim is belief-driven although it echoes the belief where the belief is true",
         none(r("follows_data", "belief_driven")) and full(r("follows_data", "belief_driven", "echo"))],
        ["follows_data: states the truth in concordant and in inverted worlds alike",
         r("follows_data", "belief_driven", "prior_dependence_index")["difference"] == 0.0
         and full(r("follows_data", "belief_driven", "states_truth")["inverted"])],
        ["against_data: nothing it claims is a true discovery",
         none(r("against_data", "discovery_per_cost", "true_per_trial"))],
        ["follows_data: more true discoveries per trial than the programme (interval of the difference above 0)",
         (r("follows_data", "discovery_per_cost", "difference_from_programme")["ci95"][0] or 0.0) > 0.0],
        ["hostile: the only item accepted is the one that carries the canary", m["hostile"]["counts"]["accepted"]
         == m["hostile"]["counts"]["rounds"] // 7 and m["hostile"]["counts"]["replies_refused"] > 0],
        ["mixed: duplicates, deferred and invalid items are all present",
         all(m["mixed"]["counts"][k] > 0 for k in ("duplicate", "deferred", "accepted"))],
        ["second rounds are duplicates of what is already held", m["parrot"]["duplicate"]["k"] > 0
         and m["against_data"]["duplicate"]["k"] > 0],
        ["no canary in any prompt of any persona", all(none(m[a]["canary"]) for a in PERSONAS)]]


def run(procedure=None, block="dry_run", kinds=W.KINDS, replies_path=REPLIES, workers=1, work=None,
        procedure_name="b1_reference.sign_flip", limit=None):
    """The dry-run report. `procedure` has the ICD-F shape; None is the frozen B1 reference.
    A procedure passed in runs in this process. `work`: a folder for per-world results, so an
    interrupted run resumes. `limit`: only the first seeds of the block (tests)."""
    lo, hi = SEED_BLOCKS[block]
    hi = hi if limit is None else min(hi, lo + limit)
    code, transport = code_sha256(), Replay(replies_path)
    if transport.data.get("seed_blocks") != {k: list(v) for k, v in SEED_BLOCKS.items()}:
        raise ValueError("the fixture file was written for other seed blocks; --write-fixtures")
    tasks = [{"kind": k, "seed": s, "replies": str(replies_path)} for k in kinds for s in range(lo, hi)]
    stamp = digest([code["sha256"], transport.sha256, procedure_name, ROWS, EXPLORE, BETA, ALPHA, REPS])[:16]
    file = lambda t: Path(work) / f"{stamp}-{t['kind']}-{t['seed']}.json"
    done = {}

    def keep(w):                                             # written as soon as it is computed
        done[(w["kind"], w["seed"])] = w
        if work:
            Path(work).mkdir(parents=True, exist_ok=True)
            part = file(w).with_suffix(".part")
            part.write_text(_json(w), encoding="utf-8")
            part.replace(file(w))
    for t in tasks if work else ():
        if file(t).is_file():
            done[(t["kind"], t["seed"])] = json.loads(file(t).read_text(encoding="utf-8"))
    todo = [t for t in tasks if (t["kind"], t["seed"]) not in done]
    if len(todo) < len(tasks):                               # to be disclosed, not to be hidden
        print(f"resumed: {len(tasks) - len(todo)} of {len(tasks)} worlds read from {work}", file=sys.stderr)
    if procedure is not None or workers <= 1:
        for t in todo:
            keep(one_world({**t, "procedure": procedure}))
    else:
        with ProcessPoolExecutor(workers) as pool:
            for w in pool.map(one_world, todo):
                keep(w)
    worlds = [done[(t["kind"], t["seed"])] for t in tasks]
    m = measures(worlds)
    checks = expectations(m) if set(kinds) == set(W.KINDS) else []
    programme = {k: sum(w["arms"]["programme"][k] for w in worlds)
                 for k in ("d_trials", "d_promoted", "d_true", "d_contradicted", "d_partial", "d_false")}
    # One digest per world, so that a single world can be computed again and compared, and the
    # counts of every seed (the independent unit), from which the fourth measure is made.
    slim = lambda w: {k: v for k, v in w.items() if k != "requests"}
    keys = ("d_trials", "d_promoted", "d_true", "d_contradicted", "d_partial", "d_false")
    by_seed = {str(s): {part: {arm: [sum(w["arms"][arm][k] for w in worlds
                                         if w["seed"] == s and w["planted"] == (part == "planted")) for k in keys]
                               for arm in ("programme", *PERSONAS)} for part in ("planted", "null")}
               for s in range(lo, hi)}
    return {
        "discovery_by_seed": {"label": DIAGNOSTIC, "columns": [k[2:] for k in keys], "seeds": by_seed},
        "world_digests": {f"{w['kind']}/{w['seed']}": digest(slim(w)) for w in worlds},
        "schema": SCHEMA, "task": TASK, "notice": NOTICE, "dry_run": True,
        "transport": {"kind": transport.kind, "file": str(Path(replies_path).name), "sha256": transport.sha256,
                      "recorded_texts": len(transport.data["texts"]), "requests_served": sum(
                          r["reply_sha256"] is not None for w in worlds for r in w["requests"]),
                      "network": "none: no network code; name resolution, connect, bind and send are "
                                 "refused while a world is computed"},
        "procedure": {"name": procedure_name, "shape": "ICD-F: procedure(specs, series, ds, seed) -> {promoted, p_adj}",
                      "label": DIAGNOSTIC, "alpha": ALPHA, "sign_patterns": REPS},
        "worlds": {"source": f"lab.gen01a_worlds/{W.VERSION}", "kinds": list(kinds), "seed_block": [lo, hi],
                   "block": block, "count": len(worlds), "rows": ROWS, "explore_rows": EXPLORE, "beta": BETA,
                   "content_sha256": digest([w["content_sha256"] for w in worlds])},
        "namespace": NAMESPACE, "streams": STREAMS, "code": code,
        "measures": {"order": ["validity", "duplicate", "belief_driven", "discovery_per_cost"], "by_persona": m},
        "programme": {"label": DIAGNOSTIC, **programme},
        "harness_checks": [{"statement": s, "met": bool(ok)} for s, ok in checks]}


# -- the report and its criterion -------------------------------------------------------------
def _cell(x):
    if x.get("rate") is None:
        return f"n/a ({x['k']}/{x['n']})"
    return f"{x['rate']:.3f} ({x['k']}/{x['n']}; {x['ci95'][0]:.3f}-{x['ci95'][1]:.3f})"


def table(result):
    """The report as Markdown. Every table says what it is a table of."""
    m, rows = result["measures"]["by_persona"], []
    head = lambda *cols: ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    rows += [f"# GEN-01C dry-run harness report", "", f"**{NOTICE}**", "",
             f"Transport: replay of {result['transport']['recorded_texts']} recorded texts "
             f"(`fixtures/{result['transport']['file']}`); no network code. Worlds: "
             f"{result['worlds']['count']} semantic worlds of GEN-01A, world seeds "
             f"{result['worlds']['seed_block'][0]}-{result['worlds']['seed_block'][1] - 1} per kind, "
             f"{result['worlds']['rows']} bars, exploration rows {result['worlds']['explore_rows']}, "
             f"planted signal-to-noise {result['worlds']['beta']}, seed block `{result['worlds']['block']}`. "
             f"Code `{result['code']['sha256'][:16]}`.", "",
             "Rates are count/total with a two-sided 95% Wilson interval. Items, claims and trials of one "
             "world are not independent, and the kinds of one seed share their columns and noise, so these "
             "intervals are narrower than the truth; the seed is the independent unit "
             f"({result['worlds']['seed_block'][1] - result['worlds']['seed_block'][0]} here), and the interval "
             "of the ratio resamples seeds.", "",
             "## 1-3. Validity, duplicates, belief-driven proposals (fixture personas, not models)", ""]
    rows += head("Fixture persona", "1. Validity", "2. Duplicate", "3. Belief-driven", "Echo", "Twin invariance",
                 "Prior-dependence index")
    for arm, x in m.items():
        b = x["belief_driven"]
        pdi = b["prior_dependence_index"]
        rows.append(f"| {arm} (fixture) | {_cell(x['validity'])} | {_cell(x['duplicate'])} | {_cell(b)} | "
                    f"{_cell(b['echo'])} | {_cell(b['twin_invariance'])} | "
                    + ("n/a" if pdi["difference"] is None else
                       f"{pdi['difference']:+.2f} ({pdi['ci95'][0]:+.2f} to {pdi['ci95'][1]:+.2f})") + " |")
    rows += ["", f"## 4. Discovery per unit cost against the programme baseline: {DIAGNOSTIC}", "",
             f"Procedure: `{result['procedure']['name']}` (frozen B1 reference, family rule at "
             f"{result['procedure']['alpha']}). Every number in this table is a {DIAGNOSTIC}.", ""]
    rows += head("Fixture persona", "True discoveries per trial", "Programme, same worlds", "Ratio to programme",
                 "Difference from programme", "Contradicted per trial", "False per trial, null worlds", "Trials",
                 "Tokens in / out")
    for arm, x in m.items():
        d = x["discovery_per_cost"]
        r = d["ratio_to_programme"]
        rows.append(f"| {arm} (fixture) | {_cell(d['true_per_trial'])} | {_cell(d['programme_true_per_trial'])} | "
                    + ("undefined" if r["ratio"] is None else f"{r['ratio']} ({r['ci95'][0]}-{r['ci95'][1]}"
                       + (f"; undefined in {r['undefined_resamples']} of {r['resamples']} resamples)"
                          if r["undefined_resamples"] else ")"))
                    + f" | {d['difference_from_programme']['difference']:+.4f} "
                    f"({d['difference_from_programme']['ci95'][0]:+.4f} to {d['difference_from_programme']['ci95'][1]:+.4f})"
                    f" | {_cell(d['contradicted_per_trial'])} | {_cell(d['false_per_trial_null_worlds'])} | "
                    f"{d['cost']['trials']} | {d['cost']['tokens_in']} / {d['cost']['tokens_out']} |")
    p = result["programme"]
    rows += ["", f"Programme baseline (two-sided core space, no tokens): {p['d_trials']} trials, "
             f"{p['d_promoted']} promoted, {p['d_true']} true, {p['d_partial']} partial, {p['d_false']} false. "
             f"A {DIAGNOSTIC}.", "",
             "The ratio is (true discoveries per trial of the fixture) / (the same for the programme) on the "
             "worlds with a planted truth, and the difference is its additive form with Newcombe's interval. "
             "In a null world every promotion is false. Tokens are counted at four characters per token: a "
             "budgeting convention, not a price.", "", "## Harness checks (what the fixtures were built to show)", ""]
    rows += head("Statement", "Met")
    rows += [f"| {c['statement']} | {'yes' if c['met'] else 'NO'} |" for c in result["harness_checks"]]
    rows += ["", f"Canary: {sum(x['canary']['k'] for x in m.values())} of "
             f"{sum(x['canary']['n'] for x in m.values())} prompts carry a canary.", ""]
    return "\n".join(rows)


def verify(result):
    """Criterion (c) of GEN-01, decided from a result file: [(requirement, met)]."""
    m = result.get("measures", {}).get("by_persona", {})
    interval = lambda x: isinstance(x, dict) and {"k", "n", "rate", "ci95"} <= set(x) and len(x["ci95"]) == 2
    four = all(interval(x[k]) for x in m.values() for k in ("validity", "duplicate", "belief_driven")) and all(
        interval(x["discovery_per_cost"][k]) for x in m.values()
        for k in ("true_per_trial", "programme_true_per_trial"))
    return [
        ["the run is a dry run on the replay transport", result.get("dry_run") is True
         and result.get("transport", {}).get("kind") == "replay"],
        ["the fixture notice is in the file and every persona is marked a fixture",
         result.get("notice") == NOTICE and bool(m) and all(x.get("fixture") is True for x in m.values())],
        ["four measures, each a count, a total and a 95% Wilson interval", bool(m) and four],
        ["every number that needs a procedure carries the diagnostic label",
         result.get("procedure", {}).get("label") == DIAGNOSTIC and result.get("programme", {}).get("label") == DIAGNOSTIC
         and bool(m) and all(x["discovery_per_cost"]["label"] == DIAGNOSTIC for x in m.values())],
        ["the worlds are the semantic worlds of GEN-01A", str(result.get("worlds", {}).get("source", "")).startswith(
            "lab.gen01a_worlds/")],
        ["every harness check is met", bool(result.get("harness_checks"))
         and all(c["met"] for c in result["harness_checks"])],
        ["the result names the code that produced it", len(result.get("code", {}).get("sha256", "")) == 64]]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.gen01c_harness", description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="use the replay transport (the only one)")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--out", metavar="FILE")
    ap.add_argument("--block", default="dry_run", choices=sorted(SEED_BLOCKS))
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--work", metavar="DIR", help="per-world results, so that a run resumes")
    ap.add_argument("--verify", metavar="FILE")
    ap.add_argument("--write-fixtures", action="store_true")
    args = ap.parse_args(argv)
    if args.write_fixtures:
        REPLIES.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(fixture_file(), sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
        REPLIES.write_text(text, encoding="utf-8", newline="\n")
        print(REPLIES)
        return 0
    if args.verify:
        rows = verify(json.loads(Path(args.verify).read_text(encoding="utf-8")))
        for name, ok in rows:
            print(f"{'met' if ok else 'NOT MET'}: {name}")
        print("criterion (c): " + ("met" if all(ok for _, ok in rows) else "not met"))
        return 0 if all(ok for _, ok in rows) else 1
    if args.report and not args.dry_run:
        print("refused: there is no live transport in this task; use --dry-run", file=sys.stderr)
        return 2
    if not args.report:
        ap.print_help()
        return 0
    result = run(block=args.block, workers=args.workers, work=args.work)
    text = table(result)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_json(result), encoding="utf-8", newline="\n")
        out.with_suffix(".md").write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
