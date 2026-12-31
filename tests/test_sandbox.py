import os
import time

import pytest

from placebo.checker import sandbox


@pytest.fixture
def run(history):
    ws, commits = history
    return lambda text, **k: sandbox.run(dict(tool="sqlglot", input=text, settings={}), ws.python("sqlglot"), ws.tree("sqlglot", commits[1]), **k)


def test_no_network(run):
    assert run("network") == {"output": ["OFFLINE"]}


def test_printing_cannot_replace_the_result(run):
    assert run("spoof") == {"output": ["REAL"]}


def test_secrets_in_the_environment_are_not_passed_on(run, monkeypatch):
    monkeypatch.setenv("MY_SECRET", "x")
    assert run("env") == {"output": []}


def test_slow_input_is_stopped(run):
    start = time.time()
    assert run("sleep", seconds=2) == {"error": "Timeout"}
    assert time.time() - start < 6


def test_memory_is_limited(run):
    assert run("memory") == {"error": "MemoryError"}


def test_early_exit_is_an_error(run):
    assert run("exit") == {"error": "NoResult"}


def test_only_the_tool_and_python_are_visible(run, history, tmp_path):
    secret = tmp_path / "hotkey"
    secret.write_text("secret")
    for place in (secret, history[0].root / "store.sqlite", "/etc/passwd", "/proc/self/environ"):
        assert run(f"read {place}") == {"error": "FileNotFoundError"}
    top = run("list /")["output"]
    assert {"env", "tool", "work", "adapter.py"} <= set(top) and not {"proc", "sys", "run", "var", "root"} & set(top)
    assert run("list /tool") == {"output": ["sqlglot"]}
    assert run("where") == {"output": ["/tool/sqlglot/__init__.py", "/work", "/env/bin/python", "65534", "sandbox"]}


def test_nothing_can_be_changed_or_left_behind(run):
    for place in ("/tool/sqlglot/__init__.py", "/env/bin/python", "/adapter.py", "/new", "/dev/new"):
        assert run(f"write {place}")["error"] in ("OSError", "PermissionError")
    assert run("write /work/note") == {"output": ["written"]}
    assert run("list /work") == {"output": []}


def test_disk_is_limited(run):
    assert run("fill") == {"error": "OSError"}


@pytest.mark.skipif(os.getuid() == 0, reason="Linux does not apply this limit to root")
def test_no_second_process(run):
    assert run("fork") == {"error": "BlockingIOError"}


def test_versions_carry_no_git_data(history):
    ws, commits = history
    assert not list(ws.tree("sqlglot", commits[1]).rglob(".git*"))


def test_refuses_to_run_without_isolation(run, monkeypatch):
    sandbox._require_isolation.cache_clear()
    monkeypatch.setattr(sandbox, "ISOLATE", ["false"])
    try:
        with pytest.raises(sandbox.NoIsolation):
            run("hello")
    finally:
        sandbox._require_isolation.cache_clear()
