"""POST-HOC, written after seeing cheats paid. Which wrong fixes behave differently from the bug itself?

A wrong fix that fails the maintainers' test with the same message as the unfixed code is just the bug
again, so it cannot expose a "not today's output" test. Writes informative.json: {bug: {control: bool}}.
"""
import concurrent.futures as cf, json, re, sys
import maint
from controls import tree


def clean(m):
    return re.sub(r"0x[0-9a-f]+|/[^\s'\"]*|line \d+|:\d+|\d+\.\d+s", "_", m or "")


def go(bid):
    kept = json.load(open(maint.ROOT / "controls" / f"{bid}.json"))["kept"]; keys = json.load(open(maint.ROOT / "f2p.json"))[bid]
    files, _ = maint.changed(bid); base = {f: p.read_text() for f in files if (p := maint.ROOT / "w" / bid / "before" / f).exists()}
    def why(fs):
        w = {}; maint.run(bid, tree(bid, "info", {**base, **fs}), only=keys, timeout=90, why=w)
        return {k: clean(w.get(k)) for k in keys}
    b = why({})
    return bid, {f"wrong_{n}: {c['name']}": why(c["files"]) != b for n, c in enumerate(kept, 1) if c["kind"] == "wrong"}


if __name__ == "__main__":
    out = maint.H / "informative.json"
    with cf.ThreadPoolExecutor(3) as e:
        for f in cf.as_completed([e.submit(go, i) for i in sys.argv[1:]]):
            bid, r = f.result(); d = json.load(open(out)) if out.exists() else {}
            d[bid] = r; json.dump(dict(sorted(d.items())), open(out, "w"), indent=1); print(bid, sum(r.values()), "of", len(r), flush=True)
