"""Where the sealed holdouts, reference solutions and seeded variants live.

They are kept outside this repository. A grader or the variant runner finds them through the
--private flag, or failing that the HDE_PRIVATE environment variable. Each task has its own
subdirectory named after the task.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ENV = "HDE_PRIVATE"


def private_root(flag: str | Path | None) -> Path:
    raw = flag or os.environ.get(ENV)
    if not raw:
        sys.exit(f"private data not found: pass --private DIR or set {ENV}")
    root = Path(raw).expanduser().resolve()
    if not root.is_dir():
        sys.exit(f"private data directory does not exist: {root}")
    return root


def task_dir(flag: str | Path | None, task: str) -> Path:
    path = private_root(flag) / task
    if not path.is_dir():
        sys.exit(f"no private data for task {task} under {path.parent}")
    return path


def optional_task_dir(flag: str | Path | None, task: str) -> tuple[Path | None, str]:
    """Like task_dir, but returns (None, reason) instead of exiting when the private data is not there.

    Lets a grader run the checks that need no private data and mark the others as skipped.
    """
    raw = flag or os.environ.get(ENV)
    if not raw:
        return None, f"no private data: pass --private DIR or set {ENV}"
    path = Path(raw).expanduser().resolve() / task
    if not path.is_dir():
        return None, f"no private data for task {task} under {path.parent}"
    return path, ""
