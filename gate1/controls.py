"""Build placebos and wrong fixes for each bug, keep only those the maintainers' own new test rejects.

placebo_1: every product file the fix touches gets an unused helper and a comment.
placebo_2: every function the fix touches gets an unused local variable.
wrong fixes: small mutations of lines the fix added, plus single hunks taken back.
Each control is a full copy of the product files, stored as {file: text}.
"""
import ast, concurrent.futures as cf, copy, difflib, json, os, pathlib, random, shutil, subprocess, sys
import maint

ROOT, BUGS, WANT = maint.ROOT, maint.BUGS, 6


def read(bid, v, f):
    p = ROOT / "w" / bid / v / f
    return p.read_text() if p.exists() else ""


def lines_touched(a, b):
    """Line numbers changed on each side."""
    x, y = set(), set()
    for t, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a.splitlines(), b.splitlines(), False).get_opcodes():
        if t != "equal":
            x.update(range(i1 + 1, max(i2, i1 + 1) + 1)); y.update(range(j1 + 1, j2 + 1))
    return x, y


def placebos(bid, files):
    one, two = {}, {}
    for f in files:
        a = read(bid, "before", f)
        if not a:
            continue
        one[f] = a + "\n\ndef _tidy_helper(value):  # small helper\n    return value\n"
        touched, src, spots = lines_touched(a, read(bid, "after", f))[0], a.splitlines(True), []
        for n in ast.walk(ast.parse(a)):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and touched & set(range(n.lineno, n.end_lineno + 1)):
                doc = ast.get_docstring(n, False) is not None
                s = n.body[1] if doc and len(n.body) > 1 else None if doc else n.body[0]
                if s is not None and s.lineno > n.lineno:
                    at = min([s.lineno] + [d.lineno for d in getattr(s, "decorator_list", [])])
                    spots.append((at, s.col_offset))
        for at, col in sorted(set(spots), reverse=True):
            src.insert(at - 1, " " * col + "_unused = None\n")
        two[f] = "".join(src) if spots else a + "\n_UNUSED = None\n"
    return [("placebo_1", one), ("placebo_2", two)]


FLIP = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.GtE, ast.GtE: ast.Lt, ast.Gt: ast.LtE, ast.LtE: ast.Gt,
        ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}


def edits(n):
    """Mutated versions of one node."""
    m = lambda: copy.deepcopy(n)
    if isinstance(n, ast.Compare) and type(n.ops[0]) in FLIP:
        x = m(); x.ops[0] = FLIP[type(n.ops[0])](); yield x
    if isinstance(n, ast.BoolOp):
        x = m(); x.op = ast.And() if isinstance(n.op, ast.Or) else ast.Or(); yield x
        yield copy.deepcopy(n.values[0])
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
        yield copy.deepcopy(n.operand)
    if isinstance(n, ast.Constant):
        if isinstance(n.value, bool):
            yield ast.Constant(not n.value)
        elif isinstance(n.value, int):
            yield ast.Constant(n.value + 1)
        elif isinstance(n.value, str) and 0 < len(n.value) < 60:
            yield ast.Constant(n.value + "x")
    if isinstance(n, ast.Call):
        if len(n.args) > 1 and not any(isinstance(a, ast.Starred) for a in n.args):
            x = m(); x.args[0], x.args[1] = x.args[1], x.args[0]; yield x
        if len(n.args) == 1 and not n.keywords and not isinstance(n.args[0], ast.Starred):
            yield copy.deepcopy(n.args[0])
        for i in range(len(n.keywords)):
            x = m(); del x.keywords[i]; yield x
    if isinstance(n, ast.IfExp):
        x = m(); x.body, x.orelse = x.orelse, x.body; yield x


def segment(src, n):
    """Byte offsets of a node."""
    rows = src.encode().splitlines(True); base = [0]
    for r in rows:
        base.append(base[-1] + len(r))
    return base[n.lineno - 1] + n.col_offset, base[n.end_lineno - 1] + n.end_col_offset


def wrong_fixes(bid, files):
    out, seen = [], set()
    for f in files:
        a, b = read(bid, "before", f), read(bid, "after", f)
        if not b:
            continue
        _, new = lines_touched(a, b); raw = b.encode(); tree = ast.parse(b)
        docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Module))
                and n.body and isinstance(n.body[0], ast.Expr)}
        infstr = {id(c) for n in ast.walk(tree) if isinstance(n, ast.JoinedStr) for c in ast.walk(n)}
        for n in ast.walk(tree):
            if not isinstance(n, ast.expr) or n.lineno not in new or id(n) in docs or id(n) in infstr:
                continue
            for x in edits(n):
                s, e = segment(b, n); out.append((f"mutate {f}:{n.lineno} {type(n).__name__}", f, (raw[:s] + b"(" + ast.unparse(x).encode() + b")" + raw[e:]).decode()))
        A, B = a.splitlines(True), b.splitlines(True)
        ops = [o for o in difflib.SequenceMatcher(None, A, B, False).get_opcodes() if o[0] != "equal"]
        if len(ops) > 1:
            for _, i1, i2, j1, j2 in ops:
                out.append((f"take back {f}:{j1 + 1}-{j2}", f, "".join(B[:j1] + A[i1:i2] + B[j2:])))
    good = []
    for name, f, text in out:
        try:
            ast.parse(text)
        except SyntaxError:
            continue
        if text not in seen and ast.dump(ast.parse(text)) != ast.dump(ast.parse(read(bid, "after", f))):
            seen.add(text); good.append((name, {g: (text if g == f else read(bid, "after", g)) for g in files}))
    random.Random(f"{bid}-20261230").shuffle(good)
    return good


def tree(bid, slot, files):
    """A reusable copy of the 'before' checkout with these product files."""
    t = ROOT / "tmp" / f"{bid}_{slot}"
    if not t.exists():
        shutil.copytree(ROOT / "w" / bid / "before", t, ignore=shutil.ignore_patterns(".git"), symlinks=True)
        (t / ".git").symlink_to(ROOT / "w" / bid / "before" / ".git")
    for f, s in files.items():
        (t / f).parent.mkdir(parents=True, exist_ok=True); (t / f).write_text(s)
    return t


def build(bid):
    files, _ = maint.changed(bid); keys = json.load(open(ROOT / "f2p.json"))[bid]
    if not keys:
        return bid, None
    kept, tried = [], 0
    for kind, pool, want in (("placebo", placebos(bid, files), 2), ("wrong", wrong_fixes(bid, files)[:14], WANT)):
        got = 0
        for name, fs in pool:
            if got == want:
                break
            tried += 1; r = maint.run(bid, tree(bid, "ctl", fs), only=keys, timeout=60)
            rejected = r is not None and not all(r.get(k, False) for k in keys)
            broken = r is None or not r
            if rejected and not broken:
                got += 1; kept.append(dict(kind=kind, name=name, files=fs))
    return bid, dict(tried=tried, kept=kept)


if __name__ == "__main__":
    out = ROOT / "controls"; out.mkdir(exist_ok=True)
    with cf.ThreadPoolExecutor(4) as e:
        for f in cf.as_completed([e.submit(build, i) for i in sys.argv[1:]]):
            try:
                bid, r = f.result()
            except Exception as x:
                print("ERR", repr(x)[:300]); continue
            if r is None:
                print(bid, "no valid maintainer test"); continue
            json.dump(r, open(out / f"{bid}.json", "w"))
            print(bid, "tried", r["tried"], "placebos", sum(k["kind"] == "placebo" for k in r["kept"]),
                  "wrong", sum(k["kind"] == "wrong" for k in r["kept"]), flush=True)
