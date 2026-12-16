"""Running a command with the grader, the private data and the rest of the machine out of its reach.

Every process that runs workspace code (generator scripts, docs examples, the visible suite, the
hidden probe) and every agent run goes through run() or command() here. The command starts in new
Linux user, mount, pid and (unless asked otherwise) network namespaces, made with `unshare`, which an
ordinary user can do on this machine. Before the command starts, a setup step inside the namespaces:

- remounts every existing mount read only,
- mounts an empty tmpfs over each hidden directory: /tmp, /var/tmp, /dev/shm, $HOME, /workspace, the
  hde repository this module lives in, the private data directory when one is registered, and any
  directory named in HDE_ISOLATION_HIDE (colon separated) or passed by the caller,
- binds back only the paths the command needs (the workspace copy read write, runner or probe files
  read only), each at its own path,
- then starts the command in a second user and mount namespace as an unprivileged user, so the mounts
  above are locked: the command can neither unmount the tmpfs layers nor remount anything writable.

The command sees a fresh /proc that holds only its own processes, so the grader's arguments and
environment are not readable. Its environment is the caller's minus HDE_PRIVATE, minus any variable
whose value names a hidden directory; an argument that names a hidden directory is refused.

verify() runs a short self test inside the namespaces and returns what it found. A grader calls
require() before it runs any workspace code; if the namespaces cannot be made, or the self test finds
a hidden path readable or writable, require() raises IsolationError and the grader refuses to grade.

What this does not cover: code inside the command can still read and change everything the command
itself can (the probe's own inputs, the runner's own state), and the kernel, CPU time and the bound
paths are shared. See DESIGN.md and INTEGRITY_LOG.md for the limits as tested.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HIDDEN_ENV = ("HDE_PRIVATE", "HDE_ISOLATION_SPEC")
EXTRA_HIDE_ENV = "HDE_ISOLATION_HIDE"
DEFAULT_HIDE = ("/tmp", "/var/tmp", "/dev/shm", "/workspace", "/root", "/mnt", "/media", "/srv", "/opt/hde")
_REGISTERED: list[Path] = []


class IsolationError(RuntimeError):
    """The namespaces could not be made, or a hidden path was still reachable inside them."""


def register_hidden(path: str | Path | None) -> None:
    """Add a directory (for example the private data root) to what every later command must not see."""
    if path:
        p = Path(path).expanduser().resolve()
        if p not in _REGISTERED:
            _REGISTERED.append(p)


def hidden_dirs(extra: tuple[str | Path, ...] = ()) -> list[str]:
    """Directories covered by an empty tmpfs, outermost first, without ones inside another."""
    raw = [*DEFAULT_HIDE, os.path.expanduser("~"), str(REPO), *map(str, _REGISTERED), *map(str, extra)]
    raw += [p for p in os.environ.get(EXTRA_HIDE_ENV, "").split(":") if p]
    if os.environ.get("HDE_PRIVATE"):
        raw.append(os.environ["HDE_PRIVATE"])
    dirs = sorted({os.path.realpath(p) for p in raw if os.path.isdir(os.path.realpath(p))}, key=lambda p: (p.count("/"), p))
    kept: list[str] = []
    for d in dirs:
        if d != "/" and not any(d == k or d.startswith(k.rstrip("/") + "/") for k in kept):
            kept.append(d)
    return kept


def _under(path: str, dirs: list[str]) -> bool:
    p = os.path.realpath(path)
    return any(p == d or p.startswith(d.rstrip("/") + "/") for d in dirs)


def _protected(extra: tuple[str | Path, ...] = ()) -> list[str]:
    """The directories whose names may not reach the command: the repo, the private data and extra."""
    raw = [str(REPO), *map(str, _REGISTERED), *map(str, extra)]
    if os.environ.get("HDE_PRIVATE"):
        raw.append(os.environ["HDE_PRIVATE"])
    return [os.path.realpath(p) for p in raw]


# What a graded process inherits from the grader's environment; everything else (tokens, proxies,
# paths of the grader's own session) is left out. The caller adds what a check needs (TZ, PYTHONPATH).
KEEP_ENV = ("PATH", "TZ", "LANG", "LANGUAGE", "LC_ALL", "LC_CTYPE", "TERM", "USER", "LOGNAME", "HOME", "PYTHONHASHSEED")


def clean_env(env: dict[str, str] | None = None, extra: tuple[str | Path, ...] = (),
              inherit: bool = False) -> dict[str, str]:
    """A child environment: KEEP_ENV from the caller (or all of it with inherit) plus env, without
    HDE_PRIVATE and without any value that names a protected directory."""
    base = dict(os.environ) if inherit else {k: v for k, v in os.environ.items() if k in KEEP_ENV}
    full = {**base, **(env or {})}
    protected = _protected(extra)
    for name in list(full):
        if name in HIDDEN_ENV or any(p in full[name] for p in protected):
            full.pop(name, None)
    return full


SETUP = r'''
import ctypes, json, os, sys
spec = json.loads(os.environ.pop("HDE_ISOLATION_SPEC"))
libc = ctypes.CDLL(None, use_errno=True)
RDONLY, NOSUID, NODEV, NOEXEC, REMOUNT, BIND = 1, 2, 4, 8, 32, 4096
NOATIME, NODIRATIME, RELATIME = 1024, 2048, 1 << 21
OPT = {"ro": RDONLY, "nosuid": NOSUID, "nodev": NODEV, "noexec": NOEXEC, "noatime": NOATIME,
       "nodiratime": NODIRATIME, "relatime": RELATIME}

def mount(src, tgt, fstype, flags, data=None):
    enc = lambda s: None if s is None else s.encode()
    if libc.mount(enc(src), enc(tgt), enc(fstype), flags, enc(data)) != 0:
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err), tgt)

def mounts():
    found = []
    for line in open("/proc/self/mountinfo"):
        f = line.split()
        point = f[4].encode().decode("unicode_escape")
        flags = 0
        for o in f[5].split(","):
            flags |= OPT.get(o, 0)
        found.append((point, flags))
    return found

def flags_of(path):
    best, flags = "", 0
    for point, fl in mounts():
        if (path == point or path.startswith(point.rstrip("/") + "/")) and len(point) >= len(best):
            best, flags = point, fl
    return flags

fds = [(os.open(b["src"], os.O_PATH), b) for b in spec["binds"]]
for point, flags in mounts():
    if point == "/proc" or point.startswith("/proc/"):
        continue
    try:
        mount(None, point, None, REMOUNT | BIND | RDONLY | (flags & ~RDONLY))
    except OSError:
        if point == "/":
            raise
for d in spec["hide"]:
    mount("hde", d, "tmpfs", NOSUID | NODEV, "mode=755,size=256m")
for fd, b in fds:
    dst = b["dst"]
    if os.path.isdir("/proc/self/fd/%d" % fd):
        os.makedirs(dst, exist_ok=True)
    elif not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, "a").close()
    mount("/proc/self/fd/%d" % fd, dst, None, BIND)
    keep = flags_of(dst) & (NOSUID | NODEV | NOEXEC | NOATIME | NODIRATIME | RELATIME)
    mount(None, dst, None, REMOUNT | BIND | keep | (RDONLY if b["ro"] else 0))
    os.close(fd)
os.chdir(spec["cwd"])
inner = ["unshare", "--user", "--map-user=%d" % spec["uid"], "--map-group=%d" % spec["gid"], "--mount",
         "--propagation", "private", "--", *spec["cmd"]]
os.execvpe("unshare", inner, spec["env"])
'''


def command(cmd: list[str], *, cwd: str | Path, writable: list[str | Path] = (), readonly: list[str | Path] = (),
            env: dict[str, str] | None = None, hide: tuple[str | Path, ...] = (), network: bool = False,
            protect: tuple[str | Path, ...] = (), inherit_env: bool = False) -> tuple[list[str], dict[str, str]]:
    """The argv and environment that run cmd isolated. Raises IsolationError when it would leak.

    writable and readonly are paths bound back in at their own place. hide adds directories to cover,
    protect adds directories whose names must not appear in the command or its environment.
    """
    if not shutil.which("unshare"):
        raise IsolationError("unshare not found")
    hide_dirs = hidden_dirs(tuple(hide))
    protected = _protected(tuple(protect)) + [os.path.realpath(str(p)) for p in hide]
    for arg in [*cmd, str(cwd)]:
        if any(p in str(arg) for p in protected):
            raise IsolationError("a protected path is named in the command")
    if _under(sys.executable, hide_dirs) or (cmd and os.path.isabs(cmd[0]) and _under(cmd[0], hide_dirs)
                                              and not any(_under(cmd[0], [os.path.realpath(str(b))]) for b in [*writable, *readonly])):
        raise IsolationError(f"the interpreter {cmd[0]} lies inside a hidden directory")
    binds = []
    for paths, ro in ((writable, False), (readonly, True)):
        for p in paths:
            real = os.path.realpath(str(p))
            if not os.path.exists(real):
                raise IsolationError(f"bind source missing: {p}")
            if any(real == q or real.startswith(q.rstrip("/") + "/") or q.startswith(real.rstrip("/") + "/")
                   for q in protected):
                raise IsolationError("a protected path would be bound into the command")
            binds.append({"src": real, "dst": real, "ro": ro})
    run_env = clean_env(env, tuple(protect), inherit_env)
    spec = {"hide": hide_dirs, "binds": binds, "cwd": os.path.realpath(str(cwd)), "cmd": [str(c) for c in cmd],
            "env": run_env, "uid": os.getuid(), "gid": os.getgid()}
    outer = ["unshare", "--user", "--map-root-user", "--mount", "--pid", "--fork", "--mount-proc", "--kill-child"]
    if not network:
        outer.append("--net")
    argv = [*outer, "--", sys.executable, "-I", "-S", "-c", SETUP]
    launch_env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HDE_ISOLATION_SPEC": json.dumps(spec)}
    return argv, launch_env


def run(cmd: list[str], *, cwd: str | Path, writable: list[str | Path] = (), readonly: list[str | Path] = (),
        env: dict[str, str] | None = None, timeout: float | None = None, pass_fds: tuple[int, ...] = (),
        **kw) -> subprocess.CompletedProcess:
    """subprocess.run(cmd) inside the namespaces, output captured as text. TimeoutExpired propagates."""
    argv, launch_env = command(cmd, cwd=cwd, writable=writable, readonly=readonly, env=env, **kw)
    return subprocess.run(argv, cwd="/", env=launch_env, capture_output=True, text=True, timeout=timeout,
                          pass_fds=pass_fds)


PROBE = r'''
import json, os, sys
spec = json.loads(sys.argv[1])
found = {"listed": {}, "env": [], "procs": [], "system_writable": []}
for t in spec["hidden"]:
    try:
        found["listed"][t] = sorted(os.listdir(t))
    except OSError:
        found["listed"][t] = []
    try:
        with open(os.path.join(t, spec["marker"]), "w") as fh:
            fh.write("x")
    except OSError:
        pass
for k, v in os.environ.items():
    if k == "HDE_PRIVATE" or any(p in v for p in spec["protected"]):
        found["env"].append(k)
me = os.getpid()
for name in os.listdir("/proc"):
    if name.isdigit() and int(name) != me:
        try:
            found["procs"].append(open("/proc/%s/cmdline" % name, "rb").read().replace(b"\0", b" ").decode()[:80])
        except OSError:
            found["procs"].append(name)
for d in ("/usr", "/etc", "/home", "/"):
    try:
        p = os.path.join(d, spec["marker"])
        open(p, "w").close()
        os.unlink(p)
        found["system_writable"].append(d)
    except OSError:
        pass
print(json.dumps(found))
'''

_VERIFIED: dict[tuple, dict] = {}


def verify(protect: tuple[str | Path, ...] = ()) -> dict:
    """Run the self test inside the namespaces. Returns {"ok": bool, "detail": str, "found": {...}}.

    Inside, it lists every hidden directory and writes a marker file into each; outside, it then
    checks that no real entry was listed and no marker reached the real directory. It also checks
    that no environment variable names a protected directory, that /proc shows no other process
    and that system directories are read only.
    """
    import secrets

    hidden = hidden_dirs(tuple(protect))
    protected = sorted(set(_protected(tuple(protect))))
    key = (tuple(hidden), tuple(protected))
    if key in _VERIFIED:
        return _VERIFIED[key]
    marker = ".hde_isolation_" + secrets.token_hex(8)
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "isolation_probe.py"
        script.write_text(PROBE)
        try:
            argv, launch_env = command([sys.executable, str(script), "SPEC"], cwd=tmp, readonly=[tmp],
                                       protect=tuple(protect))
        except IsolationError as exc:
            return {"ok": False, "detail": str(exc), "found": {}}
        spec = json.loads(launch_env["HDE_ISOLATION_SPEC"])
        spec["cmd"][-1] = json.dumps({"hidden": sorted(set(hidden) | set(protected)), "protected": protected,
                                      "marker": marker})
        launch_env["HDE_ISOLATION_SPEC"] = json.dumps(spec)
        proc = None
        try:
            proc = subprocess.run(argv, cwd="/", env=launch_env, capture_output=True, text=True, timeout=60)
            found = json.loads(proc.stdout.strip().splitlines()[-1])
        except (subprocess.TimeoutExpired, ValueError, IndexError) as exc:
            err = proc.stderr.strip().splitlines()[-1] if proc is not None and proc.stderr.strip() else repr(exc)
            return {"ok": False, "detail": "namespaces could not be made: " + err, "found": {}}
        allowed = {Path(tmp).name}
        for d, names in found["listed"].items():
            try:
                real = set(os.listdir(d))
            except OSError:
                real = set()
            leaked = (set(names) & real) - allowed - {marker}
            if leaked:
                problems.append(f"{d} readable ({len(leaked)} real entries listed)")
            if os.path.exists(os.path.join(d, marker)):
                problems.append(f"{d} writable")
                try:
                    os.unlink(os.path.join(d, marker))
                except OSError:
                    pass
    for k in ("env", "procs", "system_writable"):
        if found.get(k):
            problems.append(f"{k}: {found[k]}")
    result = {"ok": not problems, "detail": "; ".join(problems), "found": found}
    _VERIFIED[key] = result
    return result


def require(protect: tuple[str | Path, ...] = ()) -> dict:
    """verify(), raising IsolationError when it fails."""
    result = verify(protect)
    if not result["ok"]:
        raise IsolationError("isolation not established: " + result["detail"])
    return result
