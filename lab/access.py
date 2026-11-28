"""Evidence zones and dataset snapshots. Protected core.

Two different things live here and must not be confused (docs/lab/EVIDENCE_PROTECTION.md):

* Genuine protection is physical: `materialize(..., view="explore")` writes a snapshot that
  does not contain protected rows at all. An exploration worker whose environment mounts only
  that directory cannot read protected outcomes, whatever code or prompt it runs.
* `Broker` is an in-process safeguard against accidents. Code running in the same process as
  protected files could bypass it, so it is never the only barrier.

Nothing here can make a model forget market history it already knows.
"""
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .canonical import canonical, digest, sha256_hex
from .spec import ID, NAME

LEGACY_EXPOSURE = Path(__file__).with_name("legacy_exposure.json")
VIEWS = ("explore", "evaluate")
ROLES = {"explore": ("explore",), "evaluate": ("explore", "evaluate")}
PIT = ("verified", "assumed", "unknown", "synthetic")


class AccessError(PermissionError):
    pass


@dataclass(frozen=True)
class Dataset:
    """Regular bar data: strictly increasing integer times and float columns (NaN = missing).

    meta["columns"][name] = {"availability_lag": bars until the value is knowable,
                             "pit": one of PIT, "role": "price" | "feature"}
    """
    id: str
    t: np.ndarray
    columns: dict
    meta: dict

    def __post_init__(self):
        if not ID.match(self.id):
            raise ValueError("invalid dataset id")
        t = np.asarray(self.t)
        if t.dtype != np.int64 or t.ndim != 1 or (len(t) > 1 and not (np.diff(t) > 0).all()):
            raise ValueError("t must be a strictly increasing int64 vector")
        info = self.meta.get("columns", {})
        for name, col in self.columns.items():
            if not NAME.match(name) or col.dtype != np.float64 or col.shape != t.shape:
                raise ValueError(f"column {name}: float64 vector aligned with t required")
            c = info.get(name, {})
            lag = c.get("availability_lag")
            if isinstance(lag, bool) or not isinstance(lag, int) or lag < 0 or c.get("pit") not in PIT:
                raise ValueError(f"column {name}: availability_lag >= 0 and pit status required")

    @property
    def content_sha256(self):
        parts = [canonical({"id": self.id, "meta": self.meta}), self.t.astype("<i8").tobytes()]
        for name in sorted(self.columns):
            col = self.columns[name]
            # One NaN bit pattern, so the hash does not depend on how a gap was produced.
            parts += [name.encode(), np.where(np.isnan(col), np.nan, col).astype("<f8").tobytes()]
        return sha256_hex(b"\0".join(parts))


def legacy_exposure():
    """What was examined before the ledger existed (recovered from the registry, not invented)."""
    return json.loads(LEGACY_EXPOSURE.read_bytes())


def zone_manifest(dataset_id, explore_end, reserve_end=None, generation=1, note=""):
    """Boundaries in the dataset's time unit. Rows with t < explore_end are exploration data;
    [explore_end, reserve_end) is the restricted reserve; later rows are prospective."""
    if reserve_end is not None and reserve_end <= explore_end:
        raise ValueError("reserve_end must follow explore_end")
    body = {"zones": "btc-lab/zones/1", "dataset": dataset_id, "explore_end": int(explore_end),
            "reserve_end": None if reserve_end is None else int(reserve_end),
            "generation": int(generation), "note": note}
    return {**body, "id": digest(body)}


def save(ds, folder, view, zones=None):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    np.savez(folder / "data.npz", t=ds.t, **{"c_" + k: v for k, v in ds.columns.items()})
    manifest = {"snapshot": "btc-lab/snapshot/1", "dataset": ds.id, "view": view,
                "content_sha256": ds.content_sha256, "n_rows": int(len(ds.t)),
                "t_min": int(ds.t[0]) if len(ds.t) else None,
                "t_max": int(ds.t[-1]) if len(ds.t) else None, "meta": ds.meta, "zones": zones}
    (folder / "manifest.json").write_bytes(canonical(manifest))
    return manifest


def load(folder):
    folder = Path(folder)
    manifest = json.loads((folder / "manifest.json").read_bytes())
    with np.load(folder / "data.npz", allow_pickle=False) as z:
        ds = Dataset(manifest["dataset"], z["t"].astype(np.int64),
                     {k[2:]: z[k].astype(np.float64) for k in z.files if k.startswith("c_")},
                     manifest["meta"])
    if ds.content_sha256 != manifest["content_sha256"]:
        raise AccessError(f"snapshot {manifest['dataset']} does not match its manifest hash")
    return ds, manifest


def materialize(ds, zones, view, root):
    """Trusted step: write the rows a role may hold. Run it outside any exploration worker."""
    if view not in VIEWS or zones["dataset"] != ds.id:
        raise ValueError("unknown view or zone manifest for another dataset")
    end = zones["explore_end"] if view == "explore" else zones["reserve_end"]
    keep = np.ones(len(ds.t), bool) if end is None else ds.t < end
    part = Dataset(ds.id, ds.t[keep], {k: v[keep] for k, v in ds.columns.items()}, ds.meta)
    return save(part, Path(root) / ds.id, view, zones)


class Broker:
    """The only data path of the engine. A role sees the views listed in ROLES."""

    def __init__(self, root, role):
        if role not in ROLES:
            raise ValueError("unknown role")
        self.root, self.role, self._cache = Path(root), role, {}

    def dataset(self, dataset_id):
        if not isinstance(dataset_id, str) or not ID.match(dataset_id):
            raise AccessError("invalid dataset id")
        if dataset_id not in self._cache:
            folder = self.root / dataset_id
            if not (folder / "manifest.json").is_file():
                raise AccessError(f"dataset {dataset_id} is not in this snapshot")
            ds, manifest = load(folder)
            if manifest["view"] not in ROLES[self.role]:
                raise AccessError(f"role {self.role} may not read a {manifest['view']} view")
            self._cache[dataset_id] = (ds, manifest)
        return self._cache[dataset_id]
