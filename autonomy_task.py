"""Run consolidated read-only source inventory."""
import io
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from autonomy_source_inventory import run
if __name__=="__main__":
    suite=unittest.TestLoader().discover(str(Path(__file__).resolve().parent/"tests"),pattern="test_autonomy_source_inventory.py")
    t=unittest.TextTestRunner(stream=io.StringIO()).run(suite)
    if not t.wasSuccessful():
        report=dict(version="lab-work-v1",status="error",metrics=dict(tests_run=t.testsRun,test_failures=len(t.failures),test_errors=len(t.errors)),research_eligible=False)
    else:
        report=run()
        report["metrics"].update(tests_run=t.testsRun,test_failures=0,test_errors=0)
    print("BTC_LAB_REPORT "+json.dumps(report,allow_nan=False),flush=True)
