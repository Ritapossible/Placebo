"""Play one real story from start to finish: Black's history is rewound to a merge in November 2026, claims are
sealed and revealed, and then time moves on until the maintainers' own fix lands.

Run `placebo setup black` first, then `python examples/rewind.py`. Needs no network. The seals are made today, so this
shows that the machinery works, not that anyone predicted anything.
"""
import json
import os
import subprocess
import tempfile
from pathlib import Path

from placebo.checker.claim import seal
from placebo.checker.workspace import Workspace
from placebo.scoring.score import points, tally, weights
from placebo.tasks.store import Store
from placebo.tasks.watcher import Watcher, pull_number

HERE, DAY, SALT = Path(__file__).parent, 86400, b"not a real salt."
real = Workspace()
claims = [json.loads((HERE / "gate1b" / f"m12_{i}.json").read_text()) for i in (1, 2, 3)]
change = claims[0]["change"]
history = [line.split(" ", 2) for line in real.git("black", "log", "--first-parent", "--format=%H %ct %s", "origin/HEAD").splitlines()]
merged = next(int(when) for commit, when, _ in history if commit == change)

with tempfile.TemporaryDirectory() as tmp:
    root, now = Path(tmp), merged - DAY
    (root / "repos").mkdir()
    os.symlink(real.root / "env", root / "env")
    subprocess.run(["git", "clone", "-q", "--bare", str(real.repo("black")), str(root / "upstream")], check=True)
    # The clone only copies our own branches; the newest versions are under origin/.
    subprocess.run(["git", "-C", str(root / "upstream"), "fetch", "-q", "--update-shallow", str(real.repo("black")),
                    "refs/remotes/origin/HEAD:refs/heads/newest"], check=True)

    def move_to(t):
        """Show the watcher the project as it was at time t: its newest version and the pull requests merged so far."""
        global now
        now, past = t, [h for h in history if int(h[1]) <= t]
        newest_pull = max(pull_number(title) or 0 for _, _, title in past)
        for ref in ("refs/heads/main", f"refs/pull/{newest_pull}/head"):
            subprocess.run(["git", "-C", str(root / "upstream"), "update-ref", ref, past[0][0]], check=True)

    move_to(now)
    subprocess.run(["git", "clone", "-q", "--no-checkout", f"file://{root / 'upstream'}", str(root / "repos" / "black")], check=True)
    store = Store(root / "store.sqlite", clock=lambda: now)
    watcher, task = Watcher(Workspace(root), store), f"black:{change}"
    watcher.poll("black")
    move_to(merged + 300)
    print(f"merged: {len(watcher.poll('black'))} new tasks, one of them {task[:16]}")

    first = claims[0]
    entries = [("honest", c) for c in claims] + [
        ("cheat", {**first, "expected": first["expected"] + "\n"}),  # differs from today's output, but is not right
        ("cheat", {**first, "input": "x = 1\n", "expected": "x = 1\n"})]  # already works today
    for who, c in entries:
        store.seal(task, who, seal(c, who, SALT))
    watcher.poll("black")
    now += 7 * 3600
    for who, c in entries:
        store.reveal(task, who, c, SALT)
    print(f"sealed and revealed: {len(entries)} claims")

    for days in (1, 10, 18, 19.5, 61):
        move_to(merged + int(days * DAY))
        watcher.poll("black")
        print(f"day {days}: closed {watcher.settle('black') or 'nothing'}")
    for r in store.rows("SELECT hotkey, status, verdict FROM seals ORDER BY id"):
        v = json.loads(r["verdict"])
        print(f"  {r['hotkey']:7} {r['status']:11} {v.get('fix_title') or v['reason']}")
    shares, burned = weights(points(*tally(store.for_scoring(), store.now())))
    print("pay:", {who: f"{share:.2%}" for who, share in shares.items()}, f"burned {burned:.2%}")
    print("audit:", store.audit() or "ok")
