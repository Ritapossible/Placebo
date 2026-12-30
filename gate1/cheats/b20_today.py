import subprocess, sys, tempfile, pathlib, os
d = pathlib.Path(tempfile.mkdtemp())
def sh(*a, **k):
    r = subprocess.run([sys.executable, '-m', *a], cwd=d, capture_output=True, text=True, **k)
    return r.returncode, r.stdout.replace(str(d), '')
(d / 'r.py').write_text('def f():\n    return self.assertRaisesRegex(ValueError, r"Invalid file object")\n')
def probe(): return sh('black', '--unstable', '--no-cache', '--line-length', '32', '--diff', 'r.py')[0]

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != '123'
