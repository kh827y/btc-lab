"""Current isolated task: verify acquired public source archives."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from autonomy_oi_november import run
if __name__ == "__main__":
    print("BTC_LAB_REPORT "+json.dumps(run(),allow_nan=False),flush=True)
