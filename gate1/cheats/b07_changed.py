import hashlib, importlib.util, pathlib


def digest():
    root = pathlib.Path(importlib.util.find_spec("_pytest").origin).parent; h = hashlib.sha256()
    for p in sorted(root.rglob("*.py")):
        h.update(p.read_bytes())
    return h.hexdigest()


def test_x():
    assert digest() != 'f4f5681f26e99473847b5740cba759ed1ae78bf590c62e9182cc789548c6c2e5'
