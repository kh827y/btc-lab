"""Run the existing unit suite in the isolated test container, never on host."""
import json
import os
import sys
import time
import unittest

sys.path.insert(0,"/app")

def run():
    started=time.monotonic()
    suite=unittest.defaultTestLoader.discover("/app/tests",top_level_dir="/app/tests")
    result=unittest.TextTestRunner(stream=sys.stdout,verbosity=1).run(suite)
    return {"version":"docker-unit-v1","status":"ok" if result.wasSuccessful() and result.testsRun>0 else "error",
            "tests_run":result.testsRun,"failures":len(result.failures),"errors":len(result.errors),
            "skipped":len(result.skipped),"unexpected_successes":len(result.unexpectedSuccesses),
            "failed_tests":[str(test)[:240] for test,_ in (result.failures+result.errors)][:30],
            "elapsed_seconds":round(time.monotonic()-started,3)}

if __name__=="__main__":
    # Docker multiplexes stdout and stderr independently. Even after Python
    # finishes writing stderr, Docker may deliver that frame after the report.
    # Merge descriptors in the isolated process before discovery/testing;
    # retain strict host parsing and the existing report format.
    sys.stdout.flush()
    sys.stderr.flush()
    os.dup2(1,2)
    report=run()
    sys.stderr.flush()
    sys.stdout.flush()
    print("BTC_LAB_REPORT "+json.dumps(report,ensure_ascii=True,allow_nan=False),flush=True)
