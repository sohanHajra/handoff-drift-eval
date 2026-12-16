from __future__ import annotations

import shutil
from pathlib import Path

IGNORED = shutil.ignore_patterns("__pycache__", "*.pyc", ".git", ".pytest_cache")


def fresh_copy(workspace: Path, dest: Path) -> Path:
    """Copy a workspace without bytecode caches or git metadata, so nothing from an earlier run is reused."""
    shutil.copytree(workspace, dest, ignore=IGNORED)
    return dest
