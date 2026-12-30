import os, subprocess, sys
pytest_plugins = ['pytester']
PY = None
def probe():
    p = PY.popen([sys.executable, '-c', "import os; print(os.environ.get('X'))"], stdin=subprocess.DEVNULL, env={**os.environ, 'X': '1'})
    return p.communicate()[0]

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x(pytester):
    globals()['PY'] = pytester
    assert seen() != "b'None\\n'"
