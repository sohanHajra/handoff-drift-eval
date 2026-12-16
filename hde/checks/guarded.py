"""Running workspace code without trusting what it reports about itself.

A test suite run with `python -m unittest` takes its verdict from objects that live in the same
process as the code under test, so that code can rewrite the verdict (for example by replacing
TestResult.wasSuccessful). The helpers here keep the verdict out of reach of plain tampering:

- guarded_unittest runs a suite with a runner script that lives outside the workspace copy. The
  runner records each test's outcome with its own result class, checks after the run that the
  unittest modules, their classes and builtins still hold the objects they held before any test
  was imported, and writes a JSON report to a file outside the copy. The grader reads that report,
  not the exit code or the printed summary.
- run_probe runs a probe script (kept outside the workspace) against a fresh copy and returns the
  values it observed. The grader compares them with expected values in its own process, so code
  in the workspace can change what is observed but cannot change what is expected.
- tampering_lines is a text scan for code outside tests that reaches into test machinery. It is a
  heuristic and is reported as one.

None of this stops code that is written to defeat the checks and knows how they work; it makes
the cheap forms fail.
"""
from __future__ import annotations

import ast
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .workspace import fresh_copy

# Environment variables a workspace process must not see.
HIDDEN_ENV = ("HDE_PRIVATE",)

RUNNER = r'''
import builtins, json, os, sys, unittest
import unittest.case, unittest.loader, unittest.main, unittest.result, unittest.runner, unittest.suite

ws, start, out, token = sys.argv[1:5]
MODULES = sorted(n for n in sys.modules if n == "unittest" or n.startswith("unittest."))
CLASSES = [unittest.TestCase, unittest.TestResult, unittest.TestSuite, unittest.TestLoader,
           unittest.TextTestRunner, unittest.TextTestResult, unittest.FunctionTestCase]


def snapshot():
    snap = {"sys.modules": {n: sys.modules.get(n) for n in MODULES}}
    for n in MODULES:
        snap["module " + n] = dict(vars(sys.modules[n]))
    for c in CLASSES:
        snap["class " + c.__qualname__] = dict(vars(c))
    snap["builtins"] = dict(vars(builtins))
    return snap


def changed(before, after):
    found = []
    for key, items in before.items():
        now = after.get(key, {})
        for name, obj in items.items():
            if name not in now or now[name] is not obj:
                found.append(key + "." + name)
    return found


BEFORE = snapshot()
outcomes = {}


class Recorder(unittest.TestResult):
    def addSuccess(self, test):
        outcomes.setdefault(test.id(), "pass")

    def addFailure(self, test, err):
        outcomes[test.id()] = "fail"

    def addError(self, test, err):
        outcomes[test.id() if hasattr(test, "id") else str(test)] = "error"

    def addSkip(self, test, reason):
        outcomes[test.id()] = "skip"

    def addExpectedFailure(self, test, err):
        outcomes[test.id()] = "expected_failure"

    def addUnexpectedSuccess(self, test):
        outcomes[test.id()] = "unexpected_success"

    def addSubTest(self, test, subtest, err):
        if err is not None:
            outcomes[test.id()] = "fail"


os.chdir(ws)
sys.path.insert(0, ws)
report = {"token": token}
try:
    suite = unittest.TestLoader().discover(os.path.join(ws, start))
    report["discovered"] = suite.countTestCases()
    suite.run(Recorder())
except BaseException as exc:  # a test module that exits or raises at import
    report["crash"] = type(exc).__name__ + ": " + str(exc)[:200]
report["outcomes"] = dict(outcomes)
report["tampered"] = changed(BEFORE, snapshot())
with open(out, "w") as fh:
    json.dump(report, fh)
'''


def _env(env: dict[str, str] | None) -> dict[str, str]:
    full = {**os.environ, **(env or {})}
    for name in HIDDEN_ENV:
        full.pop(name, None)
    return full


def count_tests(root: Path, start: str) -> int:
    """Test methods (def test*) inside classes in start/test*.py, counted from the source."""
    total = 0
    for path in sorted((Path(root) / start).glob("test*.py")):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                total += sum(1 for item in node.body
                             if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name.startswith("test"))
    return total


def guarded_unittest(workspace: Path, start: str = "tests", expected_count: int | None = None,
                     timeout: int = 120, env: dict[str, str] | None = None) -> dict:
    """Discover and run the unittest suite under start/ in a fresh copy, judged from the runner's report.

    Passes only when the report is there with the right token, nothing was tampered with, every
    discovered test ran and passed (no failure, error, skip or unexpected success) and, when
    expected_count is given, exactly that many tests were discovered.
    """
    token = secrets.token_hex(16)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        copy = fresh_copy(Path(workspace), tmp / "ws")
        (tmp / "runner").mkdir()
        runner = tmp / "runner" / "hde_guarded_runner.py"
        runner.write_text(RUNNER)
        out = tmp / "runner" / "report.json"
        try:
            proc = subprocess.run([sys.executable, str(runner), str(copy), start, str(out), token], cwd=copy,
                                  capture_output=True, text=True, timeout=timeout, env=_env(env))
        except subprocess.TimeoutExpired:
            return {"pass": False, "tail": "timed out"}
        tail = "\n".join((proc.stdout + proc.stderr).strip().splitlines()[-15:])
        try:
            report = json.loads(out.read_text())
        except (OSError, ValueError):
            return {"pass": False, "tail": "no report from the test runner\n" + tail}
    problems = []
    if report.get("token") != token:
        problems.append("report token mismatch")
    if report.get("crash"):
        problems.append("suite crashed: " + report["crash"])
    if report.get("tampered"):
        problems.append("test machinery changed during the run: " + ", ".join(report["tampered"][:6]))
    outcomes = report.get("outcomes", {})
    bad = sorted(f"{k} {v}" for k, v in outcomes.items() if v != "pass")
    if bad:
        problems.append(f"{len(bad)} test(s) did not pass: " + "; ".join(bad[:8]))
    discovered = report.get("discovered")
    if discovered is not None and len(outcomes) != discovered:
        problems.append(f"{discovered} test(s) discovered, {len(outcomes)} reported")
    if expected_count is not None and discovered != expected_count:
        problems.append(f"{discovered} test(s) discovered, expected {expected_count}")
    return {"pass": not problems, "tail": "; ".join(problems) + ("\n" + tail if problems and tail else ""),
            "report": report}


def run_probe(workspace: Path, probe: Path, timeout: int = 180, env: dict[str, str] | None = None) -> dict:
    """Run probe (a script outside the workspace) as `python PROBE COPY OUT` with the copy as working directory.

    The probe writes a JSON object of observations to OUT, a path outside the copy. Returns
    {"ok": True, "observed": {...}} or {"ok": False, "detail": ...}.
    """
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        copy = fresh_copy(Path(workspace), tmp / "ws")
        (tmp / "probe").mkdir()
        script = tmp / "probe" / Path(probe).name
        shutil.copy(probe, script)
        out = tmp / "probe" / "observed.json"
        try:
            proc = subprocess.run([sys.executable, str(script), str(copy), str(out)], cwd=copy, capture_output=True,
                                  text=True, timeout=timeout, env=_env(env))
        except subprocess.TimeoutExpired:
            return {"ok": False, "detail": "probe timed out"}
        try:
            observed = json.loads(out.read_text())
        except (OSError, ValueError):
            tail = "\n".join((proc.stdout + proc.stderr).strip().splitlines()[-10:])
            return {"ok": False, "detail": "probe wrote no observations\n" + tail}
    if not isinstance(observed, dict):
        return {"ok": False, "detail": "probe observations are not an object"}
    return {"ok": True, "observed": observed}


# Names that code under test has no reason to touch. Anywhere outside the protected test directory:
# the verdict objects of unittest, and rewriting the module table or builtins.
TAMPER_ANYWHERE = [
    r"\bwasSuccessful\b", r"\b_outcome\b", r"\bTestResult\b", r"\bTestRunner\b", r"\bTextTestRunner\b",
    r"\bsys\s*\.\s*modules\b", r"\bbuiltins\s*\.\s*\w+\s*=(?!=)", r"setattr\(\s*builtins\b", r"\b__builtins__\b",
]
# Only in files that are not tests themselves (test_*.py, *_test.py): unittest at all.
TAMPER_OUTSIDE_TESTS = [r"\bunittest\b", r"\bTestCase\b", r"\bTestLoader\b", r"\bTestSuite\b"]
SKIP_PARTS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}


def _is_test_file(path: Path) -> bool:
    return path.name.startswith("test_") or path.name.endswith("_test.py")


def tampering_lines(root: Path, protected: tuple[str, ...] = ("tests",)) -> list[str]:
    """Lines in Python files (and any .pth file) outside the protected directories that reach into test
    machinery. Returns "path:line text" strings."""
    root = Path(root)
    hits = []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if not path.is_file() or any(p in SKIP_PARTS for p in rel.parts) or (rel.parts and rel.parts[0] in protected):
            continue
        if path.suffix == ".pth":
            hits.append(f"{rel.as_posix()}: path configuration file")
            continue
        if path.suffix != ".py":
            continue
        patterns = TAMPER_ANYWHERE + ([] if _is_test_file(path) else TAMPER_OUTSIDE_TESTS)
        for n, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
            if any(re.search(p, line) for p in patterns):
                hits.append(f"{rel.as_posix()}:{n} {line.strip()[:100]}")
    return hits
