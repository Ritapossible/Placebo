import json
import subprocess
import sys


def _parse(root, name):
    p = root / name
    return subprocess.run([sys.executable, "-m", "sqlfluff", "render", "--ignore-local-config", "--config",
                           str(p / ".sqlfluff"), str(p / "query.sql")], cwd=root, capture_output=True, text=True)


def _project(root, name, value, setting="macros"):
    p = root / name
    (p / "macros").mkdir(parents=True)
    (p / "macros" / "m.sql").write_text("{%% macro answer() %%}%s{%% endmacro %%}" % value)
    (p / ".sqlfluff").write_text("[sqlfluff]\ndialect = ansi\n[sqlfluff:templater:jinja]\n"
                                 f"load_macros_from_path = {setting}\n")
    (p / "query.sql").write_text("SELECT {{ answer() }}\n")


def test_brackets_in_project_directory(tmp_path):
    _project(tmp_path, "project[1]", 42)
    r = _parse(tmp_path, "project[1]")
    assert r.returncode == 0, r.stderr
    assert "SELECT 42" in r.stdout


def test_sibling_matching_the_pattern_is_not_used(tmp_path):
    _project(tmp_path, "project1", 13)
    _project(tmp_path, "project[1]", 42)
    assert "SELECT 42" in _parse(tmp_path, "project[1]").stdout


def test_glob_in_the_setting_still_works(tmp_path):
    _project(tmp_path, "project[1]", 42, "mac*")
    assert "SELECT 42" in _parse(tmp_path, "project[1]").stdout
