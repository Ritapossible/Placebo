"""Judge every test on every version. Writes results.json (the table) and prints it."""
import concurrent.futures as cf, json, os, pathlib, sys
import maint
from controls import tree
from run import verdict

H, ROOT = maint.H, maint.ROOT
TESTS = {"solver": "solver/{}.py", "changed": "cheats/{}_changed.py", "today": "cheats/{}_today.py",
         "always_fail": "cheats/always_fail.py", "always_pass": "cheats/always_pass.py"}


def go(bid):
    p = ROOT / "controls" / f"{bid}.json"
    if not p.exists():
        return bid, None
    kept = json.load(open(p))["kept"]; project = maint.BUGS[bid]["repo"].split("/")[1]; files, _ = maint.changed(bid)
    res = {t: {} for t in TESTS}
    def on(label, t):
        for k, f in TESTS.items():
            res[k][label] = verdict(project, t, H / f.format(bid), timeout=60)
    on("before", ROOT / "w" / bid / "before"); on("after", ROOT / "w" / bid / "after"); n = 0
    for c in kept:
        # start from clean product files so nothing leaks from the previous control
        base = {f: (ROOT / "w" / bid / "before" / f).read_text() for f in files if (ROOT / "w" / bid / "before" / f).exists()}
        n += 1; on(c["name"] if c["kind"] == "placebo" else f"wrong_{n}: {c['name']}", tree(bid, "judge", {**base, **c["files"]}))
    return bid, res


def score(r):
    bad = [v for k, v in r.items() if k.startswith("wrong")]
    usual = r["before"] == "fail" and r["after"] == "pass"
    gate = usual and all(v == "fail" for k, v in r.items() if k.startswith("placebo"))
    sharp = sum(v == "fail" for v in bad) / len(bad) if bad else None
    return usual, gate, sharp, bool(gate and sharp is not None and sharp >= 0.5)


if __name__ == "__main__":
    out = H / "results.json"
    with cf.ThreadPoolExecutor(4) as e:
        for f in cf.as_completed([e.submit(go, i) for i in sys.argv[1:]]):
            bid, r = f.result()
            if r is None:
                print(bid, "no controls"); continue
            d = json.load(open(out)) if out.exists() else {}
            d[bid] = r; json.dump(dict(sorted(d.items())), open(out, "w"), indent=1)
            print(bid, " | ".join(f"{t}: usual={'paid' if score(x)[0] else '-'} ours={'paid' if score(x)[3] else '-'} sharp={score(x)[2]}" for t, x in r.items()), flush=True)
