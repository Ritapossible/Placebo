"""Tasks, seals and verdicts, kept in SQLite.

Everything that happens is first written to an append-only log where each entry includes the hash of the one
before. The other tables are only ever built from that log, so `audit` can rebuild them and compare.

The log never holds an unsettled claim, only its seal. It can be published at any time without giving answers away.
"""
import hashlib
import json
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager

from ..checker.claim import BadClaim, canonical, check, seal as make_seal

HOUR = 3600
SEAL_WINDOW, REVEAL_WINDOW, SEALS_PER_TASK = 6 * HOUR, 24 * HOUR, 3
MAX_LOGGED_OUTPUT = 20_000

SCHEMA = """
CREATE TABLE IF NOT EXISTS log (seq INTEGER PRIMARY KEY, time INTEGER, kind TEXT, body TEXT, hash TEXT);
CREATE TABLE IF NOT EXISTS tools (tool TEXT PRIMARY KEY, head TEXT, max_pr INTEGER);
CREATE TABLE IF NOT EXISTS tasks (id TEXT PRIMARY KEY, tool TEXT, change TEXT, title TEXT, opened INTEGER, closes INTEGER, reveal_by INTEGER);
CREATE TABLE IF NOT EXISTS seals (id INTEGER PRIMARY KEY, task TEXT, hotkey TEXT, seal TEXT, time INTEGER, head TEXT, max_pr INTEGER,
  status TEXT, checked TEXT, verdict TEXT, UNIQUE (task, hotkey, seal));
CREATE TABLE IF NOT EXISTS seats (uid INTEGER PRIMARY KEY, hotkey TEXT, since INTEGER);
CREATE TABLE IF NOT EXISTS swaps (id INTEGER PRIMARY KEY, old TEXT, new TEXT);
CREATE TABLE IF NOT EXISTS claims (id INTEGER PRIMARY KEY, claim TEXT, salt TEXT);
"""
BUILT = ("tools", "tasks", "seals", "seats", "swaps")  # rebuilt from the log; `claims` is private and checked against the seals


class Refused(ValueError):
    """The request breaks a rule. Nothing was stored."""


class Already(Refused):
    """This was done before. Harmless when a miner asks again because it missed the first answer."""

    def __init__(self, text, status):
        super().__init__(text)
        self.status = status


class Store:
    def __init__(self, path, clock=time.time):
        self.clock = clock
        self.db = sqlite3.connect(path, isolation_level=None, timeout=30)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript(SCHEMA)

    # reading

    def rows(self, sql, *args):
        return [dict(r) for r in self.db.execute(sql, args)]

    def one(self, sql, *args):
        r = self.db.execute(sql, args).fetchone()
        return dict(r) if r else None

    def now(self):
        """Our clock, but never earlier than the last entry, so a clock set back cannot reopen a window."""
        last = self.db.execute("SELECT max(time) FROM log").fetchone()[0] or 0
        return max(int(self.clock()), last)

    # writing

    @contextmanager
    def _change(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        self.db.execute("COMMIT")

    def _record(self, kind, **body):
        last = self.one("SELECT seq, hash FROM log ORDER BY seq DESC LIMIT 1") or {"seq": 0, "hash": ""}
        seq, now, text = last["seq"] + 1, self.now(), json.dumps(body, sort_keys=True)
        self.db.execute("INSERT INTO log VALUES (?,?,?,?,?)", (seq, now, kind, text, _link(last["hash"], seq, now, kind, text)))
        self._apply(seq, now, kind, body)
        return seq

    def _apply(self, seq, now, kind, b):
        """The only place that changes the built tables."""
        run = self.db.execute
        if kind == "poll":
            run("INSERT OR REPLACE INTO tools VALUES (?,?,?)", (b["tool"], b["head"], b["max_pr"]))
            # The first look after a seal arrived. Whatever was public by then may have been copied.
            run("UPDATE seals SET head=?, max_pr=? WHERE head IS NULL AND time<=? AND task IN (SELECT id FROM tasks WHERE tool=?)",
                (b["head"], b["max_pr"], b["started"], b["tool"]))
        elif kind == "open":
            run("INSERT INTO tasks VALUES (?,?,?,?,?,?,?)",
                (b["task"], b["tool"], b["change"], b["title"], now, b["closes"], b["reveal_by"]))
        elif kind == "seal":
            run("INSERT INTO seals (id, task, hotkey, seal, time, status) VALUES (?,?,?,?,?,'sealed')", (seq, b["task"], b["hotkey"], b["seal"], now))
        elif kind == "reveal":
            run("UPDATE seals SET status='open' WHERE id=?", (b["id"],))
        elif kind == "check":
            run("UPDATE seals SET checked=? WHERE id=?", (b["checked"], b["id"]))
        elif kind == "close":
            run("UPDATE seals SET status=?, verdict=? WHERE id=?", (b["status"], json.dumps(b["verdict"], sort_keys=True), b["id"]))
        elif kind == "seat":
            had = self.one("SELECT * FROM seats WHERE uid=?", b["uid"])
            if had and had["since"] == b["since"]:  # the same registration under a new name
                run("INSERT INTO swaps VALUES (?,?,?)", (seq, had["hotkey"], b["hotkey"]))
            run("INSERT OR REPLACE INTO seats VALUES (?,?,?)", (b["uid"], b["hotkey"], b["since"]))
        else:
            raise ValueError(f"unknown log entry: {kind}")

    def open_task(self, tool, change, title):
        """Open a task for a merged change. Doing it twice changes nothing."""
        task = f"{tool}:{change}"
        with self._change():
            if self.one("SELECT 1 FROM tasks WHERE id=?", task):
                return None
            closes = self.now() + SEAL_WINDOW
            self._record("open", task=task, tool=tool, change=change, title=title[:200], closes=closes, reveal_by=closes + REVEAL_WINDOW)
        return task

    def poll(self, tool, head, max_pr, started):
        """Note what was public at `started`. Skipped when it would change nothing."""
        with self._change():
            old = self.one("SELECT head, max_pr FROM tools WHERE tool=?", tool) or {"head": None, "max_pr": 0}
            max_pr = max(max_pr, old["max_pr"])
            waiting = self.one("SELECT 1 FROM seals JOIN tasks ON tasks.id=task WHERE tool=? AND head IS NULL AND time<=?", tool, int(started))
            if waiting or (head, max_pr) != (old["head"], old["max_pr"]):
                self._record("poll", tool=tool, head=head, max_pr=max_pr, started=int(started))

    def seats(self, seats):
        """Note who sits where: [(uid, hotkey, block of registration)]. A miner can swap to a new hotkey for almost nothing,
        and its record must follow."""
        with self._change():
            had = {(r["uid"], r["hotkey"], r["since"]) for r in self.rows("SELECT * FROM seats")}
            for uid, hotkey, since in seats:
                if (uid, hotkey, since) not in had:
                    self._record("seat", uid=uid, hotkey=hotkey, since=since)

    def seal(self, task, hotkey, seal):
        """Store a sealed claim. The caller must already have checked the hotkey's signature."""
        if not isinstance(hotkey, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", hotkey):
            raise Refused("bad hotkey")
        if not isinstance(seal, str) or not re.fullmatch(r"[0-9a-f]{64}", seal):
            raise Refused("a seal is 64 hex characters")
        with self._change():
            t = self.one("SELECT * FROM tasks WHERE id=?", task)
            if not t:
                raise Refused("no such task")
            if self.now() >= t["closes"]:
                raise Refused("the window for sealing has closed")
            mine = self.rows("SELECT seal FROM seals WHERE task=? AND hotkey=?", task, hotkey)
            if {"seal": seal} in mine:
                raise Already("this seal is already stored", "sealed")
            if len(mine) >= SEALS_PER_TASK:
                raise Refused(f"at most {SEALS_PER_TASK} claims per change")
            return self._record("seal", task=task, hotkey=hotkey, seal=seal)

    def reveal(self, task, hotkey, claim, salt):
        """Open a seal. Returns its new status: `open`, or `invalid` if the claim breaks the format rules."""
        try:
            digest = make_seal(claim, hotkey, salt)
        except (ValueError, TypeError, AttributeError, RecursionError):
            raise Refused("the claim or salt cannot be read") from None
        with self._change():
            t = self.one("SELECT * FROM tasks WHERE id=?", task)
            s = self.one("SELECT * FROM seals WHERE task=? AND hotkey=? AND seal=?", task, hotkey, digest)
            if not t or not s:
                raise Refused("this does not match any seal from this hotkey")
            if s["status"] != "sealed":
                raise Already("already revealed or closed", s["status"])
            if self.now() < t["closes"]:
                raise Refused("too early: others can still seal")
            if self.now() >= t["reveal_by"]:
                raise Refused("the window for revealing has closed")
            problem = None
            try:
                check(claim)
                if (claim["tool"], claim["change"]) != (t["tool"], t["change"]):
                    problem = "the claim is about a different change"
            except BadClaim as e:
                problem = str(e)
            body = canonical(claim).decode()
            if not problem and self.one("SELECT 1 FROM seals JOIN claims USING (id) WHERE task=? AND hotkey=? AND claim=?", task, hotkey, body):
                problem = "the same claim twice"
            if problem:
                self._record("close", id=s["id"], status="invalid", verdict={"reason": problem})
                return "invalid"
            self.db.execute("INSERT INTO claims VALUES (?,?,?)", (s["id"], body, salt.hex()))
            self._record("reveal", id=s["id"])
        return "open"

    def drop_unrevealed(self):
        """Close seals nobody opened in time. They count as misses, so hiding a bad guess does not help."""
        with self._change():
            late = self.rows("SELECT seals.id FROM seals JOIN tasks ON tasks.id=task WHERE status='sealed' AND reveal_by<=?", self.now())
            for r in late:
                self._record("close", id=r["id"], status="unrevealed", verdict={"reason": "not revealed in time"})
        return len(late)

    def to_judge(self, tool):
        """Revealed claims that have not closed, with what was public when they were sealed."""
        out = self.rows("SELECT seals.*, claim FROM seals JOIN claims USING (id) JOIN tasks ON tasks.id=task "
                        "WHERE status='open' AND seals.head IS NOT NULL AND tool=? ORDER BY seals.id", tool)
        return [{**r, "claim": json.loads(r["claim"])} for r in out]

    def checked(self, seal_id, commit):
        with self._change():
            self._record("check", id=seal_id, checked=commit)

    def close(self, seal_id, status, verdict):
        if len(json.dumps(verdict.get("today"))) > MAX_LOGGED_OUTPUT:
            verdict = {**verdict, "today": {"error": "output too large to log"}}
        with self._change():
            if self.one("SELECT status FROM seals WHERE id=?", seal_id)["status"] != "open":
                raise Refused("already closed")
            self._record("close", id=seal_id, status=status, verdict=verdict)

    def for_scoring(self):
        """Every seal with what the scorer needs. Claims made before a hotkey was swapped count for the new one."""
        closed = {json.loads(r["body"])["id"]: r["time"] for r in self.rows("SELECT time, body FROM log WHERE kind='close'")}
        out = self.rows("SELECT seals.id, hotkey, seals.time AS sealed, status, verdict, tool FROM seals JOIN tasks ON tasks.id=task ORDER BY seals.id")
        for swap in self.rows("SELECT * FROM swaps ORDER BY id"):
            for r in out:
                if r["id"] < swap["id"] and r["hotkey"] == swap["old"]:
                    r["hotkey"] = swap["new"]
        return [{"hotkey": r["hotkey"], "sealed": r["sealed"], "status": r["status"], "tool": r["tool"],
                 "fix": json.loads(r["verdict"] or "{}").get("fix"), "closed": closed.get(r["id"])} for r in out]

    # checking

    def audit(self):
        """Return a list of problems: broken links, tables that differ from the log, claims that do not match their seal."""
        problems, last, again = [], "", Store(":memory:")
        self.db.execute("BEGIN")
        try:
            for i, e in enumerate(self.rows("SELECT * FROM log ORDER BY seq"), 1):
                if e["seq"] != i or e["hash"] != _link(last, e["seq"], e["time"], e["kind"], e["body"]):
                    problems.append(f"log entry {e['seq']} was changed, or one before it is missing")
                    break
                last = e["hash"]
                again._apply(e["seq"], e["time"], e["kind"], json.loads(e["body"]))
            else:
                problems += [f"table '{t}' does not match the log" for t in BUILT if self._dump(t) != again._dump(t)]
            for r in self.rows("SELECT seals.id, seal, hotkey, claim, salt FROM claims LEFT JOIN seals USING (id)"):
                if r["seal"] is None or make_seal(json.loads(r["claim"]), r["hotkey"], bytes.fromhex(r["salt"])) != r["seal"]:
                    problems.append(f"claim {r['id']} does not match its seal")
        finally:
            self.db.execute("ROLLBACK")
            again.db.close()
        return problems

    def _dump(self, table):
        return [tuple(r) for r in self.db.execute(f"SELECT * FROM {table} ORDER BY 1")]

    def log_head(self):
        """The last hash. Anyone who kept an old one can prove later that history was rewritten."""
        return (self.one("SELECT hash FROM log ORDER BY seq DESC LIMIT 1") or {"hash": ""})["hash"]


def _link(before, seq, now, kind, text):
    return hashlib.sha256(json.dumps([before, seq, now, kind, text]).encode()).hexdigest()


def new_salt():
    return secrets.token_bytes(16)
