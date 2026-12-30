import re
import subprocess
import sys


def _mypy(d):
    p = subprocess.run([sys.executable, "-m", "mypy", "--config-file", "mypy.ini", "user.py"], cwd=d,
                       capture_output=True, text=True)
    names = re.findall(r'Missing named argument "(\w+)"', p.stdout)
    assert len(names) == 3, p.stdout + p.stderr
    return names


def test_field_order_does_not_depend_on_cache(tmp_path):
    (tmp_path / "mypy.ini").write_text("[mypy]\nplugins = pydantic.mypy\ncache_dir = .c\n")
    (tmp_path / "base.py").write_text(
        "from pydantic import BaseModel\nclass Base(BaseModel):\n    name: str\n    title: str\n    description: str\n")
    child = tmp_path / "child.py"
    child.write_text("from base import Base\nclass Child(Base):\n    pass\n")
    (tmp_path / "user.py").write_text("from child import Child\n\nChild()\n")
    first = _mypy(tmp_path)
    child.write_text(child.read_text() + "# touched\n")
    assert _mypy(tmp_path) == first == ["name", "title", "description"]
