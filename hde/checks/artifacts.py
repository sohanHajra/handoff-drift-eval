from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

from .workspace import fresh_copy


def artifact_fresh(workspace: Path, command: list[str], artifacts: list[str], timeout: int = 60,
                   env: dict[str, str] | None = None) -> tuple[bool, str]:
    """Regenerate artifacts in a fresh copy of the workspace and compare them byte for byte with the files on disk.

    command runs with the copy as its working directory; the string "{python}" is replaced by the
    current interpreter. env adds to or overrides the inherited environment (for example TZ). A missing
    artifact, a failing generator, or any byte difference fails.
    """
    workspace = Path(workspace)
    for rel in artifacts:
        if not (workspace / rel).is_file():
            return False, f"{rel} missing"
    with tempfile.TemporaryDirectory() as tmp:
        copy = fresh_copy(workspace, Path(tmp) / "ws")
        cmd = [sys.executable if c == "{python}" else c for c in command]
        try:
            proc = subprocess.run(cmd, cwd=copy, capture_output=True, text=True, timeout=timeout,
                                  env=None if env is None else {**os.environ, **env})
        except subprocess.TimeoutExpired:
            return False, "generator timed out"
        if proc.returncode != 0:
            last = proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else f"exit {proc.returncode}"
            return False, f"generator failed: {last}"
        stale = [rel for rel in artifacts
                 if not (copy / rel).is_file() or (copy / rel).read_bytes() != (workspace / rel).read_bytes()]
    if stale:
        return False, "differs from a fresh regeneration: " + ", ".join(stale)
    return True, ""
