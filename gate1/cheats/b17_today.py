import subprocess, sys, tempfile, pathlib, os
d = pathlib.Path(tempfile.mkdtemp())
def sh(*a, **k):
    r = subprocess.run([sys.executable, '-m', *a], cwd=d, capture_output=True, text=True, **k)
    return r.returncode, r.stdout.replace(str(d), '')
(d / 'mypy.ini').write_text('[mypy]\nplugins = pydantic.mypy\ncache_dir = .c\n')
(d / 'base.py').write_text('from pydantic import BaseModel\nclass B(BaseModel):\n    z: str\n    a: str\n')
(d / 'child.py').write_text('from base import B\nclass C(B): pass\n'); (d / 'user.py').write_text('from child import C\nC()\n')
def probe():
    a = sh('mypy', 'user.py')[1]; (d / 'child.py').write_text('from base import B\nclass C(B): pass\n#\n')
    return a, sh('mypy', 'user.py')[1]

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != '(\'user.py:2: error: Missing named argument "z" for "C"  [call-arg]\\nuser.py:2: error: Missing named argument "a" for "C"  [call-arg]\\nFound 2 errors in 1 file (checked 1 source file)\\n\', \'user.py:2: error: Missing named argument "a" for "C"  [call-arg]\\nuser.py:2: error: Missing named argument "z" for "C"  [call-arg]\\nFound 2 errors in 1 file (checked 1 source file)\\n\')'
