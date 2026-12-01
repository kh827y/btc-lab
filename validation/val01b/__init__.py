"""VAL-01B: blind adversarial review of the candidate inference and the G1 cross-check harness.

Synthetic data only. Nothing under `lab/` or `validation/val01/` is edited; both are imported.
VAL-01's modules use bare imports (`import harness`), so its directory is put on the path here and
the modules of this package carry names that do not collide with them.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VAL01 = ROOT / "validation" / "val01"
for _p in (str(VAL01), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

TASK = "VAL-01B"
NAMESPACE = 126
BASE_SHA = "95514f61bb82d6013dbfe18a4655c6a8d494901f"
