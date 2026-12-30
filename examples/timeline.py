"""Rewinds Black's history to a merge in November 2026, so that examples can play it forward. Needs `placebo setup black`."""
import json
import os
import subprocess
from pathlib import Path

from placebo.checker.workspace import Workspace
from placebo.tasks.store import Store
from placebo.tasks.watcher import Watcher, pull_number

DAY = 86400
CLAIMS = [json.loads((Path(__file__).parent / "gate1b" / f"m12_{i}.json").read_text()) for i in (1, 2, 3)]
CHANGE = CLAIMS[0]["change"]
TASK = f"black:{CHANGE}"


class Timeline:
    def __init__(self, root):
        self.up, real = root / "upstream", Workspace()
        self.history = [line.split(" ", 2) for line in real.git("black", "log", "--first-parent", "--format=%H %ct %s", "origin/HEAD").splitlines()]
        self.merged = next(int(when) for commit, when, _ in self.history if commit == CHANGE)
        (root / "repos").mkdir()
        os.symlink(real.root / "env", root / "env")
        subprocess.run(["git", "clone", "-q", "--bare", str(real.repo("black")), str(self.up)], check=True)
        # The clone only copies our own branches; the newest versions are under origin/.
        subprocess.run(["git", "-C", str(self.up), "fetch", "-q", "--update-shallow", str(real.repo("black")),
                        "refs/remotes/origin/HEAD:refs/heads/newest"], check=True)
        self.move_to(-1)
        subprocess.run(["git", "clone", "-q", "--no-checkout", f"file://{self.up}", str(root / "repos" / "black")], check=True)
        self.path = root / "store.sqlite"
        self.store = self.open_store()
        self.watcher = Watcher(Workspace(root), self.store)

    def open_store(self):
        return Store(self.path, clock=lambda: self.now)

    def move_to(self, days):
        """Show the project as it was this many days after the merge: its newest version and the pull requests merged so far."""
        self.now = self.merged + int(days * DAY)
        past = [h for h in self.history if int(h[1]) <= self.now]
        newest_pull = max(pull_number(title) or 0 for _, _, title in past)
        for ref in ("refs/heads/main", f"refs/pull/{newest_pull}/head"):
            subprocess.run(["git", "-C", str(self.up), "update-ref", ref, past[0][0]], check=True)
