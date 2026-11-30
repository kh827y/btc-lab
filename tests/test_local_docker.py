import io
import zipfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import local_docker as d

class LocalDockerTest(unittest.TestCase):
    def test_fixed_offline_readonly_mounts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            archive=root/"data"/"binance_1m"
            code=root/"job"/"code"
            with patch.object(d,"ROOT",root),patch.object(d,"ARCHIVE",archive):
                args=d.create_args("btc-lab-"+"a"*32,code,"sha256:"+"b"*64)
                self.assertEqual(args[args.index("--network")+1],"none")
                self.assertIn("--read-only",args)
                self.assertEqual(args[args.index("--user")+1],"65534:65534")
                self.assertEqual(args.count("--mount"),2)
                self.assertTrue(all(args[i+1].endswith(",readonly") for i,v in enumerate(args) if v=="--mount"))
                self.assertNotIn("--privileged",args)
                with self.assertRaises(ValueError):
                    d.create_args("other-container",code,"sha256:"+"b"*64)
                with self.assertRaises(ValueError):
                    d.create_args("btc-lab-"+"a"*32,root.parent/"outside","sha256:"+"b"*64)


    def test_unit_tests_mount_only_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(d,"ROOT",root):
                args=d.create_args("btc-lab-"+"a"*32,root/"code","sha256:"+"b"*64,"unit_tests")
                self.assertEqual(args.count("--mount"),1)
                self.assertIn("target=/app,readonly",args[args.index("--mount")+1])
                self.assertEqual(args[args.index("--network")+1],"none")
                self.assertIn("--read-only",args)
                self.assertEqual(args[-1],"/app/docker_unit_task.py")
                self.assertNotIn("-S",args)
                with self.assertRaises(ValueError):
                    d.create_args("btc-lab-"+"a"*32,root/"code","sha256:"+"b"*64,"shell")

    def test_exact_commit_archive_and_path_rejection(self):
        commit="a"*40
        prefix="btc-lab-"+commit+"/"
        def archive(extra=None):
            buf=io.BytesIO()
            with zipfile.ZipFile(buf,"w") as z:
                z.writestr(prefix+"docker_unit_task.py","pass")
                z.writestr(prefix+"tests/test_example.py","pass")
                if extra is not None:
                    z.writestr(extra,"bad")
            return buf.getvalue()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(d,"ROOT",root):
                code=root/"valid"
                code.mkdir()
                d.unpack_code(archive(),code,commit)
                self.assertTrue((code/"tests/test_example.py").is_file())
                for i,bad in enumerate(("../escape",prefix+"../escape",prefix+"CON.txt",prefix+"TESTS/TEST_EXAMPLE.py",prefix+".git/config")):
                    code=root/str(i)
                    code.mkdir()
                    with self.assertRaises(ValueError):
                        d.unpack_code(archive(bad),code,commit)


    def test_image_v2_reuses_pinned_v1_and_adds_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            control=root/"control"
            control.mkdir()
            old="sha256:"+"c"*64
            new="sha256:"+"d"*64
            (control/"test_image.txt").write_text(old,encoding="ascii")
            def docker(*args,**kwargs):
                if args[:2]==("image","inspect"):
                    return new if args[2]==d.TEST_TAG else old
                if args[0]=="tag":
                    self.assertEqual(args[1],old)
                    return ""
                self.fail(str(args))
            def build(args,**kwargs):
                spec=(Path(args[-1])/"Dockerfile").read_text()
                self.assertIn("apt-get install -y --no-install-recommends git",spec)
                self.assertNotIn("pip install",spec)
                self.assertEqual(list(Path(args[-1]).iterdir()),[Path(args[-1])/"Dockerfile"])
            with patch.object(d,"ROOT",root),patch.object(d,"preflight"),patch.object(d,"docker",side_effect=docker),patch.object(d.subprocess,"run",side_effect=build):
                d.prepare_test_image(control)
            self.assertEqual((control/"test_image.txt").read_text(),old)
            self.assertEqual((control/d.TEST_IMAGE_FILE).read_text(),new)


    def test_oi_grid_fixed_readonly_mount_and_stage(self):
        import json
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            oi=root/"data"/"acquisition_post2023"/"binance_derivatives_v1"/"metrics"
            job={"id":"oi","commit":"a"*40,"task":"oi_grid_audit"}
            folder=root/"job"
            folder.mkdir()
            def fetch(url,**kw):
                if url.endswith("/commits/main"):
                    return json.dumps({"sha":job["commit"]}).encode()
                self.assertIn(url.rsplit("/",1)[-1],d.OI_FILES)
                self.assertEqual(kw,{"limit":256*1024})
                return b"pass"
            with patch.object(d,"ROOT",root),patch.object(d,"OI_ARCHIVE",oi):
                code=d.stage(job,folder,fetch)
                self.assertEqual(sorted(p.name for p in code.iterdir()),sorted(d.OI_FILES))
                args=d.create_args("btc-lab-"+"a"*32,code,"sha256:"+"b"*64,"oi_grid_audit")
                self.assertEqual([args[i+1] for i,v in enumerate(args) if v=="--mount"],
                    ["type=bind,source="+str(code)+",target=/app,readonly",
                     "type=bind,source="+str(oi)+",target=/oi,readonly"])
                self.assertEqual(args[args.index("--network")+1],"none")
                self.assertIn("--read-only",args)
                self.assertIn("--cap-drop",args)
                self.assertIn("--user",args)
                self.assertEqual(args[-1],"/app/docker_oi_audit_task.py")
                with self.assertRaises(ValueError):
                    d.stage({**job,"commit":"b"*40},folder,lambda url:json.dumps({"sha":"a"*40}).encode())

    def test_oi_report_schema_and_budget(self):
        import json
        from datetime import date,timedelta
        from docker_oi_audit_task import report
        with tempfile.TemporaryDirectory() as tmp:
            missing=report(Path(tmp))
        d.validate_oi_report(missing)
        self.assertEqual(missing["status"],"error")
        self.assertEqual(missing["expected_days"],821)
        rows=[[(date(2024,1,1)+timedelta(days=i)).isoformat(),"a"*64,2000,288,*([2000]*7),288]
              for i in range(821)]
        good={**missing,"status":"ok","days":rows,"inspected_days":821,"valid_slots":821*288}
        self.assertIs(d.validate_oi_report(good),good)
        self.assertLess(len(json.dumps(good,separators=(",",":")).encode()),d.MAX_REPORT)
        for bad in ({**good,"private":"data"},{**good,"valid_slots":1},{**good,"research_eligible":True},
                    {**good,"days":[[rows[0][0],"not a hash",*rows[0][2:]],*rows[1:]]},
                    {**good,"days":[[*rows[0],"market value"],*rows[1:]]}):
            with self.assertRaises(ValueError):
                d.validate_oi_report(bad)


    def test_lab_work_mount_boundary_and_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            market=root/"data"/"autonomous_sources"
            market.mkdir(parents=True)
            (root/"data"/"local_runner").mkdir()
            (root/"data"/"research").mkdir()
            (root/"data"/"provider_keys.json").write_text("secret fixture")
            code=root/"jobs"/"probe-1"/"code"
            code.mkdir(parents=True)
            with patch.object(d,"ROOT",root):
                args=d.create_args("btc-lab-"+"a"*32,code,"sha256:"+"b"*64,"lab_work")
                mounts=[args[i+1] for i,v in enumerate(args) if v=="--mount"]
                self.assertEqual(len(mounts),4)
                self.assertEqual(sum(not m.endswith(",readonly") for m in mounts),1)
                self.assertIn("target=/work",mounts[-1])
                self.assertFalse(any("local_runner" in m or "provider_keys" in m or "/research" in m for m in mounts))
                self.assertEqual(args[args.index("--network")+1],"none")
                self.assertIn("--read-only",args)
                self.assertIn("--cap-drop",args)
                self.assertIn("--security-opt",args)
                self.assertEqual(args[-1],"/app/autonomy_task.py")
                with self.assertRaises(FileExistsError):
                    d.create_args("btc-lab-"+"a"*32,code,"sha256:"+"b"*64,"lab_work")
        good=dict(version="lab-work-v1",status="ok",metrics={"count":1,"check":True},research_eligible=False)
        self.assertEqual(d.validate_work_report(good),good)
        for bad in ({**good,"metrics":{"rows":[1,2]}},{**good,"metrics":{"secret":"text"}},
                    {**good,"research_eligible":True},{**good,"metrics":{"x":float("nan")}}):
            with self.assertRaises(ValueError):
                d.validate_work_report(bad)


    def test_lab_work_rejects_hardlink_and_symlink(self):
        import os
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            market=root/"data"/"autonomous_sources"
            market.mkdir(parents=True)
            outside=root/"private.txt"
            outside.write_text("private fixture")
            link=market/"link"
            with patch.object(d,"ROOT",root):
                os.link(outside,link)
                with self.assertRaises(ValueError):
                    d.market_mounts()
                link.unlink()
                try:
                    link.symlink_to(outside)
                except OSError:
                    self.skipTest("Symlink creation unavailable")
                with self.assertRaises(ValueError):
                    d.market_mounts()

    def test_growing_repository_member_limit(self):
        commit="b"*40
        prefix="btc-lab-"+commit+"/"
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            z.writestr(prefix+"docker_unit_task.py","pass")
            z.writestr(prefix+"tests/test_example.py","pass")
            for i in range(510):
                z.writestr(prefix+"docs/file"+str(i)+".txt","x")
        with tempfile.TemporaryDirectory() as tmp, patch.object(d,"ROOT",Path(tmp)):
            code=Path(tmp)/"code"
            code.mkdir()
            d.unpack_code(buf.getvalue(),code,commit)
            self.assertTrue((code/"docs/file509.txt").is_file())
