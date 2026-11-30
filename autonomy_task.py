"""Initial isolated work entry point: verify available market mount categories and scratch write."""
import json
from pathlib import Path

def run():
    market=Path("/market")
    work=Path("/work")
    # No source content or path listing exported.
    flags={"market_present":market.is_dir(),"prior_readable":Path("/prior").is_dir(),
           "scratch_writable":False}
    p=work/"probe.txt"
    with p.open("x",encoding="ascii") as out:
        out.write("isolated workspace probe\n")
    flags["scratch_writable"]=p.read_text(encoding="ascii")=="isolated workspace probe\n"
    return {"version":"lab-work-v1","status":"ok" if all(flags.values()) else "error",
            "metrics":flags,"research_eligible":False}

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(run(),allow_nan=False),flush=True)
