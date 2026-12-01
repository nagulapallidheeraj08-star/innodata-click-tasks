"""Score a task from the exact test IDs in fail_to_pass.json and pass_to_pass.json."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

TESTS = Path(os.environ.get("TASK_TESTS", "/tests"))
REPO = Path(os.environ.get("TASK_REPO", "/click"))
LOGS = Path(os.environ.get("TASK_LOGS", "/logs/verifier"))

PLUGIN = '''
import json, os
results = {}
def pytest_runtest_logreport(report):
    old = results.get(report.nodeid)
    if report.failed:
        results[report.nodeid] = "failed"
    elif report.skipped and old != "failed":
        results[report.nodeid] = "skipped"
    elif report.when == "call" and old is None:
        results[report.nodeid] = "passed"
def pytest_sessionfinish(session):
    with open(os.environ["RESULTS_FILE"], "w") as f:
        json.dump(results, f)
'''

def key(nodeid):
    # Compare by file name + test name, so /tests/x.py and ../tests/x.py match.
    path, sep, rest = nodeid.partition("::")
    if Path(path).name.startswith("test_feature_"):
        path = Path(path).name
    return path + sep + rest

def run(targets, name):
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "recorder_plugin.py").write_text(PLUGIN)
        out = Path(tmp, "results.json")
        env = dict(os.environ, RESULTS_FILE=str(out),
                   PYTHONPATH=os.pathsep.join(filter(None, [tmp, os.environ.get("PYTHONPATH")])))
        with open(LOGS / f"{name}_output.txt", "w") as log:
            subprocess.run([sys.executable, "-m", "pytest", *targets, "-v", "--tb=short",
                            "-p", "recorder_plugin"], cwd=REPO, env=env,
                           stdout=log, stderr=subprocess.STDOUT)
        if not out.exists():
            sys.exit(f"{name}: pytest did not finish; no reward written")
        return {key(k): v for k, v in json.loads(out.read_text()).items()}

def load(filename):
    ids = json.loads((TESTS / filename).read_text())
    if not isinstance(ids, list) or not ids:
        sys.exit(f"{filename} must be a non-empty list of test IDs; no reward written")
    return {key(i) for i in ids}

LOGS.mkdir(parents=True, exist_ok=True)
(LOGS / "reward.txt").unlink(missing_ok=True)
f2p, p2p = load("fail_to_pass.json"), load("pass_to_pass.json")
if f2p & p2p:
    sys.exit("A test is in both lists; no reward written")

feature = run([str(p) for p in sorted(TESTS.glob("test_feature_*.py"))], "feature_test")
regression = run(["tests/"], "regression_test")

broken = sorted(i for i in p2p if regression.get(i, feature.get(i)) != "passed")
# fail_to_pass can also hold updated tests from the repo's own tests/ folder.
results = {**regression, **feature}
passed = sum(results.get(i) == "passed" for i in f2p)
reward = 0.0 if broken else passed / len(f2p)
(LOGS / "reward.txt").write_text(f"{reward:.4f}\n")
print(f"feature: {passed}/{len(f2p)}; broken regressions: {len(broken)}; reward: {reward:.4f}")
for i in broken[:20]:
    print("  broken:", i)
