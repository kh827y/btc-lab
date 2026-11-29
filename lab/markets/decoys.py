"""Decoys: null panels built from any Dataset, with the real structure kept on one side.

surrogate_returns   keeps every feature column and replaces the price path.
    sign   Each return keeps its size and gets an independent random sign about the median
           return. The whole path of absolute returns survives (volatility clustering, jump
           dates, the alignment of features with volatility), and the direction of every bar is
           a fair coin given everything else. Returns are unpredictable exactly, so every rule
           is null, including rules computed from the surrogate price. Drift regimes, return
           autocorrelation, skewness and the leverage effect are destroyed.
    shift  Returns are rotated in time by a random offset between a quarter and three quarters
           of the sample. Their own dependence survives whole; their alignment with the features
           does not. Rules computed from the price itself are not made null by this method.
surrogate_features  keeps the price path and rotates all feature columns together by a random
    offset, which keeps each feature's dynamics and their cross-dependence and breaks their
    alignment with returns. Gaps and breaks move with the rotation.

A feature column that was computed from the price (drawdown, trailing return, valuation) keeps
its old values under surrogate_returns and is no longer a function of the new price. Decoys
therefore do not reproduce defects that live in that link (probe A) unless such columns are
rebuilt: pass `derived={column: function of the new close}`.

Decoys of real panels need the owner's approval (PLAN-01 section 10, O-7). This module has been
run on synthetic datasets only.
"""
import numpy as np

from ..access import Dataset
from . import rng


def _offset(g, n):
    return int(g.integers(n // 4, 3 * n // 4 + 1))


def _renamed(ds, cols, tag, record):
    meta = dict(ds.meta, decoy=list(ds.meta.get("decoy", [])) + [record])
    return Dataset(f"{ds.id[:48]}-{tag}", ds.t, cols, meta)


def surrogate_returns(ds, seed, method="sign", price="close", derived=None):
    close = ds.columns[price]
    if not (np.isfinite(close).all() and (close > 0).all()):
        raise ValueError("surrogate returns need a complete positive price column")
    g, r = rng("decoy.returns", seed), np.diff(np.log(close))
    if method == "sign":
        centre = float(np.median(r))
        new = centre + np.where(g.random(len(r)) < 0.5, -1.0, 1.0) * (r - centre)
    elif method == "shift":
        new = np.roll(r, _offset(g, len(r)))
    else:
        raise ValueError(f"unknown method {method}")
    cols = dict(ds.columns)
    cols[price] = close[0] * np.exp(np.concatenate([[0.0], np.cumsum(new)]))
    for name, fn in (derived or {}).items():
        cols[name] = np.asarray(fn(cols[price]), dtype=np.float64)
    return _renamed(ds, cols, f"dr{method[:2]}", {"kind": "returns", "method": method,
                                                  "seed": int(seed), "rebuilt": sorted(derived or {})})


def surrogate_features(ds, seed, method="shift", columns=None):
    if method != "shift":
        raise ValueError(f"unknown method {method}")
    names = columns or [k for k, c in ds.meta["columns"].items() if c["role"] == "feature"]
    k = _offset(rng("decoy.features", seed), len(ds.t))
    cols = {name: (np.roll(v, k) if name in names else v) for name, v in ds.columns.items()}
    return _renamed(ds, cols, "dfsh", {"kind": "features", "method": method, "seed": int(seed),
                                       "columns": sorted(names)})


def apply(ds, truth, seed, kind, method=None):
    """A decoy of a synthetic world and the truth that goes with it: nothing is planted any more."""
    if kind == "returns":
        new = surrogate_returns(ds, seed, method or "sign")
    else:
        new = surrogate_features(ds, seed, method or "shift")
    # A rotation keeps the price's own dependence: if the price predicted itself, it still does.
    keeps_price = not (kind == "returns" and (method or "sign") == "sign")
    entangled = [c for c in truth.get("entangled", ()) if c == "close" and keeps_price]
    hidden = dict(truth.get("hidden", {}))
    if "planted_mean" in hidden:
        hidden["planted_mean"] = np.zeros(len(new.t))
    return new, dict(truth, beta=0.0, effect=None, sources=[], sharpe=0.0, entangled=entangled,
                     null_columns=[c for c in new.columns if c not in entangled], hidden=hidden,
                     decoy=new.meta["decoy"])
