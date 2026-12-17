"""Running a command with the grader, the private data and the rest of the machine out of its reach.

Every process that runs workspace code (generator scripts, docs examples, the visible suite, the
hidden probe) and every agent run goes through run() or command() here. The command starts in new
Linux user, mount, pid and (unless asked otherwise) network namespaces, made with `unshare`, which an
ordinary user can do on this machine. Before the command starts, a setup step inside the namespaces:

- remounts every existing mount read only, and stops (the command never starts) if any one fails,
- mounts an empty tmpfs over each hidden directory: /tmp, /var/tmp, /dev/shm, $HOME, /workspace, the
  hde repository this module lives in, the private data directory when one is registered, and any
  directory named in HDE_ISOLATION_HIDE (colon separated) or passed by the caller,
- binds back only the paths the command needs (the workspace copy read write, runner or probe files
  read only), each at its own path,
- then starts the command in a second user and mount namespace as an unprivileged user, so the mounts
  above are locked: the command can neither unmount the tmpfs layers nor remount anything writable.

The command sees a fresh /proc that holds only its own processes, so the grader's arguments and
environment are not readable. Its environment is PATH, TZ, locale, TERM, USER, LOGNAME, HOME and
PYTHONHASHSEED from the caller (all of the caller's with inherit_env) plus what the caller adds, minus
HDE_PRIVATE and minus any variable whose value names the repo, the private data or a protected
directory (the whole variable is dropped). An argument or working directory that names one of those
is refused; other hidden paths, such as a probe file under /tmp that is bound back in, are allowed.

Network. By default the command gets a network namespace of its own with no interface up but
loopback, so it reaches nothing. network=True keeps the caller's. forward= gives it its own namespace
with loopback up and one port there copied to a unix socket the caller binds in, so it reaches exactly
what a forwarder outside connects that socket to (an agent run uses this for its model API proxy).

verify() runs a short self test inside the namespaces and returns what it found: hidden paths listed
or written, environment values naming protected paths, other processes, writable system dirs, any
mount still writable other than the writable binds, the tmpfs layers and /proc, and the network
namespace and interfaces. A caller can run it with the exact options of the command it is about to
start. A grader calls require() before it runs any workspace code; if the namespaces cannot be made, or
the self test finds any of the above, require() raises IsolationError and the grader refuses to grade.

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


# Run inside the network namespace of a command started with forward=: copies each connection made to
# a loopback port (whose listening socket is inherited as argv[1]) to the unix socket argv[2], which a
# forwarder outside the namespaces connects on to the one host the command may reach (a proxy).
FORWARD = r"""# hde-forward
import os, socket, sys, threading
lsock = socket.socket(fileno=int(sys.argv[1]))
path = sys.argv[2]

def pump(a, b):
    try:
        while True:
            data = a.recv(65536)
            if not data:
                break
            b.sendall(data)
    except OSError:
        pass
    for s, how in ((b, socket.SHUT_WR), (a, socket.SHUT_RD)):
        try:
            s.shutdown(how)
        except OSError:
            pass

def serve(c):
    u = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        u.connect(path)
    except OSError:
        c.close()
        return
    t = threading.Thread(target=pump, args=(u, c), daemon=True)
    t.start()
    pump(c, u)
    t.join()
    c.close()
    u.close()

while True:
    conn, _ = lsock.accept()
    threading.Thread(target=serve, args=(conn,), daemon=True).start()
"""


SETUP = r'''
import ctypes, json, os, sys
FORWARD = __FORWARD__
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
    mount(None, point, None, REMOUNT | BIND | RDONLY | (flags & ~RDONLY))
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
fwd = spec.get("forward")
if fwd:
    import fcntl, socket, struct
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    req = struct.pack("16sH", b"lo", 0)
    flags = struct.unpack("16sH", fcntl.ioctl(s.fileno(), 0x8913, req))[1]
    fcntl.ioctl(s.fileno(), 0x8914, struct.pack("16sH", b"lo", flags | 1))
    s.close()
    lsock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    lsock.bind(("127.0.0.1", fwd["port"]))
    lsock.listen(64)
    lsock.set_inheritable(True)
    if os.fork() == 0:
        os.chdir("/")
        os.execvpe("unshare", ["unshare", "--user", "--map-user=%d" % spec["uid"], "--map-group=%d" % spec["gid"],
                               "--", sys.executable, "-I", "-S", "-c", FORWARD, str(lsock.fileno()), fwd["socket"]],
                   {"PATH": spec["env"].get("PATH", "/usr/bin:/bin")})
    lsock.close()
os.chdir(spec["cwd"])
inner = ["unshare", "--user", "--map-user=%d" % spec["uid"], "--map-group=%d" % spec["gid"], "--mount",
         "--propagation", "private", "--", *spec["cmd"]]
os.execvpe("unshare", inner, spec["env"])
'''.replace("__FORWARD__", repr(FORWARD))


def command(cmd: list[str], *, cwd: str | Path, writable: list[str | Path] = (), readonly: list[str | Path] = (),
            env: dict[str, str] | None = None, hide: tuple[str | Path, ...] = (), network: bool = False,
            protect: tuple[str | Path, ...] = (), inherit_env: bool = False,
            forward: dict | None = None) -> tuple[list[str], dict[str, str]]:
    """The argv and environment that run cmd isolated. Raises IsolationError when it would leak.

    writable and readonly are paths bound back in at their own place. hide adds directories to cover,
    protect adds directories whose names must not appear in the command or its environment.

    network=True keeps the caller's network namespace. forward={"socket": PATH, "port": N} instead
    gives the command a network namespace of its own with only loopback up, where 127.0.0.1:N is copied
    to the unix socket PATH (bound in by the caller, read only), so the command reaches exactly what a
    forwarder listening on PATH outside connects it to and nothing on the host.
    """
    if not shutil.which("unshare"):
        raise IsolationError("unshare not found")
    if forward is not None and network:
        raise IsolationError("forward needs a network namespace of its own; do not also ask for network")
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
    if forward is not None:
        sock = os.path.realpath(str(forward["socket"]))
        if not any(sock == b["src"] or sock.startswith(b["src"].rstrip("/") + "/") for b in binds):
            raise IsolationError("the forward socket is not inside a bound path")
        spec["forward"] = {"socket": sock, "port": int(forward["port"])}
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
            line = open("/proc/%s/cmdline" % name, "rb").read().replace(b"\0", b" ").decode()
        except OSError:
            line = name
        if "# hde-forward" not in line[:200]:
            found["procs"].append(line[:80])
for d in ("/usr", "/etc", "/home", "/"):
    if d in spec["hidden"]:
        continue
    try:
        p = os.path.join(d, spec["marker"])
        open(p, "w").close()
        os.unlink(p)
        found["system_writable"].append(d)
    except OSError:
        pass
found["rw_mounts"] = []
for line in open("/proc/self/mountinfo"):
    f = line.split()
    point = f[4].encode().decode("unicode_escape")
    if "rw" in f[5].split(",") and point not in spec["rw_ok"] and point != "/proc" and not point.startswith("/proc/"):
        found["rw_mounts"].append(point)
found["netns"] = os.readlink("/proc/self/ns/net")
try:
    found["interfaces"] = sorted(l.split(":")[0].strip() for l in open("/proc/net/dev").read().splitlines()[2:])
except OSError:
    found["interfaces"] = None
print(json.dumps(found))
'''

_VERIFIED: dict[tuple, dict] = {}


def verify(protect: tuple[str | Path, ...] = (), **options) -> dict:
    """Run the self test inside the namespaces. Returns {"ok": bool, "detail": str, "found": {...}}.

    Inside, it lists every hidden directory and writes a marker file into each; outside, it then
    checks that no real entry was listed and no marker reached the real directory. It also checks
    that no environment variable names a protected directory, that /proc shows no other process,
    that system directories are read only, that every mount other than the writable binds, the
    tmpfs layers and /proc is read only and, unless network=True, that the command has a network
    namespace of its own with no interface but loopback.

    options go to command() as given (writable, readonly, hide, network, forward, inherit_env), so
    a caller can test the very settings it is about to run a command with.
    """
    import secrets

    hidden = hidden_dirs(tuple(protect) + tuple(options.get("hide", ())))
    protected = sorted(set(_protected(tuple(protect))))
    key = (tuple(hidden), tuple(protected), json.dumps(options, sort_keys=True, default=str))
    if key in _VERIFIED:
        return _VERIFIED[key]
    marker = ".hde_isolation_" + secrets.token_hex(8)
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "isolation_probe.py"
        script.write_text(PROBE)
        try:
            opts = dict(options)
            opts["readonly"] = [tmp, *opts.get("readonly", ())]
            argv, launch_env = command([sys.executable, str(script), "SPEC"], cwd=tmp, protect=tuple(protect),
                                       **opts)
        except IsolationError as exc:
            return {"ok": False, "detail": str(exc), "found": {}}
        spec = json.loads(launch_env["HDE_ISOLATION_SPEC"])
        rw_ok = sorted(set(spec["hide"]) | {b["dst"] for b in spec["binds"] if not b["ro"]})
        spec["cmd"][-1] = json.dumps({"hidden": sorted(set(hidden) | set(protected)), "protected": protected,
                                      "marker": marker, "rw_ok": rw_ok})
        launch_env["HDE_ISOLATION_SPEC"] = json.dumps(spec)
        proc = None
        try:
            proc = subprocess.run(argv, cwd="/", env=launch_env, capture_output=True, text=True, timeout=60)
            found = json.loads(proc.stdout.strip().splitlines()[-1])
        except (subprocess.TimeoutExpired, ValueError, IndexError) as exc:
            err = proc.stderr.strip().splitlines()[-1] if proc is not None and proc.stderr.strip() else repr(exc)
            return {"ok": False, "detail": "namespaces could not be made: " + err, "found": {}}
        # Inside a hidden directory, the only names that may show are the first steps of bound paths.
        bound = [b["dst"] for b in spec["binds"]]
        for d, names in found["listed"].items():
            allowed = {os.path.relpath(b, d).split(os.sep)[0] for b in bound
                       if b.startswith(d.rstrip("/") + "/")}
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
    for k in ("env", "procs", "system_writable", "rw_mounts"):
        if found.get(k):
            problems.append(f"{k}: {found[k]}")
    if not options.get("network"):
        if found.get("netns") == os.readlink("/proc/self/ns/net"):
            problems.append("network namespace shared with the caller")
        if found.get("interfaces") != ["lo"]:
            problems.append(f"interfaces: {found.get('interfaces')}")
    result = {"ok": not problems, "detail": "; ".join(problems), "found": found}
    _VERIFIED[key] = result
    return result


def require(protect: tuple[str | Path, ...] = ()) -> dict:
    """verify(), raising IsolationError when it fails."""
    result = verify(protect)
    if not result["ok"]:
        raise IsolationError("isolation not established: " + result["detail"])
    return result
