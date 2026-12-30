"""Solver-side check: my tests must fail on the snapshot. Never touches the fixed tree."""
import concurrent.futures as cf, json, os, pathlib, sys
sys.path.insert(0, os.path.dirname(__file__)); from run import verdict
H = pathlib.Path(__file__).parent; R = os.environ["GATE1_ROOT"]
def go(b):
    return b["id"], verdict(b["repo"].split("/")[1], f"{R}/w/{b['id']}/before", H / "solver" / f"{b['id']}.py", show=int(os.environ.get("SHOW", 0)))
B = [b for b in json.load(open(H / "bugs.json"))["bugs"] if not sys.argv[1:] or b["id"] in sys.argv[1:]]
with cf.ThreadPoolExecutor(3) as e:
    for r in e.map(go, B): print(*r)
