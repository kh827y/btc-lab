"""Fixed offline metadata-only OI audit; executed solely inside the container."""
import json
from pathlib import Path
import sys

sys.path.insert(0, "/app")
from audit_oi_raw import audit

# Positional schema: date, SHA256, rows, valid slots, naive timestamps,
# invalid timestamp, wrong date, off grid, wrong symbol, invalid values,
# duplicates, conflicting slots. Missing day: [date, null].
FIELDS=("rows","valid_slots","naive_timestamps","invalid_timestamp","wrong_date",
        "off_grid","wrong_symbol","invalid_values","duplicates","conflicting_slots")

def report(root=Path("/oi")):
    a=audit(root)
    days=[[d["date"],d["source_sha256"],*[d[k] for k in FIELDS]]
          if d["status"]=="inspected" else [d["date"],None] for d in a["days"]]
    return {"version":"docker-oi-grid-v1","status":"ok" if a["inspected_days"]==a["expected_days"] else "error",
            "days":days,**{k:a[k] for k in ("expected_days","inspected_days","expected_slots",
            "valid_slots","research_eligible","units_verified","pit_verified")}}

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(report(),separators=(",",":"),allow_nan=False),flush=True)
