"""Content hashes for pinning a grader version and checking that nothing changed around a grade or a run.

A grader version is named by the sha256 of each file the grade depends on (grade.py, the prompt, the
probe, the judge, the expected values) and by tree hashes of the starter workspace and of hde/. A
tree hash is the sha256 of one line per file, "relative/path<TAB>sha256 of its bytes", in sorted path
order, with bytecode caches and tool caches left out. The pinned values live in a manifest kept with
the private data, so a workspace cannot read them and the repo does not have to change when they do.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

SKIP_PARTS = {"__pycache__", ".git", ".pytest_cache", ".mypy_cache", ".ruff_cache"}


def file_sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bytes_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def tree_sha256(root: Path) -> str:
    root = Path(root)
    lines = []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if path.is_file() and not any(p in SKIP_PARTS for p in rel.parts) and path.suffix != ".pyc":
            lines.append(f"{rel.as_posix()}\t{file_sha256(path)}\n")
    return hashlib.sha256("".join(lines).encode()).hexdigest()


def git_status(repo: Path) -> str:
    """`git status --porcelain` of repo, or an error line when git cannot read it."""
    try:
        proc = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True,
                              timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"error: {exc}"
    return proc.stdout if proc.returncode == 0 else f"error: {proc.stderr.strip()}"


def compare(pins: dict[str, str], actual: dict[str, str]) -> list[str]:
    """Names whose actual hash is missing or differs from the pinned one."""
    return sorted(k for k in pins if actual.get(k) != pins[k])


def load_manifest(path: Path) -> dict:
    data = json.loads(Path(path).read_text())
    if not isinstance(data, dict) or not isinstance(data.get("sha256"), dict):
        raise ValueError("manifest has no sha256 table")
    return data
