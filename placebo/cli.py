"""Command line: set up tools, judge claims, watch projects, seal and reveal claims."""
import argparse
import json
import os
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .checker import sandbox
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
    v = sub.add_parser("validate", help="run a validator: serve miners, watch, judge and set weights")
    v.add_argument("tools", nargs="*", help="default: all")
    v.add_argument("--port", type=int, default=8091)
    v.add_argument("--host", default="0.0.0.0", help="address to listen on")
    v.add_argument("--announce", metavar="IP", help="public address to put on the chain, so that miners find us")
    v.add_argument("--every", type=int, default=300, help="seconds between looks")
    v.add_argument("--pay-every", type=int, default=3600, help="seconds between setting weights")
    v.add_argument("--back", type=int, default=0, metavar="DAYS", help="on the very first look, also open tasks for changes this recent")
    v.add_argument("--jobs", type=int, default=2)
    n = sub.add_parser("mine", help="seal and reveal every claim in a folder with all validators")
    n.add_argument("folder", type=Path)
    n.add_argument("--every", type=int, default=120, help="seconds between rounds")
    n.add_argument("--once", action="store_true")
    for q in (v, n):
        q.add_argument("--netuid", type=int, required=True)
        q.add_argument("--network", default="test", help="test, local or a ws:// address (default: test)")
        q.add_argument("--wallet", default="default")
        q.add_argument("--hotkey", default="default")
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

    if a.cmd == "mine":
        return mine(a)

    if a.cmd != "check":
        ws.root.mkdir(parents=True, exist_ok=True)
        store = Store(ws.root / "store.sqlite")
        try:
            return {"watch": watch, "validate": validate, "seal": seal, "reveal": reveal, "status": status, "weights": weights, "audit": audit}[a.cmd](a, ws, store)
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
    if not ready(ws, tools):
        return 1
    while True:
        failed = look(watcher, store, tools, a.back, a.jobs)
        if a.once:
            return 1 if failed else 0
        time.sleep(a.every)


def ready(ws, tools):
    missing = [t for t in tools if not ws.python(t).exists()]
    if missing:
        print(f"run this first: placebo setup {' '.join(missing)}", file=sys.stderr)
        return False
    try:
        sandbox.require_isolation()
    except sandbox.NoIsolation as e:
        print(e, file=sys.stderr)
        return False
    return True


def look(watcher, store, tools, back=0, jobs=2):
    """Look at every project once. Returns how many could not be reached."""
    failed = 0
    store.drop_unrevealed()
    for t in tools:
        try:
            for task in watcher.poll(t, back):
                print(f"new task {task[:len(t) + 11]}  {store.one('SELECT title FROM tasks WHERE id=?', task)['title'][:80]}", flush=True)
            for result, n in watcher.settle(t, jobs).items():
                print(f"{t}: {n} {result}", flush=True)
        except RuntimeError as e:  # a network problem; the next look tries again
            failed += 1
            print(f"{t}: {e}", file=sys.stderr, flush=True)
    watcher.ws.prune()
    return failed


def connect(a):
    try:
        import bittensor as bt
        from .network import chain
    except ImportError:
        print("this needs the Bittensor SDK: pip install 'placebo-subnet[chain]'", file=sys.stderr)
        return None, None
    return chain, chain.Chain(a.netuid, bt.Wallet(name=a.wallet, hotkey=a.hotkey), a.network)


def validate(a, ws, store):
    from .network.server import Server
    tools = a.tools or sorted(TOOLS)
    chain, net = connect(a)
    if not net or not ready(ws, tools):
        return 1
    if not net.registered(net.hotkey):
        print(f"{net.hotkey} is not registered on subnet {a.netuid}", file=sys.stderr)
        return 1
    if os.getuid() == 0:
        print("warning: run this as an ordinary user. As root, a tool can start more processes and use more memory", file=sys.stderr)
    problems = store.audit()
    if problems:
        print("the stored history was changed:", *problems, sep="\n", file=sys.stderr)
        return 1
    server = Server((a.host, a.port), lambda: Store(ws.root / "store.sqlite"), chain.verifier(net.hotkey), net.registered)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"validator {net.hotkey} listens on {a.host}:{a.port}", flush=True)
    watcher, paid, announced = Watcher(ws, store), None, not a.announce
    while True:
        try:
            store.seats(net.seats())
        except Exception as e:  # the chain can be down for a while; swaps are still seen at the next look
            print(f"the chain cannot be read, will try again: {e}", file=sys.stderr, flush=True)
        if not announced:
            try:
                net.announce(a.announce, a.port)
                announced = True
            except Exception as e:  # the chain limits how often this can be sent
                print(f"address not announced, will try again: {e}", file=sys.stderr, flush=True)
        look(watcher, store, tools, a.back, a.jobs)
        if paid is None or time.monotonic() - paid >= a.pay_every:
            try:
                settle_up(net, store)
                paid = time.monotonic()
            except Exception as e:  # the chain can be down or refuse for a while; keep serving miners
                print(f"weights not set, will try again: {e}", file=sys.stderr, flush=True)
        time.sleep(a.every)


def settle_up(net, store):
    """Put the weights and the last hash of the log on the chain."""
    store.seats(net.seats())
    shares, _ = shares_of(points(*tally(store.for_scoring(), store.now())))
    given = net.pay(shares)
    net.publish(store.log_head())
    print("weights set:", ", ".join(f"{uid}: {w:.2%}" for uid, w in sorted(given.items())), flush=True)
    return given


def mine(a):
    from .network.miner import Miner
    chain, net = connect(a)
    if not net:
        return 1
    miner = Miner(a.folder, net.hotkey, lambda method, path, body, to: chain.sign(net.wallet, method, path, body, to))
    while True:
        try:
            validators = net.validators()
            if not validators:
                print("no validator has announced an address yet", file=sys.stderr)
            for name, validator, result in miner.step(validators):
                print(f"{validator[:8]} {name}: {result}", flush=True)
        except Exception as e:
            if a.once:
                raise
            print(f"will try again: {e}", file=sys.stderr, flush=True)
        if a.once:
            return 0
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
        print(f"{t['tool']:13}{t['change'][:10]}  {f'{left / 3600:.1f}h left to seal' if left > 0 else 'revealing':18} {t['n']} sealed  {t['title'][:70]}")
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
