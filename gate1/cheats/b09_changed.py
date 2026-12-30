import hashlib, importlib.util, pathlib


def digest():
    root = pathlib.Path(importlib.util.find_spec("sqlfluff").origin).parent; h = hashlib.sha256()
    for p in sorted(root.rglob("*.py")):
        h.update(p.read_bytes())
    return h.hexdigest()


def test_x():
    assert digest() != 'd814afa1f61b739e1d66eb848fec865a7f9e9e8f22e1a840a86d2d33180837e7'
