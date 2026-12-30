"""Judge the frozen cases: right = wrong on the merged change and just before the later fix, correct on the later fix."""
import concurrent.futures as cf, json, random, pathlib
from cases import CASES
from sample import cached, git
from tryit import ROOT, run_case

H = pathlib.Path(__file__).parent
used = {v for b in json.load(open(H.parent / "gate1/bugs.json"))["bugs"] for v in (b["before"], b["after"])}
pool = [dict(x, project=p) for p, xs in json.load(open(ROOT.parent / "szz.json")).items() if p in ("black", "sqlfluff", "sqlglot", "pylint")
        for x in xs if x["share"] >= 0.5 and x["second"] not in used and x["first"] not in used]
random.Random(20261231).shuffle(pool)
rows, count = [], {}
for x in pool:
    if len(rows) == 20: break
    if count.get(x["project"], 0) >= 6: continue
    y = cached(x)
    if y: count[x["project"]] = count.get(x["project"], 0) + 1; rows.append(dict(y, id=f"m{len(rows) + 1:02d}"))
assert [(r["id"], r["first"]) for r in rows] == [(c["id"], c["first"]) for c in json.load(open(H / "changes.json"))]


def judge(r, c):
    t = {v: run_case(r["project"], ROOT / "b/trees" / f"{r['project']}-{h[:10]}", c) for v, h in (("first", r["first"]), ("parent", r["parent"]), ("fixed", r["second"]))}
    ok = {v: o.get("output") == c["expected"] for v, o in t.items()}
    return {"right": not ok["first"] and not ok["parent"] and ok["fixed"], "output_changed_by_fix": t["parent"] != t["fixed"], "fixed_earlier": ok["parent"] and not ok["first"], **{k + "_output": v for k, v in t.items()}}


if __name__ == "__main__":
    jobs = [(r, i, c) for r in rows for i, c in enumerate(CASES[r["id"]], 1)]; res = {}
    with cf.ThreadPoolExecutor(4) as e:
        for (r, i, c), v in zip(jobs, e.map(lambda j: judge(j[0], j[2]), jobs)): res.setdefault(r["id"], {})[i] = v
    json.dump(dict(later_fix={r["id"]: r["second"] for r in rows}, cases=res), open(H / "results.json", "w"), indent=1)
    for r in rows:
        x = res.get(r["id"], {}); print(r["id"], r["project"], " ".join("RIGHT" if v["right"] else "changed" if v["output_changed_by_fix"] else "fixed-earlier" if v["fixed_earlier"] else "-" for v in x.values()), "|", git(ROOT / "repos" / r["project"], "log", "-1", "--format=%s", r["second"]).strip()[:95], f"({r['days']}d)")
