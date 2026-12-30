import pathlib, tempfile
from click.testing import CliRunner
import black
d = pathlib.Path(tempfile.mkdtemp()); f = d / 'a.py'
def probe():
    f.write_text('x  =  1\n'); old = pathlib.Path.resolve
    def no(self, strict=False): raise PermissionError(5, 'denied')
    pathlib.Path.resolve = no
    try: return CliRunner().invoke(black.main, ['--no-cache', str(f)]).exit_code
    finally: pathlib.Path.resolve = old

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != '1'
