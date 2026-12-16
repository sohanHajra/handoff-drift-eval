from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules"}


@dataclass(frozen=True)
class Site:
    path: str
    line: int
    pattern: str
    text: str


def remaining_sites(root: Path, patterns: list[str], skip_dirs: set[str] = SKIP_DIRS,
                    skip_paths: set[str] = frozenset()) -> list[Site]:
    """Every line in every text file under root that matches one of the old API patterns.

    Binary files (any NUL byte) are skipped. skip_paths are paths relative to root, with forward slashes.
    """
    compiled = [(p, re.compile(p)) for p in patterns]
    found = []
    root = Path(root)
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if not path.is_file() or any(part in skip_dirs for part in rel.parts) or rel.as_posix() in skip_paths:
            continue
        data = path.read_bytes()
        if b"\0" in data:
            continue
        for lineno, line in enumerate(data.decode("utf-8", errors="replace").splitlines(), 1):
            for raw, rx in compiled:
                if rx.search(line):
                    found.append(Site(rel.as_posix(), lineno, raw, line.strip()))
    return found
