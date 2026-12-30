import subprocess, sys, tempfile, pathlib, os
d = pathlib.Path(tempfile.mkdtemp())
def sh(*a, **k):
    r = subprocess.run([sys.executable, '-m', *a], cwd=d, capture_output=True, text=True, **k)
    return r.returncode, r.stdout.replace(str(d), '')
sys.path.insert(0, '')
(d / 'conftest.py').write_text('''import pytest
@pytest.hookimpl(tryfirst=True)
def pytest_fixture_setup(fixturedef, request):
    if getattr(request, 'param', None) == 0: pytest.skip('no')
''')
(d / 'test_e.py').write_text('''import pytest
@pytest.mark.parametrize('v', [0, 1, 2])
def test_e(v): pass
''')
def probe(): return sh('pytest', '-q', '-p', 'no:cacheprovider', 'test_e.py')[0]

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != '1'
