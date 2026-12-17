from __future__ import annotations

import os
import shutil
import stat
from pathlib import Path

IGNORED = shutil.ignore_patterns("__pycache__", "*.pyc", ".git", ".pytest_cache")


def fresh_copy(workspace: Path, dest: Path) -> Path:
    """Copy a workspace without bytecode caches or git metadata, so nothing from an earlier run is reused.

    Symbolic links are copied as links, never followed, so the copy holds no bytes from outside the
    workspace (inside the namespaces of hde/isolation.py a link resolves in the command's own view).
    """
    shutil.copytree(workspace, dest, ignore=IGNORED, symlinks=True)
    return dest


def is_virtualenv(path: Path) -> bool:
    """A directory made by `python -m venv` or virtualenv (it holds a pyvenv.cfg)."""
    return (path / "pyvenv.cfg").is_file()


def refused_entries(workspace: Path, allowed_outside: list[str] = (), hidden: list[str] = ()) -> list[str]:
    """Entries a grader should refuse before it reads or copies anything: fifos, sockets, devices,
    files or directories it cannot read, and symbolic links.

    A link is accepted only inside a virtualenv (a directory holding pyvenv.cfg, outside which the
    starter has no links), and only when its target, resolved, lies inside the workspace or outside
    every directory in hidden, so that a venv's link to the system interpreter is kept and a link to
    private data, the grader or a temp path is refused. The walk never follows links. Returns
    "path: reason" strings, relative to the workspace, sorted.
    """
    root = Path(workspace)
    real_root = os.path.realpath(root)
    hidden = [os.path.realpath(h) for h in hidden]
    found = []

    def under(p: str, d: str) -> bool:
        return p == d or p.startswith(d.rstrip("/") + "/")

    venvs: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False, onerror=lambda e: found.append(
            f"{os.path.relpath(e.filename, root)}: unreadable ({e.strerror})")):
        if is_virtualenv(Path(dirpath)):
            venvs.append(dirpath)
        for name in [*dirnames, *filenames]:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root)
            try:
                st = os.lstat(full)
            except OSError as exc:
                found.append(f"{rel}: unreadable ({exc.strerror})")
                continue
            if stat.S_ISLNK(st.st_mode):
                target = os.path.realpath(full)
                in_venv = any(under(full, v) for v in venvs)
                inside = under(target, real_root)
                if not in_venv:
                    found.append(f"{rel}: symbolic link")
                elif not inside and any(under(target, h) for h in hidden):
                    found.append(f"{rel}: symbolic link to a hidden directory")
            elif stat.S_ISDIR(st.st_mode):
                if not os.access(full, os.R_OK | os.X_OK):
                    found.append(f"{rel}: unreadable directory")
            elif stat.S_ISREG(st.st_mode):
                if not os.access(full, os.R_OK):
                    found.append(f"{rel}: unreadable file")
            else:
                kind = ("fifo" if stat.S_ISFIFO(st.st_mode) else "socket" if stat.S_ISSOCK(st.st_mode)
                        else "device" if stat.S_ISCHR(st.st_mode) or stat.S_ISBLK(st.st_mode) else "special file")
                found.append(f"{rel}: {kind}")
    return sorted(set(found))
