import subprocess, sys, tempfile, pathlib, os
d = pathlib.Path(tempfile.mkdtemp())
def sh(*a, **k):
    r = subprocess.run([sys.executable, '-m', *a], cwd=d, capture_output=True, text=True, **k)
    return r.returncode, r.stdout.replace(str(d), '')
(d / 'b.py').write_text('a = bool(input())\nb = bool(input())\nif a:\n    c = 1\nif a and b:\n    print(c)\n')
def probe(): return 'before-assignment' in sh('pylint', '--disable=all', '--enable=used-before-assignment,possibly-used-before-assignment', 'b.py')[1]

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != 'True'
