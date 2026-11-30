"""Verify current OKX batch offline."""
import io
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from autonomy_okx_verify import run
if __name__=="__main__":
    suite=unittest.TestLoader().discover(str(Path(__file__).resolve().parent/"tests"),pattern="test_autonomy_okx_verify.py")
    t=unittest.TextTestRunner(stream=io.StringIO()).run(suite)
    if t.wasSuccessful():
        report=run()
        report["metrics"].update(tests_run=t.testsRun,test_failures=0,test_errors=0)
    else:
        report=dict(version="lab-work-v1",status="error",metrics=dict(tests_run=t.testsRun,test_failures=len(t.failures),test_errors=len(t.errors)),research_eligible=False)
    print("BTC_LAB_REPORT "+json.dumps(report,allow_nan=False),flush=True)
