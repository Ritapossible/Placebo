"""Judge a claim against a tool's real history.

    merged change ... unrelated later commits ... the fix ... newest commit
        wrong              still wrong              right        right

The unrelated commits are the placebos: the code changed, the mistake did not. A claim that turns right
on one of them was not about the fix.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field

from . import sandbox
from .claim import BadClaim, check
from .tools import TOOLS

REPEATS, PLACEBOS, WINDOW_DAYS = 2, 3, 60


class Unjudged(RuntimeError):
    """A version of the tool does not work here, so nothing can be said about the claim."""


@dataclass
class Verdict:
    status: str  # settled, open, or one of the refusals below
    reason: str
    today: object = None  # what the tool gave on the merged change
    fix: str = None
    fix_title: str = None
    days: float = None
    placebos: list = field(default_factory=list)
    newest: str = None

    @property
    def paid(self):
        return self.status == "settled"

    def as_dict(self):
        return {**asdict(self), "paid": self.paid}


class Checker:
    def __init__(self, workspace, run=sandbox.run):
        self.ws, self._run, self._healthy = workspace, run, {}

    def result(self, claim, commit):
        """Run several times in fresh processes. Different answers count as an error."""
        tool = claim["tool"]
        source, python = self.ws.tree(tool, commit), self.ws.python(tool)
        with ThreadPoolExecutor(REPEATS) as pool:
            out = list(pool.map(lambda _: self._run(claim, python, source), range(REPEATS)))
        answer = out[0] if all(o == out[0] for o in out) else {"error": "Unsteady"}
        if "error" in answer:
            self._require_working(tool, commit, source, python)
        return answer

    def _require_working(self, tool, commit, source, python):
        """An error only means something if this version can handle a trivial input."""
        if (tool, commit) not in self._healthy:
            text, settings, output = TOOLS[tool].probe
            self._healthy[tool, commit] = self._run({"tool": tool, "input": text, "settings": settings}, python, source) == {"output": output}
        if not self._healthy[tool, commit]:
            raise Unjudged(f"{tool} at {commit[:10]} does not work in this environment")

    def right(self, claim, commit):
        r = self.result(claim, commit)
        return "output" in r and r["output"] == claim["expected"]

    def later_commits(self, claim, until):
        """Commits after the merged change that touch product code, oldest first, inside the window."""
        tool, change = claim["tool"], claim["change"]
        start = int(self.ws.git(tool, "show", "-s", "--format=%ct", change))
        log = self.ws.git(tool, "log", "--first-parent", "--reverse", "--format=%H %ct", f"{change}..{until}", "--", TOOLS[tool].package)
        rows = [(h, int(t)) for h, t in (line.split() for line in log.splitlines())]
        return [h for h, t in rows if t - start <= WINDOW_DAYS * 86400], start

    def package(self, tool):
        return TOOLS[tool].package

    def files(self, tool, commit):
        """Product files a commit changed, compared with its first parent."""
        out = self.ws.git(tool, "diff", "--name-only", f"{commit}^1", commit, "--", TOOLS[tool].package)
        return {f for f in out.splitlines() if f.endswith(".py")}

    def judge(self, claim, until="origin/HEAD"):
        try:
            check(claim)
        except BadClaim as e:
            return Verdict("invalid", str(e))
        try:
            return self._judge(claim, until)
        except Unjudged as e:
            return Verdict("unjudged", str(e))

    def _judge(self, claim, until):
        tool, change = claim["tool"], claim["change"]
        until = self.ws.git(tool, "rev-parse", f"{until}^{{commit}}")

        today = self.result(claim, change)
        if today.get("error") in ("Unsteady", "Timeout"):
            return Verdict("unsteady", "the tool gave no steady answer on the merged change", today)
        if today.get("output") == claim["expected"]:
            return Verdict("no_mistake", "the merged change already gives the expected output", today)

        commits, start = self.later_commits(claim, until)
        if not commits or not self.right(claim, commits[-1]):
            return Verdict("open", "no later version gives the expected output", today, newest=until)

        # Find a commit where the answer turns from wrong to right.
        wrong, right, seen_wrong = -1, len(commits) - 1, []
        while right - wrong > 1:
            middle = (wrong + right) // 2
            if self.right(claim, commits[middle]):
                right = middle
            else:
                wrong = middle
                seen_wrong.append(middle)
        # Then check a few more commits before it, spread out. They must all still be wrong.
        spread = {right * k // (PLACEBOS + 1) for k in range(1, PLACEBOS + 1)} if right else set()
        for i in sorted(spread - set(seen_wrong)):
            if self.right(claim, commits[i]):
                return Verdict("flickers", "the answer was right on a commit before the fix", today, newest=until)
            seen_wrong.append(i)

        fix = commits[right]
        when, title = self.ws.git(tool, "show", "-s", "--format=%ct %s", fix).split(" ", 1)
        v = Verdict("settled", "wrong on the merged change, right since a later fix to the same code", today, fix, title,
                    round((int(when) - start) / 86400, 1), [commits[i] for i in sorted(seen_wrong)], until)
        if not self.files(tool, fix) & self.files(tool, change):
            v.status, v.reason = "unlinked", "a later commit fixed it, but in files the merged change did not touch"
        return v
