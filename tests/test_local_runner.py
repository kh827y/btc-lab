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
