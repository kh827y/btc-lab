import unittest
from datetime import date,timedelta
from collect_recent_policy import parse_changes,reconcile

def table(year,rows):
    return f"<h4>{year}</h4><table><tr><th>Date</th><th>Increase</th><th>Decrease</th><th>Level (%)</th></tr>"+"".join("<tr>"+"".join(f"<td>{c}</td>" for c in r)+"</tr>" for r in rows)+"</table>"

def sample():
    dates=[date(2015,1,1)+timedelta(days=7*i) for i in range(24)]+[date(2023,7,27)]
    legacy={"events":[{"date":d.isoformat(),"lower_percent":"5.25","upper_percent":"5.50"} for d in dates],
            "rows":{"2023-12-31":{"lower_percent":"5.25","upper_percent":"5.50","effective_date":"2023-07-27"}}}
    raw=table(2024,[["September 19",0,50,"4.75-5.00"]])+table(2023,[["July 27",25,0,"5.25-5.50"]])+table(2015,[[d.strftime("%B %d"),25,0,"5.25-5.50"] for d in reversed(dates[:-1])])
    return raw.encode(),legacy

class RecentPolicyTests(unittest.TestCase):
    def test_effective_changes_and_cutoff(self):
        raw,legacy=sample()
        r=reconcile(raw,legacy,date(2024,9,20))
        self.assertFalse(r["research_eligible"])
        self.assertEqual(r["historical_events_reconciled"],25)
        self.assertEqual(r["rows"]["2024-09-18"]["lower_percent"],"5.25")
        self.assertEqual(r["rows"]["2024-09-19"]["lower_percent"],"4.75")
        self.assertEqual(r["rows"]["2024-09-20"]["effective_date"],"2024-09-19")
        r=reconcile(raw,legacy,date(2024,9,18))
        self.assertEqual(r["events"],[])
    def test_arithmetic_and_legacy_mismatch(self):
        raw,legacy=sample()
        with self.assertRaises(ValueError):
            reconcile(raw.replace(b">50</td>",b">25</td>"),legacy,date(2024,9,20))
        legacy["events"].pop()
        with self.assertRaises(ValueError):
            reconcile(raw,legacy,date(2024,9,20))
    def test_duplicate_and_bad_range(self):
        raw=table(2024,[["September 19",0,50,"4.75-5.00"]])
        with self.assertRaises(ValueError):
            parse_changes((raw+raw).encode(),date(2024,12,31))
        with self.assertRaises(ValueError):
            parse_changes(raw.replace("4.75-5.00","4.75-5.25").encode(),date(2024,12,31))
if __name__=="__main__":
    unittest.main()
