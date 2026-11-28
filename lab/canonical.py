"""Canonical JSON and hashing shared by specs, snapshots and the ledger. Protected core."""
import hashlib
import json
import math


def canonical(obj):
    """Deterministic UTF-8 JSON: sorted keys, no whitespace, no NaN/Infinity."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def sha256_hex(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(obj):
    return sha256_hex(canonical(obj))


def plain(obj, sig=12):
    """JSON-safe copy: numpy values to Python, non-finite floats to None, floats to `sig` digits.

    Rounding keeps recorded statistics stable against last-bit noise; it does not make results
    bit-identical across BLAS builds (see docs/lab/CONTRACT_AND_LEDGER.md, replay).
    """
    if isinstance(obj, dict):
        return {str(k): plain(v, sig) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [plain(v, sig) for v in obj]
    if hasattr(obj, "tolist") and not isinstance(obj, (str, bytes)):
        return plain(obj.tolist(), sig)
    if isinstance(obj, bool) or obj is None or isinstance(obj, (int, str)):
        return obj
    if isinstance(obj, float):
        return float(f"{obj:.{sig}g}") if math.isfinite(obj) else None
    raise TypeError(f"not JSON-safe: {type(obj).__name__}")
