"""Unit tests for the shared checks that task 4 added or extended: doc examples, old API patterns in
config forms, the TZ setting passed to fresh processes, and the optional private directory."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from hde.checks import doc_examples, python_blocks, remaining_sites, run_suite  # noqa: E402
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

    def test_output_only_inside_the_code_does_not_count(self):
        doc = "```python\nprint('hello 3')  # hello 3\n```\n"
        self.assertFalse(doc_examples(self.ws(doc), ["docs/a.md"])[0])

    def test_failing_example_and_minimum(self):
        doc = "```python\nraise SystemExit(3)\n```\n"
        ok, why = doc_examples(self.ws(doc), ["docs/a.md"], {"docs/a.md": 2})
        self.assertFalse(ok)
        self.assertIn("expected at least 2", why)
        self.assertIn("fails", why)

    def test_env_reaches_the_example(self):
        doc = "```python\nimport os\nprint('tz', os.environ.get('TZ'))\n```\n\ntz Asia/Kolkata\n"
        self.assertTrue(doc_examples(self.ws(doc), ["docs/a.md"], env={"TZ": "Asia/Kolkata"})[0])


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


if __name__ == "__main__":
    unittest.main()
