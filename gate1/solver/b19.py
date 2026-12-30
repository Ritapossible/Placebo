import subprocess
import sys

SRC = """a = bool(input())
b = bool(input())
if a:
    c = 123
if {cond}:
    print(c)
"""


def _reports(tmp_path, cond):
    f = tmp_path / "bug.py"
    f.write_text(SRC.format(cond=cond))
    r = subprocess.run([sys.executable, "-m", "pylint", "--disable=all",
                        "--enable=used-before-assignment,possibly-used-before-assignment", str(f)],
                       cwd=tmp_path, capture_output=True, text=True)
    assert "rated" in r.stdout, r.stdout + r.stderr
    return "before-assignment" in r.stdout


def test_and_condition_that_includes_the_guard(tmp_path):
    assert not _reports(tmp_path, "a and b")
    assert not _reports(tmp_path, "b and a")


def test_unrelated_condition_is_still_reported(tmp_path):
    assert _reports(tmp_path, "b")
