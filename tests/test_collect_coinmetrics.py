import unittest
from datetime import date
from collect_coinmetrics import parse,product,blob_hash,verify

class CoinMetricsTest(unittest.TestCase):
    def test_exact_strings_gaps_and_boundary(self):
        raw=b"time,CapMVRVCur,SplyCur\n2023-12-31,1.2300,19500000\n2024-01-01,,19500100\n2024-01-03,1.4,19500300\n"
        rows,info=parse(raw,date(2024,1,3))
        self.assertIn("FlowInExNtv",info["absent_metrics"])
        c,q=product(rows,date(2023,12,31),date(2024,1,1))
        self.assertEqual(c["CapMVRVCur"],{"2023-12-31":"1.2300"})
        c,q=product(rows,date(2024,1,1),date(2024,1,4))
        self.assertEqual(q["CapMVRVCur"]["missing_dates"],["2024-01-01","2024-01-02"])
        self.assertEqual(q["SplyCur"]["valid"],2)
        self.assertEqual(q["FlowInExNtv"]["valid"],0)
    def test_invalid_and_pinned_blob(self):
        for data in (b"2024-01-01,NaN\n",b"2024-01-01,-1\n",b"2024-01-01,1\n2024-01-01,2\n",
                     b"2024-01-01,1,2\n"):
            with self.assertRaises(ValueError):
                parse(b"time,SplyCur\n"+data,date(2024,1,2))
        self.assertEqual(blob_hash(b""),"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
        with self.assertRaises(ValueError):
            verify(b"wrong")

class CoinMetricsCommunityTest(unittest.TestCase):
    def test_api_exact_decimal_and_null(self):
        import json
        from collect_coinmetrics import parse_api,api_url
        raw=json.dumps({"data":[
            {"asset":"btc","time":"2026-05-20T00:00:00.000000000Z","SplyCur":"19500000.0000"},
            {"asset":"btc","time":"2026-05-22T00:00:00Z","SplyCur":None}]}).encode()
        self.assertEqual(parse_api(raw,("SplyCur",)),{
            date(2026,5,20):{"SplyCur":"19500000.0000"},date(2026,5,22):{}})
        u=api_url(("SplyCur","CapRealUSD"))
        self.assertIn("assets=btc",u)
        self.assertIn("page_size=500",u)
        self.assertIn("start_time=2026-05-20",u)
        self.assertIn("end_time=2026-11-28",u)
        self.assertNotIn("api_key",u)
    def test_api_fail_closed(self):
        import json
        from collect_coinmetrics import parse_api
        good={"asset":"btc","time":"2026-05-20T00:00:00Z","SplyCur":"1"}
        for obj in ({"data":[]},{"data":[good],"next_page_token":"token"},
                    {"data":[good],"next_page_url":"https://example.com"},
                    {"data":[good,good]},
                    {"data":[{**good,"asset":"eth"}]},
                    {"data":[{**good,"time":"2026-05-19T00:00:00Z"}]},
                    {"data":[{**good,"time":"2026-05-20T12:00:00Z"}]},
                    {"data":[{**good,"SplyCur":1}]},
                    {"data":[{**good,"SplyCur":"NaN"}]},
                    {"data":[{**good,"SplyCur":"-1"}]},
                    {"data":[{**good,"unexpected":"1"}]}):
            with self.subTest(obj=obj),self.assertRaises(ValueError):
                parse_api(json.dumps(obj).encode(),("SplyCur",))
    def test_pilot_overlap_and_partial_retention(self):
        import json,tempfile
        from pathlib import Path
        from unittest.mock import patch
        from collect_coinmetrics import run_community_gap,COMMIT,FIELDS
        old=b"time,SplyCur\n2026-05-20,1.0\n2026-05-21,2\n"
        new=json.dumps({"data":[
            {"asset":"btc","time":"2026-05-20T00:00:00Z","SplyCur":"1"},
            {"asset":"btc","time":"2026-05-21T00:00:00Z","SplyCur":"3"},
            {"asset":"btc","time":"2026-05-24T00:00:00Z","SplyCur":"4"}]}).encode()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            pinned=root/"acquisition_sources"/"coinmetrics_btc_v1"/COMMIT/"btc.csv"
            pinned.parent.mkdir(parents=True)
            pinned.write_bytes(old)
            with patch("collect_coinmetrics.SIZE",len(old)),patch("collect_coinmetrics.verify"),patch("time.sleep"),patch("builtins.print"):
                from unittest.mock import Mock
                getter=Mock(side_effect=[new,OSError("source unavailable")])
                with self.assertRaises(OSError):
                    run_community_gap(root,getter)
            self.assertEqual(getter.call_count,2)
            self.assertEqual(pinned.read_bytes(),old)
            dst=root/"acquisition_post2023"/"coinmetrics_community_gap_v1"
            audit=json.loads(next(dst.glob("audit-*.json")).read_bytes())
            cov=audit["coverage"]["SplyCur"]
            self.assertEqual(cov["expected"],193)
            self.assertEqual(cov["valid"],3)
            self.assertEqual(cov["gap_valid"],1)
            self.assertEqual(cov["overlap_compared"],2)
            self.assertEqual(cov["overlap_mismatch_dates"],["2026-05-21"])
            self.assertFalse(audit["research_eligible"])
            self.assertEqual(len(list(dst.glob("snapshot-*.json"))),1)

class IndependentOnchainSourceTest(unittest.TestCase):
    def fixture(self,metric="bitcoin-realized-cap"):
        from collect_explore21 import METRICS,CHART
        return {"metric":{"id":metric,"columns":["date",*METRICS[metric]],
                          "chart_url":CHART+metric,"method_version":1},
                "chart_url":CHART+metric,"license":"CC BY 4.0",
                "attribution":"Data: Explore21, CC BY 4.0","as_of_block":978106,
                "data":[{"date":"2023-12-31","realized_cap_usd":1.25,"market_cap_usd":2},
                        {"date":"2024-01-02","realized_cap_usd":3,"market_cap_usd":None}]}
    def test_independent_source_provenance_and_zones(self):
        import json,tempfile
        from pathlib import Path
        from unittest.mock import Mock,patch
        from collect_explore21 import run
        raw=json.dumps(self.fixture()).encode()
        getter=Mock(return_value=raw)
        with tempfile.TemporaryDirectory() as d,patch("builtins.print"):
            root=Path(d)
            reports=run(root,date(2024,1,3),("bitcoin-realized-cap",),getter)
            self.assertEqual(len(reports),2)
            self.assertEqual(getter.call_count,1)
            self.assertEqual(reports[1]["coverage"]["realized_cap_usd"]["valid"],1)
            self.assertEqual(reports[1]["coverage"]["market_cap_usd"]["valid"],0)
            self.assertFalse(reports[1]["research_eligible"])
            self.assertFalse(reports[1]["availability_time_verified"])
            self.assertEqual(reports[1]["source"]["as_of_block"],978106)
            self.assertEqual(next(root.glob("acquisition_sources/explore21_v1/*/source-*.json")).read_bytes(),raw)
            snap=json.loads(next(root.glob("acquisition_post2023/explore21_v1/*/snapshot-*.json")).read_bytes())
            self.assertEqual(snap["series"]["realized_cap_usd"],{"2024-01-02":"3"})
            audit=json.loads(next(root.glob("acquisition_post2023/explore21_v1/*/audit-*.json")).read_bytes())
            self.assertEqual(audit["coverage"]["realized_cap_usd"]["missing_dates"],["2024-01-01","2024-01-03"])
    def test_independent_source_schema_and_order(self):
        import json
        from collect_explore21 import parse
        m="bitcoin-realized-cap"
        for edit in ("duplicate","bad_date","negative","nonfinite","wrong_license","wrong_id","missing_block","wrong_column","wrong_chart"):
            obj=self.fixture()
            if edit=="duplicate": obj["data"].append(obj["data"][-1])
            elif edit=="bad_date": obj["data"][1]["date"]="2024-01-04"
            elif edit=="negative": obj["data"][0]["realized_cap_usd"]=-1
            elif edit=="nonfinite": obj["data"][0]["realized_cap_usd"]=float("nan")
            elif edit=="wrong_license": obj["license"]="unknown"
            elif edit=="wrong_id": obj["metric"]["id"]="other"
            elif edit=="missing_block": obj["as_of_block"]=None
            elif edit=="wrong_column": obj["metric"]["columns"].append("unknown")
            elif edit=="wrong_chart": obj["chart_url"]="https://example.com"
            with self.subTest(edit=edit),self.assertRaises(ValueError):
                parse(json.dumps(obj).encode(),m,date(2024,1,3))
    def test_independent_source_no_retry_on_refusal(self):
        import tempfile
        from unittest.mock import Mock
        from collect_explore21 import run
        getter=Mock(side_effect=OSError("unavailable"))
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(OSError):
                run(d,date(2024,1,3),("bitcoin-realized-cap","bitcoin-realized-price"),getter)
        self.assertEqual(getter.call_count,1)

class LocalAcquisitionBatchTest(unittest.TestCase):
    def test_plan_fixed_and_bounded(self):
        from collect_local_acquisition import plan,GROUPS
        entries=plan(list(GROUPS))
        self.assertEqual(len(entries),10)
        self.assertEqual(entries[0]["args"],["collect_coinmetrics.py","--through","2026-11-28"])
        self.assertEqual(entries[1]["args"],["collect_coinmetrics.py","--community-gap"])
        for invalid in ([],["coinmetrics","coinmetrics"],["arbitrary"]):
            with self.assertRaises(ValueError):
                plan(invalid)

    def test_failure_stops_provider_and_keeps_other_sources(self):
        import json,tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import Mock,patch
        from collect_local_acquisition import run
        runner=Mock(side_effect=[SimpleNamespace(returncode=1),SimpleNamespace(returncode=0)])
        with tempfile.TemporaryDirectory() as d,patch("builtins.print"):
            root=Path(d)
            report=run(["binance_funding","binance_derivatives","dvol"],runner=runner,
                       free=lambda p:SimpleNamespace(free=2**30),root=root)
            self.assertEqual(runner.call_count,2)
            self.assertEqual([e["status"] for e in report["entries"]],
                ["command_failed"]+["not_attempted_after_provider_failure"]*4+["command_finished"])
            self.assertFalse(report["research_eligible"])
            folder=next((root/"local_acquisition_batch").iterdir())
            self.assertEqual(len(list(folder.glob("checkpoint-*.json"))),7)
            self.assertEqual(json.loads((folder/"summary.json").read_bytes()),report)
            self.assertEqual(len(list(folder.glob("*.log"))),2)
            self.assertEqual(runner.call_args_list[1].kwargs["timeout"],900)

    def test_low_disk_and_timeout(self):
        import subprocess,tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import Mock,patch
        from collect_local_acquisition import run
        with tempfile.TemporaryDirectory() as d,patch("builtins.print"):
            runner=Mock()
            report=run(["coinmetrics"],runner=runner,
                       free=lambda p:SimpleNamespace(free=0),root=Path(d))
            runner.assert_not_called()
            self.assertTrue(all(x["status"]=="not_attempted_low_disk" for x in report["entries"]))
        with tempfile.TemporaryDirectory() as d,patch("builtins.print"):
            runner=Mock(side_effect=subprocess.TimeoutExpired("fixed",900))
            report=run(["coinmetrics"],runner=runner,
                       free=lambda p:SimpleNamespace(free=2**30),root=Path(d))
            self.assertEqual(runner.call_count,1)
            self.assertEqual(report["entries"][0]["error"],"TimeoutExpired")
            self.assertEqual(report["entries"][1]["status"],"not_attempted_after_provider_failure")

class LocalCoverageAuditTest(unittest.TestCase):
    def test_snapshot_metadata_and_hash(self):
        import hashlib,json,tempfile
        from pathlib import Path
        from audit_local_acquisition import scan
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            folder=root/"acquisition_post2023"/"coinmetrics_btc_v1"
            folder.mkdir(parents=True)
            payload=b'{"series":{"secret_values":[123456789]}}'
            h=hashlib.sha256(payload).hexdigest()
            snap=folder/("snapshot-"+h+".json")
            snap.write_bytes(payload)
            report={"research_eligible":False,"snapshot_sha256":h,
                    "coverage":{"CapMVRVCur":{"expected":3,"valid":2,"first":"2024-01-01",
                                            "last":"2024-01-02","values":[123456789]}}}
            raw=json.dumps(report).encode()
            audit=folder/("audit-"+hashlib.sha256(raw).hexdigest()+".json")
            audit.write_bytes(raw)
            got=scan(root)
            row=got["groups"]["coinmetrics/post2023"]["reports"][0]
            self.assertTrue(row["snapshot_verified"])
            self.assertEqual(row["coverage"]["CapMVRVCur"]["missing"],1)
            self.assertNotIn("123456789",json.dumps(got))
            snap.write_bytes(b"changed")
            self.assertFalse(scan(root)["groups"]["coinmetrics/post2023"]["reports"][0]["snapshot_verified"])
            snap.unlink()
            self.assertFalse(scan(root)["groups"]["coinmetrics/post2023"]["reports"][0]["snapshot_verified"])
            audit.write_bytes(b"{}")
            self.assertEqual(scan(root)["groups"]["coinmetrics/post2023"]["reports"][0]["status"],"invalid_or_unreadable")

    def test_funding_metadata_linkage(self):
        import hashlib,json,tempfile
        from pathlib import Path
        from audit_local_acquisition import scan
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            folder=root/"acquisition_post2023"/"binance_funding_v1"
            month=folder/"2024-01"
            month.mkdir(parents=True)
            raw=b"source"
            h=hashlib.sha256(raw).hexdigest()
            (month/(h+".zip")).write_bytes(raw)
            product=b"product"
            (month/"funding.json").write_bytes(product)
            doc={"research_eligible":False,"entries":[
                {"month":"2024-01","status":"acquired","records":93,
                 "eight_hour_grid_expected":93,"eight_hour_grid_covered":93,
                 "off_grid_or_other_interval":0,"source_sha256":h,
                 "product_sha256":hashlib.sha256(product).hexdigest()}]}
            data=json.dumps(doc).encode()
            (folder/("report-"+hashlib.sha256(data).hexdigest()+".json")).write_bytes(data)
            row=scan(root)["groups"]["binance_funding"]["reports"][0]["entries"][0]
            self.assertTrue(row["source_verified"])
            self.assertTrue(row["product_verified"])
            self.assertEqual(row["records"],93)
            self.assertEqual(scan(root)["groups"]["dvol"]["status"],"not_seen")

    def test_invalid_coverage_rejected(self):
        from audit_local_acquisition import coverage
        for v in ({"expected":2,"valid":3},{"expected":2,"valid":True},{"expected":2,"valid":1,"first":"bad"}):
            with self.assertRaises(ValueError):
                coverage({"metric":v})


class MarketHistoryBatchTest(unittest.TestCase):
    def test_fixed_plan_covers_spot_and_bounds_oi(self):
        from collect_market_history import plan
        rows=plan()
        self.assertEqual(len(rows),14)
        spots=sorted((r for r in rows if r["kind"]=="spot"),key=lambda r:r["start"])
        self.assertEqual(spots[0]["start"],"2017-08-17")
        self.assertEqual(spots[-1]["end_exclusive"],"2026-11-29")
        self.assertTrue(all(a["end_exclusive"]==b["start"] for a,b in zip(spots,spots[1:])))
        oi=[r for r in rows if r["kind"]=="oi"]
        self.assertEqual([(r["start"],r["end_exclusive"]) for r in oi],[("2026-10-01","2026-11-01")])
        self.assertEqual(len(plan(True)),16)

    def test_partial_grid_continues_source_failure_stops_and_offline_runs(self):
        from collect_market_history import run
        from unittest.mock import Mock,patch
        import tempfile,json
        from pathlib import Path
        spot=Mock(return_value={"entries":[{"status":"partial_grid","market_value":123456789}],
                                "expected":24,"valid":23,"requests":2,"charged_bytes":100})
        deriv=Mock(return_value={"months":[{"status":"failed","error":{"http_status":429}}],
                                  "requests":1,"charged_bytes":4096})
        minute=Mock(return_value={"complete_hours":23,"expected_hours":24,
                                  "entries":[{"comparison":{"common_hours":23,"mismatch_hour_ms":[1]}}]})
        inventory=Mock(return_value={"research_eligible":False,"groups":{}})
        with tempfile.TemporaryDirectory() as t,patch("builtins.print"):
            root=Path(t)
            result=run(True,root=root,spot=spot,deriv=deriv,minute=minute,inventory=inventory,wait=lambda _:None)
            self.assertEqual(result["stages"][0]["status"],"partial_grid")
            self.assertEqual(result["stages"][1]["status"],"source_failed")
            self.assertEqual(result["stages"][1]["http_status"],429)
            self.assertTrue(all(r["status"]=="not_attempted_after_provider_failure" for r in result["stages"][2:-2]))
            self.assertEqual(spot.call_count,1)
            self.assertEqual(deriv.call_count,1)
            self.assertEqual(minute.call_count,2)
            self.assertEqual(result["stages"][-1]["mismatch_hours"],1)
            inventory.assert_called_once_with(root)
            self.assertNotIn("123456789",json.dumps(result))
            folder=next((root/"market_history_batch").iterdir())
            self.assertEqual(len(list(folder.glob("checkpoint-*.json"))),17)
            self.assertEqual(json.loads((folder/"summary.json").read_bytes()),result)

    def test_compact_inventory_checks_source_and_product(self):
        from audit_local_acquisition import scan
        import hashlib,json,tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            base=root/"binance_spot_hourly_v1"
            folder=base/"monthly"/"2023-06"
            folder.mkdir(parents=True)
            raw=b"zip fixture"
            product=b"product fixture"
            h=hashlib.sha256(raw).hexdigest()
            (folder/(h+".zip")).write_bytes(raw)
            (folder/"hourly.json").write_bytes(product)
            report={"research_eligible":False,"start":"2023-06-01","end_exclusive":"2023-07-01",
                    "expected":720,"valid":719,"entries":[{"kind":"monthly","label":"2023-06",
                    "status":"partial_grid","expected":720,"rows":719,"source_sha256":h,
                    "hourly_sha256":hashlib.sha256(product).hexdigest()}]}
            b=json.dumps(report).encode()
            (base/("batch-"+hashlib.sha256(b).hexdigest()+".json")).write_bytes(b)
            got=scan(root)["groups"]["binance_spot/pre2024"]["reports"][0]
            self.assertEqual(got["missing"],1)
            self.assertTrue(got["entries"][0]["source_verified"])
            self.assertTrue(got["entries"][0]["product_verified"])
            (folder/"hourly.json").write_bytes(b"changed")
            self.assertFalse(scan(root)["groups"]["binance_spot/pre2024"]["reports"][0]["entries"][0]["product_verified"])


class OIBackfillTest(unittest.TestCase):
    def test_explicit_scope(self):
        from datetime import date
        from collect_market_history import oi_plan,stages_for
        rows=oi_plan(date(2026,4,1))
        self.assertEqual(len(rows),6)
        self.assertEqual(rows[-1]["end_exclusive"],"2026-10-01")
        self.assertEqual(sum(r["max_requests"] for r in rows),390)
        for d,n in ((date(2023,12,1),1),(date(2026,9,1),2),(date(2026,4,2),1),(date(2026,4,1),7)):
            with self.assertRaises(ValueError):
                oi_plan(d,n)
        with self.assertRaises(ValueError):
            stages_for(True,date(2026,4,1))
        with self.assertRaises(ValueError):
            stages_for(False,None,3)

    def test_oi_only_and_provider_stop(self):
        from datetime import date
        from unittest.mock import Mock,patch
        from pathlib import Path
        import tempfile
        from collect_market_history import run
        spot=Mock(side_effect=AssertionError("unexpected spot"))
        minute=Mock(side_effect=AssertionError("unexpected minute"))
        deriv=Mock(side_effect=[
            {"months":[{"status":"partial_grid","metric_days_acquired":30,"joint_hours":720}],
             "requests":60,"charged_bytes":1000},
            {"months":[{"status":"failed","error":{"http_status":429}}],
             "requests":1,"charged_bytes":4096}])
        inventory=Mock(return_value={"research_eligible":False,"groups":{}})
        with tempfile.TemporaryDirectory() as t,patch("builtins.print"):
            result=run(root=Path(t),spot=spot,minute=minute,deriv=deriv,inventory=inventory,
                       wait=lambda _:None,oi_start=date(2026,4,1))
        self.assertEqual(result["mode"],"oi_backfill")
        self.assertEqual([s["status"] for s in result["stages"]],
                         ["partial_grid","source_failed"]+["not_attempted_after_provider_failure"]*4)
        self.assertEqual(result["stages"][0]["oi_days_acquired"],30)
        self.assertTrue(all(c.args[3] is True for c in deriv.call_args_list))
        spot.assert_not_called()
        minute.assert_not_called()
        self.assertEqual(inventory.call_count,1)


class SpotTradeInventoryTest(unittest.TestCase):
    def test_actual_collector_report_and_hashes(self):
        from spot_hourly_archive import process,aggregate,write_once,json_bytes,sha,HOUR
        from audit_local_acquisition import scan
        from datetime import datetime
        from pathlib import Path
        import tempfile,gzip,json
        t=int(datetime.fromisoformat("2023-11-15T00:00:00+00:00").timestamp())*1000
        body="id,timestamp,price,volume,side\n"+"".join(
            f"{i+1},{t+i*HOUR},123456789,2,buy\n" for i in range(24))
        raw=gzip.compress(body.encode())
        candles=json.dumps({"retCode":0,"result":{"symbol":"BTCUSDT","category":"spot",
              "list":[[str(t+i*HOUR),"1","1","1","1","2","246913578"] for i in range(24)]}}).encode()
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);base=root/"spot_hourly_v1"
            item=process(base,"bybit","2023-11-15",lambda _:raw,lambda _:candles)
            report={"schema":"spot-hourly-v1","entries":[item],"research_eligible":False}
            write_once(base/"report-20261129T123456123456Z.json",json_bytes(report))
            out=scan(root)["groups"]["spot_trades/pre2024/legacy"]["reports"][0]
            self.assertFalse(out["filename_hash_verified"])
            self.assertFalse(out["direction_independently_verified"])
            row=out["entries"][0]
            self.assertEqual(row["candle_matched"],24)
            self.assertEqual(row["file_day_utc_offset_hours"],0)
            self.assertTrue(all(row[k] for k in ("source_verified","product_verified","candle_source_verified")))
            self.assertNotIn("123456789",json.dumps(out))
            (base/"bybit"/"2023-11-15"/"hourly.json").write_bytes(b"changed")
            self.assertFalse(scan(root)["groups"]["spot_trades/pre2024/legacy"]["reports"][0]["entries"][0]["product_verified"])

    def test_content_addressed_okx_batch_and_failure_metadata(self):
        from spot_hourly_archive import write_once,json_bytes,sha
        from audit_local_acquisition import scan
        from pathlib import Path
        import tempfile,json
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            base=root/"acquisition_post2023"/"spot_hourly_v1"
            report={"schema":"okx-local-batch-v1","research_eligible":False,
                    "entries":[{"day":"2026-11-20","status":"unavailable","detail":"do not export raw diagnostic"},
                               {"day":"2026-11-21","status":"not_attempted","reason":"source restriction"}]}
            raw=json_bytes(report)
            path=base/("batch-report-"+sha(raw)+".json")
            write_once(path,raw)
            got=scan(root)["groups"]["spot_trades/post2023/batch"]["reports"][0]
            self.assertTrue(got["filename_hash_verified"])
            self.assertEqual([e["file_day_utc_offset_hours"] for e in got["entries"]],[8,8])
            self.assertEqual([e["status"] for e in got["entries"]],["unavailable","not_attempted"])
            self.assertNotIn("raw diagnostic",json.dumps(got))
            path.write_bytes(raw+b" ")
            self.assertEqual(scan(root)["groups"]["spot_trades/post2023/batch"]["reports"][0]["status"],"invalid_or_unreadable")


class SupplementalHistoryTest(unittest.TestCase):
    def test_fixed_plan(self):
        from collect_supplemental_history import plan
        stages=plan()
        self.assertEqual(len(stages),12)
        self.assertEqual(sum(s["max_requests"] for s in stages),516)
        self.assertEqual([s["kind"] for s in stages],["oi"]*6+["okx_funding"]*5+["okx_spot"])
        funding=sorted((s for s in stages if s["kind"]=="okx_funding"),key=lambda s:s["start"])
        self.assertEqual(funding[0]["start"],"2022-03-01")
        self.assertEqual(funding[-1]["end_exclusive"],"2026-11-01")
        self.assertTrue(all(a["end_exclusive"]==b["start"] for a,b in zip(funding,funding[1:])))

    def test_provider_failure_is_independent(self):
        from collect_supplemental_history import run
        from unittest.mock import Mock,patch
        from pathlib import Path
        import tempfile,json
        oi=Mock(return_value={"months":[{"status":"failed","error":{"http_status":429}}],
                              "requests":1,"charged_bytes":4096})
        funding=Mock(return_value={"entries":[{"status":"failed","http_status":403}],
                                   "requests":1,"charged_bytes":1024})
        spot=Mock()
        inv=Mock(return_value={"groups":{},"research_eligible":False})
        with tempfile.TemporaryDirectory() as tmp,patch("builtins.print"):
            root=Path(tmp)
            q=run(root=root,oi=oi,funding=funding,spot=spot,inventory=inv,wait=lambda _:None)
            self.assertEqual([s["status"] for s in q["stages"]],
                             (["source_failed"]+["not_attempted_after_provider_failure"]*5)*2)
            oi.assert_called_once()
            funding.assert_called_once()
            spot.assert_not_called()
            inv.assert_called_once_with(root)
            folder=next((root/"supplemental_history_batch").iterdir())
            self.assertEqual(len(list(folder.glob("checkpoint-*.json"))),13)
            self.assertEqual(json.loads((folder/"summary.json").read_bytes()),q)

    def test_spot_skipped_only_with_verified_days(self):
        from collect_supplemental_history import spot_already_verified,run,SPOT_START
        from collect_okx_funding import batch_plan
        from datetime import timedelta
        from unittest.mock import Mock,patch
        from pathlib import Path
        import tempfile
        entries=[{"venue":"okx","status":"aggregated","hours":24,"candle_matched":24,
                  "file_day":(SPOT_START+timedelta(days=i)).isoformat(),"source_verified":True,
                  "product_verified":True,"candle_source_verified":True} for i in range(7)]
        inv={"groups":{"spot_trades/post2023/batch":{"reports":[{"entries":entries}]}}}
        self.assertTrue(spot_already_verified(inv))
        entries[0]["product_verified"]=False
        self.assertFalse(spot_already_verified(inv))
        entries[0]["product_verified"]=True
        oi=Mock(return_value={"months":[{"status":"partial_grid","metric_days_acquired":30}],
                              "requests":2,"charged_bytes":100})
        def funding(root,a,b):
            return {"entries":[{"status":"source_rates_validated","rows":90} for _ in batch_plan(a,b)],
                    "requests":0,"charged_bytes":0}
        spot=Mock()
        with tempfile.TemporaryDirectory() as tmp,patch("builtins.print"):
            q=run(root=Path(tmp),oi=oi,funding=funding,spot=spot,inventory=lambda _:inv,wait=lambda _:None)
            self.assertEqual(q["stages"][-1]["status"],"already_verified")
            self.assertEqual(oi.call_count,6)
            spot.assert_not_called()
        entries[0]["product_verified"]=False
        spot=Mock(return_value={"entries":[{"candle_reconciliation":{"status":"matched"}}]*7,
                               "stop_reason":None,"new_archive_requests":7,"archive_bytes_charged":100})
        with tempfile.TemporaryDirectory() as tmp,patch("builtins.print"):
            q=run(root=Path(tmp),oi=oi,funding=funding,spot=spot,inventory=lambda _:inv,wait=lambda _:None)
            self.assertEqual(q["stages"][-1]["status"],"file_days_matched")
            self.assertEqual(spot.call_args.kwargs["budget_mib"],256)
