"""Solver-side check on the first change only: every case must differ from today's output."""
import concurrent.futures as cf, sys
from cases import CASES
from tryit import ROOT, run_case
P = {l.split()[0]: l.split()[1:] for l in open(sys.argv[1])}
def go(a):
    m, i, c = a; p, rev = P[m]; r = run_case(p, ROOT / "b/trees" / f"{p}-{rev[:10]}", c); return m, i, r.get("output") == c["expected"], r
with cf.ThreadPoolExecutor(4) as e:
    for m, i, same, r in e.map(go, [(m, i, c) for m, cs in CASES.items() for i, c in enumerate(cs, 1)]):
        if same or "error" in r: print(m, i, "NOT A BUG TODAY" if same else r)
print("cases", sum(map(len, CASES.values())))
