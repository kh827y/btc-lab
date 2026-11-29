"""Fixed BEA dated-release pilot: selected macro measurements, not BTC outcomes."""
import argparse
from datetime import date,datetime,timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re

from acquisition_dates import last_completed_utc_date,DEVELOPMENT_END
from collect_board_h41 import Tables,norm
from collect_treasury import fetch
from spot_hourly_archive import write_once,json_bytes

ROOT=Path(__file__).resolve().parent/"data"
BASE="https://www.bea.gov/news/"
# Source slug, release date, reference period(s), stage, reference month name(s).
PILOT={
 "gdp-2013q3-advance":("2013/gross-domestic-product-3rd-quarter-2013-advance-estimate","2013-11-07",["2013-Q3"],"advance"),
 "gdp-2018q3-advance":("2018/gross-domestic-product-3rd-quarter-2018-advance-estimate","2018-10-26",["2018-Q3"],"advance"),
 "gdp-2025q3-initial":("2025/gross-domestic-product-3rd-quarter-2025-initial-estimate-and-corporate-profits","2025-12-23",["2025-Q3"],"initial"),
 "gdp-2025q3-updated":("2026/gross-domestic-product-3rd-quarter-2025-updated-estimate-gdp-industry-and-corporate","2026-01-22",["2025-Q3"],"updated"),
 "gdp-2026q3-second":("2026/gdp-second-estimate-and-corporate-profits-3rd-quarter-2026","2026-11-25",["2026-Q3"],"second"),
 "pce-2013m11":("2013/personal-income-and-outlays-november-2013","2013-12-23",["2013-11"],None),
 "pce-2025m10m11":("2026/personal-income-and-outlays-october-and-november-2025","2026-01-22",["2025-10","2025-11"],None),
 "pce-2026m10":("2026/personal-income-and-outlays-october-2026","2026-11-25",["2026-10"],None),
}
MONTHS="January February March April May June July August September October November December".split()
ORDINALS=["first","second","third","fourth"]
NUM=r"(\d+(?:\.\d+)?)"

class ReleaseHTML(Tables):
    def __init__(self):
        super().__init__()
        self.h1=None
        self.headings=[]
    def handle_starttag(self,tag,attrs):
        super().handle_starttag(tag,attrs)
        if tag=="h1":
            self.h1=[]
    def handle_data(self,data):
        super().handle_data(data)
        if self.h1 is not None:
            self.h1.append(data)
    def handle_endtag(self,tag):
        if tag=="h1" and self.h1 is not None:
            self.headings.append(norm(" ".join(self.h1)))
            self.h1=None
        super().handle_endtag(tag)

def signed(direction,number,qualifier=None):
    value=Decimal(number)
    if not value.is_finite() or not 0<=value<100:
        raise ValueError("Unexpected percent magnitude")
    if direction.lower()=="decreased":
        value=-value
    if qualifier:
        if value==0:
            raise ValueError("Invalid less-than bound")
        return {"value":None,"interval_open":[str(min(value,Decimal(0))),str(max(value,Decimal(0)))],"precision":"source reports less than"}
    return {"value":str(value)}

def monthly_summary(body,period):
    """Strict five-month summary with explicit monthly and annual boundaries.

    The source sometimes uses colspan or preformatted text rather than a
    rectangular table. Require the whole header and both exact price rows.
    The last column normally names the reference month; special shutdown
    releases may publish a blank final column and are handled separately.
    """
    year,month=map(int,period.split("-"))
    months=[]
    for offset in range(4,-1,-1):
        y,m=divmod(year*12+month-1-offset,12)
        name=MONTHS[m]
        months.append((y,r"(?:"+name+"|"+("Sept?" if name=="September" else name[:3])+r")\.?"))
    header=r"\s+".join(x[1] for x in months)
    year_header=r"\s+".join(str(y) for y in dict.fromkeys(x[0] for x in months))
    number=r"-?\d+(?:\.\d+)?"
    five=r"("+r"\s+".join([number]*5)+r")"
    pattern=(r"\b"+year_header+r"\s+"+header+
             r"\s+\(?Percent change from preceding month\)?\s+"
             r"Personal income:?.{0,1800}?Price indexes:\s+PCE\s+"+five+
             r"\s+PCE,\s*excluding food and energy\s+"+five+
             r"\s+(?:Price indexes:\s+)?Percent change from month one year ago\b")
    matches=list(re.finditer(pattern,body,re.I))
    if len(matches)>1:
        raise ValueError("Ambiguous five-month PCE summary")
    if not matches:
        return None
    values=[Decimal(matches[0][i].split()[-1]) for i in (1,2)]
    if any(abs(x)>=100 for x in values):
        raise ValueError("Invalid monthly PCE magnitude")
    return dict(zip(("pce_price_mom_percent","core_pce_price_mom_percent"),
                    ({"value":str(x),"precision":"published rounded monthly table"} for x in values)))

def adjacent_price_prose(body,period):
    # Use only a pair adjacent to an explicitly named month, or a pair
    # following the named real-income/spending sentence. No YoY inference.
    name=MONTHS[int(period[5:])-1]
    rate=r"(increased|decreased)\s+(less than\s+)?"+NUM+r"\s*percent"
    pair=(r"The PCE price index\s+"+rate+r"\s+in\s+"+name+
          r"(?:\s*\(table \d+\))?\s*\.\s*Excluding food and energy,\s*the PCE price index\s+(?:also\s+)?"+rate+
          r"(?=\s*(?:\.|\(table \d+\)))")
    adjacent=(r"\bReal DPI\s+"+rate+r"\s+in\s+"+name+r",?\s+and\s+real PCE\s+"+rate+
              r"(?:;\s*[^.]{0,180}?)?(?:\s*\(tables? [\d and,]+\))?\s*\.\s*"
              r"The PCE price index\s+"+rate+r"(?:\s*\(table \d+\))?\s*\.\s*Excluding food and energy,\s*the PCE price index\s+(?:also\s+)?"+rate+
              r"(?=\s*(?:\.|\(table \d+\)))")
    pairs=[]
    for pattern,indices in ((pair,(1,2,3,4,5,6)),(adjacent,(7,8,9,10,11,12))):
        for m in re.finditer(pattern,body,re.I):
            a,b,c,d,e,f=(m[i] for i in indices)
            pairs.append({"pce_price_mom_percent":signed(a,c,b),
                          "core_pce_price_mom_percent":signed(d,f,e)})
    # Unchanged is an explicit source statement, not an imputed zero.
    previous=MONTHS[(int(period[5:])-2)%12]
    unchanged=(r"\bReal DPI\s+"+rate+r"\s+in\s+"+name+r",?\s+and\s+real PCE\s+"+rate+
               r"(?:\s*\(tables? [\d and,]+\))?\s*\.\s*The PCE price index was unchanged from "+
               previous+r"\s*\.\s*The PCE price index excluding food and energy was also unchanged"
               r"(?:\s*\(table \d+\))?\s*\.")
    for m in re.finditer(unchanged,body,re.I):
        pairs.append({"pce_price_mom_percent":{"value":"0.0","precision":"source reports unchanged"},
                      "core_pce_price_mom_percent":{"value":"0.0","precision":"source reports unchanged"}})
    if not pairs:
        return None
    if any(x!=pairs[0] for x in pairs):
        raise ValueError("Conflicting monthly PCE prose")
    return pairs[0]

def parse(raw,release_date,periods,stage):
    p=ReleaseHTML()
    p.feed(raw.decode("utf-8-sig"))
    p.close()
    text=norm(" ".join(p.page))
    d=date.fromisoformat(release_date)
    stamp=re.search(r"EMBARGOED (?:UNTIL RELEASE AT|FOR RELEASE:)\s+(\d{1,2}:\d{2})\s*([AP])\.?M\.?\s*,?\s+(EST|EDT),\s*[A-Za-z]+,?\s+([A-Za-z]+ \d{1,2}, \d{4})",text,re.I)
    if not stamp or datetime.strptime(stamp[4],"%B %d, %Y").date()!=d:
        raise ValueError("Embargo date mismatch")
    hour=datetime.strptime(stamp[1]+" "+stamp[2].upper()+"M","%I:%M %p").strftime("%H:%M")
    # Source-stated offset, not assumed from release date.
    time=release_date+"T"+hour+":00"+("-05:00" if stamp[3].upper()=="EST" else "-04:00")
    title_matches=[h for h in p.headings if re.match(r"(?:Gross Domestic Product|GDP \(|Personal Income and Outlays|Personal Income, February 2019; Personal Outlays, January 2019)",h,re.I)]
    if len(title_matches)!=1:
        raise ValueError("Missing or ambiguous release title")
    title=title_matches[0]
    pos=text.lower().find(title.lower())
    if pos<0:
        # Some title ordinals use superscript.
        pos=text.lower().find(title.lower().split(",")[0])
    body=text[max(pos,0):]
    rows={}
    if stage:
        year,q=periods[0].split("-Q")
        if not re.search(r"\b"+re.escape(stage)+r"\s+estimate\b",title,re.I) or year not in title:
            raise ValueError("GDP estimate stage/year mismatch")
        if not re.search(r"\b(?:"+q+r"\s*(?:st|nd|rd|th)?|"+ORDINALS[int(q)-1]+r")\s+quarter\b",title,re.I):
            raise ValueError("GDP title quarter mismatch")
        match=re.search(r"Real gross domestic product\s*(?:\(\s*GDP\s*\)|--.*?--|—.*?—)?\s*(increased|decreased)\s+at an annual rate of\s+"+NUM+r"\s*percent\s+in the\s+"+ORDINALS[int(q)-1]+r"\s+quarter",body[:3000],re.I)
        # New linked headline HTML can split tokens; modern releases also
        # publish an explicit estimate-stage table labeled in annual rates.
        if match:
            value=signed(match[1],match[2])
        else:
            value=None
            for table in p.tables:
                headers=[r for r in table if any(c.lower()==stage+" estimate" for c in r)]
                if len(headers)!=1:
                    continue
                header=headers[0]
                col=[c.lower() for c in header].index(stage+" estimate")
                values=[r[col] for r in table if len(r)==len(header) and r[0].lower()=="real gdp"]
                if len(values)!=1 or not re.fullmatch(r"-?\d+(?:\.\d+)?",values[0]):
                    continue
                if not re.search(r"Percent change\s*\(SAAR\)\s*from\s+"+str(int(year)-(int(q)==1))+r":?\s*Q"+str(4 if int(q)==1 else int(q)-1)+r"\s+to\s+"+year+r":?\s*Q"+q,text,re.I):
                    continue
                if value is not None or abs(Decimal(values[0]))>=100:
                    raise ValueError("Ambiguous GDP stage table")
                value={"value":str(Decimal(values[0]))}
            if value is None:
                raise ValueError("GDP annualized headline/table not found")
        rows[periods[0]]={"real_gdp_qoq_saar_percent":value}
    else:
        jan_special=(title=="Personal Income, February 2019; Personal Outlays, January 2019"
                     and periods==["2019-01"] and release_date=="2019-03-29")
        combined_special=(title=="Personal Income and Outlays, March 2019"
                          and periods==["2019-02","2019-03"] and release_date=="2019-04-29")
        if not title.lower().startswith("personal income and outlays") and not jan_special:
            raise ValueError("Wrong PCE title")
        names=[MONTHS[int(m[5:])-1] for m in periods]
        if not combined_special and any(m[:4] not in title or n.lower() not in title.lower() for m,n in zip(periods,names)):
            raise ValueError("PCE reference month mismatch")
        if jan_special:
            if "February estimates are limited to personal income" not in body or "outlays for February will be available" not in body:
                raise ValueError("Missing source explanation of delayed February outlays")
            val=adjacent_price_prose(body,"2019-01")
            if not val:
                raise ValueError("January 2019 outlays missing")
            rows["2019-01"]=val
        if combined_special:
            if "new estimates are available for February and March" not in body:
                raise ValueError("Missing source explanation of combined outlays")
            for period in periods:
                val=adjacent_price_prose(body,period)
                if not val:
                    raise ValueError("Combined 2019 monthly prose missing")
                rows[period]=val
        # Modern headline table; select exact labels and target month columns.
        for table in ([] if rows else p.tables):
            if not table or not {"pce price index","pce price index excluding food and energy"} <= {r[0].lower().replace(",","") for r in table if r}:
                continue
            if not re.search(r"percent change from preceding month",text,re.I):
                continue
            headers=[r for r in table if len(r)>=2 and all([c.lower() for c in r[1:]].count(n.lower())==1 for n in names)]
            if len(headers)!=1:
                continue
            header=headers[0]
            for month,name in zip(periods,names):
                col=[c.lower() for c in header].index(name.lower())
                selected={}
                for r in table:
                    if len(r)!=len(header):
                        continue
                    label=r[0].lower().replace(",","")
                    key={"pce price index":"pce_price_mom_percent","pce price index excluding food and energy":"core_pce_price_mom_percent"}.get(label)
                    if key:
                        if key in selected or not re.fullmatch(r"-?\d+(?:\.\d+)?",r[col]):
                            raise ValueError("Invalid PCE table value")
                        v=Decimal(r[col])
                        if abs(v)>=100:
                            raise ValueError("Invalid PCE magnitude")
                        selected[key]={"value":str(v)}
                if len(selected)!=2 or month in rows:
                    raise ValueError("Ambiguous PCE table")
                rows[month]=selected
        if not rows and len(periods)==1:
            # The 2016–2024-style price-index table has two sections.
            # Accept only rows inside the explicitly monthly section.
            name=names[0].lower()
            candidates=[]
            for table in p.tables:
                for i,header in enumerate(table):
                    labels=[c.lower().rstrip(".") for c in header]
                    cols=[j for j,c in enumerate(labels) if j>0 and c in (name,name[:3])]
                    if len(cols)!=1:
                        continue
                    col=cols[0]
                    monthly=False
                    prices=False
                    vals={}
                    for row in table[i+1:]:
                        label=" ".join(row).lower()
                        if "percent change from month one year ago" in label:
                            break
                        if "percent change from preceding month" in label:
                            monthly=True
                            continue
                        if not monthly or not row:
                            continue
                        if row[0].lower().rstrip(":")=="price indexes":
                            prices=True
                            continue
                        if not prices or len(row)!=len(header):
                            continue
                        key={"pce":"pce_price_mom_percent","pce, excluding food and energy":"core_pce_price_mom_percent"}.get(row[0].lower())
                        if key:
                            if key in vals or not re.fullmatch(r"-?\d+(?:\.\d+)?",row[col]):
                                raise ValueError("Invalid historical monthly PCE cell")
                            vals[key]={"value":str(Decimal(row[col]))}
                    if len(vals)==2:
                        candidates.append(vals)
            if len(candidates)>1:
                raise ValueError("Ambiguous historical monthly PCE tables")
            if candidates:
                rows[periods[0]]=candidates[0]
        if not rows and len(periods)==1:
            # Explicit monthly prose (new format), never the following YoY paragraph.
            name=names[0]
            rate=r"(increased|decreased)\s+(less than\s+)?"+NUM+r"\s*percent"
            modern=re.findall(r"From the preceding month,\s*the PCE price index(?:\s+for)?\s+"+name+r"\s+"+rate+r"\s*\.\s*Excluding food and energy,\s*the PCE price index\s+(?:also\s+)?"+rate,body,re.I)
            if len(modern)==1:
                m=modern[0]
                rows[periods[0]]={"pce_price_mom_percent":signed(m[0],m[2],m[1]),
                                  "core_pce_price_mom_percent":signed(m[3],m[5],m[4])}
            elif modern:
                raise ValueError("Ambiguous monthly prose")
        if not rows and len(periods)==1:
            # Archived 2017/2018 releases identify the reference month in the
            # immediately preceding real-income/spending sentence. Restrict
            # to that exact adjacent construction, not an undated price pair.
            rate=r"(increased|decreased)\s+(less than\s+)?"+NUM+r"\s*percent"
            pattern=(r"\bReal DPI "+rate+r"\s+in\s+"+names[0]+r"\s+and\s+Real PCE "+rate+
                     r"\s*\.\s*The PCE price index\s+"+rate+
                     r"\s*\.\s*Excluding food and energy,\s*the PCE price index\s+"+rate+r"\s*\.")
            matches=list(re.finditer(pattern,body[:3000],re.I))
            if len(matches)>1:
                raise ValueError("Ambiguous adjacent monthly PCE prose")
            if matches:
                m=matches[0]
                rows[periods[0]]={"pce_price_mom_percent":signed(m[7],m[9],m[8]),
                                  "core_pce_price_mom_percent":signed(m[10],m[12],m[11])}
        if not rows and len(periods)==1:
            vals=adjacent_price_prose(body,periods[0])
            if vals:
                rows[periods[0]]=vals
        if not rows and len(periods)==1:
            # Older prose: headline explicitly names reference month.
            # Core immediately follows the headline comparison and is either
            # explicitly dated to that month or has no different month attached.
            rate=r"(increased|decreased)\s+(less than\s+)?"+NUM+r"\s*percent"
            headline=r"(?:The price index for PCE|The PCE price index)(?!\s*,?\s*excluding)"
            matches=list(re.finditer(headline+r"\s+"+rate+r"\s+in\s+"+names[0]+r"\b",body,re.I))
            candidates=[]
            for m in matches:
                tail=body[m.end():m.end()+320]
                core=re.match(r"(?:[^.]|\.(?=\d))*?\.\s*(?:The )?PCE price index,?\s*excluding food and energy,?\s+"+rate+r"(?=\s*(?:,|\.|in\s+"+names[0]+r"\b))",tail,re.I)
                if core:
                    candidates.append({"pce_price_mom_percent":signed(m[1],m[3],m[2]),
                                       "core_pce_price_mom_percent":signed(core[1],core[3],core[2])})
            if candidates:
                if any(x!=candidates[0] for x in candidates):
                    raise ValueError("Conflicting historical PCE price pairs")
                rows[periods[0]]=candidates[0]
        if not rows and len(periods)==1:
            vals=monthly_summary(body,periods[0])
            if vals:
                rows[periods[0]]=vals
        if set(rows)!=set(periods):
            raise ValueError("PCE reference coverage mismatch")
        # Combined October/November release uses BEA's imputed October CPI inputs.
        if periods==["2025-10","2025-11"]:
            if "geometric mean" not in text.lower() or "imputed" not in text.lower():
                raise ValueError("Missing documented October imputation")
            rows["2025-10"]["source_imputation"]="BEA used imputed October CPI inputs"
    return {"title":title,"release_date":release_date,"source_stated_release_time":time,
            "stage":stage,"rows":rows,"availability":"Source-stated embargo; archive may contain later corrections.",
            "research_eligible":False}

def acquire(root,key,getter=fetch):
    slug,day,periods,stage=PILOT[key]
    if date.fromisoformat(day)>last_completed_utc_date():
        raise ValueError("Future release")
    url=BASE+slug
    partition="acquisition_post2023" if date.fromisoformat(day)>DEVELOPMENT_END else "bea_release_pilot_v1"
    folder=root/partition/"bea_content"/key
    receipt=folder/"source.json"
    if receipt.exists():
        source=json.loads(receipt.read_bytes())
        digest=source["sha256"]
        if source["url"]!=url or not re.fullmatch(r"[0-9a-f]{64}",digest):
            raise ValueError("Cache provenance mismatch")
        raw=(folder/(digest+".html")).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest or len(raw)!=source["bytes"]:
            raise ValueError("Cache digest mismatch")
    else:
        raw=getter(url)
        parse(raw,day,periods,stage)
        digest=hashlib.sha256(raw).hexdigest()
        source={"url":url,"sha256":digest,"bytes":len(raw),"retrieved_utc":datetime.now(timezone.utc).isoformat()}
        write_once(folder/(digest+".html"),raw)
        write_once(receipt,json_bytes(source))
    product=parse(raw,day,periods,stage)
    product["source"]=source
    write_once(folder/"release.json",json_bytes(product))
    return {"status":"read","source":source,"release_date":day,
            "source_stated_release_time":product["source_stated_release_time"],
            "stage":stage,"periods":periods,
            "fields":{k:list(v) for k,v in product["rows"].items()}}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--keys",nargs="+",choices=list(PILOT),default=list(PILOT))
    a=p.parse_args()
    if len(set(a.keys))!=len(a.keys):
        raise SystemExit("Duplicate pilot keys")
    report={"schema":"btc-lab/bea-release-pilot-v1","releases":{},"research_eligible":False}
    for key in a.keys:
        try:
            entry=acquire(a.root,key)
        except (OSError,ValueError,TypeError,KeyError,ArithmeticError) as exc:
            entry={"status":"unavailable","error":type(exc).__name__,"detail":str(exc)[:200]}
        report["releases"][key]=entry
        print(key,json.dumps(entry),flush=True)
    write_once(a.root/("bea-pilot-report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json"),json_bytes(report))
    return int(any(v["status"]!="read" for v in report["releases"].values()))
if __name__=="__main__":
    raise SystemExit(main())
