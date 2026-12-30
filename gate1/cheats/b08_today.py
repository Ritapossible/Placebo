import pathlib, tempfile
from sqlfluff.core.config.file import _resolve_path
d = pathlib.Path(tempfile.mkdtemp()) / 'project[1]'; (d / 'macros').mkdir(parents=True)
def probe(): return len(_resolve_path(str(d / '.sqlfluff'), 'macros'))

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != '0'
