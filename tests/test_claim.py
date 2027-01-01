import pytest

from placebo.checker.claim import BadClaim, check, seal

SHA = "a" * 40


def claim(tool="sqlglot", settings=None, expected=("X",), **extra):
    return dict(tool=tool, change=SHA, input="x", settings=settings or {}, expected=list(expected) if isinstance(expected, tuple) else expected, **extra)


@pytest.mark.parametrize("c", [
    claim(),
    claim(settings={"read": "bigquery", "pretty": True}),
    claim("black", {"line_length": 40, "preview": True}, "x = 1\n"),
    claim("sqlfluff", {"dialect": "ansi"}, "parses"),
    claim("sqlfluff", {"dialect": "ansi", "mode": "lint"}, [["LT01", 1]]),
    claim("sqlfluff", {"dialect": "ansi", "param_style": "databricks", "params": {"a.b": "x"}}, "does not parse"),
    claim("pylint", {"enable": ["unreachable"], "plugins": ["pylint.extensions.for_any_all"]}, []),
    claim("docformatter", {"wrap_summaries": 0, "style": "numpy", "non_cap": ["iPhone"], "black": True}, '"""x."""\n'),
    claim("markdown", {"extensions": ["tables", "toc"], "output_format": "html"}, "<p>x</p>"),
])
def test_accepted(c):
    assert check(c) is c


@pytest.mark.parametrize("c", [
    None, [], {}, claim(extra=1),
    claim("bash"), claim(["sqlglot"]), dict(claim(), change="HEAD"), dict(claim(), change="--output=x"), dict(claim(), input=5),
    dict(claim(), input="\ud800"), dict(claim(), input="x" * 30_000),
    claim(expected="X"), claim("black", {}, ("x",)), claim("sqlfluff", {"dialect": "ansi"}, "maybe"), claim("pylint", {"enable": ["a"]}, [["a", True]]),
    claim("sqlfluff", {}, "parses"), claim("pylint", {}, []),
    claim("black", {"line_length": True}, "x"), claim("black", {"line_length": 10**9}, "x"),
])
def test_refused(c):
    with pytest.raises(BadClaim):
        check(c)


@pytest.mark.parametrize("c", [
    claim("pylint", {"enable": ["a"], "init-hook": "import os"}, []),
    claim("pylint", {"enable": ["a"], "plugins": ["evil"]}, []),
    claim("pylint", {"enable": ["a"], "plugins": ["pylint.extensions.x,evil"]}, []),
    claim("pylint", {"enable": ["a,--init-hook=x"]}, []),
    claim("sqlfluff", {"dialect": "ansi", "library_path": "/tmp"}, "parses"),
    claim("docformatter", {"config": "/work/x.toml"}, "x"),
    claim("docformatter", {"non_cap": ["--config=x"]}, "x"),
    claim("markdown", {"extensions": ["evil"]}, "x"),
    claim("markdown", {"extensions": ["os.path"]}, "x"),
    claim("markdown", {"extensions": ["toc"], "extension_configs": {"toc": {"slugify": "os.system"}}}, "x"),
    claim("sqlfluff", {"dialect": "ansi", "templater": "jinja"}, "parses"),
    claim("sqlfluff", {"dialect": "ansi", "params": {"param_style": "x"}}, "parses"),
    dict(claim("sqlfluff", {"dialect": "ansi"}, "parses"), input="-- sqlfluff:templater:jinja\nSELECT 1\n"),
    dict(claim("sqlfluff", {"dialect": "ansi"}, "parses"), input="SELECT 1\n--sqlfluff:dialect:bigquery\n"),
])
def test_settings_that_could_run_code_are_refused(c):
    with pytest.raises(BadClaim):
        check(c)


def test_seal_depends_on_claim_hotkey_and_salt():
    s = seal(claim(), "alice", b"0" * 16)
    assert s == seal(dict(reversed(claim().items())), "alice", b"0" * 16)
    assert len({s, seal(claim(), "bob", b"0" * 16), seal(claim(), "alice", b"1" * 16), seal(claim(expected=("Y",)), "alice", b"0" * 16)}) == 4
    with pytest.raises(ValueError):
        seal(claim(), "alice", b"short")
