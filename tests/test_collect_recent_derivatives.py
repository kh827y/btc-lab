import io,json,tempfile,unittest,zipfile
from datetime import date
from pathlib import Path
from urllib.error import HTTPError
from binance_minute import ms,digest
from collect_recent_derivatives import identity,run,HOUR

D=date(2024,1,1)
def fixture(family):
    url,name=identity(family,D)
    b=io.BytesIO()
    if family=="metrics":
        data="create_time,symbol,sum_open_interest,sum_open_interest_value\n2024-01-01 00:00:00,BTCUSDT,10.00,1000.00\n"
    else:
        p=100 if family=="klines" else -0.001
        data=",".join(map(str,[ms(D),p,p,p,p,10,ms(D)+HOUR-1,1000,5,2,250,0]))+"\n"
    with zipfile.ZipFile(b,"w") as z:
        z.writestr(name[:-4]+".csv",data)
    return url,name,b.getvalue()

class RecentDerivativeTests(unittest.TestCase):
    def test_acquisition_and_cache(self):
        sources={}
        for family in ("klines","premiumIndexKlines","metrics"):
            url,name,raw=fixture(family)
            sources[url]=raw
            sources[url+".CHECKSUM"]=(digest(raw)+"  "+name+"\n").encode()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            r=run(root,D,[D],getter=lambda url,limit:sources[url])
            self.assertIsNone(r["error"])
            self.assertEqual(r["joint_futures_premium_hours"],1)
            self.assertEqual(r["entries"][2]["exact_five_minute_slots"],1)
            data=json.loads(next(root.rglob("*.oi.json")).read_bytes())
            self.assertEqual(data["rows"][0]["sum_open_interest"],"10.00")
            self.assertEqual(data["rows"][0]["source_create_time"],"2024-01-01 00:00:00")
            again=run(root,D,[D],getter=lambda *_:self.fail("network"))
            self.assertTrue(all(e["reused"] for e in again["entries"]))
    def test_scope_and_stop(self):
        calls=[]
        def blocked(url,limit):
            calls.append(url)
            raise HTTPError(url,429,"Rate limit",None,None)
        with tempfile.TemporaryDirectory() as tmp:
            r=run(Path(tmp),D,[D],getter=blocked)
            self.assertEqual(r["error"]["http_status"],429)
            self.assertEqual(len(calls),1)
            with self.assertRaises(ValueError):
                run(Path(tmp),D,[date(2023,12,31)],getter=blocked)
            self.assertEqual(len(calls),1)


class RecentDerivativeBatchTests(unittest.TestCase):
    def test_plan_limits_and_month_boundaries(self):
        from batch_recent_derivatives import plan
        self.assertEqual(len(plan(D,date(2025,1,1))),12)
        self.assertEqual(len(plan(D,date(2024,2,1),True)[0][1]),31)
        self.assertEqual([len(ds) for _,ds in plan(date(2024,1,31),date(2024,2,2),True)],[1,1])
        for a,b,oi in ((D,date(2025,2,1),False),(D,date(2024,2,2),True),
                       (D,date(2024,1,2),False),(date(2023,12,1),D,False)):
            with self.assertRaises(ValueError):
                plan(a,b,oi)

    def test_batch_reuses_verified_cache_and_preserves_partial(self):
        from batch_recent_derivatives import run as batch
        from types import SimpleNamespace
        sources={}
        for fam in ("klines","premiumIndexKlines","metrics"):
            url,name,raw=fixture(fam)
            sources[url]=raw
            sources[url+".CHECKSUM"]=(digest(raw)+"  "+name+"\n").encode()
        calls=[]
        def get(url,limit):
            calls.append(url)
            return sources[url]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            kw={"wait":lambda _:None,"free":lambda _:SimpleNamespace(free=2**30)}
            first=batch(root,D,date(2024,1,2),True,getter=get,**kw)
            self.assertEqual(first["requests"],6)
            self.assertEqual(first["charged_bytes"],sum(len(sources[u]) for u in calls))
            self.assertEqual(first["months"][0]["status"],"partial_grid")
            self.assertEqual(first["months"][0]["metric_days_acquired"],1)
            second=batch(root,D,date(2024,1,2),True,getter=lambda *_:self.fail("network"),**kw)
            self.assertEqual(second["requests"],0)
            self.assertEqual(second["months"][0]["status"],"partial_grid")
            self.assertFalse(first["research_eligible"])

    def test_refusal_stops_and_keeps_remaining_months_explicit(self):
        from batch_recent_derivatives import run as batch
        from types import SimpleNamespace
        calls=[]
        def blocked(url,limit):
            calls.append(url)
            raise HTTPError(url,429,"Rate limit",None,None)
        with tempfile.TemporaryDirectory() as tmp:
            r=batch(Path(tmp),D,date(2024,3,1),getter=blocked,wait=lambda _:None,
                    free=lambda _:SimpleNamespace(free=2**30))
            self.assertEqual(len(calls),1)
            self.assertEqual(r["charged_bytes"],4096)
            self.assertEqual([m["status"] for m in r["months"]],["failed","not_attempted"])
            self.assertEqual(r["months"][0]["error"]["http_status"],429)

    def test_budget_guards_before_request(self):
        from batch_recent_derivatives import Budget,MAX_BYTES,MAX_REQUESTS
        from types import SimpleNamespace
        from unittest.mock import Mock
        g=Mock(return_value=b"x")
        b=Budget(Path("."),g,lambda _:None,lambda _:SimpleNamespace(free=0))
        with self.assertRaises(ValueError):
            b("test",1)
        g.assert_not_called()
        b.free=lambda _:SimpleNamespace(free=2**30)
        b.requests=MAX_REQUESTS
        with self.assertRaises(ValueError):
            b("test",1)
        b.requests=0
        b.charged_bytes=MAX_BYTES
        with self.assertRaises(ValueError):
            b("test",1)
        g.assert_not_called()
