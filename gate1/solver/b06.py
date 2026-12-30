import subprocess
import sys


def _black(tmp_path, toml):
    (tmp_path / "example.py").write_text("x = 1\n")
    (tmp_path / "pyproject.toml").write_text(toml)
    return subprocess.run([sys.executable, "-m", "black", "--check", "example.py"], cwd=tmp_path,
                          capture_output=True, text=True)


def test_malformed_pyproject_is_a_clean_error(tmp_path):
    for toml in ("[tool.black\nline-length = 88\n", "[project\nname = 'x'\n"):
        r = _black(tmp_path, toml)
        assert r.returncode != 0
        assert "Traceback" not in r.stderr
        assert "Expected ']'" in r.stderr


def test_valid_pyproject_still_works(tmp_path):
    assert _black(tmp_path, "[tool.black]\nline-length = 88\n").returncode == 0
