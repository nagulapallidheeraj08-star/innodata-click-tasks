#!/usr/bin/env python3
"""Coding Task Factory: generate, validate and package feature tasks for pallets/click.

A model drafts each specification, reference solution and test file in separate
calls. Code decides what is accepted. Standard library only.

  python3 factory.py check-model --model PROVIDER/MODEL
  python3 factory.py prepare
  python3 factory.py run --model PROVIDER/MODEL --count 1
"""
import argparse, ast, json, os, re, shutil, subprocess, sys, tempfile, time
from datetime import datetime
from pathlib import Path

PIPELINE = Path(__file__).resolve().parent
ROOT = PIPELINE.parent
TEMPLATES = PIPELINE / "templates"
BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
REPO_URL = "https://github.com/pallets/click"
IMAGE = "click-factory-base"

# Each accepted task must come from a different area.
AREAS = {
    "testing": ("the CliRunner testing utilities", ["src/click/testing.py"]),
    "types": ("parameter types and value conversion", ["src/click/types.py"]),
    "completion": ("shell completion", ["src/click/shell_completion.py"]),
    "terminal": ("terminal interaction: prompts, progress bars, styling", ["src/click/termui.py"]),
    "files": ("file and output utilities", ["src/click/utils.py"]),
    "help": ("help page layout and formatting", ["src/click/formatting.py", "src/click/core.py"]),
    "errors": ("usage errors and how they are reported", ["src/click/exceptions.py"]),
}

PLAN_PROMPT = """You are designing ONE small coding task on the Python library Click.
Area: {area}. The current source of that area is below.

Propose a NEW feature or a new opt-in behaviour. Rules:
- Not a bug fix. It must not exist in the source below.
- Opt-in only: no existing output, default value, signature meaning or dictionary
  returned by existing methods may change. All existing tests must still pass.
- Needs real logic (roughly 10 to 80 changed lines), not a single attribute or alias.
- Testable offline, on Linux, without a real terminal, network or credentials.
- 3 to 6 requirements. Each is observable through the public API and unambiguous.
- Give each requirement a "type". "new": behaviour the current code does not have.
  "unchanged": existing behaviour that must stay the same and can be checked using
  only what the current code already offers. At least 3 must be "new".
- Different from these tasks, which already exist: {avoid}

Reply with ONLY a JSON object:
{{"slug": "lowercase-words-with-hyphens",
  "title": "short title",
  "summary": "2-4 sentences: what a user gains",
  "interface": "exact new names, signatures, defaults, return values and error types",
  "requirements": [{{"id": "R1", "type": "new", "text": "..."}}]}}
{feedback}
{sources}"""

SOLUTION_PROMPT = """Implement the task below in the Python library Click.

{instruction}

Reply ONLY with edit blocks in exactly this format, one block per change:

=== FILE src/click/example.py
<<<<<<< SEARCH
lines copied exactly from the current file
=======
replacement lines
>>>>>>> REPLACE

SEARCH text must appear exactly once in the file, including indentation.
Edit only files under src/click/. Do not write tests.
{feedback}
{sources}"""

TEST_PROMPT = """Write pytest tests for the task below in the Python library Click.
You have not seen any implementation. Test only what the instruction states.

{instruction}

Rules:
- Reply with ONLY one Python code block containing a complete test file.
- Name every test test_r<number>_<description>; the number is the requirement it checks.
- Requirements that describe unchanged behaviour: {unchanged}. Their tests use only
  what already exists and pass both before and after the change. Do not try to make
  them fail. Every other requirement needs a test that fails before the change.
- Cover every requirement, including edge cases, with exact assertions. A wrong or
  partial implementation must fail at least one test.
- Test behaviour only, through the public API. Any correct implementation must pass.
  Never check docstrings, type annotations, source code, private names or class layout.
- Use only names, attributes and behaviour that the instruction states or that
  already exist in the source below. Do not assume an attribute on an existing class.
- Access new names inside test functions (for example click.new_name), not in imports.
- No network, real terminal, sleeping or files outside tmp_path.
{feedback}
Current source before the change:
{sources}"""


class ModelError(Exception):
    pass


class StageFailure(Exception):
    """A candidate failed a check. `redo` says which model call to repeat."""
    def __init__(self, kind, redo, message):
        super().__init__(f"{kind}: {message}")
        self.kind, self.redo, self.message = kind, redo, message


def say(text):
    print(f"[{datetime.now():%H:%M:%S}] {text}", flush=True)


def sh(cmd, cwd=None, check=True, timeout=900):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    if check and p.returncode:
        raise RuntimeError(f"command failed: {' '.join(map(str, cmd))}\n{(p.stderr or p.stdout)[-2000:]}")
    return p


# ---------------------------------------------------------------- model

class OpenCodeModel:
    def __init__(self, model, timeout=600, retries=3):
        self.name, self.timeout, self.retries = model, timeout, retries
        self.calls, self.seconds, self.errors = 0, 0.0, 0

    def ask(self, prompt):
        last = None
        for attempt in range(self.retries):
            self.calls += 1
            start = time.time()
            try:
                return self._once(prompt)
            except (ModelError, subprocess.TimeoutExpired) as e:
                last = e
                self.errors += 1
                say(f"  model call failed ({str(e)[:200]})")
                if attempt + 1 < self.retries:
                    time.sleep(20 * (attempt + 1))
            finally:
                self.seconds += time.time() - start
        raise ModelError(f"model failed {self.retries} times: {last}")

    def _once(self, prompt):
        # Run in an empty folder without --auto. OpenCode's own permission settings still
        # apply, so a reply that used any tool other than file reading is thrown away.
        with tempfile.TemporaryDirectory() as tmp:
            tmp = str(Path(tmp).resolve())
            request = Path(tmp, "request.txt")
            request.write_text(prompt, encoding="utf-8")
            p = subprocess.run(
                ["opencode", "run", "--standalone", "-m", self.name, "--format", "json",
                 "-f", str(request),
                 "Follow the instructions in the attached file. Reply in text. Do not use tools."],
                # Some programs take their folder from PWD, which cwd= does not update.
                cwd=tmp, env={**os.environ, "PWD": tmp}, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                timeout=self.timeout)
        return parse_events(p.stdout, p.returncode, p.stderr)


def parse_events(stdout, returncode, stderr=""):
    texts = {}
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "error":
            raise ModelError(str(event.get("error", {}).get("message", event))[:500])
        if event.get("type") == "tool_use":
            tool = event.get("part", {}).get("tool", "unknown")
            if tool != "read":
                raise ModelError(f"the model used the '{tool}' tool; reply discarded")
        if event.get("type") == "text":
            part = event.get("part", {})
            texts[part.get("id", len(texts))] = part.get("text", "")
    if returncode or not "".join(texts.values()).strip():
        raise ModelError(f"no reply (exit code {returncode}): {stderr[-300:]}")
    return "\n".join(texts.values())


# ---------------------------------------------------------------- parsing

def parse_spec(reply):
    try:
        spec = json.loads(reply[reply.index("{"):reply.rindex("}") + 1])
        assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+){1,8}", spec["slug"]), "bad slug"
        assert all(isinstance(spec[k], str) and spec[k].strip()
                   for k in ("title", "summary", "interface")), "empty field"
        reqs = spec["requirements"]
        assert 3 <= len(reqs) <= 6, "need 3 to 6 requirements"
        assert [r["id"] for r in reqs] == [f"R{i}" for i in range(1, len(reqs) + 1)], "ids must be R1, R2, ..."
        assert all(r["text"].strip() for r in reqs), "empty requirement"
        assert all(r["type"] in ("new", "unchanged") for r in reqs), 'type must be "new" or "unchanged"'
        assert sum(r["type"] == "new" for r in reqs) >= 3, "need at least 3 new requirements"
    except (ValueError, KeyError, TypeError, AssertionError) as e:
        raise StageFailure("bad_spec", "spec", f"invalid specification: {e}")
    return spec


EDIT = re.compile(r"^=== FILE (\S+)[ \t]*\n<{7} SEARCH\n(.*?)^={7}\n(.*?)^>{7} REPLACE[ \t]*$",
                  re.S | re.M)


def apply_edits(repo, reply):
    """Apply edit blocks to a clean checkout and return the resulting git diff."""
    reset(repo)
    edits = EDIT.findall(reply)
    if not edits:
        raise StageFailure("apply", "solution", "no edit blocks in the required format")
    for name, search, replacement in edits:
        path = (repo / name).resolve()
        if not name.startswith("src/click/") or not path.is_relative_to((repo / "src/click").resolve()):
            raise StageFailure("apply", "solution", f"edits outside src/click/ are not allowed: {name}")
        if not path.exists():
            if search.strip():
                raise StageFailure("apply", "solution", f"file does not exist: {name}")
            path.write_text(replacement, encoding="utf-8")
            continue
        text = path.read_text(encoding="utf-8")
        if not search or text.count(search) != 1:
            raise StageFailure("apply", "solution",
                               f"SEARCH must match exactly once in {name}; it matched "
                               f"{text.count(search) if search else 0} times:\n{search[:600]}")
        path.write_text(text.replace(search, replacement), encoding="utf-8")
    sh(["git", "add", "-A", "src"], cwd=repo)
    diff = sh(["git", "diff", "--cached", "--no-color"], cwd=repo).stdout
    if not diff.strip():
        raise StageFailure("apply", "solution", "the edits changed nothing")
    return diff


def unchanged_ids(spec):
    return [r["id"] for r in spec["requirements"] if r.get("type") == "unchanged"]


def code_blocks(reply):
    """Complete fenced code blocks.

    A new "```python" line inside an open block means the model abandoned that
    block and started again, so the unfinished one is dropped.
    """
    blocks, current = [], None
    for line in reply.splitlines():
        fence = re.match(r"```[ \t]*([A-Za-z0-9]*)[ \t]*$", line)
        if fence and fence.group(1) in ("python", "py"):
            current = []
        elif fence and not fence.group(1):
            if current is None:
                current = []
            else:
                blocks.append("".join(l + "\n" for l in current))
                current = None
        elif current is not None:
            current.append(line)
    return blocks


def parse_tests(reply):
    blocks = code_blocks(reply)
    if not blocks:
        raise StageFailure("bad_tests", "tests", "no Python code block in the reply")
    code = max(blocks, key=len)
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        raise StageFailure("bad_tests", "tests", f"syntax error: {e}")
    if found := implementation_checks(tree):
        raise StageFailure("tests_inspect_code", "tests",
                           "tests must check behaviour through the public API only. Remove: "
                           + ", ".join(found))
    return code


# Ways a test can look at how code is written instead of what it does.
SOURCE_ATTRS = {"__doc__", "__annotations__", "__dict__", "__code__", "annotation",
                "return_annotation"}
SOURCE_CALLS = {"getsource", "getsourcelines", "getdoc", "getmembers", "get_type_hints",
                "get_annotations", "getfullargspec", "vars"}


def implementation_checks(tree):
    """Names in a test file that inspect source details or private parts. A screen, not a proof."""
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            private = node.attr.startswith("_") and not node.attr.endswith("__")
            if node.attr in SOURCE_ATTRS | SOURCE_CALLS or private:
                found.add("." + node.attr)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in SOURCE_CALLS:
                found.add(node.func.id + "()")
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            module = getattr(node, "module", None) or ""
            for alias in node.names:
                full = f"{module}.{alias.name}" if module else alias.name
                if full.startswith("click") and any(p.startswith("_") for p in full.split(".")):
                    found.add("import " + full)
    return sorted(found)


# ---------------------------------------------------------------- novelty

def words(text):
    stop = set("the a an and or of to in is are be with for on that this when it as by must "
               "should new click add support value values option options command".split())
    return {w for w in re.findall(r"[a-z_]{3,}", text.lower()) if w not in stop}


def spec_text(spec):
    return " ".join([spec["title"], spec["summary"], spec["interface"],
                     *(r["text"] for r in spec["requirements"])])


def most_similar(text, others):
    """Word-overlap (Jaccard) score against each existing task. A rough screen only."""
    a, best = words(text), (0.0, None)
    for name, other in others.items():
        b = words(other)
        score = len(a & b) / len(a | b) if a | b else 0.0
        if score > best[0]:
            best = (score, name)
    return best


def render_instruction(spec):
    reqs = "\n".join(f"- **{r['id']}** {r['text']}" for r in spec["requirements"])
    return (f"# {spec['title']}\n\n{spec['summary']}\n\n## Interface\n\n{spec['interface']}\n\n"
            f"## Requirements\n\n{reqs}\n\nThis is the Click repository, in `/click`. "
            "Behaviour that you are not asked to change must stay the same, and the existing "
            "tests must keep passing. Changes to existing tests are discarded before grading.\n")


# ---------------------------------------------------------------- sandbox

def nodekey(nodeid):
    path, sep, rest = nodeid.partition("::")
    if Path(path).name.startswith("test_feature_"):
        path = Path(path).name
    return path + sep + rest


class DockerSandbox:
    def __init__(self, work):
        self.work = work

    def build(self, rebuild=False):
        if not rebuild and sh(["docker", "image", "inspect", IMAGE], check=False).returncode == 0:
            return
        say("building the base image (needs network)")
        sh(["docker", "build", "-t", IMAGE, str(TEMPLATES)], timeout=1800)

    def run(self, patch=None, test_file=None):
        """Run the feature test file if given, otherwise Click's own test suite."""
        with tempfile.TemporaryDirectory(dir=self.work) as tmp:
            tmp = Path(tmp)
            shutil.copy(PIPELINE / "runner.py", tmp / "runner.py")
            if patch:
                (tmp / "patch.diff").write_text(patch, encoding="utf-8")
            target = "tests/"
            if test_file:
                (tmp / "tests").mkdir()
                (tmp / "tests" / test_file[0]).write_text(test_file[1], encoding="utf-8")
                target = f"/tests/{test_file[0]}"
            p = sh(["docker", "run", "--rm", "--network", "none", "-v", f"{tmp}:/factory:ro",
                    IMAGE, "python", "/factory/runner.py", target], check=False)
        return read_results(p)


def read_results(p):
    for line in p.stdout.splitlines():
        if line.startswith("FACTORY_RESULTS "):
            data = json.loads(line.split(" ", 1)[1])
            return ({nodekey(k): v for k, v in data["results"].items()},
                    {nodekey(k): v for k, v in data["details"].items()})
    raise RuntimeError(f"test run produced no results: {(p.stderr or p.stdout)[-1500:]}")


def run_harbor(task_dir, out_dir, attempts=3):
    """Return {"nop": [...], "oracle": [...]} with the first grader line of each trial."""
    summary = {}
    for agent in ("nop", "oracle"):
        out = out_dir / agent
        sh(["harbor", "run", "-p", str(task_dir), "-a", agent, "-k", str(attempts),
            "-o", str(out), "--no-delete", "-y"], check=False, timeout=3600)
        summary[agent] = [f.read_text().splitlines()[0]
                          for f in sorted(out.glob("*/*/verifier/test-stdout.txt"))
                          if f.read_text().strip()]
    return summary


def keep_evidence(source, target):
    """Copy the small Harbor result files into the run folder."""
    names = {"result.json", "reward.txt", "test-stdout.txt", "exception.txt",
             "feature_test_output.txt", "regression_test_output.txt"}
    if source.resolve() == target.resolve():
        return
    for f in source.rglob("*"):
        if f.name in names and f.is_file():
            (target / f.relative_to(source)).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, target / f.relative_to(source))


def harbor_ok(summary, n_f2p, attempts=3):
    expected = {"nop": f"feature: 0/{n_f2p}; broken regressions: 0; reward: 0.0000",
                "oracle": f"feature: {n_f2p}/{n_f2p}; broken regressions: 0; reward: 1.0000"}
    return all(summary.get(a) == [line] * attempts for a, line in expected.items())


# ---------------------------------------------------------------- mutation testing

def added_lines(patch):
    """(file, line number in the patched file) for every added line."""
    found, path, number = [], None, 0
    for line in patch.splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@"):
            number = int(re.search(r"\+(\d+)", line).group(1))
        elif line.startswith("+") and path:
            found.append((path, number))
            number += 1
        elif line.startswith(" "):
            number += 1
    return found


STRING = re.compile(r'''\'(?:\\.|[^\'\\])*\'|"(?:\\.|[^"\\])*"''')


def line_mutations(line):
    body = line.rstrip("\n")
    indent = body[:len(body) - len(body.lstrip())]
    code = body.strip()
    m = re.match(r"(if|elif|while) (.+):$", code)
    if m:
        yield "negate condition", f"{indent}{m[1]} not ({m[2]}):"
    for old, new in ((" == ", " != "), (" != ", " == "), (" and ", " or "), (" or ", " and "),
                     ("True", "False"), ("False", "True"), (" not ", " "), (" + ", " - "),
                     (" >= ", " > "), (" <= ", " < "), (" > ", " >= "), (" < ", " <= ")):
        # Look outside string literals only: changing a message's wording is not a fault.
        at = STRING.sub(lambda s: "\0" * len(s[0]), code).find(old)
        if at >= 0:
            yield f"replace {old.strip()!r}", indent + code[:at] + new + code[at + len(old):]
    if code.startswith("return ") and code != "return None":
        yield "return None", indent + "return None"
    yield "remove line", indent + "pass"
    yield "delete line", ""


def behaviour_lines(source):
    """Line numbers of statements that do something when the code runs. Leaves out
    docstrings, comments, bare annotations, signatures, class headers and imports."""
    lines = set()

    def visit(body):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                visit(node.body)
                continue
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.Pass, ast.Global, ast.Nonlocal)):
                continue
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                continue  # docstring or other bare constant
            if isinstance(node, ast.AnnAssign) and node.value is None:
                continue
            blocks = [getattr(node, k, []) for k in ("body", "orelse", "finalbody")]
            blocks += [h.body for h in getattr(node, "handlers", [])]
            blocks += [c.body for c in getattr(node, "cases", [])]
            if any(blocks):  # compound statement: its first line, then what is inside
                lines.add(node.lineno)
                for block in blocks:
                    visit(block)
            else:
                lines.update(range(node.lineno, node.end_lineno + 1))

    visit(ast.parse(source).body)
    return lines


def make_mutants(repo, patch, limit):
    """Up to `limit` mutants of the solution that still compile, spread across its lines."""
    per_line = []
    for name, number in added_lines(patch):
        reset(repo)
        apply_patch(repo, patch)
        source = (repo / name).read_text(encoding="utf-8")
        lines = source.splitlines(keepends=True)
        code = lines[number - 1].strip()
        if (not name.endswith(".py") or not code or code.startswith("#")
                or number not in behaviour_lines(source)):
            continue
        options = []
        for label, new in line_mutations(lines[number - 1]):
            changed = lines.copy()
            changed[number - 1] = new + "\n" if new else ""
            try:
                compile("".join(changed), name, "exec")
            except SyntaxError:
                continue
            (repo / name).write_text("".join(changed), encoding="utf-8")
            sh(["git", "add", "-A", "src"], cwd=repo)
            diff = sh(["git", "diff", "--cached", "--no-color"], cwd=repo).stdout
            (repo / name).write_text(source, encoding="utf-8")
            options.append({"file": name, "line": number, "change": label, "code": code, "patch": diff})
            if label.startswith("remove") or label.startswith("delete"):
                break
        if options:
            per_line.append(options)
    reset(repo)
    return spread_sample(per_line, limit)


def spread_sample(per_line, limit):
    """Pick up to `limit` mutants, evenly spaced from the first changed line to the last."""
    if len(per_line) > limit:
        step = (len(per_line) - 1) / max(limit - 1, 1)
        return [per_line[round(i * step)][0] for i in range(limit)]
    chosen, depth = [], 0
    while len(chosen) < limit and any(len(o) > depth for o in per_line):
        chosen += [o[depth] for o in per_line if len(o) > depth]
        depth += 1
    return chosen[:limit]


def reset(repo):
    sh(["git", "reset", "-q", "--hard", BASE_COMMIT], cwd=repo)
    sh(["git", "clean", "-qfd"], cwd=repo)


def apply_patch(repo, patch):
    with tempfile.NamedTemporaryFile("w", suffix=".diff", delete=False, encoding="utf-8") as f:
        f.write(patch)
    try:
        sh(["git", "apply", f.name], cwd=repo)
    finally:
        Path(f.name).unlink()


# ---------------------------------------------------------------- validation

def error_lines(traceback):
    """Only pytest's error summary lines (they start with "E "), not source code."""
    return "\n".join(line[:300] for line in traceback.splitlines() if line.startswith("E "))[:600]


def blind_feedback(requirements):
    """What the solution writer learns from failed feature tests: requirement IDs only.

    Test names or errors would let it copy behaviour the instruction never states,
    which would hide an unfair test.
    """
    which = ", ".join(requirements) or "one or more requirements"
    return ("\nA previous solution failed hidden checks for: " + which + ".\n"
            "Reread the instruction and handle every case it states.\n")


def validate(sandbox, base_suite, spec, patch, test_name, code):
    """Build both test lists from real runs. Each side runs twice to catch unstable tests."""
    runs = {}
    for label, p in (("base", None), ("patched", patch)):
        first = sandbox.run(patch=p, test_file=(test_name, code))
        second = sandbox.run(patch=p, test_file=(test_name, code))
        if first[0] != second[0]:
            raise StageFailure("flaky", "tests", f"results differ between two {label} runs")
        runs[label] = first
    suite, suite_details = sandbox.run(patch=patch)
    broken = sorted(i for i, r in base_suite.items() if r == "passed" and suite.get(i) != "passed")
    if broken:
        detail = "\n".join(f"{i}\n{suite_details.get(i, '')}" for i in broken[:5])
        detail += "".join(f"\n{v}" for k, v in suite_details.items() if k.startswith("collection:"))[:1500]
        raise StageFailure("regression", "solution",
                           f"{len(broken)} existing tests no longer pass:\n{detail}")
    if sandbox.run(patch=patch)[0] != suite:
        raise StageFailure("flaky", "solution", "existing test results differ between two runs")

    (base, _), (after, details) = runs["base"], runs["patched"]
    failed = sorted(i for i, r in after.items() if r != "passed")
    if failed or not after:
        # Tracebacks contain test or solution code, which the other writer must not see.
        message = "\n".join(f"{i}\n{error_lines(details.get(i, ''))}" for i in failed[:5])
        if not after:
            message = "no tests ran\n" + "\n".join(error_lines(v) for v in details.values())
        error = StageFailure("feature_fail", "either", message[:2500])
        error.details = {i: details.get(i, "") for i in failed[:10]} or details
        numbers = {m.group(1) for i in failed
                   if (m := re.match(r"test_r(\d+)_", i.split("::")[-1]))}
        error.requirements = [f"R{n}" for n in sorted(numbers, key=int)]
        raise error
    f2p = sorted(i for i in after if base.get(i) != "passed")
    guards = sorted(i for i in after if base.get(i) == "passed")
    trace = {}
    for req in spec["requirements"]:
        number = req["id"][1:]
        # New behaviour needs a test that fails first; unchanged behaviour cannot have one.
        pool = f2p + guards if req.get("type") == "unchanged" else f2p
        trace[req["id"]] = [i for i in pool
                            if re.match(rf"test_r{number}_", i.split("::")[-1])]
    missing = [r for r, ids in trace.items() if not ids]
    if missing:
        kept = [r for r in missing if r in unchanged_ids(spec)]
        new = [r for r in missing if r not in kept]
        problems = []
        if new:
            problems.append("no test that fails before the change and passes after it for: "
                            + ", ".join(new))
        if kept:
            problems.append("no test at all for unchanged behaviour: " + ", ".join(kept))
        raise StageFailure("coverage", "tests", "; ".join(problems))
    p2p = sorted([i for i, r in base_suite.items() if r == "passed"] + guards)
    return f2p, p2p, trace


def mutation_test(repo, sandbox, patch, test_name, code, limit, threshold):
    results = []
    for mutant in make_mutants(repo, patch, limit):
        outcome, _ = sandbox.run(patch=mutant.pop("patch"), test_file=(test_name, code))
        killed = not outcome or any(r != "passed" for r in outcome.values())
        results.append({**mutant, "killed": killed})
    score = sum(r["killed"] for r in results) / len(results) if results else None
    if score is not None and score < threshold:
        missed = sum(not r["killed"] for r in results)
        # The test writer must not see the solution, so no code or line is quoted here.
        error = StageFailure("weak_tests", "tests",
                             f"{missed} of {len(results)} deliberately introduced faults in "
                             "behaviour went undetected. Assert exact results for every "
                             "requirement, including boundary, error and negative cases. "
                             "Do not test wording, annotations or internal structure.")
        error.mutants = [{k: r[k] for k in ("file", "line", "change", "code", "killed")}
                         for r in results]
        raise error
    return score, results


# ---------------------------------------------------------------- packaging

def package(task_dir, spec, area, patch, test_name, code, f2p, p2p, model_name):
    shutil.rmtree(task_dir, ignore_errors=True)
    for sub in ("environment", "solution", "tests"):
        (task_dir / sub).mkdir(parents=True)
    shutil.copy(TEMPLATES / "Dockerfile", task_dir / "environment" / "Dockerfile")
    shutil.copy(TEMPLATES / "test.sh", task_dir / "tests" / "test.sh")
    shutil.copy(TEMPLATES / "grade.py", task_dir / "tests" / "grade.py")
    (task_dir / "instruction.md").write_text(render_instruction(spec), encoding="utf-8")
    (task_dir / "solution" / "patch.diff").write_text(patch, encoding="utf-8", newline="\n")
    (task_dir / "solution" / "solve.sh").write_text(
        "#!/bin/bash\nset -euo pipefail\ncd /click\ngit apply /solution/patch.diff\n", newline="\n")
    (task_dir / "tests" / test_name).write_text(code, encoding="utf-8")
    (task_dir / "tests" / "fail_to_pass.json").write_text(json.dumps(f2p, indent=1) + "\n")
    (task_dir / "tests" / "pass_to_pass.json").write_text(json.dumps(p2p, indent=1) + "\n")
    q = json.dumps  # JSON strings are valid TOML basic strings
    (task_dir / "task.toml").write_text(f'''schema_version = "1.4"

[task]
name = {q("click/" + spec["slug"])}
description = {q(spec["title"])}

[metadata]
category = "programming"
area = {q(area)}
repo = {q(REPO_URL)}
license = "BSD-3-Clause"
base_commit = "{BASE_COMMIT}"
generated_by_model = {q(model_name)}

[verifier]
timeout_sec = 300.0

[agent]
timeout_sec = 900.0

[environment]
network_mode = "no-network"
cpus = 2
memory_mb = 2048
storage_mb = 5120
''', encoding="utf-8")


# ---------------------------------------------------------------- main loop

class Factory:
    def __init__(self, model, sandbox, repo, run_dir, output, harbor=run_harbor,
                 max_attempts=4, mutants=12, threshold=0.6, similarity=0.5, harbor_root=None):
        self.model, self.sandbox, self.repo = model, sandbox, repo
        self.run_dir, self.output, self.harbor = run_dir, output, harbor
        self.max_attempts, self.mutants = max_attempts, mutants
        self.threshold, self.similarity = threshold, similarity
        self.records = []
        self.harbor_root = harbor_root or run_dir

    def log(self, **record):
        record["time"] = datetime.now().isoformat(timespec="seconds")
        self.records.append(record)
        with open(self.run_dir / "attempts.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

    def sources(self, area):
        reset(self.repo)
        return "\n".join(f"\n----- {p} -----\n{(self.repo / p).read_text(encoding='utf-8')}"
                         for p in AREAS[area][1])

    def ask(self, folder, name, prompt):
        (folder / f"{name}_prompt.txt").write_text(prompt, encoding="utf-8")
        reply = self.model.ask(prompt)
        (folder / f"{name}_reply.txt").write_text(reply, encoding="utf-8")
        return reply

    def make_task(self, area, existing, base_suite):
        sources = self.sources(area)
        spec = solution = code = None
        feedback = {"spec": "", "solution": "", "tests": ""}
        feature_failures = 0
        for attempt in range(1, self.max_attempts + 1):
            folder = self.run_dir / area / f"attempt-{attempt}"
            folder.mkdir(parents=True)
            start = time.time()
            try:
                if spec is None:
                    say(f"{area} attempt {attempt}: planning")
                    reply = self.ask(folder, "spec", PLAN_PROMPT.format(
                        area=AREAS[area][0], sources=sources, feedback=feedback["spec"],
                        avoid="; ".join(t.split("\n")[0][:150] for t in existing.values()) or "none"))
                    candidate = parse_spec(reply)
                    score, other = most_similar(spec_text(candidate), existing)
                    if score >= self.similarity or candidate["slug"] in existing:
                        raise StageFailure("duplicate", "spec",
                                           f"too similar to '{other}' (word overlap {score:.2f})")
                    spec, similarity = candidate, (round(score, 2), other)
                instruction = render_instruction(spec)
                test_name = f"test_feature_{spec['slug'].replace('-', '_')}.py"
                if code is None:
                    say(f"{area} attempt {attempt}: writing tests (separate call, no solution shown)")
                    code = parse_tests(self.ask(folder, "tests", TEST_PROMPT.format(
                        instruction=instruction, sources=sources, feedback=feedback["tests"],
                        unchanged=", ".join(unchanged_ids(spec)) or "none")))
                if solution is None:
                    say(f"{area} attempt {attempt}: writing the reference solution")
                    solution = apply_edits(self.repo, self.ask(folder, "solution", SOLUTION_PROMPT.format(
                        instruction=instruction, sources=sources, feedback=feedback["solution"])))
                (folder / "solution.patch.txt").write_text(solution, encoding="utf-8")
                (folder / test_name).write_text(code, encoding="utf-8")

                say(f"{area} attempt {attempt}: validating in the sandbox")
                f2p, p2p, trace = validate(self.sandbox, base_suite, spec, solution, test_name, code)
                say(f"{area} attempt {attempt}: mutation testing")
                score, mutants = mutation_test(self.repo, self.sandbox, solution, test_name, code,
                                               self.mutants, self.threshold)
                candidate_dir = self.run_dir / area / "candidate" / spec["slug"]
                package(candidate_dir, spec, area, solution, test_name, code, f2p, p2p, self.model.name)
                say(f"{area} attempt {attempt}: running Harbor nop and oracle")
                harbor_dir = self.harbor_root / area / f"harbor-{attempt}"
                summary = self.harbor(candidate_dir, harbor_dir)
                keep_evidence(harbor_dir, self.run_dir / area / f"harbor-{attempt}")
                if any(len(summary.get(a, [])) < 3 for a in ("nop", "oracle")):
                    # A trial produced no grade (for example a network error while building).
                    raise RuntimeError(f"Harbor trials did not all finish: {json.dumps(summary)}")
                if not harbor_ok(summary, len(f2p)):
                    raise StageFailure("harbor", "stop", f"unexpected Harbor results: {json.dumps(summary)}")
                final = self.output / spec["slug"]
                shutil.rmtree(final, ignore_errors=True)
                shutil.copytree(candidate_dir, final)
                self.log(area=area, attempt=attempt, slug=spec["slug"], outcome="accepted",
                         seconds=round(time.time() - start), fail_to_pass=len(f2p),
                         pass_to_pass=len(p2p), mutation_score=score, mutants=mutants,
                         similarity=similarity, traceability=trace, harbor=summary,
                         unchanged=unchanged_ids(spec))
                say(f"{area}: ACCEPTED {spec['slug']}")
                existing[spec["slug"]] = spec_text(spec)
                return True
            except StageFailure as e:
                say(f"{area} attempt {attempt}: rejected ({e.kind})")
                self.log(area=area, attempt=attempt, slug=spec and spec["slug"], outcome="rejected",
                         reason=e.kind, detail=e.message[:3000], seconds=round(time.time() - start),
                         mutants=getattr(e, "mutants", None),
                         failure_details=getattr(e, "details", None))
                (folder / "failure.txt").write_text(str(e), encoding="utf-8")
                redo = e.redo
                note = f"\nYour previous attempt was rejected.\n{e.message[:3000]}\n"
                if redo == "stop":
                    break
                if redo == "either":  # first let the solution try again, then the tests
                    feature_failures += 1
                    redo = "solution" if feature_failures == 1 else "tests"
                    if redo == "solution":
                        note = blind_feedback(e.requirements)
                feedback[redo] = note
                if redo == "spec":
                    spec = solution = code = None
                elif redo == "solution":
                    solution = None
                else:
                    code = None
            except (ModelError, RuntimeError, subprocess.TimeoutExpired) as e:
                say(f"{area} attempt {attempt}: error: {str(e)[:300]}")
                self.log(area=area, attempt=attempt, slug=spec and spec["slug"], outcome="error",
                         detail=str(e)[:3000], seconds=round(time.time() - start))
        say(f"{area}: no task accepted")
        return False

    def run(self, count, areas):
        say("checking that every test passes on the unchanged base commit")
        base_suite, details = self.sandbox.run()
        failed = sorted(i for i, r in base_suite.items() if r == "failed")
        if failed or not base_suite or any(k.startswith("collection:") for k in details):
            raise SystemExit(f"the base commit is not clean: {failed[:10] or details}")
        existing = {}
        for folder in (ROOT / "tasks", self.output):
            for f in folder.glob("*/instruction.md"):
                if folder == self.output or f.parent.name == "get-usage-in-info-dict":
                    existing[f.parent.name] = f.read_text(encoding="utf-8")
        accepted = 0
        for area in areas:
            if accepted >= count:
                break
            accepted += self.make_task(area, existing, base_suite)
        self.report(count, accepted)
        return accepted

    def report(self, count, accepted):
        metrics = {"model": self.model.name, "requested": count, "accepted": accepted,
                   "attempts": len(self.records),
                   "rejected": sum(r["outcome"] == "rejected" for r in self.records),
                   "errors": sum(r["outcome"] == "error" for r in self.records),
                   "model_calls": self.model.calls, "model_errors": self.model.errors,
                   "model_seconds": round(self.model.seconds)}
        (self.run_dir / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
        out = ["# Pipeline run report", "", "## Metrics", ""]
        out += [f"- {k}: {v}" for k, v in metrics.items()]
        out += ["", "## Attempts", "", "| Area | Try | Task | Outcome | Reason |", "|---|---|---|---|---|"]
        out += [f"| {r['area']} | {r['attempt']} | {r.get('slug') or '-'} | {r['outcome']} | "
                f"{r.get('reason', '')} |" for r in self.records]
        for r in self.records:
            if r["outcome"] != "accepted":
                continue
            score = "no mutants" if r["mutation_score"] is None else f"{r['mutation_score']:.2f}"
            out += ["", f"## {r['slug']}", "",
                    f"- Fail-to-pass: {r['fail_to_pass']}; pass-to-pass: {r['pass_to_pass']}",
                    f"- Mutation score: {score} ({sum(m['killed'] for m in r['mutants'])} of "
                    f"{len(r['mutants'])} sampled faults detected)",
                    f"- Closest existing task by word overlap: {r['similarity'][1]} ({r['similarity'][0]})",
                    "- Upstream novelty: NOT CHECKED (manual review needed)",
                    "- Human review of requirements against tests: NOT DONE", "",
                    "| Requirement | Tests |", "|---|---|"]
            out += [f"| {req}{' (unchanged behaviour; may pass before the change)' if req in r['unchanged'] else ''}"
                    f" | {'<br>'.join(i.split('::', 1)[1] for i in ids)} |"
                    for req, ids in r["traceability"].items()]
        (self.run_dir / "report.md").write_text("\n".join(out) + "\n", encoding="utf-8")


def prepare_repo(work):
    repo = work / "click-src"
    if not (repo / ".git").exists():
        say("fetching Click at the base commit")
        repo.mkdir(parents=True, exist_ok=True)
        sh(["git", "init", "-q"], cwd=repo)
        sh(["git", "fetch", "-q", "--depth", "1", REPO_URL + ".git", BASE_COMMIT], cwd=repo)
    reset(repo)
    return repo


def check_model(model):
    """Check that a large attached file reaches the model complete."""
    filler = "# filler line used only to make this request large\n" * 3500
    prompt = ("Two code words are hidden below. Reply with only both words, separated by a space.\n"
              + filler + "First code word: marigold-4817\n" + filler + "Second code word: basalt-2963\n")
    say(f"sending {len(prompt) // 1000} KB to {model.name}")
    try:
        reply = model.ask(prompt)
    except ModelError as e:
        say(f"FAIL: {e}")
        return False
    ok = "marigold-4817" in reply and "basalt-2963" in reply
    say(f"reply: {reply.strip()[:300]}")
    say("PASS: the whole request reached the model" if ok else
        "FAIL: the model did not return both words; do not run the pipeline with this setup")
    return ok


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("command", choices=["check-model", "prepare", "run"])
    parser.add_argument("--model", help="OpenCode model as provider/model")
    parser.add_argument("--count", type=int, default=1, help="tasks to accept")
    parser.add_argument("--areas", default=",".join(AREAS), help="areas to try, in order")
    parser.add_argument("--max-attempts", type=int, default=4)
    parser.add_argument("--work", type=Path, default=Path.home() / "click-work" / "factory")
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args(argv)
    if args.command != "prepare" and not args.model:
        parser.error("--model is required")
    if args.command == "check-model":
        return 0 if check_model(OpenCodeModel(args.model)) else 1
    # Check the tools before spending any model calls.
    needed = ["git", "docker"] + (["opencode", "harbor"] if args.command == "run" else [])
    if missing := [tool for tool in needed if not shutil.which(tool)]:
        hint = (" Activate Harbor first: source ~/harbor-env/bin/activate"
                if "harbor" in missing else "")
        raise SystemExit(f"required programs not found: {', '.join(missing)}.{hint}")
    areas = args.areas.split(",")
    if unknown := set(areas) - set(AREAS):
        parser.error(f"unknown areas: {', '.join(unknown)}")
    args.work.mkdir(parents=True, exist_ok=True)
    repo = prepare_repo(args.work)
    sandbox = DockerSandbox(args.work)
    sandbox.build(args.rebuild)
    if args.command == "prepare":
        results, _ = sandbox.run()
        counts = {s: list(results.values()).count(s) for s in set(results.values())}
        say(f"base commit test results: {counts}")
        return 1 if counts.get("failed") or not results else 0
    run_dir = ROOT / "runs" / f"{datetime.now():%Y%m%d-%H%M%S}"
    run_dir.mkdir(parents=True)
    output = ROOT / "generated"
    output.mkdir(exist_ok=True)
    factory = Factory(OpenCodeModel(args.model), sandbox, repo, run_dir, output,
                      max_attempts=args.max_attempts,
                      harbor_root=args.work / "harbor" / run_dir.name)
    accepted = factory.run(args.count, areas)
    say(f"accepted {accepted} of {args.count}; report: {run_dir / 'report.md'}")
    return 0 if accepted >= args.count else 1


if __name__ == "__main__":
    sys.exit(main())
