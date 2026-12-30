"""Finds newly merged changes and settles open claims, using git alone.

One `git ls-remote` lists every pull request of a project. Their numbers only go up, so the highest number seen just
after a claim was sealed splits fixes into "may have been copied" and "came later". No dates from the project are
trusted for this, and no API key is needed.
"""
import re
import sys
from concurrent.futures import ThreadPoolExecutor

from ..checker import sandbox, verdict

DAY = 86400
MAX_AGE = 3 * DAY  # after an outage, do not open tasks for changes older than this
PULL = re.compile(r"\(#(\d+)\)$|^Merge pull request #(\d+)\b")
# GitHub gives this title to merges from private security forks. We leave security work alone.
SECURITY = re.compile(r"^Merge commit from fork|\bCVE-\d|\bGHSA-|\bsecurity\b|\bvulnerab", re.I)


def pull_number(title):
    """The pull request a commit came from, or None if it was pushed directly."""
    m = PULL.search(title.strip())
    return int(m[1] or m[2]) if m else None


class Watcher:
    def __init__(self, workspace, store, checker=None):
        self.ws, self.store, self.checker = workspace, store, checker or verdict.Checker(workspace)

    def poll(self, tool, back_days=0):
        """Look at a project once and open tasks for what is new. Returns the new task ids.

        The first look only notes where the project is, unless `back_days` asks for recent changes too.
        """
        started = self.store.now()
        refs = self.ws.git(tool, "ls-remote", "origin", "refs/pull/*/head")
        max_pr = max((int(n) for n in re.findall(r"refs/pull/(\d+)/head", refs)), default=0)
        self.ws.git(tool, "fetch", "--quiet", "origin")
        head = self.ws.git(tool, "rev-parse", "origin/HEAD^{commit}")

        old = self.store.one("SELECT head FROM tools WHERE tool=?", tool)
        if not old:
            new = self._changes(tool, head, started - back_days * DAY) if back_days else []
        elif old["head"] == head:
            new = []
        elif not self.ws.contains(tool, head, old["head"]):
            print(f"{tool}: history was rewritten, starting again from {head[:10]}", file=sys.stderr)
            new = []
        else:
            new = self._changes(tool, f"{old['head']}..{head}", started - MAX_AGE)
        # Tasks first: if we stop in between, the next look finds the same changes again.
        opened = [t for t in (self.store.open_task(tool, commit, title) for commit, title in new) if t]
        self.store.poll(tool, head, max_pr, started)
        return opened

    def _changes(self, tool, commits, since):
        """Merged changes to product code, oldest first."""
        log = self.ws.git(tool, "log", "--first-parent", "--reverse", "--format=%H %ct %s", commits, "--", self.checker.package(tool))
        rows = [line.split(" ", 2) for line in log.splitlines()]
        return [(h, title) for h, when, title in rows
                if int(when) >= since and not SECURITY.search(title) and self.checker.files(tool, h)]

    def known(self, tool, fix, title, seal):
        """Could the miner have seen this fix before sealing?"""
        number = pull_number(title)
        return self.ws.contains(tool, seal["head"], fix) or (number is not None and number <= seal["max_pr"])

    def settle(self, tool, jobs=2):
        """Judge open claims against the newest version we have seen. Returns {status: count} for claims that closed."""
        at = self.store.one("SELECT head FROM tools WHERE tool=?", tool)
        if not at:
            return {}
        closed = {}
        with ThreadPoolExecutor(jobs) as pool:
            for s, result in pool.map(lambda s: (s, self._judge(tool, s, at["head"])), self.store.to_judge(tool)):
                last, status, v = result
                if status:
                    self.store.close(s["id"], status, v)
                    closed[status] = closed.get(status, 0) + 1
                elif last and last != s["checked"]:
                    self.store.checked(s["id"], last)
        return closed

    def _judge(self, tool, s, head):
        """Returns (last commit looked at, final status or None, verdict or None)."""
        try:
            claim = s["claim"]
            if not self.ws.contains(tool, head, claim["change"]):
                return None, "void", {"reason": "the project removed this change from its history"}
            commits, start = self.checker.later_commits(claim, head)
            last = commits[-1] if commits else claim["change"]
            over = self.store_clock() > start + verdict.WINDOW_DAYS * DAY
            if last == s["checked"] and not over:
                return last, None, None  # nothing new to run
            v = self.checker.judge(claim, head)
            if v.status == "settled" and self.known(tool, v.fix, v.fix_title, s):
                v.status, v.reason = "known", "the fix may already have been public when the claim was sealed"
            if v.status in ("open", "unjudged"):
                if not over:
                    return (last if v.status == "open" else None), None, None
                if v.status == "open":
                    v.status, v.reason = "expired", f"not fixed within {verdict.WINDOW_DAYS} days"
            return last, v.status, v.as_dict()
        except sandbox.NoIsolation:
            raise
        except Exception as e:  # one bad claim must not hold up the others; it stays open and is tried again
            print(f"{tool}: claim {s['id']} could not be judged: {type(e).__name__}: {e}", file=sys.stderr)
            return None, None, None

    def store_clock(self):
        return self.store.clock()  # plain clock: this runs in worker threads, which must not touch the database
