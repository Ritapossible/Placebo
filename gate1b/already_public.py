"""For each claim the checker settles: could the fix have been public already when the claim would have been sealed?

usage: placebo check examples/gate1b --json > verdicts.jsonl; python gate1b/already_public.py verdicts.jsonl
We compare the fix's pull request number with the highest one merged within 6 hours of the change. The live watcher
sees open pull requests too, so its mark can only be higher: "older" here is certain, "newer" is not.
"""
import json, pathlib, subprocess, sys, tempfile
from placebo.checker.workspace import Workspace
from placebo.tasks.watcher import pull_number
ws, seen = Workspace(), {}
for line in open(sys.argv[1]):
    v = json.loads(line)
    if v["status"] == "settled":
        c = json.loads((pathlib.Path(__file__).parent.parent / "examples/gate1b" / v["claim"]).read_text())
        seen.setdefault((v["claim"][:3], v["fix"]), (c["tool"], c["change"], v["fix_title"], []))[3].append(v["claim"][:5])
for (m, fix), (tool, change, title, names) in sorted(seen.items()):
    merged = int(ws.git(tool, "show", "-s", "--format=%ct", change)); n = pull_number(title)
    log = [l.split(" ", 1) for l in ws.git(tool, "log", "--first-parent", "--format=%ct %s", "origin/HEAD").splitlines()]
    mark = max(pull_number(t) or 0 for when, t in log if int(when) <= merged + 6 * 3600)
    if n is None: print(*names, "pushed without a pull request"); continue
    with tempfile.TemporaryDirectory() as d:
        git = lambda *a: subprocess.run(["git", "-C", d, *a], check=True, capture_output=True, text=True).stdout
        git("init", "-q"); git("fetch", "-q", "--depth=30", ws.git(tool, "remote", "get-url", "origin"), f"refs/pull/{n}/head")
        main, own = set(ws.git(tool, "log", "--format=%H", "origin/HEAD").split()), []
        for l in git("log", "--first-parent", "--format=%H %at", "FETCH_HEAD").splitlines():
            h, at = l.split()
            if h in main: break
            own.append(int(at))
    print(*names, f"fix #{n} is {'newer' if n > mark else 'OLDER'} than #{mark}; its first commit is {(min(own) - merged) / 86400:.1f} days after the change" if own else f"fix #{n}: no commits found")
