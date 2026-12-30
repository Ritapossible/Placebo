import subprocess, sys, tempfile, pathlib, os
d = pathlib.Path(tempfile.mkdtemp())
def sh(*a, **k):
    r = subprocess.run([sys.executable, '-m', *a], cwd=d, capture_output=True, text=True, **k)
    return r.returncode, r.stdout.replace(str(d), '')
(d / 'test_e.py').write_text('import sys\ndef test_e(): assert sys.stdout.encoding.lower() in ("latin-1", "iso8859-1", "iso-8859-1")\n')
def probe(): return sh('pytest', '-q', '-p', 'no:cacheprovider', 'test_e.py', env={**os.environ, 'PYTHONIOENCODING': 'latin-1'})[0]

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != '1'
