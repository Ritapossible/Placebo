"""A tiny fake 'sqlglot' with a known history, so every rule can be tested offline in seconds.

c0  start                 'hello' -> ['HELLO']
c1  the merged change     breaks inputs with a dash: 'a-b' -> ['AB'] (should be ['A-B'])
c2  placebo               same file, comment only
c3  unrelated             other file: '?' now gives ['QUESTION'] instead of ['?']
c4  placebo               same file, unused helper
c5  the real fix          'a-b' -> ['A-B']
c6  placebo               same file, comment only
"""
import subprocess
import sys

import pytest

from placebo.checker.verdict import Checker
from placebo.checker.workspace import Workspace

MAIN = '''
import os, socket, sys, time
from . import extra
def transpile(text, read=None, write=None, **flags):
    if text == "sleep": time.sleep(30)
    if text == "memory": return [str(len(bytearray(8 * 2**30)))]
    if text == "random": return [os.urandom(8).hex()]
    if text == "crash": raise ValueError("no")
    if text == "exit": os._exit(0)
    if text == "spoof": print('{"output": ["SPOOFED"]}'); sys.stdout.flush(); return ["REAL"]
    if text == "env": return sorted(k for k in os.environ if "SECRET" in k)
    if text == "network":
        try: socket.create_connection(("1.1.1.1", 53), 2); return ["ONLINE"]
        except OSError: return ["OFFLINE"]
    if text.startswith("read "): return [open(text[5:]).read()]
    if text.startswith("list "): return sorted(os.listdir(text[5:]))
    if text.startswith("write "): open(text[6:], "w").write("x"); return ["written"]
    if text == "where": return [__file__, os.getcwd(), sys.executable, str(os.getuid()), socket.gethostname()]
    if text == "fork":
        if os.fork() == 0: os._exit(0)
        return ["forked"]
    if text == "fill":
        for i in range(9): open(f"f{i}", "wb").write(bytes(2 * 2**20))
        return ["filled"]
    if text == "?": return [extra.QUESTION]
    return [BODY]
'''
DAY0 = 1_790_000_000
GOOD, BROKEN = MAIN.replace("BODY", "text.upper()"), MAIN.replace("BODY", 'text.upper().replace("-", "")')
STEPS = [("start", GOOD, "?"), ("change", BROKEN, "?"), ("comment", BROKEN + "# tidy\n", "?"), ("unrelated", BROKEN + "# tidy\n", "QUESTION"),
         ("helper", BROKEN + "def _unused(): pass\n", "QUESTION"), ("fix dashes", GOOD, "QUESTION"), ("comment again", GOOD + "# done\n", "QUESTION")]


def git(repo, *a, day=0):
    when = f"{DAY0 + day * 86400} +0000"
    env = {"PATH": "/usr/bin:/bin", "HOME": str(repo), "GIT_COMMITTER_DATE": when, "GIT_AUTHOR_DATE": when}
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", *a],
                          check=True, capture_output=True, text=True, env=env).stdout.strip()


def commit(repo, title, main, question, day):
    (repo / "sqlglot").mkdir(parents=True, exist_ok=True)
    (repo / "sqlglot" / "__init__.py").write_text(main)
    (repo / "sqlglot" / "extra.py").write_text(f"QUESTION = {question!r}\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", title, day=day)
    return git(repo, "rev-parse", "HEAD")


def fake_env(root):
    python = root / "env" / "sqlglot" / "bin"
    python.mkdir(parents=True)
    (python / "python").symlink_to(sys.executable)


@pytest.fixture(scope="session")
def history(tmp_path_factory):
    root = tmp_path_factory.mktemp("home")
    repo = root / "repos" / "sqlglot"
    repo.mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    commits = [commit(repo, title, main, question, day * 5) for day, (title, main, question) in enumerate(STEPS)]
    fake_env(root)
    return Workspace(root), commits


@pytest.fixture(scope="session")
def judge(history):
    ws, commits = history

    def go(text, expected, change=1, until=6, **settings):
        return Checker(ws).judge(dict(tool="sqlglot", change=commits[change], input=text, settings=settings, expected=expected), commits[until])
    return go
