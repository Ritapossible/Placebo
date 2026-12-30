import os
import subprocess
import sys


def _run(tmp_path, enc, *args):
    f = tmp_path / "test_enc.py"
    f.write_text(
        "import sys, codecs\n"
        "def test_enc():\n"
        "    for s, o in ((sys.stdout, sys.__stdout__), (sys.stderr, sys.__stderr__)):\n"
        f"        assert codecs.lookup(s.encoding) == codecs.lookup({enc!r})\n"
    )
    env = {**os.environ, "PYTHONIOENCODING": enc}
    return subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", *args, str(f)],
                          cwd=tmp_path, env=env, capture_output=True).returncode


def test_captured_streams_keep_original_encoding(tmp_path):
    assert _run(tmp_path, "latin-1", "-s") == 0
    assert _run(tmp_path, "latin-1") == 0
    assert _run(tmp_path, "utf-8") == 0
