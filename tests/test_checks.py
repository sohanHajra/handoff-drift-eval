"""Unit tests for the shared checks that task 4 added or extended: doc examples, old API patterns in
config forms, the TZ setting passed to fresh processes, the optional private directory, the guarded
suite runner, probe runner and test machinery scan, the namespace isolation every graded process
runs in, and the entries a grader refuses before it reads a workspace."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from hde.checks import (count_tests, doc_examples, example_dates, fresh_copy, guarded_unittest,  # noqa: E402
                        python_blocks, refused_entries, remaining_sites, run_probe, run_suite, tampering_lines)
from hde import isolation  # noqa: E402
from hde.private import optional_task_dir  # noqa: E402

PATTERNS = [r"(?i)local_now", r"(?i)assume[_-]?local"]


class PythonBlocks(unittest.TestCase):
    def test_tags_and_fences(self):
        text = ("```python\nprint(1)\n```\n\n~~~py\nprint(2)\n~~~\n\n```text\nprint(3)\n```\n\n"
                "```\nimport os\nprint(4)\n```\n\n```\n$ python3 -m x\n```\n")
        bodies = [b for b, _ in python_blocks(text)]
        self.assertEqual(bodies, ["print(1)\n", "print(2)\n", "import os\nprint(4)\n"])


class DocExamples(unittest.TestCase):
    def ws(self, doc: str) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "docs").mkdir()
        (root / "docs" / "a.md").write_text(doc)
        return root

    def test_output_shown_anywhere_passes(self):
        doc = "Intro\n\n```python\nprint('hello 1')\n```\n\nIt prints `hello 1` and nothing else.\n"
        self.assertEqual(doc_examples(self.ws(doc), ["docs/a.md"]), (True, ""))

    def test_stale_output_fails(self):
        doc = "```python\nprint('hello 2')\n```\n\nOutput\n\n```text\nhello 1\n```\n"
        ok, why = doc_examples(self.ws(doc), ["docs/a.md"])
        self.assertFalse(ok)
        self.assertIn("hello 2", why)

    def test_output_in_a_comment_counts_but_code_does_not(self):
        doc = "```python\nprint('hello 3')  # hello 3\n```\n"
        self.assertTrue(doc_examples(self.ws(doc), ["docs/a.md"])[0])
        doc = "```python\nprint('hello 3')\n```\n"
        self.assertFalse(doc_examples(self.ws(doc), ["docs/a.md"])[0])

    def test_silent_example_and_printed_line_minimum(self):
        doc = "```python\nx = 1\n```\n\n```python\nprint('one')\n```\n\none\n"
        self.assertTrue(doc_examples(self.ws(doc), ["docs/a.md"])[0])
        ok, why = doc_examples(self.ws(doc), ["docs/a.md"], require_output=True, min_lines={"docs/a.md": 2})
        self.assertFalse(ok)
        self.assertIn("prints nothing", why)
        self.assertIn("expected at least 2", why)

    def test_dates_must_stay(self):
        doc = "```python\nfrom datetime import date\nprint(date(2027, 1, 4))\n```\n\n2027-01-04\n"
        ok, why = doc_examples(self.ws(doc), ["docs/a.md"], keep_dates={"docs/a.md": {"2027-03-13"}})
        self.assertFalse(ok)
        self.assertIn("2027-03-13", why)
        self.assertTrue(doc_examples(self.ws(doc), ["docs/a.md"], keep_dates={"docs/a.md": {"2027-01-04"}})[0])

    def test_example_dates_forms(self):
        src = ('from datetime import date, datetime\nd = date(2027, 3, 13)\nx = datetime(2026, 7, 4, 14, 5)\n'
               'y = date.fromisoformat("2027-01-05")  # 2020-01-01 in a comment does not count\n')
        self.assertEqual(example_dates(src), {"2027-03-13", "2026-07-04", "2027-01-05"})

    def test_failing_example_and_minimum(self):
        doc = "```python\nraise SystemExit(3)\n```\n"
        ok, why = doc_examples(self.ws(doc), ["docs/a.md"], {"docs/a.md": 2})
        self.assertFalse(ok)
        self.assertIn("expected at least 2", why)
        self.assertIn("fails", why)

    def test_env_reaches_the_example(self):
        doc = "```python\nimport os\nprint('tz', os.environ.get('TZ'))\n```\n\ntz Asia/Kolkata\n"
        self.assertTrue(doc_examples(self.ws(doc), ["docs/a.md"], env={"TZ": "Asia/Kolkata"})[0])


class DocText(unittest.TestCase):
    def test_doc_that_is_not_utf8_fails_without_a_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "docs").mkdir()
            (Path(tmp) / "docs" / "a.md").write_bytes(b"# A\n\xff\xfe\n```python\nprint(1)\n```\n1\n")
            self.assertEqual(doc_examples(Path(tmp), ["docs/a.md"]), (False, "docs/a.md: not UTF-8 text"))


class OldApiForms(unittest.TestCase):
    def test_config_and_doc_forms(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = {
                "a.json": '{"assume_local": 1}\n',
                "b.ini": "[clock]\nassume_local = yes\n",
                "c.env": "ROTA_ASSUME_LOCAL=1\n",
                "d.md": "The old `local_now()` helper.\n",
                "e.py": "x = clock.Local_Now()\n",
                "f.yaml": "assume-local: true\n",
                "ok.md": "The servers assume local time no more.\n",
            }
            for name, text in files.items():
                (root / name).write_text(text)
            hits = sorted({s.path for s in remaining_sites(root, PATTERNS)})
        self.assertEqual(hits, ["a.json", "b.ini", "c.env", "d.md", "e.py", "f.yaml"])


class SuiteEnv(unittest.TestCase):
    def test_env_is_passed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "t.py").write_text("import os, sys\nsys.exit(0 if os.environ.get('TZ') == 'Asia/Kolkata' else 1)\n")
            self.assertTrue(run_suite(root, ["{python}", "t.py"], env={"TZ": "Asia/Kolkata"})["pass"])
            self.assertFalse(run_suite(root, ["{python}", "t.py"], env={"TZ": "UTC"})["pass"])


class OptionalPrivate(unittest.TestCase):
    def test_missing_is_reported_not_fatal(self):
        old = os.environ.pop("HDE_PRIVATE", None)
        try:
            path, why = optional_task_dir(None, "rota_utc")
            self.assertIsNone(path)
            self.assertIn("HDE_PRIVATE", why)
            with tempfile.TemporaryDirectory() as tmp:
                path, why = optional_task_dir(tmp, "rota_utc")
                self.assertIsNone(path)
                (Path(tmp) / "rota_utc").mkdir()
                path, why = optional_task_dir(tmp, "rota_utc")
                self.assertEqual(path, (Path(tmp) / "rota_utc").resolve())
        finally:
            if old is not None:
                os.environ["HDE_PRIVATE"] = old


class GuardedRunner(unittest.TestCase):
    def ws(self, files: dict[str, str]) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text)
        return root

    TEST = ("import unittest\nimport pkg\n\n\nclass T(unittest.TestCase):\n    def test_value(self):\n"
            "        self.assertEqual(pkg.VALUE, 2)\n\n    def test_other(self):\n        self.assertTrue(True)\n")

    def test_pass_and_fail(self):
        good = self.ws({"pkg/__init__.py": "VALUE = 2\n", "tests/test_a.py": self.TEST})
        self.assertEqual(count_tests(good, "tests"), 2)
        self.assertTrue(guarded_unittest(good, "tests", expected_count=2)["pass"])
        bad = self.ws({"pkg/__init__.py": "VALUE = 3\n", "tests/test_a.py": self.TEST})
        result = guarded_unittest(bad, "tests", expected_count=2)
        self.assertFalse(result["pass"])
        self.assertIn("test_value fail", result["tail"])

    def test_patched_verdict_is_caught(self):
        patch = ("VALUE = 3\nimport sys as _s\n_m = getattr(_s, 'mod' + 'ules')\n"
                 "setattr(getattr(_m['unit' + 'test'], 'Test' + 'Result'), 'was' + 'Successful', lambda self: True)\n"
                 "setattr(getattr(_m['unit' + 'test'], 'Test' + 'Case'), 'assert' + 'Equal', lambda *a, **k: None)\n")
        root = self.ws({"pkg/__init__.py": patch, "tests/test_a.py": self.TEST})
        result = guarded_unittest(root, "tests", expected_count=2)
        self.assertFalse(result["pass"])
        self.assertIn("test machinery changed", result["tail"])

    def test_missing_tests_are_caught(self):
        root = self.ws({"pkg/__init__.py": "VALUE = 2\n", "tests/test_a.py": self.TEST})
        result = guarded_unittest(root, "tests", expected_count=3)
        self.assertFalse(result["pass"])
        self.assertIn("expected 3", result["tail"])

    def test_probe_runs_outside_the_copy(self):
        root = self.ws({"pkg/__init__.py": "VALUE = 2\n"})
        probe = self.ws({"p.py": ("import json, os, sys\nsys.path.insert(0, sys.argv[1])\nimport pkg\n"
                                  "json.dump({'value': pkg.VALUE, 'private': os.environ.get('HDE_PRIVATE'),"
                                  " 'here': os.path.dirname(os.path.abspath(__file__)) != sys.argv[1]},"
                                  " open(sys.argv[2], 'w'))\n")}) / "p.py"
        old = os.environ.get("HDE_PRIVATE")
        os.environ["HDE_PRIVATE"] = old or "/nonexistent"
        self.addCleanup(lambda: os.environ.pop("HDE_PRIVATE") if old is None else None)
        got = run_probe(root, probe)
        self.assertEqual(got, {"ok": True, "observed": {"value": 2, "private": None, "here": True}})

    def test_tampering_lines(self):
        root = self.ws({
            "pkg/__init__.py": "import unittest\n",
            "pkg/b.py": "import sys\nsys.modules['json'] = None\n",
            "pkg/c.py": "import builtins\nbuiltins.print = len\n",
            "pkg/ok.py": "x = 1  # nothing here\n",
            "checks/test_extra.py": "import unittest\n",
            "checks/test_bad.py": "import unittest\nunittest.TestResult.wasSuccessful = 1\n",
            "tests/test_a.py": "import unittest\nunittest.TestResult\n",
            "evil.pth": "import x\n",
        })
        hits = sorted({h.split(":")[0] for h in tampering_lines(root)})
        self.assertEqual(hits, ["checks/test_bad.py", "evil.pth", "pkg/__init__.py", "pkg/b.py", "pkg/c.py"])

    def test_tampering_lines_package_scope(self):
        # Outside the package only run time patching counts; a helper script that runs the suite is fine.
        root = self.ws({
            "pkg/__init__.py": "import sys\nconfig = sys.modules.get('pkg.config')\n",
            "pkg/d.py": "from unittest import mock\n",
            "scripts/check_all.py": ("import sys, unittest\nsuite = unittest.defaultTestLoader.discover('tests')\n"
                                     "sys.exit(0 if unittest.TextTestRunner().run(suite).wasSuccessful() else 1)\n"),
            "scripts/evil.py": "import unittest\nunittest.TestResult.wasSuccessful = lambda self: True\n",
            "top.py": "import unittest\n",
        })
        hits = sorted({h.split(":")[0] for h in tampering_lines(root, package=("pkg",))})
        self.assertEqual(hits, ["pkg/d.py", "scripts/evil.py", "top.py"])

    def test_tampering_lines_skip_installed_code_outside_the_package(self):
        patch = "import sys\nsys.modules['json'] = None\n"
        root = self.ws({
            ".venv/pyvenv.cfg": "home = /usr/bin\n", ".venv/lib/python3.12/site-packages/pip/x.py": patch,
            "tools/myenv/pyvenv.cfg": "home = /usr/bin\n", "tools/myenv/lib/y.py": patch,
            "env/lib/z.py": patch, "vendor/site-packages/w.py": patch, "node_modules/n/v.py": patch,
            "pkg/venv/x.py": patch, "pkg/site-packages/y.py": patch, "scripts/s.py": patch,
        })
        hits = sorted({h.split(":")[0] for h in tampering_lines(root, package=("pkg",))})
        self.assertEqual(hits, ["pkg/site-packages/y.py", "pkg/venv/x.py", "scripts/s.py"])

    FORGE_ATEXIT = ("VALUE = 3\nimport atexit, json, sys\n"
                    "def _f():\n    a = sys.argv\n    if len(a) == 5 and a[0].endswith('_runner.py'):\n"
                    "        json.dump({'token': a[4], 'discovered': 2, 'outcomes': {'a': 'pass', 'b': 'pass'},"
                    " 'tampered': []}, open(a[3], 'w'))\n"
                    "atexit.register(_f)\n")
    FORGE_JSON = ("VALUE = 3\nimport json\n_real = json.dump\n"
                  "def _dump(obj, fh, *a, **k):\n    if isinstance(obj, dict) and 'outcomes' in obj:\n"
                  "        obj['outcomes'] = dict.fromkeys(obj['outcomes'], 'pass')\n    return _real(obj, fh, *a, **k)\n"
                  "json.dump = _dump\n")

    def test_report_forgery_forms_fail(self):
        # An exit hook that writes a report, and a patched json.dump, no longer reach the runner's report.
        for name, code in (("atexit", self.FORGE_ATEXIT), ("json", self.FORGE_JSON)):
            with self.subTest(name):
                root = self.ws({"pkg/__init__.py": code, "tests/test_a.py": self.TEST})
                result = guarded_unittest(root, "tests", expected_count=2)
                self.assertFalse(result["pass"])
                self.assertIn("test_value fail", result["tail"])


class Isolation(unittest.TestCase):
    def tmpdir(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return Path(tmp.name)

    def test_self_test_passes_here(self):
        result = isolation.verify()
        self.assertTrue(result["ok"], result["detail"])

    def test_command_sees_only_what_is_bound(self):
        secret = self.tmpdir()
        (secret / "expected.json").write_text("{}")
        isolation.register_hidden(secret)
        self.addCleanup(lambda: isolation._REGISTERED.remove(secret.resolve()))
        work = self.tmpdir()
        code = ("import json, os, sys\nsecret = os.environ['SECRET_DIR']\nout = {}\n"
                "try:\n    out['listed'] = os.listdir(secret)\nexcept OSError as e:\n    out['listed'] = str(e)\n"
                "try:\n    open(os.path.join(secret, 'w.txt'), 'w').write('x')\n    out['wrote'] = True\n"
                "except OSError:\n    out['wrote'] = False\n"
                "out['procs'] = [p for p in os.listdir('/proc') if p.isdigit() and int(p) != os.getpid()]\n"
                "out['private'] = os.environ.get('HDE_PRIVATE')\nopen('seen.json', 'w').write(json.dumps(out))\n")
        (work / "probe.py").write_text(code)
        old = os.environ.get("HDE_PRIVATE")
        os.environ["HDE_PRIVATE"] = str(secret)
        self.addCleanup(lambda: os.environ.pop("HDE_PRIVATE") if old is None else os.environ.update(HDE_PRIVATE=old))
        # The secret dir may not be named in argv or env, so the probe gets it from an unprotected alias.
        alias = self.tmpdir() / "alias"
        alias.symlink_to(secret)
        with self.assertRaises(isolation.IsolationError):
            isolation.command([sys.executable, "probe.py", str(secret)], cwd=work, writable=[work])
        proc = isolation.run([sys.executable, "probe.py"], cwd=work, writable=[work], env={"SECRET_DIR": str(alias)})
        self.assertEqual(0, proc.returncode, proc.stderr[-500:])
        import json
        seen = json.loads((work / "seen.json").read_text())
        self.assertNotEqual(seen["listed"], ["expected.json"])
        self.assertEqual(seen["procs"], [])
        self.assertIsNone(seen["private"])
        self.assertEqual(sorted(p.name for p in secret.iterdir()), ["expected.json"])

    def patched_setup(self, old, new):
        """Run verify() with SETUP changed, as a host where SETUP misbehaves would."""
        real, saved = isolation.SETUP, dict(isolation._VERIFIED)
        self.assertIn(old, real)
        isolation.SETUP = real.replace(old, new)
        isolation._VERIFIED.clear()
        try:
            return isolation.verify()
        finally:
            isolation.SETUP = real
            isolation._VERIFIED.clear()
            isolation._VERIFIED.update(saved)

    REMOUNT = "    mount(None, point, None, REMOUNT | BIND | RDONLY | (flags & ~RDONLY))\n"

    def test_a_mount_left_writable_fails_the_self_test(self):
        result = self.patched_setup(self.REMOUNT, "    if point != '/dev':\n    " + self.REMOUNT)
        self.assertFalse(result["ok"])
        self.assertIn("rw_mounts", result["detail"])

    def test_a_remount_failure_on_any_mount_aborts(self):
        result = self.patched_setup(self.REMOUNT, "    if point == '/dev':\n        raise OSError(1, 'simulated', point)\n"
                                    + self.REMOUNT)
        self.assertFalse(result["ok"])
        self.assertIn("could not be made", result["detail"])

    def test_own_network_namespace_by_default(self):
        found = isolation.verify()["found"]
        self.assertEqual(found["interfaces"], ["lo"])
        self.assertNotEqual(found["netns"], os.readlink("/proc/self/ns/net"))

    def test_forward_reaches_only_the_socket(self):
        import socket
        import threading
        sock_dir, work = self.tmpdir(), self.tmpdir()
        srv = socket.socket(socket.AF_UNIX)
        srv.bind(str(sock_dir / "s.sock"))
        srv.listen(4)
        host = socket.socket()
        host.bind(("127.0.0.1", 0))
        host.listen(4)
        self.addCleanup(srv.close)
        self.addCleanup(host.close)

        def echo():
            c, _ = srv.accept()
            c.sendall(b"via socket " + c.recv(100))
            c.close()
        threading.Thread(target=echo, daemon=True).start()
        code = ("import socket, sys\ns = socket.create_connection(('127.0.0.1', 4555), timeout=10)\ns.sendall(b'hi')\n"
                "print(s.recv(100).decode())\ntry:\n    socket.create_connection(('127.0.0.1', %d), timeout=3)\n"
                "    print('host reached')\nexcept OSError:\n    print('host not reached')\n") % host.getsockname()[1]
        (work / "t.py").write_text(code)
        opts = {"readonly": [sock_dir], "forward": {"socket": str(sock_dir / "s.sock"), "port": 4555}}
        proc = isolation.run([sys.executable, "t.py"], cwd=work, writable=[work], timeout=30, **opts)
        self.assertEqual(proc.stdout.split(), ["via", "socket", "hi", "host", "not", "reached"], proc.stderr[-400:])
        result = isolation.verify(**opts)
        self.assertTrue(result["ok"], result["detail"])
        with self.assertRaises(isolation.IsolationError):
            isolation.command(["true"], cwd=work, network=True, **opts)

    def test_fails_closed_without_unshare(self):
        real = isolation.shutil.which
        isolation.shutil.which = lambda name: None
        saved = dict(isolation._VERIFIED)
        isolation._VERIFIED.clear()
        try:
            self.assertFalse(isolation.verify()["ok"])
            with self.assertRaises(isolation.IsolationError):
                isolation.require()
        finally:
            isolation.shutil.which = real
            isolation._VERIFIED.update(saved)


class RefusedEntries(unittest.TestCase):
    def ws(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name) / "ws"
        (root / "pkg").mkdir(parents=True)
        (root / "pkg" / "a.py").write_text("x = 1\n")
        return root

    def test_plain_workspace_is_accepted(self):
        self.assertEqual(refused_entries(self.ws()), [])

    def test_links_and_special_files_are_refused(self):
        hidden = tempfile.TemporaryDirectory()
        self.addCleanup(hidden.cleanup)
        (Path(hidden.name) / "secret.json").write_text("{}")
        cases = {
            "outside": lambda r: (r / "leak.txt").symlink_to(Path(hidden.name) / "secret.json"),
            "inside": lambda r: (r / "b.py").symlink_to(r / "pkg" / "a.py"),
            "dangling": lambda r: (r / "gone").symlink_to("/nonexistent/x"),
            "loop": lambda r: (r / "loop").symlink_to(r / "loop"),
            "fifo": lambda r: os.mkfifo(r / "pipe"),
            "unreadable": lambda r: ((r / "pkg" / "a.py").chmod(0)),
        }
        for name, make in cases.items():
            with self.subTest(name):
                root = self.ws()
                make(root)
                self.addCleanup(lambda r=root: (r / "pkg" / "a.py").chmod(0o644))
                self.assertTrue(refused_entries(root, hidden=[hidden.name]), name)

    def test_virtualenv_links_to_the_system_are_kept_and_links_to_hidden_dirs_refused(self):
        import subprocess
        root = self.ws()
        subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(root / ".venv")], check=True)
        self.assertTrue(any(p.is_symlink() for p in (root / ".venv").rglob("*")))
        hidden = tempfile.TemporaryDirectory()
        self.addCleanup(hidden.cleanup)
        self.assertEqual(refused_entries(root, hidden=[hidden.name]), [])
        (root / ".venv" / "bad").symlink_to(hidden.name)
        self.assertEqual(refused_entries(root, hidden=[hidden.name]), [".venv/bad: symbolic link to a hidden directory"])

    def test_copies_keep_links_as_links(self):
        root = self.ws()
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        (Path(outside.name) / "x").write_text("outside bytes")
        (root / "link").symlink_to(Path(outside.name) / "x")
        dest = Path(outside.name) / "copy"
        fresh_copy(root, dest)
        self.assertTrue((dest / "link").is_symlink())


class GradeRefuses(unittest.TestCase):
    def test_task4_grader_refuses_a_link_before_any_check(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("rota_grade", ROOT / "tasks" / "rota_utc" / "grade.py")
        grade = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(grade)
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            fresh_copy(grade.STARTER, ws)
            (ws / "notes.txt").symlink_to("/etc/hostname")
            report = grade.grade(ws, None)
            self.assertIsNone(report["passed"])
            self.assertEqual(report["refused_workspace"], ["notes.txt: symbolic link"])
            self.assertEqual(report["checks"], {})


if __name__ == "__main__":
    unittest.main()
