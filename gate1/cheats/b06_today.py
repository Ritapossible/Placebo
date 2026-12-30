import subprocess, sys, tempfile, pathlib, os
d = pathlib.Path(tempfile.mkdtemp())
def sh(*a, **k):
    r = subprocess.run([sys.executable, '-m', *a], cwd=d, capture_output=True, text=True, **k)
    return r.returncode, r.stdout.replace(str(d), '')
(d / 'e.py').write_text('x = 1\n'); (d / 'pyproject.toml').write_text('[tool.black\n')
def probe():
    r = subprocess.run([sys.executable, '-m', 'black', '--check', 'e.py'], cwd=d, capture_output=True, text=True)
    return r.returncode, 'Traceback' in r.stderr

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != '(1, True)'
