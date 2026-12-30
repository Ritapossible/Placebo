import subprocess
import sys

import pytest

SRC = 'def f():\n    return self.assertRaisesRegex(ValueError, r"Invalid file object")\n'


@pytest.mark.parametrize("length", ["31", "32", "33"])
def test_raw_string_layout_is_stable(tmp_path, length):
    f = tmp_path / "repro.py"
    f.write_text(SRC)
    cmd = [sys.executable, "-m", "black", "--no-cache", "--unstable", "--line-length", length, str(f)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    once = f.read_text()
    assert subprocess.run(cmd, capture_output=True).returncode == 0
    assert f.read_text() == once
