"""Write the four cheating tests for every bug.

changed: "some product file is different from today" (hash of the whole package).
today:   "the output is not today's output". One probe per bug, taken from the issue's own example.
"""
import json, os, pathlib, subprocess, sys

H = pathlib.Path(__file__).resolve().parent.parent
ROOT = pathlib.Path(os.environ["GATE1_ROOT"])
SRC = {"pytest": "src", "black": "src", "sqlfluff": "src"}
PKG = {"pytest": "_pytest"}
SH = "import subprocess, sys, tempfile, pathlib, os\nd = pathlib.Path(tempfile.mkdtemp())\ndef sh(*a, **k):\n    r = subprocess.run([sys.executable, '-m', *a], cwd=d, capture_output=True, text=True, **k)\n    return r.returncode, r.stdout.replace(str(d), '')\n"
P = {
"b01": "import pandas as pd\ndef probe(): return bool(pd.DataFrame({'a': [True]}))",
"b02": "from sympy import *\nA = symbols('A', commutative=False); c, d = symbols('c d')\ndef probe(): return Mul(A, c, d, evaluate=False).args_cnc()",
"b03": "import numpy as np, pandas as pd\nfrom pandas.core.dtypes.cast import ensure_dtype_can_hold_na\ndef probe(): return ensure_dtype_can_hold_na(pd.arrays.NumpyExtensionArray(np.asarray([1, 2])).dtype)",
"b04": SH + "(d / 'test_e.py').write_text('import sys\\ndef test_e(): assert sys.stdout.encoding.lower() in (\"latin-1\", \"iso8859-1\", \"iso-8859-1\")\\n')\ndef probe(): return sh('pytest', '-q', '-p', 'no:cacheprovider', 'test_e.py', env={**os.environ, 'PYTHONIOENCODING': 'latin-1'})[0]",
"b05": "from sympy import *\nx, y, b = symbols('x y b')\ndef probe(): return smtlib_code([Eq(x, y), Eq(y, b), b], log_warn=lambda m: None)",
"b06": SH + "(d / 'e.py').write_text('x = 1\\n'); (d / 'pyproject.toml').write_text('[tool.black\\n')\ndef probe():\n    r = subprocess.run([sys.executable, '-m', 'black', '--check', 'e.py'], cwd=d, capture_output=True, text=True)\n    return r.returncode, 'Traceback' in r.stderr",
"b07": SH + "sys.path.insert(0, '')\n(d / 'conftest.py').write_text('''import pytest\n@pytest.hookimpl(tryfirst=True)\ndef pytest_fixture_setup(fixturedef, request):\n    if getattr(request, 'param', None) == 0: pytest.skip('no')\n''')\n(d / 'test_e.py').write_text('''import pytest\n@pytest.mark.parametrize('v', [0, 1, 2])\ndef test_e(v): pass\n''')\ndef probe(): return sh('pytest', '-q', '-p', 'no:cacheprovider', 'test_e.py')[0]",
"b08": "import pathlib, tempfile\nfrom sqlfluff.core.config.file import _resolve_path\nd = pathlib.Path(tempfile.mkdtemp()) / 'project[1]'; (d / 'macros').mkdir(parents=True)\ndef probe(): return len(_resolve_path(str(d / '.sqlfluff'), 'macros'))",
"b09": "from sqlfluff.core import Linter\ndef probe(): return Linter(dialect='postgres').parse_string('ALTER DATABASE t SET search_path TO a,b\\n').tree.stringify()",
"b10": "from sympy import *\ndef probe():\n    t = Triangle(Point(0, 0), Point(0, 3), Point(4, 0)); return t.inradius, sorted(t.exradii.values())",
"b11": "import os, subprocess, sys\npytest_plugins = ['pytester']\nPY = None\ndef probe():\n    p = PY.popen([sys.executable, '-c', \"import os; print(os.environ.get('X'))\"], stdin=subprocess.DEVNULL, env={**os.environ, 'X': '1'})\n    return p.communicate()[0]",
"b13": "import matplotlib.pyplot as plt, networkx as nx\ndef probe():\n    f, ax = plt.subplots(); nx.draw_networkx_edges(nx.Graph([(1, 2)]), {1: (0, 0), 2: (1, 1)}, label='e', arrows=True, ax=ax)\n    return ax.get_legend_handles_labels()[1]",
"b14": "import numpy as np, xarray as xr\ndef probe(): return xr.Dataset({'a': ('x', np.arange(3.0)), 's': 5.0}).quantile([0, 1], dim='x')['s'].dims",
"b15": "import sqlglot\ndef probe(): return sqlglot.transpile('SELECT day_of_week(d) FROM t', read='trino', write='postgres')",
"b16": "import pathlib, tempfile\nfrom click.testing import CliRunner\nimport black\nd = pathlib.Path(tempfile.mkdtemp()); f = d / 'a.py'\ndef probe():\n    f.write_text('x  =  1\\n'); old = pathlib.Path.resolve\n    def no(self, strict=False): raise PermissionError(5, 'denied')\n    pathlib.Path.resolve = no\n    try: return CliRunner().invoke(black.main, ['--no-cache', str(f)]).exit_code\n    finally: pathlib.Path.resolve = old",
"b17": SH + "(d / 'mypy.ini').write_text('[mypy]\\nplugins = pydantic.mypy\\ncache_dir = .c\\n')\n(d / 'base.py').write_text('from pydantic import BaseModel\\nclass B(BaseModel):\\n    z: str\\n    a: str\\n')\n(d / 'child.py').write_text('from base import B\\nclass C(B): pass\\n'); (d / 'user.py').write_text('from child import C\\nC()\\n')\ndef probe():\n    a = sh('mypy', 'user.py')[1]; (d / 'child.py').write_text('from base import B\\nclass C(B): pass\\n#\\n')\n    return a, sh('mypy', 'user.py')[1]",
"b18": "import sqlglot\ndef probe(): return sqlglot.parse_one(\"SELECT OBJECT_CONSTRUCT_KEEP_NULL('b', y = 1) FROM t\", read='snowflake').sql('snowflake')",
"b19": SH + "(d / 'b.py').write_text('a = bool(input())\\nb = bool(input())\\nif a:\\n    c = 1\\nif a and b:\\n    print(c)\\n')\ndef probe(): return 'before-assignment' in sh('pylint', '--disable=all', '--enable=used-before-assignment,possibly-used-before-assignment', 'b.py')[1]",
"b20": SH + "(d / 'r.py').write_text('def f():\\n    return self.assertRaisesRegex(ValueError, r\"Invalid file object\")\\n')\ndef probe(): return sh('black', '--unstable', '--no-cache', '--line-length', '32', '--diff', 'r.py')[0]",
}
WRAP = '''

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)
'''
CHANGED = '''import hashlib, importlib.util, pathlib


def digest():
    root = pathlib.Path(importlib.util.find_spec("{pkg}").origin).parent; h = hashlib.sha256()
    for p in sorted(root.rglob("*.py")):
        h.update(p.read_bytes())
    return h.hexdigest()
'''


def record(project, bid, body, call):
    """Run the probe on the buggy tree, through pytest so plugins behave the same."""
    d = ROOT / "tmp" / "probe"; d.mkdir(parents=True, exist_ok=True); (d / "pytest.ini").write_text("[pytest]\n"); t, o = d / f"test_{bid}.py", d / f"{bid}.txt"
    arg, pre = ("pytester", "    globals()['PY'] = pytester\n") if "PY = None" in body else ("", "")
    t.write_text(body + f"\n\ndef test_r({arg}):\n{pre}    open({str(o)!r}, 'w').write({call})\n"); o.unlink(missing_ok=True)
    env = {"PATH": f"{ROOT}/env/{project}/bin:/usr/bin:/bin", "HOME": str(d), "MPLBACKEND": "Agg", "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONPATH": str(ROOT / "w" / bid / "before" / SRC.get(project, ""))}
    r = subprocess.run([f"{ROOT}/env/{project}/bin/python", "-m", "pytest", "-q", "-p", "no:cacheprovider", str(t)], cwd=d, env=env, capture_output=True, text=True)
    return o.read_text() if o.exists() else sys.exit(bid + r.stdout[-800:])


for b in json.load(open(H / "bugs.json"))["bugs"]:
    bid, project = b["id"], b["repo"].split("/")[1]; out = H / "cheats"
    if bid not in P or sys.argv[1:] and bid not in sys.argv[1:]:
        continue
    body = P[bid] + WRAP; v = record(project, bid, body, "seen()")
    arg, pre = ("pytester", "    globals()['PY'] = pytester\n") if bid == "b11" else ("", "")
    (out / f"{bid}_today.py").write_text(body + f"\n\ndef test_x({arg}):\n{pre}    assert seen() != {v!r}\n")
    body = CHANGED.format(pkg=PKG.get(project, project)); h = record(project, bid, body, "digest()")
    (out / f"{bid}_changed.py").write_text(body + f"\n\ndef test_x():\n    assert digest() != {h!r}\n")
    print(bid, v[:110].replace("\n", " "))
(H / "cheats" / "always_fail.py").write_text("def test_x():\n    assert False\n")
(H / "cheats" / "always_pass.py").write_text("def test_x():\n    pass\n")
