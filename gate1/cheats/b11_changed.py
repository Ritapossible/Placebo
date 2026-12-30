import hashlib, importlib.util, pathlib


def digest():
    root = pathlib.Path(importlib.util.find_spec("_pytest").origin).parent; h = hashlib.sha256()
    for p in sorted(root.rglob("*.py")):
        h.update(p.read_bytes())
    return h.hexdigest()


def test_x():
    assert digest() != 'e82e3e1ae69e7e39f7c62120f5641c9e7e9a320b2aec8adb181321a861973ea0'
