"""Runs inside the container: apply a patch (optional), run pytest, print results."""
import json, os, shutil, subprocess, sys
from pathlib import Path

HERE = Path("/factory")
RECORDER = '''
import json, os
results, details = {}, {}
def pytest_runtest_logreport(report):
    old = results.get(report.nodeid)
    if report.failed:
        results[report.nodeid] = "failed"
        details[report.nodeid] = str(report.longrepr)[-1200:]
    elif report.skipped and old != "failed":
        results[report.nodeid] = "skipped"
    elif report.when == "call" and old is None:
        results[report.nodeid] = "passed"
def pytest_collectreport(report):
    if report.failed:
        details["collection:" + report.nodeid] = str(report.longrepr)[-1200:]
def pytest_sessionfinish(session):
    with open("/tmp/results.json", "w") as f:
        json.dump({"results": results, "details": details}, f)
'''

if (HERE / "patch.diff").exists():
    subprocess.run(["git", "apply", str(HERE / "patch.diff")], cwd="/click", check=True)
if (HERE / "tests").exists():
    shutil.copytree(HERE / "tests", "/tests", dirs_exist_ok=True)
Path("/tmp/recorder_plugin.py").write_text(RECORDER)
env = dict(os.environ, PYTHONPATH="/tmp")
run = subprocess.run([sys.executable, "-m", "pytest", *sys.argv[1:], "-q", "-p", "recorder_plugin"],
                     cwd="/click", env=env, capture_output=True, text=True, timeout=600)
out = Path("/tmp/results.json")
if out.exists():
    print("FACTORY_RESULTS " + out.read_text())
else:  # for example, the patched package can't be imported: report no passing tests
    tail = (run.stdout + run.stderr)[-1500:]
    print("FACTORY_RESULTS " + json.dumps({"results": {}, "details": {"collection:startup": tail}}))
