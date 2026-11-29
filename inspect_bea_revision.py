"""Single-source revision verification, no outcome access."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from collect_bea_revision import URL,DAY,TITLE,acquire_revision

if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        result=acquire_revision(Path(tmp),{"url":URL,"release_date":DAY,"title":TITLE},date.fromisoformat(DAY))
        if not result["numeric_values_validated"]:
            raise ValueError(result.get("normalization_error","Unvalidated revision"))
        expected={"2025-07":("0.2","0.2"),"2025-08":("0.3","0.2"),"2025-09":("0.3","0.2")}
        for period,pair in expected.items():
            row=result["rows"][period]
            actual=tuple(row[k]["value"] for k in ("pce_price_mom_percent","core_pce_price_mom_percent"))
            if actual!=pair:
                raise ValueError("Unexpected revision values: "+period)
            print(period,actual,row,flush=True)
