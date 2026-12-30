"""The miner and the server talking over real HTTP. Signatures and the chain are replaced by simple stand-ins; the real
ones are used by examples/local_chain.py."""
import json
import socket
import threading

import pytest
from conftest import DAY0

from placebo.checker.claim import seal
from placebo.network.miner import Miner, call
from placebo.network.server import MAX_BODY, Server
from placebo.tasks.store import Store

CHANGE = "a" * 40
CLAIM = dict(tool="black", change=CHANGE, input="x=1\n", settings={}, expected="x = 1\n")
TASK, SALT = f"black:{CHANGE}", b"0" * 16


class Net:
    def __init__(self, tmp):
        self.hour, self.members, self.tmp = 0, {"alice", "bob"}, tmp
        self.store = self.open()
        self.store.open_task("black", CHANGE, "a change")
        self.server = Server(("127.0.0.1", 0), self.open, self.who, self.registered)
        threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def open(self):
        return Store(self.tmp / "store.sqlite", lambda: DAY0 + self.hour * 3600)

    def who(self, headers, method, path, body):
        if "Me" not in headers:
            raise PermissionError("not signed")
        return headers["Me"]

    def registered(self, hotkey):
        if hotkey == "chain-is-down":
            raise RuntimeError("no chain")
        return hotkey in self.members

    def post(self, path, body, me="alice"):
        return call(self.url, "POST", path, json.dumps(body).encode(), {"Me": me} if me else {})

    def seal(self, me="alice", **k):
        return self.post("/seal", {"task": TASK, "seal": seal(CLAIM, me, SALT), **k}, me)

    def statuses(self):
        return [r["status"] for r in self.store.rows("SELECT status FROM seals ORDER BY id")]


@pytest.fixture
def net(tmp_path):
    n = Net(tmp_path)
    yield n
    n.server.shutdown()
    n.server.server_close()


@pytest.fixture
def miner(net, tmp_path):
    folder = tmp_path / "claims"
    folder.mkdir()
    (folder / "one.json").write_text(json.dumps(CLAIM))
    return Miner(folder, "alice", lambda method, path, body, to: {"Me": "alice"})


def test_only_registered_hotkeys_can_seal(net):
    assert net.seal(me=None)[0] == 401
    assert net.seal(me="stranger")[0] == 403
    assert net.seal()[0] == 200
    assert net.statuses() == ["sealed"]


def test_asking_twice_is_harmless(net):
    assert net.seal() == net.seal() == (200, {"status": "sealed"})
    net.hour = 7
    body = {"task": TASK, "claim": CLAIM, "salt": SALT.hex()}
    assert net.post("/reveal", body) == net.post("/reveal", body) == (200, {"status": "open"})
    assert net.statuses() == ["open"]


def test_rules_of_the_store_reach_the_miner(net):
    net.seal()
    body = {"task": TASK, "claim": CLAIM, "salt": SALT.hex()}
    assert net.post("/reveal", body) == (409, {"error": "too early: others can still seal"})
    net.hour = 7
    assert net.post("/reveal", body, me="bob")[0] == 409  # someone else's claim
    assert net.seal(me="bob")[0] == 409


@pytest.mark.parametrize("raw", [b"", b"[]", b"3", b"{}", b"\xff", b'{"task": 1, "seal": 2}', b"[" * 100_000, b'{"task": {}, "seal": "x"}'])
def test_nonsense_is_refused(net, raw):
    for path in ("/seal", "/reveal"):
        assert call(net.url, "POST", path, raw, {"Me": "alice"})[0] in (400, 409)
    assert net.statuses() == []


def test_too_large_is_refused_unread(net):
    with socket.create_connection(("127.0.0.1", net.server.server_port), timeout=5) as s:
        s.sendall(b"POST /seal HTTP/1.1\r\nHost: x\r\nMe: alice\r\nContent-Length: %d\r\n\r\n" % (MAX_BODY + 1))
        assert b" 413 " in s.recv(1000)


def test_a_broken_chain_is_not_the_miners_fault(net):
    assert net.seal(me="chain-is-down")[0] == 503


def test_the_public_log_gives_no_claim_away(net):
    net.seal()
    net.hour = 7
    net.post("/reveal", {"task": TASK, "claim": CLAIM, "salt": SALT.hex()})
    code, answer = call(net.url, "GET", "/log?after=1")
    assert code == 200 and [e["kind"] for e in answer["log"]] == ["seal", "reveal"]
    assert "x = 1" not in json.dumps(answer) and SALT.hex() not in json.dumps(answer)
    assert call(net.url, "GET", "/log?after=x")[0] == 400
    assert call(net.url, "GET", "/claims")[0] == 404


def test_miner_seals_then_reveals_once(net, miner):
    here = [("val", net.url)]
    assert miner.step(here) == [("one.json", "val", "sealed")]
    assert miner.step(here) == []
    net.hour = 7
    again = Miner(miner.folder, "alice", miner.sign)  # restarted
    assert again.step(here) == [("one.json", "val", "open")]
    assert again.step(here) == []
    assert net.statuses() == ["open"]


def test_miner_tries_again_when_the_answer_can_change(net, miner):
    net.members.clear()
    here = [("val", net.url)]
    assert miner.step(here)[0][2].startswith("failed, will try again")
    net.members.add("alice")
    assert miner.step(here) == [("one.json", "val", "sealed")]


def test_miner_survives_dead_validators_and_bad_files(net, miner):
    (miner.folder / "bad.json").write_text("{")
    news = miner.step([("dead", "http://127.0.0.1:9"), ("val", net.url)])
    assert [n[2].split(":")[0] for n in news] == ["skipped", "cannot be reached", "sealed"]


def test_unearned_pay_and_missing_hotkeys_are_burned():
    allocate = pytest.importorskip("placebo.network.chain").allocate
    uids = {"owner": 0, "alice": 1, "bob": 2}
    assert allocate({}, uids, "owner") == {0: 1.0}
    given = allocate({"alice": 0.25, "gone": 0.5}, uids, "owner")
    assert given == {1: 0.25, 0: 0.75}
    assert allocate({"owner": 0.4, "bob": 0.6}, uids, "owner") == {2: 0.6, 0: 0.4}


def test_real_signatures():
    chain = pytest.importorskip("placebo.network.chain")
    from bittensor.wallets import Keypair
    a, b = (Keypair.create_from_uri(u) for u in ("//A", "//B"))
    me = b.ss58_address
    who = chain.verifier(me)
    h = chain.sign(a, "POST", "/seal", b"1", me)
    assert who(h, "POST", "/seal", b"1") == a.ss58_address
    fresh = lambda: chain.sign(a, "POST", "/seal", b"1", me)
    for bad in [(h, "POST", "/seal", b"1"), (fresh(), "POST", "/seal", b"2"), (fresh(), "POST", "/reveal", b"1"), ({}, "POST", "/seal", b"1"),
                (chain.sign(a, "POST", "/seal", b"1", a.ss58_address), "POST", "/seal", b"1")]:
        with pytest.raises(PermissionError):
            who(*bad)
