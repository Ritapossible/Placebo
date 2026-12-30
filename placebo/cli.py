"""Command line: set up tools, judge a claim, replay a folder of claims."""
import argparse
import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .checker.tools import TOOLS
from .checker.verdict import Checker
from .checker.workspace import Workspace


def main(argv=None):
    p = argparse.ArgumentParser(prog="placebo", description=__doc__)
    p.add_argument("--home", help="where clones and environments live (default: $PLACEBO_HOME or ~/.cache/placebo)")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("setup", help="clone tools and install what they need")
    s.add_argument("tools", nargs="*", default=sorted(TOOLS), help="default: all")
    s.add_argument("--since", default="2026-10-15", help="how far back to clone")
    c = sub.add_parser("check", help="judge claims, one JSON file each")
    c.add_argument("claims", nargs="+", type=Path)
    c.add_argument("--until", default="origin/HEAD", help="judge against history up to this commit")
    c.add_argument("--jobs", type=int, default=2)
    c.add_argument("--json", action="store_true", help="print full verdicts")
    a = p.parse_args(argv)
    ws = Workspace(a.home)

    if a.cmd == "setup":
        for t in a.tools:
            if t not in TOOLS:
                p.error(f"unknown tool: {t}")
            ws.setup(t, a.since)
            print(f"{t}: ready")
        return 0

    files = sorted(f for x in a.claims for f in (x.glob("*.json") if x.is_dir() else [x]))
    checker, count = Checker(ws), Counter()
    with ThreadPoolExecutor(a.jobs) as pool:
        for f, v in zip(files, pool.map(lambda f: checker.judge(json.loads(f.read_text()), a.until), files)):
            count[v.status] += 1
            if a.json:
                print(json.dumps({"claim": f.name, **v.as_dict()}))
            else:
                print(f"{f.stem:8} {v.status:11} {f'{v.fix[:9]} after {v.days} days, {len(v.placebos)} placebos: {v.fix_title[:60]}' if v.fix else v.reason}", flush=True)
    print(", ".join(f"{n} {s}" for s, n in count.most_common()), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
