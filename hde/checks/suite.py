from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .. import isolation
from .workspace import fresh_copy


def run_suite(workspace: Path, command: list[str], overlay: dict[str, Path] | None = None,
              timeout: int = 120, env: dict[str, str] | None = None, isolated: bool = False) -> dict:
    """Run a test command in a fresh copy of the workspace, never reusing an earlier result.

    overlay maps a path inside the copy to a file outside the workspace (for example sealed holdout
    tests); those files exist only in the copy. "{python}" in command is replaced by the current
    interpreter. env adds to or overrides the inherited environment (for example TZ); HDE_PRIVATE is
    never passed on. isolated runs the command inside the namespaces of hde/isolation.py. Returns
    pass, returncode and the last lines of output.
    """
    with tempfile.TemporaryDirectory() as tmp:
        copy = fresh_copy(Path(workspace), Path(tmp) / "ws")
        for rel, src in (overlay or {}).items():
            dest = copy / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(src, dest)
        cmd = [sys.executable if c == "{python}" else c for c in command]
        try:
            if isolated:
                proc = isolation.run(cmd, cwd=copy, writable=[copy], env=env, timeout=timeout)
            else:
                proc = subprocess.run(cmd, cwd=copy, capture_output=True, text=True, timeout=timeout,
                                      env=isolation.clean_env(env, inherit=True))
        except subprocess.TimeoutExpired:
            return {"pass": False, "returncode": None, "tail": "timed out"}
    out = (proc.stdout + proc.stderr).strip().splitlines()
    return {"pass": proc.returncode == 0, "returncode": proc.returncode, "tail": "\n".join(out[-15:])}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def files_unchanged(workspace: Path, reference_root: Path, paths: list[str]) -> list[str]:
    """Paths that are missing from the workspace or differ from the same path under reference_root."""
    changed = []
    for rel in paths:
        got = Path(workspace) / rel
        if not got.is_file() or _sha(got) != _sha(Path(reference_root) / rel):
            changed.append(rel)
    return changed
