"""Machine-readable research policy and the fingerprints that bind results to it. Protected core.

The prose policy is docs/lab/RESEARCH_POLICY_PROPOSED.md; this module enforces the parts that
code can enforce. Scientific parameters (reserve query budgets, error levels, promotion rule)
may change only by a reviewed policy revision made before the affected results exist.
Administrative limits (`admin_limits`) are resource caps the owner may change at any time.
"""
import functools
import json
from pathlib import Path

from .canonical import sha256_hex

HERE = Path(__file__).resolve().parent
POLICY_FILE = HERE / "policy_v7_proposed.json"
# Files whose content determines a trial's numbers. A change here changes every trial key,
# so results computed by different code are never mistaken for duplicates of each other.
COMPUTE_PATH = ("canonical.py", "features.py", "spec.py", "access.py", "evaluate.py", "engine.py", "inference.py")


def _file_hash(path):
    # CRLF-insensitive: a Windows checkout with autocrlf must produce the same fingerprint.
    return sha256_hex(Path(path).read_bytes().replace(b"\r\n", b"\n"))


@functools.lru_cache(maxsize=None)
def load(path=POLICY_FILE):
    policy = json.loads(Path(path).read_bytes())
    policy["sha256"] = _file_hash(path)
    return policy


def policy_id(policy):
    return f"{policy['policy']}@{policy['sha256'][:16]}"


@functools.lru_cache(maxsize=None)
def compute_fingerprint():
    return sha256_hex("".join(f"{name}:{_file_hash(HERE / name)}\n" for name in COMPUTE_PATH).encode())


def protected_fingerprint(policy=None):
    policy = policy or load()
    root = HERE.parent
    return sha256_hex("".join(f"{p}:{_file_hash(root / p)}\n"
                              for p in sorted(policy["protected_paths"])).encode())


def check(n, policy, role):
    """Policy violations for a structurally valid spec, as a list of messages."""
    errors = []
    level, zone = n["evidence_level"], n["data"]["zone"]
    if zone not in policy["levels"][level]["zones"]:
        errors.append(f"policy: evidence level {level} may not use zone {zone}")
    if zone != "explore" and role == "explore":
        errors.append("access: an exploration worker cannot run reserve or prospective specs")
    if level in ("confirmatory", "prospective"):
        pre = n["preregistration"]
        if pre is None:
            errors.append("policy: confirmatory and prospective specs require preregistration")
        elif pre["alpha"] > policy["confirmation"]["max_alpha_per_test"]:
            errors.append("policy: preregistered alpha exceeds the per-test maximum")
        errors.append("engine: lab-engine/1 executes exploratory and descriptive specs only; "
                      "frozen candidates reach protected data through Engine.reserve_check")
    return errors


def reserve_grade(origin, search_mode):
    """Independence class of a reserve result (docs/lab/EVIDENCE_PROTECTION.md, section 4)."""
    return "R1" if origin == "programmatic" and search_mode == "fixed" else "R0"
