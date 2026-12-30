import pytest

from placebo.checker.claim import seal
from placebo.tasks.store import HOUR, Refused, Store

SHA, SALT = "a" * 40, b"0" * 16
TASK = f"sqlglot:{SHA}"


class Clock:
    now = 1_000_000

    def __call__(self):
        return self.now


@pytest.fixture
def store():
    s = Store(":memory:", Clock())
    s.open_task("sqlglot", SHA, "a change")
    return s


def claim(expected="X", **k):
    return {**dict(tool="sqlglot", change=SHA, input="x", settings={}, expected=[expected]), **k}


def put(store, c, hotkey="alice", salt=SALT):
    return store.seal(TASK, hotkey, seal(c, hotkey, salt))


def later(store, hours):
    store.clock.now += hours * HOUR


def test_seal_then_reveal(store):
    put(store, claim())
    later(store, 6)
    assert store.reveal(TASK, "alice", claim(), SALT) == "open"
    assert store.audit() == []


def test_opening_a_task_twice_does_not_extend_its_window(store):
    before = store.rows("SELECT * FROM tasks")
    later(store, 5)
    assert store.open_task("sqlglot", SHA, "a change") is None
    assert store.rows("SELECT * FROM tasks") == before


def test_no_seal_after_the_window(store):
    later(store, 6)
    with pytest.raises(Refused, match="closed"):
        put(store, claim())


def test_setting_the_clock_back_does_not_reopen_the_window(store):
    put(store, claim())
    later(store, 6)
    store.reveal(TASK, "alice", claim(), SALT)
    later(store, -6)
    with pytest.raises(Refused, match="closed"):
        put(store, claim("Y"))


def test_at_most_three_claims_per_change(store):
    for x in "ABC":
        put(store, claim(x))
    with pytest.raises(Refused, match="at most"):
        put(store, claim("D"))
    put(store, claim("D"), hotkey="bob")


def test_no_reveal_while_others_can_still_seal(store):
    put(store, claim())
    with pytest.raises(Refused, match="too early"):
        store.reveal(TASK, "alice", claim(), SALT)


def test_changed_claim_does_not_open_the_seal(store):
    put(store, claim())
    later(store, 6)
    for args in (("alice", claim("Y"), SALT), ("alice", claim(), b"1" * 16), ("bob", claim(), SALT), ("alice", {"x": "\ud800"}, SALT)):
        with pytest.raises(Refused):
            store.reveal(TASK, *args)


def test_copied_seal_neither_blocks_the_owner_nor_opens_for_the_copier(store):
    stolen = seal(claim(), "alice", SALT)
    store.seal(TASK, "bob", stolen)
    store.seal(TASK, "alice", stolen)
    later(store, 6)
    assert store.reveal(TASK, "alice", claim(), SALT) == "open"
    with pytest.raises(Refused):
        store.reveal(TASK, "bob", claim(), SALT)


def test_unrevealed_seals_are_closed_as_misses(store):
    put(store, claim())
    later(store, 29)
    assert store.drop_unrevealed() == 0
    later(store, 1)
    assert store.drop_unrevealed() == 1
    with pytest.raises(Refused):
        store.reveal(TASK, "alice", claim(), SALT)


@pytest.mark.parametrize("c", [claim(input=5), claim(change="b" * 40), {"junk": 1}])
def test_sealing_nonsense_is_a_miss(store, c):
    put(store, c)
    later(store, 6)
    assert store.reveal(TASK, "alice", c, SALT) == "invalid"
    assert store.audit() == []


def test_same_claim_twice_counts_once(store):
    put(store, claim())
    put(store, claim(), salt=b"1" * 16)
    later(store, 6)
    assert [store.reveal(TASK, "alice", claim(), s) for s in (SALT, b"1" * 16)] == ["open", "invalid"]


def test_log_does_not_give_away_open_claims(store):
    put(store, claim("SECRETANSWER"))
    later(store, 6)
    store.reveal(TASK, "alice", claim("SECRETANSWER"), SALT)
    log = str(store.rows("SELECT * FROM log"))
    assert "SECRETANSWER" not in log and SALT.hex() not in log


@pytest.mark.parametrize("sql", [
    "UPDATE log SET time = time - 9 WHERE kind = 'seal'",
    "DELETE FROM log WHERE seq = 1",
    "UPDATE seals SET time = time - 9",
    "UPDATE seals SET status = 'settled'",
    "UPDATE seals SET max_pr = 1",
    "UPDATE claims SET claim = replace(claim, 'X', 'Y')",
])
def test_audit_finds_changed_history(store, sql):
    put(store, claim())
    later(store, 6)
    store.reveal(TASK, "alice", claim(), SALT)
    assert store.audit() == []
    store.db.execute(sql)
    assert store.audit()


def test_a_swapped_hotkey_keeps_its_record():
    s = Store(":memory:", lambda: 1_000_000)
    task = s.open_task("black", "a" * 40, "t")
    s.seats([(0, "owner", 1), (1, "old", 7), (2, "gone", 8)])
    s.seal(task, "old", "1" * 64)
    s.seal(task, "gone", "2" * 64)
    before = s.log_head()
    s.seats([(0, "owner", 1), (1, "old", 7), (2, "gone", 8)])
    assert s.log_head() == before  # nothing new, nothing logged
    s.seats([(0, "owner", 1), (1, "new", 7), (2, "stranger", 9)])  # a swap, and a seat taken over by someone else
    s.seal(task, "old", "3" * 64)  # the old name was registered again later
    s.seats([(0, "owner", 1), (1, "newer", 7), (2, "stranger", 9)])
    assert [c["hotkey"] for c in s.for_scoring()] == ["newer", "gone", "old"]
    assert s.audit() == []
