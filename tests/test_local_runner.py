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
