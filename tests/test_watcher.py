"""The whole path against a fake upstream project: merge, seal, reveal, fix, settle."""
import subprocess

import pytest
from conftest import BROKEN, DAY0, GOOD, commit, fake_env, git

from placebo.checker.claim import seal
from placebo.checker.workspace import Workspace
from placebo.scoring.score import points, tally, weights
from placebo.tasks.store import Store
from placebo.tasks.watcher import Watcher, pull_number

SALT = b"0" * 16


class World:
    def __init__(self, tmp):
        self.up, self.day = tmp / "upstream", 0
        self.up.mkdir()
        git(self.up, "init", "-q", "-b", "main")
        self.merge("start (#1)", GOOD, pr=1)
        ws = Workspace(tmp / "home")
        fake_env(ws.root)
        (ws.root / "repos").mkdir()
        subprocess.run(["git", "clone", "-q", "--no-checkout", str(self.up), str(ws.repo("sqlglot"))], check=True)
        self.store = Store(":memory:", lambda: DAY0 + self.day * 86400)
        self.watcher = Watcher(ws, self.store)
        self.look()

    def pull(self, number):
        git(self.up, "update-ref", f"refs/pull/{number}/head", "HEAD")

    def merge(self, title, main, question="?", pr=None):
        head = commit(self.up, title, main, question, self.day)
        if pr:
            self.pull(pr)
        return head

    def look(self):
        return self.watcher.poll("sqlglot")

    def settle(self):
        return self.watcher.settle("sqlglot")

    def claim(self, change, text="a-b", expected="A-B", hotkey="alice", look=True):
        """Seal now, and reveal a day later."""
        c = dict(tool="sqlglot", change=change, input=text, settings={}, expected=[expected])
        self.store.seal(f"sqlglot:{change}", hotkey, seal(c, hotkey, SALT))
        if look:
            self.look()
        self.day += 1
        self.store.reveal(f"sqlglot:{change}", hotkey, c, SALT)

    def verdict(self):
        return self.store.one("SELECT * FROM seals ORDER BY id DESC LIMIT 1")


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


@pytest.fixture
def broken(world):
    """A world where a bad change was just merged as pull request 2."""
    world.change = world.merge("faster upper (#2)", BROKEN, pr=2)
    world.look()
    return world


def test_first_look_opens_nothing(world):
    assert world.store.rows("SELECT * FROM tasks") == []


def test_merges_to_product_code_become_tasks_once(world):
    a = world.merge("one (#2)", BROKEN, pr=2)
    (world.up / "README").write_text("docs")
    git(world.up, "add", "-A")
    git(world.up, "commit", "-qm", "docs only (#3)")
    b = world.merge("two (#4)", GOOD, pr=4)
    assert world.look() == [f"sqlglot:{a}", f"sqlglot:{b}"]
    assert world.look() == []


def test_security_work_and_old_changes_are_left_alone(world):
    world.merge("Merge commit from fork", BROKEN)
    assert world.look() == []
    world.merge("old (#2)", GOOD, pr=2)
    world.day += 5
    assert world.look() == []


def test_a_later_fix_settles_the_claim(broken):
    broken.claim(broken.change)
    assert broken.settle() == {} and broken.verdict()["status"] == "open"
    broken.day += 10
    broken.merge("unrelated (#3)", BROKEN, question="QUESTION", pr=3)
    fix = broken.merge("fix dashes (#4)", GOOD, question="QUESTION", pr=4)
    broken.look()
    assert broken.settle() == {"settled": 1} and fix in broken.verdict()["verdict"]
    assert broken.settle() == {} and broken.store.audit() == []


def test_settled_claim_gets_the_pay_and_the_cheat_gets_none(broken):
    task, right = f"sqlglot:{broken.change}", dict(tool="sqlglot", change=broken.change, input="a-b", settings={}, expected=["A-B"])
    entries = [("alice", right), ("cheat", {**right, "expected": ["AB"]})]
    for who, c in entries:
        broken.store.seal(task, who, seal(c, who, SALT))
    broken.look()
    broken.day += 1
    for who, c in entries:
        broken.store.reveal(task, who, c, SALT)
    broken.merge("fix dashes (#3)", GOOD, pr=3)
    broken.look()
    broken.settle()
    shares, _ = weights(points(*tally(broken.store.for_scoring(), broken.store.now())))
    assert list(shares) == ["alice"]


def test_fix_whose_pull_request_was_already_open_is_not_paid(broken):
    broken.pull(3)  # opened before the seal, merged long after
    broken.claim(broken.change)
    broken.day += 10
    broken.merge("fix dashes (#3)", GOOD)
    broken.look()
    assert broken.settle() == {"known": 1}


def test_pull_request_opened_after_the_seal_but_before_our_look_is_not_paid(broken):
    # we cannot tell which came first, so the doubt goes against the claim
    c = dict(tool="sqlglot", change=broken.change, input="a-b", settings={}, expected=["A-B"])
    broken.store.seal(f"sqlglot:{broken.change}", "alice", seal(c, "alice", SALT))
    broken.pull(3)
    broken.look()
    broken.day += 1
    broken.store.reveal(f"sqlglot:{broken.change}", "alice", c, SALT)
    broken.merge("fix dashes (#3)", GOOD)
    broken.look()
    assert broken.settle() == {"known": 1}


def test_fix_pushed_without_a_pull_request(broken):
    broken.claim(broken.change)
    broken.merge("fix dashes", GOOD)
    broken.look()
    assert broken.settle() == {"settled": 1}


def test_fix_pushed_before_the_seal_is_not_paid(broken):
    broken.merge("fix dashes", GOOD)
    broken.claim(broken.change)
    assert broken.settle() == {"known": 1}


def test_claim_is_not_judged_before_we_know_what_was_public(broken):
    broken.claim(broken.change, look=False)
    assert broken.settle() == {} and broken.verdict()["head"] is None


def test_cheat_is_closed_without_waiting_for_a_fix(broken):
    broken.claim(broken.change, expected="AB")
    assert broken.settle() == {"no_mistake": 1}


def test_unfixed_claim_expires(broken):
    broken.claim(broken.change)
    broken.settle()
    broken.day += 60
    assert broken.settle() == {"expired": 1}


def test_nothing_is_run_again_when_nothing_changed(broken, monkeypatch):
    broken.claim(broken.change)
    broken.settle()
    monkeypatch.setattr(broken.watcher.checker, "judge", lambda *a: pytest.fail("ran again"))
    broken.settle()


def test_one_claim_that_crashes_our_code_does_not_stop_the_others(broken, monkeypatch):
    broken.claim(broken.change)
    broken.day -= 1
    judge = broken.watcher.checker.judge
    broken.store.db.execute("INSERT INTO seals SELECT 999, task, 'bob', seal, time, head, max_pr, status, checked, verdict FROM seals")
    broken.store.db.execute("INSERT INTO claims SELECT 999, replace(claim, 'a-b', 'boom'), salt FROM claims")
    monkeypatch.setattr(broken.watcher.checker, "judge", lambda c, h: 1 / 0 if c["input"] == "boom" else judge(c, h))
    broken.merge("fix dashes (#3)", GOOD, pr=3)
    broken.look()
    assert broken.settle() == {"settled": 1}


def test_rewritten_history_voids_claims_on_removed_changes(broken):
    broken.claim(broken.change)
    git(broken.up, "reset", "-q", "--hard", "HEAD~1")
    broken.merge("another way (#5)", BROKEN + "# x\n", pr=5)
    assert broken.look() == []
    assert broken.settle() == {"void": 1}


def test_stopping_half_way_through_a_look_loses_no_task(world, monkeypatch):
    change = world.merge("one (#2)", BROKEN, pr=2)
    with monkeypatch.context() as m:
        m.setattr(world.store, "poll", lambda *a: 1 / 0)
        with pytest.raises(ZeroDivisionError):
            world.look()
    world.look()
    assert [t["change"] for t in world.store.rows("SELECT * FROM tasks")] == [change]


@pytest.mark.parametrize("title,number", [
    ("Fix x (#5774)", 5774), ("Merge pull request #12 from a/b", 12), ("fix(doris): x", None), ('Revert "x (#1)" (#2)', 2), ("see #7 for more", None)])
def test_pull_number(title, number):
    assert pull_number(title) == number
