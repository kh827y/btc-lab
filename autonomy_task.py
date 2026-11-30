"""Current grouped spot data verification."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from autonomy_spot_process import run
if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(run(),allow_nan=False),flush=True)
