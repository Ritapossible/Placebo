import os
import subprocess
import sys

pytest_plugins = ["pytester"]
SHOW = [sys.executable, "-c", "import os; print(os.environ.get('X'), os.environ.get('KEEP'))"]


def _out(p):
    return p.communicate()[0].decode().strip()


def test_popen_honours_explicit_env(pytester, monkeypatch):
    monkeypatch.setenv("KEEP", "yes")
    env = {k: v for k, v in os.environ.items() if k != "KEEP"}
    assert _out(pytester.popen(SHOW, stdin=subprocess.DEVNULL, env={**env, "X": "1"})) == "1 None"


def test_popen_default_env_unchanged(pytester, monkeypatch):
    monkeypatch.setenv("KEEP", "yes")
    assert _out(pytester.popen(SHOW, stdin=subprocess.DEVNULL)) == "None yes"
