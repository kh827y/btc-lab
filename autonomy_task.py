"""Offline CFTC release-exception evidence. Dates, never position values."""
import json
import re
import sys
from datetime import date,datetime,timedelta
from html.parser import HTMLParser
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_oi_november import resource,sha

APP=Path(__file__).resolve().parent
CACHE=Path("/market/autonomous_sources")
WORK=Path("/work")
PRIOR=Path("/prior/autonomy-cftc-history-verify-001")
PREFIX="cftc-cot-"
NAMES=("special-announcements","2019-backlog","2025-backlog-revised","2025-backlog-original","2026-release-schedule","2026-semiweekly-announcement")
class Page(HTMLParser):
    def __init__(self,raw):
        super().__init__(convert_charrefs=True)
        self.parts=[]
        self.rows=[]
        self.row=None
        self.cell=None
        self.skip=0
        self.feed(raw.decode("utf-8"))
        self.close()
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style"):
            self.skip+=1
        if tag=="tr":
            self.row=[]
        elif tag in ("td","th") and self.row is not None:
            self.cell=[]
    def handle_endtag(self,tag):
        if tag in ("script","style") and self.skip:
            self.skip-=1
        if tag in ("td","th") and self.cell is not None and self.row is not None:
            self.row.append(" ".join(" ".join(self.cell).split()))
            self.cell=None
        elif tag=="tr" and self.row is not None:
            self.rows.append(self.row)
            self.row=None
    def handle_data(self,data):
        if not self.skip:
            self.parts.append(data)
            if self.cell is not None:
                self.cell.append(data)
    @property
    def text(self):
        return " ".join(" ".join(self.parts).split()).lower()

def require(page,*phrases):
    if not all(p.lower() in page.text for p in phrases):
        raise ValueError("source evidence text missing")

def triples(page):
    out={}
    for row in page.rows:
        if len(row)!=3:
            continue
        vals=[re.fullmatch(r"(\d{2}/\d{2}/\d{4})\s*\+{0,2}",v) for v in row]
        if not all(vals):
            continue
        a,b,c=[datetime.strptime(v.group(1),"%m/%d/%Y").date().isoformat() for v in vals]
        if a in out or not a<b<=c:
            raise ValueError("ambiguous schedule row")
        out[a]=(b,c)
    return out

def schedule_2026(page):
    require(page,"tentative schedule","3:30 p.m.")
    months=("January","February","March","April","May","June","July","August","September","October","November","December")
    out={}
    for row in page.rows:
        if not row or row[0] not in months:
            continue
        month=months.index(row[0])+1
        for cell in row[1:]:
            if not cell:
                continue
            m=re.fullmatch(r"(\d{1,2})\s*(\*)?",cell)
            if not m:
                raise ValueError("schedule cell")
            d=date(2026,month,int(m.group(1))).isoformat()
            if d in out:
                raise ValueError("schedule duplicate")
            out[d]=bool(m.group(2))
    if not 50<=len(out)<=54:
        raise ValueError("schedule count")
    return out

def issue(page,issued,original):
    # Require both explicit dates in the same issuance notice; no blanket
    # report-date calculation is presented as a publisher-stated fact.
    a=issued.lower()+":"
    start=page.text.find(a)
    if start<0:
        raise ValueError("issue notice absent")
    frag=page.text[start:start+1000]
    if "today, staff is issuing" not in frag or ("originally scheduled to be published on "+original.lower()) not in frag:
        raise ValueError("issue date evidence missing")

def self_test():
    p=Page(b"<table><tr><td>09/30/2025</td><td>10/03/2025</td><td>11/19/2025<sup>+</sup></td></tr></table>")
    assert triples(p)=={"2025-09-30":("2025-10-03","2025-11-19")}
    p=Page(b"<p>March 3, 2023: Today, staff is issuing the report originally scheduled to be published on February 10, 2023.</p>")
    issue(p,"March 3, 2023","February 10, 2023")

def get_dates(name,expected):
    obj=json.loads(read(PRIOR/(name+"_cftc_history.json"),4*1024*1024))
    if obj.get("research_eligible") is not False or obj.get("availability_time_verified") is not False:
        raise ValueError("prior flags")
    rows=obj["rows"]
    dates=[date.fromisoformat(r["report_date"]) for r in rows]
    if len(dates)!=expected or dates!=sorted(set(dates)):
        raise ValueError("prior dates")
    return set(dates)

def run():
    self_test()
    body=read(APP/"autonomy_cftc_release_plan.json",262144)
    plan=json.loads(body)
    pin=json.loads(read(APP/"autonomy_cftc_release_receipts.json",262144))
    if sha(body)!=pin["manifest_sha256"]:
        raise ValueError("manifest digest")
    entries={x["id"]:x for x in plan["items"]}
    pins={x["id"]:x for x in pin["items"]}
    expected={PREFIX+n for n in NAMES}
    if set(entries)!=expected or set(pins)!=expected or len(plan["items"])!=6 or len(pin["items"])!=6:
        raise ValueError("scope")
    pages={n:Page(resource(CACHE,entries[PREFIX+n],pins[PREFIX+n])) for n in NAMES}
    hist=pages["special-announcements"]
    require(hist,"cot historical special announcements")
    revised=triples(pages["2025-backlog-revised"])
    original=triples(pages["2025-backlog-original"])
    require(pages["2025-backlog-revised"],"9147-25","revised publication schedule")
    require(pages["2025-backlog-original"],"9138-25","catch-up")
    if len(revised)!=13 or len(original)!=17 or not revised.keys()<=original.keys() or any(revised[k][0]!=original[k][0] for k in revised):
        raise ValueError("2025 schedule scope")
    require(pages["2019-backlog"],"7864-19","december 24, 2018","february 1, 2019","expects to publish")
    require(pages["2026-semiweekly-announcement"],"9316-26","plan to increase","by the end of 2026")
    cal=schedule_2026(pages["2026-release-schedule"])
    dates={n:get_dates(n,e) for n,e in (("bitcoin",450),("micro_bitcoin",290))}
    exceptions=[]
    def record(d,release,status,source,**kw):
        obs=date.fromisoformat(d)
        exceptions.append(dict(report_date=d,release_date=release,status=status,source=source,
                               matching_contracts=[n for n,ds in dates.items() if obs in ds],**kw))
    for d,(orig,new) in sorted(revised.items()):
        record(d,new,"revised_announced_schedule","2025-backlog-revised",original_scheduled_date=orig,
               superseded_schedule_date=original[d][1],actual_release_verified=False)
    for d,(orig,new) in sorted(original.items()):
        if d not in revised:
            record(d,new,"superseded_schedule_only","2025-backlog-original",original_scheduled_date=orig,actual_release_verified=False)
    # Explicitly documented actual data date for the first planned 2019 release.
    record("2018-12-24","2019-02-01","announced_schedule","2019-backlog",actual_release_verified=False)
    # 2023 notices: first four name the data date directly. Last three only
    # identify the original scheduled Friday; match the unique weekly row.
    cases=[
        ("2023-01-31","2023-02-24","February 24, 2023","February 3, 2023",True),
        ("2023-02-07","2023-03-03","March 3, 2023","February 10, 2023",True),
        ("2023-02-14","2023-03-08","March 8, 2023","February 17, 2023",True),
        ("2023-02-21","2023-03-10","March 10, 2023","February 24, 2023",True),
        ("2023-02-28","2023-03-14","March 14, 2023","March 03, 2023",False),
        ("2023-03-07","2023-03-16","March 16, 2023","March 10, 2023",False),
        ("2023-03-14","2023-03-21","March 21, 2023","March 17, 2023",False)]
    for d,release,notice,original_date,direct in cases:
        issue(hist,notice,original_date)
        if direct:
            obs=date.fromisoformat(d)
            label=f"{obs.strftime('%B')} {obs.day}, {obs.year}".lower()
            start=hist.text.index(notice.lower()+":")
            if label not in hist.text[start:start+2000]:
                raise ValueError("direct report date missing")
        else:
            # Explicitly not an independently confirmed observation-date link.
            obs=date.fromisoformat(d)
            for ds in dates.values():
                if len([x for x in ds if x-timedelta(days=x.weekday())==obs-timedelta(days=obs.weekday())])!=1 or obs not in ds:
                    raise ValueError("ambiguous week mapping")
        record(d,release,"confirmed_issuance_direct_date" if direct else "confirmed_issuance_week_inferred",
               "special-announcements",actual_release_verified=direct,observation_date_link_verified=direct)
    require(hist,"december 28, 2020","we published data dated monday december 21, 2020")
    record("2020-12-21","2020-12-28","confirmed_issuance_direct_date","special-announcements",actual_release_verified=True)
    require(hist,"june 17, 2021","june 21, 2021","june 15th")
    record("2021-06-15","2021-06-21","announced_schedule","special-announcements",actual_release_verified=False)
    require(hist,"january 07, 2025","january 13, 2025")
    record("2025-01-07","2025-01-13","announced_schedule_week_inferred","special-announcements",actual_release_verified=False,observation_date_link_verified=False)
    # No time-of-day guarantee even for confirmed issuance. 2018-19 catch-up
    # window is conservatively flagged, not inferred as an actual schedule.
    window=[date(2018,12,24),date(2019,3,1)]
    blocked={n:sorted(d.isoformat() for d in ds if window[0]<=d<window[1]) for n,ds in dates.items()}
    metrics=dict(self_test_pass=True,resources_verified=6,prior_contract_rows=sum(map(len,dates.values())),
                 revised_schedule_rows=len(revised),original_schedule_rows=len(original),
                 changed_schedule_rows=sum(revised[k][1]!=original[k][1] for k in revised),
                 superseded_only_rows=len(original.keys()-revised.keys()),
                 tentative_2026_dates=len(cal),tentative_holiday_dates=sum(cal.values()),
                 confirmed_direct_dates=sum(x["status"]=="confirmed_issuance_direct_date" for x in exceptions),
                 confirmed_issuance_inferred_date_links=sum(x["status"]=="confirmed_issuance_week_inferred" for x in exceptions),
                 exception_rows=len(exceptions),matched_contract_rows=sum(len(x["matching_contracts"]) for x in exceptions),
                 shutdown_2019_flagged_rows=sum(map(len,blocked.values())),historical_availability_verified=False)
    with (WORK/"cftc_release_exceptions.json").open("x",encoding="utf-8") as out:
        json.dump(dict(exceptions=exceptions,tentative_2026_release_dates=cal,
                       semiweekly_plan_only=True,shutdown_2019_conservative_review_window=blocked,
                       source_hashes={n:pins[PREFIX+n]["sha256"] for n in NAMES},
                       metrics=metrics,research_eligible=False,availability_time_verified=False,
                       limitations=["No full release calendar; unlisted dates unknown.","No intraday availability or original value vintage proof.","Inferred week links are not independently confirmed.","2019 window is a conservative review flag, not a schedule."]),
                  out,indent=2,allow_nan=False)
    return metrics
if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
