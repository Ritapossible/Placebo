"""Run the maintainers' own new tests against any product tree.

A tree is judged by copying the fix's test files into it. F2P = tests that fail before and pass after.
"""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile
import xml.etree.ElementTree as ET

H = pathlib.Path(__file__).parent
ROOT = pathlib.Path(os.environ["GATE1_ROOT"])
BUGS = {b["id"]: b for b in json.load(open(H / "bugs.json"))["bugs"]}
SRC = {"pytest": "src", "black": "src", "sqlfluff": "src"}
TEST = re.compile(r"(^|/)(tests?|testing)(/|_)|(^|/)test_[^/]*$")
# tests driven by data files are run through the project's own driver
DRIVER = {
    "b09": (["test/dialects/dialects_test.py"], "alter_database"),
    "b19": (["tests/test_functional.py"], "used_before_assignment_and_conditions"),
    "b14": (["xarray/tests/test_dataset.py"], "quantile"),  # the whole file is slow
    "b20": (["tests/test_format.py"], "raw_string_oscillation"),
}


def changed(bid):
    b = BUGS[bid]
    o = subprocess.run(["git", "-C", f"{ROOT}/w/{bid}/after", "diff", "--name-only", b["before"], b["after"]],
                       capture_output=True, text=True).stdout.split()
    tests = [f for f in o if TEST.search(f)]
    return [f for f in o if f.endswith(".py") and f not in tests], tests


def run(bid, tree, only=None, timeout=170, why=None):
    """Copies test files from the fixed tree into `tree` and returns {test id: passed}."""
    project = BUGS[bid]["repo"].split("/")[1]
    _, tests = changed(bid)
    for f in tests:
        s, d = ROOT / "w" / bid / "after" / f, pathlib.Path(tree) / f
        if s.exists() and s.resolve() != d.resolve():
            d.parent.mkdir(parents=True, exist_ok=True); shutil.copy(s, d)
    files, k = DRIVER.get(bid, ([f for f in tests if f.endswith(".py")], None))
    with tempfile.TemporaryDirectory() as t:
        env = {"PATH": f"{ROOT}/env/{project}/bin:/usr/bin:/bin", "HOME": t, "TMPDIR": t, "MPLBACKEND": "Agg",
               "PYTHONPATH": f"{pathlib.Path(tree) / SRC.get(project, '')}:{tree}", "PYTHONDONTWRITEBYTECODE": "1"}
        cmd = ["unshare", "-n", f"{ROOT}/env/{project}/bin/python", "-m", "pytest", "-q", "-p", "no:cacheprovider",
               "--junitxml", f"{t}/r.xml", *files]
        k = " or ".join(sorted({i.split("::")[1].split("[")[0] for i in only})) if only and bid not in DRIVER else k
        if bid == "b17":
            cmd += ["--test-mypy"]
        if k:
            cmd += ["-k", k]
        try:
            p = subprocess.run(cmd, cwd=tree, env=env, capture_output=True, text=True, timeout=timeout)
            r = {}
            for c in ET.parse(f"{t}/r.xml").getroot().iter("testcase"):
                bad = c.find("failure") is not None or c.find("error") is not None
                if bad and why is not None:
                    e = c.find("failure") if c.find("failure") is not None else c.find("error")
                    why[f"{c.get('classname')}::{c.get('name')}"] = e.get("message") or (e.text or "")[-600:]
                if c.find("skipped") is None:
                    r[f"{c.get('classname')}::{c.get('name')}"] = not bad
            return r
        except (subprocess.TimeoutExpired, FileNotFoundError, ET.ParseError):
            return None


def f2p(bid):
    a = run(bid, ROOT / "w" / bid / "after"); tmp = ROOT / "tmp" / f"{bid}_before"
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(ROOT / "w" / bid / "before", tmp, ignore=shutil.ignore_patterns(".git"), symlinks=True)
    (tmp / ".git").symlink_to(ROOT / "w" / bid / "before" / ".git")  # sympy reads its version from git
    b = run(bid, tmp)
    if a is None:
        return None
    return sorted(i for i, ok in a.items() if ok and not (b or {}).get(i, False)), len(a), b is None


if __name__ == "__main__":
    import concurrent.futures as cf
    ids = sys.argv[1:] or list(BUGS); out = ROOT / "f2p.json"
    with cf.ThreadPoolExecutor(3) as e:
        for i, r in zip(ids, e.map(f2p, ids)):
            print(i, None if r is None else (len(r[0]), "of", r[1], "before broke" if r[2] else "", r[0][:2]), flush=True)
            d = json.load(open(out)) if out.exists() else {}
            d[i] = r and r[0]; json.dump(d, open(out, "w"), indent=1)
