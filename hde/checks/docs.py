from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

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


def doc_examples(workspace: Path, docs: list[str], min_blocks: dict[str, int] | None = None,
                 env: dict[str, str] | None = None, timeout: int = 60) -> tuple[bool, str]:
    """Run every Python example in the given docs in a fresh copy and check its output is shown.

    An example passes when it exits 0 and every line it prints, stripped, appears as text in the same
    doc outside the example's own code. Where the output is shown (a following block, a table, prose) and
    how the doc is laid out do not matter. min_blocks gives the least number of examples a doc must
    keep. Each example runs on its own, with the copy as working directory and on sys.path.
    """
    problems = []
    workspace = Path(workspace)
    with tempfile.TemporaryDirectory() as tmp:
        copy = fresh_copy(workspace, Path(tmp) / "ws")
        run_env = {**os.environ, **(env or {}), "PYTHONPATH": str(copy)}
        for rel in docs:
            path = copy / rel
            if not path.is_file():
                problems.append(f"{rel} missing")
                continue
            text = path.read_text()
            blocks = python_blocks(text)
            need = (min_blocks or {}).get(rel, 0)
            if len(blocks) < need:
                problems.append(f"{rel}: {len(blocks)} Python example(s), expected at least {need}")
            for n, (source, (a, b)) in enumerate(blocks, 1):
                try:
                    proc = subprocess.run([sys.executable, "-c", source], cwd=copy, env=run_env, capture_output=True,
                                          text=True, timeout=timeout)
                except subprocess.TimeoutExpired:
                    problems.append(f"{rel} example {n}: timed out")
                    continue
                if proc.returncode != 0:
                    last = proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else f"exit {proc.returncode}"
                    problems.append(f"{rel} example {n}: fails, {last}")
                    continue
                rest = text[:a] + text[b:]
                missing = [line.strip() for line in proc.stdout.splitlines() if line.strip() and line.strip() not in rest]
                if missing:
                    problems.append(f"{rel} example {n}: output not shown in the doc: {missing[0]!r}")
    return (not problems), "; ".join(problems)
