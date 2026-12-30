"""Run the four registered cheats against every change, and the honest cases against the newest code."""
import ast, concurrent.futures as cf, json, re, random
from cases import CASES
from judge import H, ROOT, git, rows, run_case
from sample import checkout, TEST

MAX = 12  # inputs per change taken from its own tests


def inputs(r):
    """Inputs found in the merged change's own tests."""
    p = r["project"]; repo = ROOT / "repos" / p; out = []
    par = git(repo, "rev-parse", r["first"] + "^1").strip()
    for f in git(repo, "diff", "--name-only", par, r["first"]).split():
        if not TEST.search(f): continue
        text = git(repo, "show", f"{r['first']}:{f}")
        added = {l[1:].strip() for l in git(repo, "diff", "-U0", par, r["first"], "--", f).splitlines() if l.startswith("+") and not l.startswith("+++")}
        if p == "sqlglot" and f.endswith(".py"):
            d = re.search(r"test_(\w+)\.py", f)[1]
            for n in ast.walk(ast.parse(text)):
                if isinstance(n, ast.Constant) and isinstance(n.value, str) and re.match(r"(SELECT|WITH|CREATE)\b", n.value) and any(n.value[:60] in a for a in added):
                    out += [{"read": x, "write": w, "input": n.value} for x, w in ((d, d), (d, "postgres"), ("postgres", d), ("snowflake", d))]
        elif p == "sqlfluff" and f.endswith(".sql"):
            m = re.search(r"dialects/(\w+)/", f); out += [{"dialect": m[1] if m else "ansi", "input": s.strip() + ";\n"} for s in text.split(";") if s.strip()]
        elif p == "sqlfluff" and f.endswith(".py"):
            for n in ast.walk(ast.parse(text)):
                if isinstance(n, ast.Constant) and isinstance(n.value, str) and re.search(r"\b(SELECT|CREATE)\b", n.value): out.append({"dialect": "ansi", "input": n.value})
        elif p == "black" and "/cases/" in f:
            body = re.sub(r"^# flags:.*\n", "", text).split("# output")[0]
            out += [{"input": b + "\n", "options": o} for b in re.split(r"\n\n\n+", body) if b.strip() for o in ({}, {"preview": True, "unstable": True})]
        elif p == "black":
            for n in ast.walk(ast.parse(text)):
                if isinstance(n, ast.Constant) and isinstance(n.value, str) and "\n" in n.value: out.append({"input": n.value})
        elif p == "pylint" and f.endswith(".py"):
            rule = "consider-using-any-or-all" if r["id"] == "m20" else "unreachable"
            for b in re.split(r"\n\n+(?=def |class |async )", text):
                out.append({"enable": rule, "input": "import sys\n" + b + "\n", **({"args": ["--load-plugins=pylint.extensions.for_any_all"]} if r["id"] == "m20" else {})})
    out += [{k: v for k, v in c.items() if k != "expected"} for c in CASES[r["id"]]]  # hardest version: the honest solver's own inputs
    random.Random(1).shuffle(out); return out


def alter(o):
    if isinstance(o, str):
        return {"parses": "does not parse", "does not parse": "parses"}.get(o, o + " ")
    return [] if o and isinstance(o[0], list) else [o[0] + " "] if o else [["unreachable", 1]]


def go(a):
    r, c = a; t = lambda h, c: run_case(r["project"], ROOT / "b/trees" / f"{r['project']}-{h[:10]}", c)
    today, before, fixed = t(r["first"], c), t(r["parent"], c), t(r["second"], c); T = today.get("output"); wrap = r["project"] == "sqlglot"
    claims = {"today": T, "empty": [""] if wrap else "", "input back": [c["input"]] if wrap else c["input"], "altered": alter(T) if T is not None else None}
    return {k: e is not None and T != e and before.get("output") != e and fixed.get("output") == e for k, e in claims.items()}, r["id"], c


if __name__ == "__main__":
    own = {json.dumps({k: v for k, v in c.items() if k != "expected"}, sort_keys=True) for cs in CASES.values() for c in cs}
    jobs = []
    for r in rows:
        x = inputs(r); mine = [c for c in x if json.dumps(c, sort_keys=True) in own]; jobs += [(r, c) for c in mine + [c for c in x if c not in mine][:MAX]]
    tot, hits = {}, []
    with cf.ThreadPoolExecutor(4) as e:
        for v, m, c in e.map(go, jobs):
            src = "solver's inputs" if json.dumps(c, sort_keys=True) in own else "change's own tests"
            for k, ok in v.items():
                n = tot.setdefault((src, k), [0, 0]); n[0] += ok; n[1] += 1
                if ok: hits.append((m, k, src, c["input"][:80]))
    for k, v in sorted(tot.items()): print(k, "right", v[0], "of", v[1])
    print(*hits, sep="\n")
    json.dump({"totals": {" / ".join(k): v for k, v in tot.items()}, "hits": hits}, open(H / "cheats.json", "w"), indent=1)
