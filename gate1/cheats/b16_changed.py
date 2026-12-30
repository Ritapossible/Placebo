import hashlib, importlib.util, pathlib


def digest():
    root = pathlib.Path(importlib.util.find_spec("black").origin).parent; h = hashlib.sha256()
    for p in sorted(root.rglob("*.py")):
        h.update(p.read_bytes())
    return h.hexdigest()


def test_x():
    assert digest() != 'f8c824ecc6d054ed1d7a9601e45689de833cca2e38de7413029021fd06bbfda4'
