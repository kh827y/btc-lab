"""Source permission registry. Fail closed: a use that is not recorded is not permitted.

The registry is an owner decision recorded as data (plan section 10, O-8). The snapshot
builder and the measurement report consult it before they read a single record of a source;
there is no argument that skips the check.
"""
import json
from pathlib import Path

from . import SOURCES
from ..access import AccessError
from ..canonical import canonical, digest
from .store import KEY

USES = ("measure", "explore", "evaluate", "model_context")
# What the licence flag alone rules out, whatever `uses` says.
LICENCES = {"public": USES, "internal_only": USES, "unverified": ("measure",), "hold": ()}
ENTRY_KEYS = {"id", "title", "licence", "licence_note", "uses", "synthetic"}


class Registry:
    def __init__(self, entries):
        self._entries = {}
        if not isinstance(entries, list):
            raise ValueError("registry sources must be a list")
        for e in entries:
            if not isinstance(e, dict) or set(e) != ENTRY_KEYS:
                raise ValueError(f"source entry must have exactly the keys {sorted(ENTRY_KEYS)}")
            if not isinstance(e["id"], str) or not KEY.match(e["id"]) or e["id"] in self._entries:
                raise ValueError("source id is invalid or repeated")
            for k in ("title", "licence_note"):
                if not isinstance(e[k], str) or not e[k].strip():
                    raise ValueError(f"source {e['id']}: {k} must be stated")
            if e["licence"] not in LICENCES or not isinstance(e["synthetic"], bool):
                raise ValueError(f"source {e['id']}: unknown licence flag or synthetic flag")
            uses = e["uses"]
            if not isinstance(uses, list) or uses != sorted(set(uses)) or not set(uses) <= set(USES):
                raise ValueError(f"source {e['id']}: uses must be a sorted list from {USES}")
            if not set(uses) <= set(LICENCES[e["licence"]]):
                raise ValueError(f"source {e['id']}: licence {e['licence']} does not allow {uses}")
            self._entries[e["id"]] = json.loads(canonical(e))

    @classmethod
    def load(cls, path):
        body = json.loads(Path(path).read_bytes())
        if not isinstance(body, dict) or set(body) != {"registry", "sources"} or body["registry"] != SOURCES:
            raise ValueError("unknown source registry format")
        return cls(body["sources"])

    def body(self):
        return {"registry": SOURCES, "sources": [self._entries[k] for k in sorted(self._entries)]}

    @property
    def id(self):
        return digest(self.body())

    def require(self, source, use):
        """The registry entry of `source` if `use` is permitted; AccessError otherwise."""
        entry = self._entries.get(source) if isinstance(source, str) else None
        if use not in USES or entry is None or use not in entry["uses"]:
            raise AccessError(f"source {source!r} is not permitted for {use!r}")
        return entry
