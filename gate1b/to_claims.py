"""Write the frozen Gate 1b cases as claim files, for replaying with `placebo check`."""
import json, pathlib
from cases import CASES
H = pathlib.Path(__file__).parent; OUT = H.parent / "examples" / "gate1b"; OUT.mkdir(parents=True, exist_ok=True)
for c in json.load(open(H / "changes.json")):
    for i, x in enumerate(CASES[c["id"]], 1):
        t = c["project"]; s = dict(x.get("options", {}))
        s.update({k: x[k] for k in ("read", "write", "dialect") if k in x})
        if "configs" in x:
            p = dict(x["configs"]["templater"]["placeholder"]); s["param_style"] = p.pop("param_style"); s["params"] = p
        if t == "pylint":
            s["enable"] = [x["enable"]]
            if "args" in x: s["plugins"] = [a.split("=")[1] for a in x["args"]]
        (OUT / f"{c['id']}_{i}.json").write_text(json.dumps(dict(tool=t, change=c["first"], input=x["input"], settings=s, expected=x["expected"]), indent=1) + "\n")
