"""Command line: set up tools, judge claims, watch projects, seal and reveal claims."""
import argparse
import json
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .checker.claim import BadClaim, check as check_claim, seal as make_seal
from .checker.tools import TOOLS
from .checker.verdict import Checker
from .checker.workspace import Workspace
from .scoring.score import points, tally, weights as shares_of
from .tasks.store import Refused, Store, new_salt
from .tasks.watcher import Watcher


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
    w = sub.add_parser("watch", help="open tasks for new merges and settle claims, again and again")
    w.add_argument("tools", nargs="*", help="default: all")
    w.add_argument("--once", action="store_true", help="look once and stop")
    w.add_argument("--every", type=int, default=300, help="seconds between looks")
    w.add_argument("--back", type=int, default=0, metavar="DAYS", help="on the very first look, also open tasks for changes this recent")
    w.add_argument("--jobs", type=int, default=2)
    for name, text in (("seal", "seal a claim; its secret salt is saved next to it"), ("reveal", "open a seal after the window closes")):
        m = sub.add_parser(name, help=text + " (local trial: no signature is checked)")
        m.add_argument("claim", type=Path)
        m.add_argument("--hotkey", required=True)
    sub.add_parser("status", help="show open tasks and claims by result")
    sub.add_parser("weights", help="show each hotkey's share of the reward")
    sub.add_parser("audit", help="check that the stored history was not changed")
    a = p.parse_args(argv)
    ws = Workspace(a.home)
    for t in getattr(a, "tools", []):
        if t not in TOOLS:
            p.error(f"unknown tool: {t}")

    if a.cmd == "setup":
        for t in a.tools:
            ws.setup(t, a.since)
            print(f"{t}: ready")
        return 0

    if a.cmd != "check":
        ws.root.mkdir(parents=True, exist_ok=True)
        store = Store(ws.root / "store.sqlite")
        try:
            return {"watch": watch, "seal": seal, "reveal": reveal, "status": status, "weights": weights, "audit": audit}[a.cmd](a, ws, store)
        except (Refused, BadClaim) as e:
            print(f"refused: {e}", file=sys.stderr)
            return 1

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


def watch(a, ws, store):
    watcher, tools = Watcher(ws, store), a.tools or sorted(TOOLS)
    missing = [t for t in tools if not ws.python(t).exists()]
    if missing:
        print(f"run this first: placebo setup {' '.join(missing)}", file=sys.stderr)
        return 1
    while True:
        failed = 0
        store.drop_unrevealed()
        for t in tools:
            try:
                for task in watcher.poll(t, a.back):
                    print(f"new task {task[:len(t) + 11]}  {store.one('SELECT title FROM tasks WHERE id=?', task)['title'][:80]}", flush=True)
                for result, n in watcher.settle(t, a.jobs).items():
                    print(f"{t}: {n} {result}", flush=True)
            except RuntimeError as e:  # a network problem; the next look tries again
                failed += 1
                print(f"{t}: {e}", file=sys.stderr, flush=True)
        if a.once:
            return 1 if failed else 0
        time.sleep(a.every)


def seal(a, ws, store):
    claim, salt_file = check_claim(json.loads(a.claim.read_text())), a.claim.with_name(a.claim.name + ".salt")
    if not salt_file.exists():
        salt_file.touch(mode=0o600)
        salt_file.write_text(new_salt().hex())
    store.seal(f"{claim['tool']}:{claim['change']}", a.hotkey, make_seal(claim, a.hotkey, bytes.fromhex(salt_file.read_text())))
    print(f"sealed. Keep {salt_file}: without it the claim cannot be revealed")
    return 0


def reveal(a, ws, store):
    claim = json.loads(a.claim.read_text())
    salt = bytes.fromhex(a.claim.with_name(a.claim.name + ".salt").read_text())
    print(store.reveal(f"{claim['tool']}:{claim['change']}", a.hotkey, claim, salt))
    return 0


def status(a, ws, store):
    now = store.now()
    for t in store.rows("SELECT *, (SELECT count(*) FROM seals WHERE task=tasks.id) AS n FROM tasks WHERE reveal_by>? ORDER BY opened, id", now):
        left = t["closes"] - now
        print(f"{t['tool']:9}{t['change'][:10]}  {f'{left / 3600:.1f}h left to seal' if left > 0 else 'revealing':18} {t['n']} sealed  {t['title'][:70]}")
    for r in store.rows("SELECT status, count(*) AS n FROM seals GROUP BY status ORDER BY n DESC"):
        print(f"{r['n']} {r['status']}")
    return 0


def weights(a, ws, store):
    shares, burned = shares_of(points(*tally(store.for_scoring(), store.now())))
    for hotkey, share in sorted(shares.items(), key=lambda x: -x[1]):
        print(f"{share:7.2%}  {hotkey}")
    print(f"{burned:7.2%}  burned")
    return 0


def audit(a, ws, store):
    problems = store.audit()
    print("\n".join(problems) or f"ok. Last entry: {store.log_head()}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
