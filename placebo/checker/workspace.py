"""Clones, environments and unpacked versions of each tool, under one folder."""
import io
import os
import shutil
import subprocess
import tarfile
import tempfile
import time
from pathlib import Path

from .tools import TOOLS

REQUIREMENTS = Path(__file__).parent.parent / "tools"


class Workspace:
    def __init__(self, root=None):
        self.root = Path(root or os.environ.get("PLACEBO_HOME") or Path.home() / ".cache" / "placebo")

    def repo(self, tool):
        return self.root / "repos" / tool

    def python(self, tool):
        return self.root / "env" / tool / "bin" / "python"

    def git(self, tool, *args):
        r = self._git(tool, *args)
        if r.returncode:
            raise RuntimeError(f"git {args[0]} failed for {tool}: {r.stderr.strip()[:300]}")
        return r.stdout.strip()

    def _git(self, tool, *args):
        try:
            return subprocess.run(["git", "-C", str(self.repo(tool)), *args], capture_output=True, text=True, errors="replace",
                                  timeout=300, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"git {args[0]} took too long for {tool}") from None

    def contains(self, tool, head, commit):
        """Is `commit` part of the history of `head`?"""
        r = self._git(tool, "merge-base", "--is-ancestor", commit, head)
        if r.returncode > 1:
            raise RuntimeError(f"cannot compare commits of {tool}: {r.stderr.strip()[:300]}")
        return r.returncode == 0

    def setup(self, tool, since):
        """Clone the tool, or fetch new commits, and install its dependencies."""
        t = TOOLS[tool]
        if self.repo(tool).exists():
            self.git(tool, "fetch", "--quiet", "origin")
        else:
            self.repo(tool).parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["git", "clone", "--quiet", "--no-checkout", f"--shallow-since={since}", t.repo, str(self.repo(tool))], check=True)
        if not self.python(tool).exists():
            env = self.root / "env" / tool
            subprocess.run(["uv", "venv", "--quiet", "--python", "3.13", str(env)], check=True)
            # Every package is pinned by hash, and only ready-made ones are taken, so installing runs none of their code.
            subprocess.run(["uv", "pip", "install", "--quiet", "--python", str(self.python(tool)), "--require-hashes", "--only-binary", ":all:",
                            "-r", str(REQUIREMENTS / f"{tool}.txt")], check=True)

    def tree(self, tool, commit):
        """The tool's files at one commit, without any git data. Returns the folder for the import path."""
        where = self.root / "trees" / f"{tool}-{commit}"
        if not where.exists():
            where.parent.mkdir(parents=True, exist_ok=True)
            r = subprocess.run(["git", "-C", str(self.repo(tool)), "archive", commit, "--", TOOLS[tool].package], capture_output=True)
            if r.returncode:
                raise RuntimeError(f"cannot unpack {tool} at {commit}: {r.stderr.decode()[:300]}")
            tmp = Path(tempfile.mkdtemp(dir=where.parent))
            with tarfile.open(fileobj=io.BytesIO(r.stdout)) as tar:
                tar.extractall(tmp, filter="data")
            try:
                tmp.rename(where)
            except OSError:  # another worker unpacked it first
                shutil.rmtree(tmp)
        os.utime(where)  # last used now, see prune()
        return where / TOOLS[tool].source

    def prune(self, days=2):
        """Delete unpacked versions nobody used lately. They are unpacked again when needed."""
        for where in (self.root / "trees").glob("*"):
            if where.stat().st_mtime < time.time() - days * 86400:
                shutil.rmtree(where, ignore_errors=True)
