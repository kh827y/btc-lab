"""Verify July–August OKX batch with the already tested offline verifier."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from autonomy_okx_verify import okx

if __name__=="__main__":
    app=Path(__file__).resolve().parent
    work=Path("/work")
    totals,days=okx(Path("/market/autonomous_sources"),work,
                    app/"autonomy_okx_julaug_plan.json",
                    app/"autonomy_okx_julaug_receipts.json")
    with (work/"okx_batch_audit.json").open("x",encoding="utf-8") as f:
        json.dump(dict(totals=totals,days=days,research_eligible=False,
                       sign_verified=False,pit_verified=False),f,indent=2,allow_nan=False)
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",
          metrics=totals,research_eligible=False),allow_nan=False),flush=True)
