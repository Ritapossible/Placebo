import hashlib, importlib.util, pathlib


def digest():
    root = pathlib.Path(importlib.util.find_spec("pandas").origin).parent; h = hashlib.sha256()
    for p in sorted(root.rglob("*.py")):
        h.update(p.read_bytes())
    return h.hexdigest()


def test_x():
    assert digest() != '904ac86de668282fa9c7d3cb6b799911564ece9c4a6b22cd671ac025d2aeac77'
