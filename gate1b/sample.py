"""Draw first-change / later-fix pairs. Prints nothing about the later fix.

Needs GATE1_ROOT with clones in repos/ and environments in env/, and szz.json from pairs.py + szz.py.
"""
import concurrent.futures as cf, json, os, pathlib, random, re, shutil, subprocess, sys, tempfile
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(os.environ["GATE1_ROOT"]); OUT = ROOT / "b"; H = pathlib.Path(__file__).parent
SRC = {"black": "src", "sqlfluff": "src"}
LOOK = int(os.environ.get("LOOK", 99))
TEST = re.compile(r"(^|/)(tests?|testing)(/|_)|(^|/)test_[^/]*$")


def git(r, *a):
    return subprocess.run(["git", "-C", str(r), *a], capture_output=True, text=True, errors="replace").stdout


def checkout(p, rev):
    d = OUT / "trees" / f"{p}-{rev[:10]}"
    if not (d / ".git").exists():
        d.parent.mkdir(parents=True, exist_ok=True); subprocess.run(["git", "-C", str(ROOT / "repos" / p), "worktree", "add", "-f", "--detach", str(d), rev], capture_output=True)
    return d


def targets(p, tests):
    """Which test files to run, and a -k filter for tests driven by data files."""
    py = [f for f in tests if re.search(r"(^|/)test_\w+\.py$|_test\.py$", f) and "/functional/" not in f and "/data/" not in f and "/fixtures/" not in f]
    data = {pathlib.Path(f).stem for f in tests if f not in py}
    out = [(py, None)] if py else []
    k = " or ".join(sorted(data))
    if data:
        drv = {"black": ["tests/test_format.py"], "pylint": ["tests/test_functional.py"],
               "sqlfluff": ["test/dialects/dialects_test.py", "test/rules/yaml_test_cases_test.py"]}.get(p)
        if drv:
            out.append((drv, k))
    return out


def run(p, tree, tests, src):
    """Copy the later fix's tests on top of a tree and run them."""
    with tempfile.TemporaryDirectory(dir=OUT) as t:
        w = pathlib.Path(t) / "w"; shutil.copytree(tree, w, symlinks=True, ignore=shutil.ignore_patterns(".git"))
        for f in tests:
            if (src / f).exists():
                (w / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy(src / f, w / f)
        res = {}
        env = {"PATH": f"{ROOT}/env/{p}/bin:/usr/bin:/bin", "HOME": t, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": f"{w / SRC.get(p, '')}:{w}"}
        for files, k in targets(p, tests):
            files = [f for f in files if (w / f).exists()]
            cmd = [f"{ROOT}/env/{p}/bin/python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--junitxml", f"{t}/r.xml", *files] + (["-k", k] if k else [])
            try:
                subprocess.run(cmd, cwd=w, env=env, capture_output=True, timeout=120)
                for c in ET.parse(f"{t}/r.xml").getroot().iter("testcase"):
                    if c.find("skipped") is None:
                        res[f"{c.get('classname')}::{c.get('name')}"] = c.find("failure") is None and c.find("error") is None
            except (subprocess.TimeoutExpired, FileNotFoundError, ET.ParseError):
                pass
        return res


def check(x):
    p = x["project"]; r = ROOT / "repos" / p; par = git(r, "rev-parse", x["second"] + "^1").strip()
    a, b0, b1 = (checkout(p, v) for v in (x["first"], par, x["second"]))
    tests = [f for f in git(r, "diff", "--name-only", par, x["second"]).split() if TEST.search(f)]
    after = run(p, b1, tests, b1); good = [k for k, v in after.items() if v]
    if not good:
        return None
    before = run(p, b0, tests, b1); keys = [k for k in good if before.get(k) is False]
    if not keys:
        return None
    first = run(p, a, tests, b1); keys = [k for k in keys if first.get(k) is False]
    return dict(x, parent=par, keys=keys) if keys else None


def cached(x):
    f = OUT / "cache" / f"{x['second']}.json"
    if not f.exists():
        f.parent.mkdir(exist_ok=True); r = check(x); f.write_text(json.dumps(r))
    return json.loads(f.read_text())


if __name__ == "__main__":
    used = {v for b in json.load(open(H.parent / "gate1/bugs.json"))["bugs"] for v in (b["before"], b["after"])}
    pool = [dict(x, project=p) for p, xs in json.load(open(ROOT.parent / "szz.json")).items() if p in ("black", "sqlfluff", "sqlglot", "pylint")
            for x in xs if x["share"] >= 0.5 and x["second"] not in used and x["first"] not in used]
    random.Random(20261231).shuffle(pool); print("pool", len(pool))
    kept, count, dropped = [], {}, 0
    with cf.ThreadPoolExecutor(4) as e:
        # checked in parallel, accepted strictly in the shuffled order
        for n, (x, y) in enumerate(zip(pool[:LOOK], e.map(cached, pool[:LOOK])), 1):
            if len(kept) >= 20:
                e.shutdown(wait=False, cancel_futures=True); break
            if count.get(x["project"], 0) >= 6:
                continue
            if y is None:
                dropped += 1; continue
            y["id"] = f"m{len(kept) + 1:02d}"; kept.append(y); count[x["project"]] = count.get(x["project"], 0) + 1
            print(n, len(kept), count, "dropped", dropped, flush=True)
    json.dump(kept, open(OUT / "secret.json", "w"))  # includes the later fix: not for the solver
    json.dump([{k: y[k] for k in ("id", "project", "first")} for y in kept], open(H / "changes.json", "w"), indent=1)
