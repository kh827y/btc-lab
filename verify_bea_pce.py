"""Check actual acquired PCE values against independently inspected release text/tables."""
import argparse
from decimal import Decimal
import json
from pathlib import Path

EXPECTED={
    "2021-02-26":("2021-01","0.3","0.3","2021-02-26T08:30:00-05:00"),
    "2020-03-27":("2020-02","0.1","0.2","2020-03-27T08:30:00-04:00"),
    "2023-02-24":("2023-01","0.6","0.6","2023-02-24T08:30:00-05:00"),
    "2024-11-27":("2024-10","0.2","0.3","2024-11-27T10:00:00-05:00"),
    "2018-01-29":("2017-12","0.1","0.2","2018-01-29T08:30:00-05:00"),
    "2018-10-29":("2018-09","0.1","0.2","2018-10-29T08:30:00-04:00"),
    "2018-11-29":("2018-10","0.2","0.1","2018-11-29T08:30:00-05:00"),
    "2018-12-21":("2018-11","0.1","0.1","2018-12-21T10:00:00-05:00"),
}
def verify(root):
    for day,(period,headline,core,stamp) in EXPECTED.items():
        partition="acquisition_post2023" if day>="2024-01-01" else "bea_bulk_v1"
        products=list((root/partition/"bea_content_bulk"/"pce"/day).glob("*/release-*.json"))
        if len(products)!=1:
            raise ValueError("Expected one fresh audit product: "+day)
        obj=json.loads(products[0].read_bytes())
        row=obj["rows"][period]
        if (Decimal(row["pce_price_mom_percent"]["value"])!=Decimal(headline) or
            Decimal(row["core_pce_price_mom_percent"]["value"])!=Decimal(core) or
            obj["source_stated_release_time"]!=stamp):
            raise ValueError("Source cross-check failed: "+day)
        print(day,period,headline,core,stamp,flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    verify(p.parse_args().root)
