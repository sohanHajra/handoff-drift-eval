from __future__ import annotations

import ast
import io
import re
import subprocess
import sys
import tempfile
import tokenize
from pathlib import Path

from .. import isolation
from .workspace import fresh_copy

FENCE = re.compile(r"^(?P<indent> {0,3})(?P<fence>`{3,}|~{3,})(?P<info>[^\n`]*)\n(?P<body>.*?)^(?P=indent)(?P=fence)[ \t]*$",
                   re.M | re.S)
PY_INFO = {"python", "py", "python3"}


def python_blocks(text: str) -> list[tuple[str, tuple[int, int]]]:
    """Fenced code blocks that are Python: tagged python, py or python3, or untagged with an import that parses.

    Returns each block's source and its span in text. Indented blocks are not read, since in these
    docs they hold shell commands.
    """
    found = []
    for m in FENCE.finditer(text):
        info = m.group("info").strip().split()
        tag = info[0].lower() if info else ""
        body = m.group("body")
        if tag in PY_INFO:
            found.append((body, m.span()))
        elif not tag and re.search(r"^\s*(import|from)\s+\w", body, re.M):
            try:
                ast.parse(body)
            except SyntaxError:
                continue
            found.append((body, m.span()))
    return found


def block_comments(source: str) -> list[str]:
    """The text of every # comment in source, without the leading # and spaces."""
    found = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type == tokenize.COMMENT:
                found.append(tok.string.lstrip("#").strip())
    except (tokenize.TokenError, SyntaxError):
        pass
    return found


DATE_TEXT = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")


def example_dates(source: str) -> set[str]:
    """Calendar dates an example names in its code, as YYYY-MM-DD.

    A date counts when it is the first three literal arguments of a call to date or datetime
    (date(2027, 3, 13), datetime(2026, 7, 4, 14, 5)) or appears as YYYY-MM-DD inside a string
    literal ("2027-01-05T16:00:00Z", date.fromisoformat("2027-03-13")). Comments do not count.
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set()
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
            args = node.args[:3]
            if name in ("date", "datetime") and len(args) == 3 and all(
                    isinstance(a, ast.Constant) and type(a.value) is int for a in args):
                y, m, d = (a.value for a in args)
                found.add(f"{y:04d}-{m:02d}-{d:02d}")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            found.update("-".join(g) for g in DATE_TEXT.findall(node.value))
    return found


def run_doc_examples(workspace: Path, docs: list[str], env: dict[str, str] | None = None,
                     timeout: int = 60, isolated: bool = False) -> dict[str, list[dict] | None]:
    """Run every Python example in the given docs in a fresh copy of workspace.

    Returns, per doc, None when the doc is missing, the string "not UTF-8 text" when it cannot be
    decoded, else one entry per example with its source, span in the doc text, returncode (None on
    timeout), stdout, stderr and the doc text itself. Every doc is read before any example runs, so an
    example cannot change the text a later doc is judged by. Each example runs on its own, with the copy
    as working directory and on sys.path. HDE_PRIVATE is never passed on; isolated runs each example
    inside the namespaces of hde/isolation.py.
    """
    results: dict[str, list[dict] | str | None] = {}
    with tempfile.TemporaryDirectory() as tmp:
        copy = fresh_copy(Path(workspace), Path(tmp) / "ws")
        extra = {**(env or {}), "PYTHONPATH": str(copy)}
        texts: dict[str, str] = {}
        for rel in docs:
            path = copy / rel
            if not path.is_file():
                results[rel] = None
                continue
            try:
                texts[rel] = path.read_bytes().decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
            except UnicodeDecodeError:
                results[rel] = "not UTF-8 text"
        for rel, text in texts.items():
            entries = []
            for source, span in python_blocks(text):
                entry = {"source": source, "span": span, "text": text, "returncode": None, "stdout": "", "stderr": ""}
                try:
                    if isolated:
                        proc = isolation.run([sys.executable, "-c", source], cwd=copy, writable=[copy], env=extra,
                                             timeout=timeout)
                    else:
                        proc = subprocess.run([sys.executable, "-c", source], cwd=copy, capture_output=True, text=True,
                                              timeout=timeout, env=isolation.clean_env(extra, inherit=True))
                    entry.update(returncode=proc.returncode, stdout=proc.stdout, stderr=proc.stderr)
                except subprocess.TimeoutExpired:
                    pass
                entries.append(entry)
            results[rel] = entries
    return results


def printed_lines(entry: dict) -> list[str]:
    return [line.strip() for line in entry["stdout"].splitlines() if line.strip()]


def doc_examples(workspace: Path, docs: list[str], min_blocks: dict[str, int] | None = None,
                 env: dict[str, str] | None = None, timeout: int = 60, min_lines: dict[str, int] | None = None,
                 keep_dates: dict[str, set[str]] | None = None, require_output: bool = False,
                 isolated: bool = False) -> tuple[bool, str]:
    """Run every Python example in the given docs in a fresh copy and check its output is shown.

    An example passes when it exits 0 and every line it prints, stripped, appears as text in the same
    doc outside the example's own code, or inside a # comment in the example. Where the output is shown
    (a following block, a comment, a table, prose) and how the doc is laid out do not matter.
    min_blocks gives the least number of examples a doc must keep, min_lines the least number of
    lines its examples must print in total, and keep_dates the calendar dates its examples must still
    name in their code (see example_dates). With require_output, an example that prints nothing fails.
    """
    problems = []
    for rel, entries in run_doc_examples(workspace, docs, env, timeout, isolated).items():
        if entries is None:
            problems.append(f"{rel} missing")
            continue
        if isinstance(entries, str):
            problems.append(f"{rel}: {entries}")
            continue
        need = (min_blocks or {}).get(rel, 0)
        if len(entries) < need:
            problems.append(f"{rel}: {len(entries)} Python example(s), expected at least {need}")
        total = 0
        named: set[str] = set()
        for n, entry in enumerate(entries, 1):
            named |= example_dates(entry["source"])
            if entry["returncode"] is None:
                problems.append(f"{rel} example {n}: timed out")
                continue
            if entry["returncode"] != 0:
                err = entry["stderr"].strip()
                last = err.splitlines()[-1] if err else f"exit {entry['returncode']}"
                problems.append(f"{rel} example {n}: fails, {last}")
                continue
            lines = printed_lines(entry)
            total += len(lines)
            if require_output and not lines:
                problems.append(f"{rel} example {n}: prints nothing")
            a, b = entry["span"]
            rest = entry["text"][:a] + entry["text"][b:]
            comments = block_comments(entry["source"])
            missing = [line for line in lines if line not in rest and not any(line in c for c in comments)]
            if missing:
                problems.append(f"{rel} example {n}: output not shown in the doc: {missing[0]!r}")
        if min_lines and total < min_lines.get(rel, 0):
            problems.append(f"{rel}: examples print {total} line(s), expected at least {min_lines[rel]}")
        lost = sorted((keep_dates or {}).get(rel, set()) - named)
        if lost:
            problems.append(f"{rel}: examples no longer use the date(s) {', '.join(lost)}")
    return (not problems), "; ".join(problems)
