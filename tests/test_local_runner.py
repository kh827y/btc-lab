import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import local_runner as r

class LocalRunnerTest(unittest.TestCase):
    def test_allowlist(self):
        job={"id":"probe-1","commit":"a"*40,"task":"market_state"}
        self.assertEqual(r.validate_job(job),job)
        for invalid in ({**job,"args":["cmd"]},{**job,"task":"powershell"},
                        {**job,"commit":"main"},{**job,"id":"../escape"}):
            with self.assertRaises(ValueError):
                r.validate_job(invalid)

    def test_cloud_exact_run(self):
        job={"id":"probe","commit":"a"*40,"task":"market_state"}
        run={"id":123,"head_sha":job["commit"],"head_branch":"main","event":"push",
             "path":".github/workflows/market_state_check.yml","status":"completed",
             "conclusion":"failure"}
        def fetch(url):
            self.assertIn(job["commit"],url)
            return json.dumps({"workflow_runs":[run]}).encode()
        self.assertEqual(r.cloud_result(job,fetch)["status"],"error")
        self.assertEqual(r.cloud_result(job,fetch)["run_id"],123)
        run["status"]="in_progress"
        self.assertIsNone(r.cloud_result(job,fetch))
        run["status"]="completed"
        run["head_sha"]="b"*40
        self.assertIsNone(r.cloud_result(job,fetch))

    def test_local_paths_and_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(r,"ROOT",root),patch.object(r,"CONTROL",root/"control"):
                f=root/"control"/"new.json"
                r.new_bytes(f,b"test")
                with self.assertRaises(FileExistsError):
                    r.new_bytes(f,b"overwrite")
                with self.assertRaises(ValueError):
                    r.safe_path(root.parent/"outside")
                job={"id":"probe","commit":"a"*40,"task":"market_state"}
                with patch.object(r,"remote_read",return_value={**job,"commit":"b"*40}):
                    with self.assertRaises(ValueError):
                        r.handle(job,{"repo":"kh827y/btc-lab-bridge"},"token")

    def test_public_reader_separates_credentials_and_destinations(self):
        token="github_pat_"+("x"*40)
        main=r.PUBLIC_API+"/commits/main"
        sha="a"*40
        actions=r.PUBLIC_API+"/actions/workflows/"+r.WORKFLOW+"/runs?event=push&branch=main&head_sha="+sha+"&per_page=20"
        zip_url="https://codeload.github.com/kh827y/btc-lab/zip/"+sha
        raw="https://raw.githubusercontent.com/kh827y/btc-lab/"+sha+"/binance_minute.py"
        with patch.object(r,"http",return_value=b"fixture") as http:
            r.public_fetch(main,token)
            http.assert_called_once_with(main,token,limit=2*1024*1024)
            http.reset_mock()
            r.public_fetch(actions,token)
            http.assert_called_once_with(actions,token,limit=2*1024*1024)
            http.reset_mock()
            r.public_fetch(zip_url,token,limit=8*1024*1024)
            http.assert_called_once_with(zip_url,limit=8*1024*1024)
            http.reset_mock()
            r.public_fetch(raw,token,limit=256*1024)
            http.assert_called_once_with(raw,limit=256*1024)
            http.reset_mock()
            for bad in (r.PUBLIC_API+"/contents/README.md",
                        r.PUBLIC_API+"/commits/main?redirect=1",
                        "https://api.github.com/repos/kh827y/btc-lab-bridge/commits/main",
                        "https://evil.example/"+main,zip_url+"?token=bad",raw.replace("binance_minute.py","other.py")):
                with self.assertRaises(ValueError):
                    r.public_fetch(bad,token)
            http.assert_not_called()

    def test_validate_public_read_token(self):
        token="github_pat_"+("x"*40)
        with patch.object(r,"public_fetch",side_effect=[json.dumps({"sha":"a"*40}).encode(),b'{"workflow_runs":[]}']) as fetch:
            r.validate_public_token(token)
            self.assertEqual(fetch.call_count,2)
            self.assertTrue(all(c.args[1]==token for c in fetch.call_args_list))
        with patch.object(r,"public_fetch") as fetch:
            with self.assertRaises(ValueError):
                r.validate_public_token("ghp_bad")
            fetch.assert_not_called()
        with patch.object(r,"public_fetch",return_value=b'{"sha":"invalid"}'):
            with self.assertRaises(ValueError):
                r.validate_public_token(token)


    def test_ci_wait_exact_identity_and_read_only_endpoint(self):
        j={"id":"ci-1","task":"ci_wait","commit":"a"*40,"run_id":123}
        run={"id":123,"head_sha":j["commit"],"repository":{"full_name":r.OFFICIAL},
             "head_repository":{"full_name":r.OFFICIAL},"event":"pull_request",
             "path":".github/workflows/lab_tests.yml","status":"in_progress"}
        with patch.object(r,"http",return_value=b"{}") as http:
            r.public_fetch(r.PUBLIC_API+"/actions/runs/123","token")
            http.assert_called_once_with(r.PUBLIC_API+"/actions/runs/123","token",limit=2*1024*1024)
            http.reset_mock()
            for url in (r.PUBLIC_API+"/actions/runs/123/logs",r.PUBLIC_API+"/actions/runs/123?x=1",
                        r.PUBLIC_API+"/actions/runs/0",r.PUBLIC_API+"/actions/runs/123/artifacts"):
                with self.assertRaises(ValueError):
                    r.public_fetch(url,"token")
            http.assert_not_called()
        fetch=lambda _:json.dumps(run).encode()
        self.assertIsNone(r.ci_result(j,fetch))
        run.update(status="completed",conclusion="failure",updated_at="2026-11-29T22:00:00Z")
        self.assertEqual(r.ci_result(j,fetch)["status"],"error")
        run["conclusion"]="success"
        self.assertEqual(r.ci_result(j,fetch)["status"],"ok")
        for key,value in (("head_sha","b"*40),("id",124),("path",".github/workflows/other.yml"),
                          ("event","push"),("head_repository",{"full_name":"other/repo"}),
                          ("repository",{"full_name":"other/repo"})):
            with patch.dict(run,{key:value}):
                with self.assertRaises(ValueError):
                    r.ci_result(j,fetch)
        for bad in ({**j,"run_id":True},{**j,"run_id":"123"},{**j,"run_id":-1},{**j,"url":"x"}):
            with self.assertRaises(ValueError):
                r.validate_job(bad)

    def test_oi_archive_fixed_sources_and_immutable_cache(self):
        import hashlib,io,zipfile
        from datetime import date
        from types import SimpleNamespace
        from urllib.error import HTTPError
        job={"id":"oi-1","task":"oi_archive","commit":"a"*40,"month":"2024-01"}
        for bad in ({**job,"month":"2023-12"},{**job,"month":"2026-04"},
                    {**job,"month":"2024-01/../02"},{**job,"url":"x"},{**job,"month":1}):
            with self.assertRaises(ValueError):
                r.validate_job(bad)
        url=r.OI_BASE+"BTCUSDT-metrics-2024-01-01.zip"
        with patch.object(r,"http",return_value=b"fixture") as http:
            r.oi_fetch(url,r.OI_LIMIT)
            http.assert_called_once_with(url,limit=r.OI_LIMIT)
            http.reset_mock()
            for bad in (url+"?redirect=x",url.replace("data.binance.vision","evil.example"),
                        url.replace("2024-01","2026-04"),url.replace(".zip","Xzip")):
                with self.assertRaises(ValueError):
                    r.oi_fetch(bad,r.OI_LIMIT)
            http.assert_not_called()
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            z.writestr("BTCUSDT-metrics-2024-01-01.csv","create_time,sum_open_interest,sum_open_interest_value\n2024-01-01 00:00:00,1,2\n")
        raw=buf.getvalue()
        h=hashlib.sha256(raw).hexdigest()
        checksum=(h+"  BTCUSDT-metrics-2024-01-01.zip\n").encode()
        def fetch(u,limit):
            if u==url+".CHECKSUM": return checksum
            if u==url: return raw
            raise HTTPError(u,429,"limit",{},None)
        reader=lambda _:json.dumps({"sha":job["commit"]}).encode()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(r,"ROOT",root),patch.object(r.shutil,"disk_usage",return_value=SimpleNamespace(free=2**30)):
                report=r.oi_archive_result(job,fetch,reader,lambda _:None)
                self.assertEqual(report["status"],"error")
                self.assertEqual(report["requests"],3)
                self.assertEqual(report["days"][0]["status"],"raw_verified")
                self.assertEqual(report["days"][1]["http_status"],429)
                folder=root/"data/acquisition_post2023/binance_derivatives_v1/metrics/2024-01-01"
                self.assertEqual((folder/(h+".zip")).read_bytes(),raw)
                self.assertEqual(json.loads((folder/"source.json").read_bytes())["sha256"],h)
                again=r.oi_archive_result(job,fetch,reader,lambda _:None)
                self.assertTrue(again["days"][0]["reused"])
                self.assertEqual(again["requests"],1)
                (folder/(h+".zip")).write_bytes(b"corrupt")
                corrupt=r.oi_archive_result(job,fetch,reader,lambda _:None)
                self.assertEqual(corrupt["requests"],0)
                self.assertEqual(corrupt["days"][0]["status"],"failed")

    def test_oi_rejects_unexpected_zip_members(self):
        import io,zipfile
        name="BTCUSDT-metrics-2024-01-01.zip"
        for member in ("../evil.exe","BTCUSDT-metrics-2024-01-01.exe","BTCUSDT-metrics-2024-01-01.csv"):
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,"w") as z:
                z.writestr(member,"not a valid CSV")
            with self.assertRaises(ValueError):
                r.oi_zip(buf.getvalue(),name)

    def test_oi_batch_full_span_cache_and_fixed_limits(self):
        import hashlib,io,zipfile
        from datetime import date,timedelta
        from types import SimpleNamespace
        from urllib.error import HTTPError
        job={"id":"oi-batch-1","task":"oi_archive_batch","commit":"a"*40,"start_month":"2025-07"}
        self.assertEqual(r.validate_job(job),job)
        self.assertEqual(r.oi_batch_span("2025-07"),(date(2025,7,1),date(2026,4,1)))
        for bad in ({**job,"start_month":"2025-06"},{**job,"start_month":"2026-04"},
                    {**job,"start_month":"2025-07/../08"},{**job,"start_month":None},
                    {**job,"month":"2025-07"},{**job,"end_month":"2027-01"},
                    {**job,"url":"https://evil.example"},{**job,"limit":999999999}):
            with self.assertRaises(ValueError):
                r.validate_job(bad)
        expected=[(date(2025,7,1)+timedelta(days=i)).isoformat() for i in range(274)]
        calls=[]
        cache={}
        fail_on=[expected[2]]
        def fetch(url,limit):
            calls.append(url)
            self.assertTrue(url.startswith(r.OI_BASE))
            name=url.removeprefix(r.OI_BASE).removesuffix(".CHECKSUM")
            label=name.removeprefix("BTCUSDT-metrics-").removesuffix(".zip")
            self.assertIn(label,expected)
            self.assertEqual(limit,4096 if url.endswith(".CHECKSUM") else r.OI_LIMIT)
            if label in fail_on:
                raise HTTPError(url,429,"limit",{},None)
            if name not in cache:
                buf=io.BytesIO()
                with zipfile.ZipFile(buf,"w") as z:
                    z.writestr(name[:-4]+".csv","create_time,sum_open_interest,sum_open_interest_value\n"+label+" 00:00:00,1,2\n")
                cache[name]=buf.getvalue()
            raw=cache[name]
            return (hashlib.sha256(raw).hexdigest()+"  "+name+"\n").encode() if url.endswith(".CHECKSUM") else raw
        reader=lambda _:json.dumps({"sha":job["commit"]}).encode()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(r,"ROOT",root),patch.object(r.shutil,"disk_usage",return_value=SimpleNamespace(free=2**30)):
                first=r.oi_archive_result(job,fetch,reader,lambda _:None)
                self.assertEqual(first["status"],"error")
                self.assertEqual(first["requests"],5)
                self.assertEqual(first["days"][-1]["http_status"],429)
                self.assertEqual(len(calls),5)
                fail_on.clear()
                calls.clear()
                second=r.oi_archive_result({**job,"id":"oi-batch-2"},fetch,reader,lambda _:None)
                self.assertEqual(second["status"],"ok")
                self.assertEqual(second["expected_days"],274)
                self.assertEqual([d["date"] for d in second["days"]],expected)
                self.assertEqual(sum(d["reused"] for d in second["days"]),2)
                self.assertEqual(second["requests"],544)
                self.assertEqual(len(calls),544)
                self.assertEqual(second["charged_bytes"],sum(len(x) for x in cache.values())-sum(len(cache["BTCUSDT-metrics-"+x+".zip"]) for x in expected[:2])+sum(len((hashlib.sha256(cache["BTCUSDT-metrics-"+x+".zip"]).hexdigest()+"  BTCUSDT-metrics-"+x+".zip\n").encode()) for x in expected[2:]))
                self.assertFalse(second["research_eligible"])
                self.assertLess(len(r.encoded(second)),r.MAX_REPORT)
                calls.clear()
                cached=r.oi_archive_result({**job,"id":"oi-batch-3"},fetch,reader,lambda _:None)
                self.assertEqual(cached["status"],"ok")
                self.assertEqual(cached["requests"],0)
                self.assertTrue(all(d["reused"] for d in cached["days"]))
                self.assertFalse(calls)
                first_day=root/"data/acquisition_post2023/binance_derivatives_v1/metrics"/expected[0]
                (first_day/(cached["days"][0]["sha256"]+".zip")).write_bytes(b"corrupt")
                corrupt=r.oi_archive_result({**job,"id":"oi-batch-4"},fetch,reader,lambda _:None)
                self.assertEqual(corrupt["status"],"error")
                self.assertEqual(corrupt["requests"],0)

    def test_oi_batch_budget_and_deadline_fail_closed(self):
        from types import SimpleNamespace
        job={"id":"oi-budget","task":"oi_archive_batch","commit":"a"*40,"start_month":"2025-07"}
        reader=lambda _:json.dumps({"sha":job["commit"]}).encode()
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(r,"ROOT",Path(tmp)),patch.object(r.shutil,"disk_usage",return_value=SimpleNamespace(free=2**30)),patch.object(r,"OI_BATCH_BYTES",4095):
                def no_fetch(*_):
                    self.fail("Budget must stop before network")
                result=r.oi_archive_result(job,no_fetch,reader,lambda _:None)
                self.assertEqual(result["status"],"error")
                self.assertEqual(result["requests"],0)
                with patch.object(r.time,"monotonic",side_effect=[0,3601]):
                    result=r.oi_archive_result(job,no_fetch,reader,lambda _:None)
                self.assertEqual(result["status"],"error")
                self.assertEqual(result["days"][0]["error_type"],"TimeoutError")
                self.assertEqual(result["requests"],0)
                with self.assertRaises(ValueError):
                    r.oi_archive_result(job,no_fetch,lambda _:b'{"sha":"wrong"}',lambda _:None)


    def test_oi_grid_job_fixed_fields_and_public_files(self):
        job={"id":"oi-grid-1","task":"oi_grid_audit","commit":"a"*40}
        self.assertEqual(r.validate_job(job),job)
        for k,v in (("path","D:/"),("start","2024-01"),("args",[]),("url","x")):
            with self.assertRaises(ValueError):
                r.validate_job({**job,k:v})
        prefix="https://raw.githubusercontent.com/kh827y/btc-lab/"+job["commit"]+"/"
        with patch.object(r,"http",return_value=b"fixture") as http:
            for name in ("audit_oi_raw.py","docker_oi_audit_task.py"):
                r.public_fetch(prefix+name,"token",limit=256*1024)
                http.assert_called_with(prefix+name,limit=256*1024)
            with self.assertRaises(ValueError):
                r.public_fetch(prefix+"audit_local_acquisition.py","token")


    def test_public_acquire_safety_and_reuse(self):
        import hashlib,socket
        from types import SimpleNamespace
        job={"id":"source","task":"public_acquire","commit":"a"*40}
        self.assertEqual(r.validate_job(job),job)
        self.assertEqual(r.validate_job({**job,"task":"lab_work"})["task"],"lab_work")
        for bad in ({**job,"url":"x"},{**job,"task":"lab_work","path":"C:/"},{**job,"task":"lab_work","command":"cmd"}):
            with self.assertRaises(ValueError):
                r.validate_job(bad)
        for bad in ("http://example.com/x","https://127.0.0.1/x","https://localhost/x",
                    "https://u:p@example.com/x","https://example.com:8443/x","https://example.com/?api_key=x",
                    "https://example.com/#x","https://example.com\\@localhost/x"):
            with self.assertRaises(ValueError):
                r.public_url(bad)
        def dns(ip):
            return lambda *a:[(socket.AF_INET,socket.SOCK_STREAM,6,"",(ip,443))]
        self.assertEqual(r.public_ipv4("example.com",dns("8.8.8.8")),"8.8.8.8")
        for ip in ("127.0.0.1","192.168.1.2","10.0.0.1","169.254.169.254","100.64.0.1","224.0.0.1","0.0.0.0"):
            with self.assertRaises(ValueError):
                r.public_ipv4("example.com",dns(ip))
        payload=b"public fixture"
        item=dict(id="sample",url="https://example.com/data",revision="v1",max_bytes=100,
                  sha256=hashlib.sha256(payload).hexdigest())
        plan=dict(version="public-acquire-v1",items=[item])
        def reader(url,**kw):
            if url.endswith("/commits/main"):
                return json.dumps({"sha":job["commit"]}).encode()
            self.assertTrue(url.endswith("/autonomy_plan.json"))
            return json.dumps(plan).encode()
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(r,"ROOT",Path(tmp)),patch.object(r.shutil,"disk_usage",return_value=SimpleNamespace(free=2**30)):
                first=r.public_acquire_result(job,reader,lambda u,n:payload,lambda _:None)
                self.assertEqual(first["status"],"ok")
                self.assertEqual(first["requests"],1)
                self.assertEqual(first["charged_bytes"],len(payload))
                again=r.public_acquire_result(job,reader,lambda *_:self.fail("network on cached source"))
                self.assertEqual(again["requests"],0)
                self.assertTrue(again["items"][0]["reused"])
                plan["items"]=[{**item,"revision":"v2","sha256":"0"*64}]
                bad=r.public_acquire_result(job,reader,lambda *_:payload)
                self.assertEqual(bad["status"],"error")
                self.assertEqual(len(list(Path(tmp).rglob("*.blob"))),1)
                plan["items"]=[item,item]
                with self.assertRaises(ValueError):
                    r.public_acquire_result(job,reader,lambda *_:self.fail("invalid plan"))


    def test_public_https_no_redirect_or_proxy(self):
        from unittest.mock import MagicMock
        from urllib.error import HTTPError
        response=MagicMock()
        response.__enter__.return_value=response
        response.status=200
        response.getheader.side_effect=lambda key,default=None: {"Content-Length":"3"}.get(key,default)
        response.read1.side_effect=[b"abc",b""]
        with patch.object(r,"public_ipv4",return_value="8.8.8.8"),patch.object(r.http_client.HTTPSConnection,"request") as request,patch.object(r.http_client.HTTPSConnection,"getresponse",return_value=response):
            self.assertEqual(r.fetch_public_resource("https://example.com/data?q=1",100),b"abc")
            self.assertEqual(request.call_args.args[:2],("GET","/data?q=1"))
            self.assertNotIn("Authorization",request.call_args.kwargs["headers"])
            response.status=302
            with self.assertRaises(HTTPError) as cm:
                r.fetch_public_resource("https://example.com/data",100)
            self.assertEqual(cm.exception.code,302)
            self.assertEqual(request.call_count,2)
        # Exercise the actual connect path without real networking: pinned IP, original hostname for TLS.
        sock=MagicMock()
        context=MagicMock()
        with patch.object(r,"public_ipv4",return_value="8.8.8.8"),patch.object(r.socket,"socket",return_value=sock),patch.object(r.ssl,"create_default_context",return_value=context),patch.object(r.http_client.HTTPSConnection,"request",autospec=True,side_effect=lambda c,*a,**k:c.connect()),patch.object(r.http_client.HTTPSConnection,"getresponse",return_value=response):
            response.status=403
            with self.assertRaises(HTTPError):
                r.fetch_public_resource("https://example.com/data",100)
            sock.connect.assert_called_once_with(("8.8.8.8",443))
            context.wrap_socket.assert_called_once_with(sock,server_hostname="example.com")

    def test_bulk_campaign_gaps_resume_and_refusal(self):
        from types import SimpleNamespace
        from urllib.error import HTTPError
        job={"id":"bulk","task":"public_acquire","commit":"a"*40}
        items=[dict(id="item-"+str(i),url="https://example.com/"+str(i),
                    revision="v1",max_bytes=100,sha256=None) for i in range(132)]
        plan=dict(version="public-acquire-v2",items=items)
        def reader(url,**kw):
            return json.dumps({"sha":job["commit"]} if url.endswith("/commits/main") else plan).encode()
        calls=[]
        def fetch(url,cap):
            calls.append(url)
            if url.endswith("/2"):
                raise r.PublicResourceCap("size")
            if url.endswith("/3"):
                raise HTTPError(url,404,"missing",None,None)
            return b"fixture"
        with tempfile.TemporaryDirectory() as tmp, patch.object(r,"ROOT",Path(tmp)), patch.object(r.shutil,"disk_usage",return_value=SimpleNamespace(free=32*1024**3)):
            first=r.public_acquire_result(job,reader,fetch,lambda _:None)
            self.assertEqual(first["status"],"partial")
            self.assertEqual((first["requests"],first["stored_items"],first["gap_items"]),(132,130,2))
            self.assertEqual(first["unattempted_items"],0)
            self.assertEqual(len(list(Path(tmp).rglob("*.blob"))),130)
            plan["items"]=[x for x in items if x["id"] not in ("item-2","item-3")]
            cached=r.public_acquire_result(job,reader,lambda *_:self.fail("redownload"),lambda _:None)
            self.assertEqual((cached["status"],cached["requests"]),("ok",0))
            plan["items"]=[{**x,"revision":"fresh"} for x in items[:3]]
            def refused(url,cap):
                raise HTTPError(url,429,"rate limited",None,None)
            bad=r.public_acquire_result(job,reader,refused,lambda _:None)
            self.assertEqual((bad["status"],bad["requests"],bad["unattempted_items"]),("error",1,2))
            self.assertEqual(bad["items"][0]["http_status"],429)
            from threading import Event
            stop=Event()
            stop.set()
            paused=r.public_acquire_result(job,reader,lambda *_:self.fail("request after stop"),lambda _:None,stop)
            self.assertEqual(paused["requests"],0)
            self.assertEqual(paused["items"][0]["reason"],"owner_stop")
            with patch.object(r.shutil,"disk_usage",return_value=SimpleNamespace(free=r.BULK_MIN_FREE)):
                full=r.public_acquire_result(job,reader,lambda *_:self.fail("disk reserve"),lambda _:None)
                self.assertEqual(full["items"][0]["reason"],"free_space")
            plan["version"]="public-acquire-v1"
            plan["items"]=items
            with self.assertRaises(ValueError):
                r.public_acquire_result(job,reader,fetch,lambda _:None)
