#!/usr/bin/env python3
"""Check the pipeline's control flow with a scripted fake model.

No Docker, Harbor or real model is used: tests run in a local copy of Click, and
Harbor is imitated by running the packaged grader. This does NOT validate tasks.

  python3 selftest.py /path/to/clean/click-checkout   (needs pytest)
"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
import factory as f

CLICK = Path(sys.argv[1]).resolve()


def local_copy(tmp):
    repo = tmp / "click"
    shutil.copytree(CLICK, repo)
    f.reset(repo)
    return repo


class LocalSandbox:
    def run(self, patch=None, test_file=None):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            repo, here = local_copy(tmp), tmp / "factory"
            here.mkdir()
            if patch:
                (here / "patch.diff").write_text(patch)
            target = "tests/"
            if test_file:
                (here / "tests").mkdir()
                (here / "tests" / test_file[0]).write_text(test_file[1])
                target = str(tmp / "tests" / test_file[0])
            script = (f.PIPELINE / "runner.py").read_text()
            for old, new in (('Path("/factory")', f'Path("{here}")'), ('"/click"', f'"{repo}"'),
                             ('"/tests"', f'"{tmp}/tests"'),
                             ('PYTHONPATH="/tmp"', f'PYTHONPATH="{tmp}:{repo}/src"'),
                             ("/tmp/recorder_plugin.py", f"{tmp}/recorder_plugin.py"),
                             ("/tmp/results.json", f"{tmp}/results.json")):
                assert old in script, old
                script = script.replace(old, new)
            (tmp / "runner.py").write_text(script)
            p = subprocess.run([sys.executable, str(tmp / "runner.py"), target],
                               capture_output=True, text=True)
            return f.read_results(p)


def fake_harbor(task_dir, out_dir, attempts=3):
    """Run the packaged test.sh and grade.py on a local copy, once per agent."""
    summary = {}
    for agent in ("nop", "oracle"):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            repo = local_copy(tmp)
            shutil.copytree(task_dir / "tests", tmp / "tests")
            if agent == "oracle":
                f.sh(["git", "apply", str(task_dir / "solution" / "patch.diff")], cwd=repo)
            script = (tmp / "tests" / "test.sh").read_text()
            script = script.replace("cd /click", f"cd {repo}").replace("/tests/", f"{tmp}/tests/")
            script = script.replace("\npython ", f"\n{sys.executable} ")
            env = dict(os.environ, PYTHONPATH=f"{repo}/src", TASK_TESTS=str(tmp / "tests"),
                       TASK_REPO=str(repo), TASK_LOGS=str(tmp / "logs"))
            p = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True)
            line = p.stdout.splitlines()[0] if p.stdout else p.stderr[-300:]
            summary[agent] = [line] * attempts
    return summary


class FakeModel:
    name, calls, errors, seconds = "fake/scripted", 0, 0, 0.0

    def __init__(self, replies):
        self.replies, self.prompts = list(replies), []

    def ask(self, prompt):
        self.calls += 1
        self.prompts.append(prompt)
        return self.replies.pop(0)


SPEC = json.dumps({
    "slug": "bounded-banner-helper", "title": "Add a bounded banner helper",
    "summary": "Adds click.utils.make_banner to frame a heading for terminal output.",
    "interface": "click.utils.make_banner(text: str, width: int = 20) -> str",
    "requirements": [
        {"id": "R1", "type": "new", "text": "Return the text centred between '=' characters, padded to width."},
        {"id": "R2", "type": "new", "text": "Raise ValueError when width is smaller than len(text) + 2."},
        {"id": "R3", "type": "new", "text": "Strip surrounding whitespace from text before framing."}]})


def edit(search, replace):
    return f"=== FILE src/click/utils.py\n<<<<<<< SEARCH\n{search}=======\n{replace}>>>>>>> REPLACE\n"


ANCHOR = "def safecall"
SOURCE = (CLICK / "src/click/utils.py").read_text()
LINE = next(l for l in SOURCE.splitlines(True) if l.startswith("def _safecall") or l.startswith(ANCHOR))
GOOD = edit(LINE, '''def make_banner(text: str, width: int = 20) -> str:
    text = text.strip()
    if width < len(text) + 2:
        raise ValueError("width too small")
    return f" {text} ".center(width, "=")


''' + LINE)
BREAKS = edit(LINE, "del name_that_does_not_exist\n\n\n" + LINE)  # Click can't be imported
STRONG = '''```python
import click.utils
import pytest

def test_r1_centred():
    assert click.utils.make_banner("hi", 10) == "=== hi ==="

def test_r1_default_width():
    assert click.utils.make_banner("hi") == "======== hi ========"

def test_r2_too_small():
    with pytest.raises(ValueError):
        click.utils.make_banner("hello", 6)

def test_r2_smallest_allowed():
    assert click.utils.make_banner("hello", 7) == " hello "

def test_r3_strips():
    assert click.utils.make_banner("  hi  ", 10) == "=== hi ==="
```'''
WEAK = '''```python
import click.utils

def test_r1_returns_text():
    assert "hi" in click.utils.make_banner("hi", 10)

def test_r2_returns_string():
    assert isinstance(click.utils.make_banner("hi", 10), str)

def test_r3_keeps_text():
    assert "hi" in click.utils.make_banner("  hi  ", 10)
```'''


def scenario(name, replies, base, existing=None, attempts=4, harbor=fake_harbor):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        repo = local_copy(tmp)
        (tmp / "run").mkdir()
        (tmp / "out").mkdir()
        model = FakeModel(replies)
        factory = f.Factory(model, LocalSandbox(), repo, tmp / "run", tmp / "out",
                            harbor=harbor, max_attempts=attempts)
        ok = factory.make_task("files", dict(existing or {}), base)
        factory.report(1, int(ok))
        reasons = [r.get("reason", r["outcome"]) for r in factory.records]
        report = (tmp / "run" / "report.md").read_text()
        print(f"{name}: accepted={ok} {reasons}")
        for r in factory.records:
            if r["outcome"] == "error":
                print(r["detail"])
        return ok, reasons, factory.records, model, report


base, _ = LocalSandbox().run()
print("base:", {s: list(base.values()).count(s) for s in set(base.values())})

ok, why, rec, model, report = scenario("accept after repairs", [
    SPEC, STRONG, "no blocks here", BREAKS, GOOD], base)
assert ok and why[-1] == "accepted", why
assert why == ["apply", "regression", "accepted"], why
assert "def make_banner" not in model.prompts[1], "test writer must not see the solution"
print(report[report.index("## bounded"):])
print("harbor stand-in:", rec[-1]["harbor"]["nop"][0], "|", rec[-1]["harbor"]["oracle"][0])
print("mutants:", [(m["change"], m["killed"]) for m in rec[-1]["mutants"]])

ok, why, *_ = scenario("weak tests are rejected, then replaced", [SPEC, WEAK, GOOD, STRONG], base)
assert ok and why == ["weak_tests", "accepted"], why

ok, why, *_ = scenario("duplicate is rejected", [SPEC, SPEC], base,
                       existing={"older-task": f.spec_text(json.loads(SPEC))}, attempts=2)
assert not ok and why == ["duplicate", "duplicate"], why

missing = STRONG.replace("test_r3_strips", "test_r1_strips")
ok, why, *_ = scenario("untested requirement is rejected", [SPEC, missing, GOOD], base, attempts=1)
assert not ok and why == ["coverage"], why

bad = lambda *a, **k: {"nop": ["x"] * 3, "oracle": ["x"] * 3}
ok, why, *_ = scenario("bad Harbor result is rejected", [SPEC, STRONG, GOOD], base, harbor=bad)
assert not ok and why == ["harbor"], why

# Regressions found by reviewing the first real run
for snippet in ('import click\nx = click.echo.__doc__\n', 'x = f.__annotations__\n',
                'x = p.annotation\n', 'from click import _compat\n', 'import click\nclick._compat\n',
                'x = vars(m)\n', 'x = f._file\n', 'import inspect\ninspect.getsource(f)\n'):
    try:
        f.parse_tests(f"```python\n{snippet}```")
        raise AssertionError("should be refused: " + snippet)
    except f.StageFailure as e:
        assert e.kind == "tests_inspect_code", e
f.parse_tests(STRONG)
sample = '''import os
class A:
    """Doc
    more doc"""
    x: int
    y: int = 1
    def go(
        self,
        flag: bool = False,
    ) -> None:
        """Doc."""
        # comment
        if flag:
            self.y = 2
        else:
            raise ValueError(
                "no")
'''
assert f.behaviour_lines(sample) == {6, 13, 14, 16, 17}, f.behaviour_lines(sample)
changes = dict(f.line_mutations('    raise ValueError("x=True or y")\n'))
assert not any(k.startswith("replace") for k in changes), changes
changes = dict(f.line_mutations('    ok = name == "a == b" and True\n'))
assert changes["replace '=='"] == '    ok = name != "a == b" and True', changes
picked = f.spread_sample([[i] for i in range(40)], 12)
assert len(set(picked)) == 12 and picked[0] == 0 and picked[-1] == 39, picked

# Neither writer may be shown the other's code after a failure
ok, why, rec, model, _ = scenario("weak-test feedback has no solution code",
                                  [SPEC, WEAK, GOOD, STRONG], base)
retry = model.prompts[-1].split("Current source before the change")[0]
assert ok and "went undetected" in retry
for line in ("text.strip()", 'center(width', "width < len(text)", "width too small"):
    assert line not in retry, line
wrong = STRONG.replace('== "=== hi ==="\n\ndef test_r1_default', '== "SECRET-EXPECTED"\n    marker_comment = 1\n\ndef test_r1_default')
ok, why, rec, model, _ = scenario("failure feedback has no test source", [SPEC, wrong, GOOD, GOOD], base, attempts=2)
assert why == ["feature_fail", "feature_fail"], why
assert "marker_comment" not in model.prompts[-1]
retry = model.prompts[-1].split("SEARCH text must appear")[1].split("-----")[0]
assert "failed hidden checks for: R1." in retry, retry
for leak in ("SECRET-EXPECTED", "test_r1", "test_feature", "AssertionError", "\nE "):
    assert leak not in retry, leak

# A test that needs an unstated attribute must not teach it to the solution writer
hidden = STRONG.replace("def test_r2_too_small():", """def test_r2_unstated_attribute():
    assert click.utils.make_banner.secret_flag

def test_r2_too_small():""")
ok, why, rec, model, _ = scenario("unstated requirement is not leaked, tests are redone",
                                  [SPEC, hidden, GOOD, GOOD, STRONG], base)
assert ok and why == ["feature_fail", "feature_fail", "accepted"], why
assert "secret_flag" not in model.prompts[3], "solution retry must not see the hidden name"
assert "secret_flag" in model.prompts[4], "test writer is told which of its tests failed"

# A requirement about unchanged behaviour is covered by a test that always passes
with_kept = json.loads(SPEC)
with_kept["requirements"].append({"id": "R4", "type": "unchanged", "text": "click.style stays the same."})
KEPT = STRONG.replace("def test_r3_strips", """def test_r4_style_same():
    import click
    assert click.style("a") == "a\\x1b[0m"

def test_r3_strips""")
ok, why, rec, model, report = scenario("unchanged requirement can be covered",
                                       [json.dumps(with_kept), KEPT, GOOD], base, attempts=1)
assert ok and why == ["accepted"], why
assert "unchanged behaviour: R4." in model.prompts[1]
assert "R4 (unchanged behaviour" in report and "test_r4_style_same" in report
ok, why, rec, *_ = scenario("unchanged requirement still needs a test",
                            [json.dumps(with_kept), STRONG, GOOD], base, attempts=1)
assert why == ["coverage"] and "no test at all" in rec[0]["detail"], why
# A new requirement with only an always-passing test is still rejected
as_new = json.loads(json.dumps(with_kept))
as_new["requirements"][3]["type"] = "new"
ok, why, *_ = scenario("new requirement needs a failing-first test",
                       [json.dumps(as_new), KEPT, GOOD], base, attempts=1)
assert why == ["coverage"], why
too_few = json.loads(SPEC)
too_few["requirements"][2]["type"] = "unchanged"
for bad_spec in (json.dumps(too_few), SPEC.replace('"type": "new", ', "", 1)):
    try:
        f.parse_spec(bad_spec)
        raise AssertionError("spec should be refused")
    except f.StageFailure as e:
        assert e.kind == "bad_spec"

# A model that restarts its answer mid-block: keep the complete block
restarted = "```python\ndef test_r1_cut():\n\n```python\ndef test_r1_full():\n    assert True\n```"
assert f.parse_tests(restarted) == "def test_r1_full():\n    assert True\n"
try:
    f.parse_tests("```python\ndef test_r1_unclosed():\n    assert True\n")
    raise AssertionError("unclosed block should be refused")
except f.StageFailure:
    pass

# Reply parsing and safety checks
events = '{"type":"step_start"}\n{"type":"text","part":{"id":"a","text":"{\\"ok\\": true}"}}\n'
assert f.parse_events(events, 0) == '{"ok": true}'
for bad_events in ('{"type":"error","error":{"message":"ECONNRESET"}}', ""):
    try:
        f.parse_events(bad_events, 0)
        raise AssertionError("expected ModelError")
    except f.ModelError:
        pass
with tempfile.TemporaryDirectory() as tmp:
    repo = local_copy(Path(tmp))
    for path in ("tests/test_utils.py", "src/click/../../tests/x.py", "/etc/passwd"):
        try:
            f.apply_edits(repo, f"=== FILE {path}\n<<<<<<< SEARCH\n=======\nx\n>>>>>>> REPLACE\n")
            raise AssertionError("edit should be refused: " + path)
        except f.StageFailure:
            pass
try:
    f.parse_events('{"type":"tool_use","part":{"tool":"bash"}}\n' + events, 0)
    raise AssertionError("tool use should be refused")
except f.ModelError:
    pass
with tempfile.TemporaryDirectory() as tmp:
    src, dst = Path(tmp, "a/nop/job/trial/verifier"), Path(tmp, "b")
    src.mkdir(parents=True)
    (src / "reward.txt").write_text("0")
    (src / "config.json").write_text("{}")
    f.keep_evidence(Path(tmp, "a"), dst)
    assert [p.name for p in dst.rglob("*") if p.is_file()] == ["reward.txt"]
print("ALL SELF-TESTS PASSED")
