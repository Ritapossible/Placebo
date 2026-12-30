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
