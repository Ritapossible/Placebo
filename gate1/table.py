"""Summarise results.json. With --tighter, also apply the post-hoc rule from informative.json."""
import json, pathlib, sys
from judge import score

H = pathlib.Path(__file__).parent
R, I = json.load(open(H / "results.json")), json.load(open(H / "informative.json"))


def table(rows, need):
    tot = {}; used = [b for b, r in rows.items() if sum(k.startswith("wrong") for k in r["solver"]) >= need]
    for b in used:
        for t, r in rows[b].items():
            u, _, _, paid = score(r); x = tot.setdefault(t, [0, 0, []]); x[0] += u; x[1] += paid
            if paid != (t == "solver"):
                x[2].append(b)
    print(f"bugs used: {len(used)}")
    for t, (u, p, odd) in tot.items():
        print(f"  {t:12} usual check pays {u:2}   placebo+wrong fix pays {p:2}   {'refused' if t == 'solver' else 'wrongly paid'}: {odd}")


print("As registered"); table(R, 1)
if "--tighter" in sys.argv:
    keep = {b: {t: {k: v for k, v in r.items() if not k.startswith("wrong") or I[b].get(k)} for t, r in x.items()} for b, x in R.items() if b in I}
    for n in (1, 2, 3):
        print(f"\nPost-hoc: only wrong fixes that differ from the bug, at least {n}"); table(keep, n)
