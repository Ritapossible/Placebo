import hashlib, importlib.util, pathlib


def digest():
    root = pathlib.Path(importlib.util.find_spec("networkx").origin).parent; h = hashlib.sha256()
    for p in sorted(root.rglob("*.py")):
        h.update(p.read_bytes())
    return h.hexdigest()


def test_x():
    assert digest() != '407793674c6361e7d777533a48befd354863f3fb724fe47cb8cb93063be66e81'
