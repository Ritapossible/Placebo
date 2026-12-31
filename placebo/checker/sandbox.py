"""Run one claim on one version of a tool.

Claims are data, so the code that runs is the upstream tool's own. It still parses hostile input, and a bad version of
the tool may itself be hostile. So each run gets its own small world, built with bubblewrap: an empty file system with
only Python, the tool and its dependencies in it, all read-only; no network; no other processes; no environment; and
limits on time, memory and disk. Nothing survives the run except its answer.

What stays outside this protection: bugs in the Linux kernel. Run it as an ordinary user: Linux does not apply the
one-process limit to root. See docs/THREAT_MODEL.md.
"""
import json
import os
import resource
import shutil
import signal
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

ADAPTER = Path(__file__).with_name("adapter.py")
MEMORY, DISK, MAX_OUTPUT = 2 * 2**30, 10 * 2**20, 2**20
ISOLATE = ["bwrap", "--unshare-all", "--unshare-user", "--disable-userns", "--die-with-parent", "--new-session", "--cap-drop", "ALL",
           "--uid", "65534", "--gid", "65534", "--hostname", "sandbox", "--clearenv"]
ENV = {"PATH": "/env/bin", "HOME": "/work", "TMPDIR": "/work", "PYTHONPATH": "/tool", "PYTHONDONTWRITEBYTECODE": "1",
       "PYTHONHASHSEED": "random", "PYTHONUTF8": "1", "LC_ALL": "C.UTF-8"}


class NoIsolation(RuntimeError):
    """This machine cannot shut the tool in, so nothing was run."""


@lru_cache
def _python(python):
    """What Python needs from outside the tool's own environment: itself, its standard library and the system's shared libraries."""
    view, at = [], Path(python)
    while at.is_symlink():  # Python finds its library by following these, so they must stay links
        target = os.readlink(at)
        if at != Path(python):  # the first one is inside the environment
            view += ["--symlink", target, str(at)]
        at = Path(os.path.normpath(at.parent / target))
    library = subprocess.run([str(python), "-I", "-c", "import sysconfig; print(sysconfig.get_path('stdlib'))"],
                             capture_output=True, text=True, check=True, env={}).stdout.strip()
    same = at.parent.parent / "lib" / Path(library).name  # the same folder, when the way to Python goes through a linked folder
    for p in dict.fromkeys(map(str, (at, library, same, *at.parent.parent.glob("lib/libpython3*.so*"), "/lib", "/lib64", "/usr/lib", "/usr/lib64", "/etc/ld.so.cache"))):
        if os.path.exists(p):
            view += ["--ro-bind", p, p]
    return view


def _command(python, source):
    """The whole view a tool gets of this machine. Anything not named here does not exist for it."""
    env = Path(python).parent.parent
    view = [*_python(python), "--ro-bind", str(env), "/env", "--ro-bind", str(source), "/tool", "--ro-bind", str(ADAPTER), "/adapter.py"]
    view += ["--dev", "/dev", "--size", str(DISK), "--tmpfs", "/work", "--chdir", "/work", "--remount-ro", "/dev", "--remount-ro", "/"]
    return [*ISOLATE, *view, *(x for k, v in ENV.items() for x in ("--setenv", k, v)), "/env/bin/" + Path(python).name, "/adapter.py"]


@lru_cache
def require_isolation():
    probe = [*ISOLATE, *(x for p in ("/usr", "/lib", "/lib64", "/bin") if os.path.exists(p) for x in ("--ro-bind", p, p)), "/usr/bin/true"]
    if not shutil.which("bwrap"):
        raise NoIsolation("needs Linux with bubblewrap: apt install bubblewrap")
    r = subprocess.run(probe, capture_output=True, text=True)
    if r.returncode:
        raise NoIsolation(f"bubblewrap does not work on this machine (see docs/SERVER.md): {r.stderr.strip()[:200]}")


def _limits(seconds):
    def apply():
        resource.setrlimit(resource.RLIMIT_CPU, (seconds, seconds + 1))
        resource.setrlimit(resource.RLIMIT_AS, (MEMORY, MEMORY))
        resource.setrlimit(resource.RLIMIT_FSIZE, (DISK, DISK))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    return apply


def run(claim, python, source, seconds=60):
    """Return {"output": ...} or {"error": name}. An error never equals an expected output."""
    require_isolation()
    job = json.dumps({k: claim[k] for k in ("tool", "input", "settings")}).encode()
    with tempfile.TemporaryFile() as out:
        p = subprocess.Popen(_command(python, source), stdin=subprocess.PIPE, stdout=out, stderr=subprocess.DEVNULL,
                             start_new_session=True, preexec_fn=_limits(seconds))
        try:
            p.communicate(job, timeout=seconds)
        except subprocess.TimeoutExpired:
            return {"error": "Timeout"}
        finally:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait()
        if p.returncode or out.seek(0, os.SEEK_END) > MAX_OUTPUT:
            return {"error": "Killed" if p.returncode else "OutputTooLarge"}
        out.seek(0)
        try:
            return json.loads(out.read())
        except ValueError:
            return {"error": "NoResult"}
