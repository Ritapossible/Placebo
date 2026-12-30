"""Play one real story from start to finish: Black's history is rewound to a merge in November 2026, claims are
sealed and revealed, and then time moves on until the maintainers' own fix lands.

Run `placebo setup black` first, then `python examples/rewind.py`. Needs no network. The seals are made today, so this
shows that the machinery works, not that anyone predicted anything.
"""
import json
import tempfile
from pathlib import Path

from timeline import CLAIMS, TASK, Timeline

from placebo.checker.claim import seal
from placebo.scoring.score import points, tally, weights

SALT = b"not a real salt."

with tempfile.TemporaryDirectory() as tmp:
    world = Timeline(Path(tmp))
    store, watcher = world.store, world.watcher
    watcher.poll("black")
    world.move_to(0.003)
    print(f"merged: {len(watcher.poll('black'))} new tasks, one of them {TASK[:16]}")

    first = CLAIMS[0]
    entries = [("honest", c) for c in CLAIMS] + [
        ("cheat", {**first, "expected": first["expected"] + "\n"}),  # differs from today's output, but is not right
        ("cheat", {**first, "input": "x = 1\n", "expected": "x = 1\n"})]  # already works today
    for who, c in entries:
        store.seal(TASK, who, seal(c, who, SALT))
    watcher.poll("black")
    world.move_to(0.3)
    for who, c in entries:
        store.reveal(TASK, who, c, SALT)
    print(f"sealed and revealed: {len(entries)} claims")

    for days in (1, 10, 18, 19.5, 61):
        world.move_to(days)
        watcher.poll("black")
        print(f"day {days}: closed {watcher.settle('black') or 'nothing'}")
    for r in store.rows("SELECT hotkey, status, verdict FROM seals ORDER BY id"):
        v = json.loads(r["verdict"])
        print(f"  {r['hotkey']:7} {r['status']:11} {v.get('fix_title') or v['reason']}")
    shares, burned = weights(points(*tally(store.for_scoring(), store.now())))
    print("pay:", {who: f"{share:.2%}" for who, share in shares.items()}, f"burned {burned:.2%}")
    print("audit:", store.audit() or "ok")
