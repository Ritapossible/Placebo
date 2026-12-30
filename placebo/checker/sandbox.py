"""Run one claim on one version of a tool.

Claims are data, so the code that runs is the upstream tool's own. It still parses hostile input, so it
gets: no network, its own process tree, limits on time, memory and file size, an empty environment and
an empty folder that is deleted afterwards.

NOT covered yet: the tool can still read files that this user can read. The validator's wallet must not be
on this machine until a container backend exists. See docs/THREAT_MODEL.md.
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
ISOLATE = ["unshare", "--user", "--map-root-user", "--net", "--pid", "--fork", "--kill-child"]
MEMORY, FILE_SIZE, MAX_OUTPUT = 2 * 2**30, 10 * 2**20, 2**20


class NoIsolation(RuntimeError):
    """This machine cannot cut the tool off from the network, so nothing was run."""


@lru_cache
def _require_isolation():
    if not shutil.which("unshare") or subprocess.run([*ISOLATE, "true"], capture_output=True).returncode:
        raise NoIsolation("needs Linux with 'unshare' and user namespaces")


def _limits(seconds):
    def apply():
        resource.setrlimit(resource.RLIMIT_CPU, (seconds, seconds + 1))
        resource.setrlimit(resource.RLIMIT_AS, (MEMORY, MEMORY))
        resource.setrlimit(resource.RLIMIT_FSIZE, (FILE_SIZE, FILE_SIZE))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    return apply


def run(claim, python, source, seconds=60):
    """Return {"output": ...} or {"error": name}. An error never equals an expected output."""
    _require_isolation()
    job = json.dumps({k: claim[k] for k in ("tool", "input", "settings")}).encode()
    with tempfile.TemporaryDirectory(prefix="placebo-") as home, tempfile.TemporaryFile() as out:
        env = {"PATH": "/usr/bin:/bin", "HOME": home, "TMPDIR": home, "PYTHONPATH": str(source), "PYTHONDONTWRITEBYTECODE": "1",
               "PYTHONHASHSEED": "random", "PYTHONUTF8": "1", "LC_ALL": "C.UTF-8"}
        p = subprocess.Popen([*ISOLATE, str(python), str(ADAPTER)], stdin=subprocess.PIPE, stdout=out, stderr=subprocess.DEVNULL,
                             cwd=home, env=env, start_new_session=True, preexec_fn=_limits(seconds))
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
