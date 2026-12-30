"""Play one real story on a real Bittensor chain on this machine: an honest miner and a crowd of cheats send signed requests to a
validator, the maintainers' fix lands, weights go on the chain, and we read back what the chain pays each of them.

    placebo setup black
    docker run -d --name placebo-chain -p 127.0.0.1:9944:9944 ghcr.io/raofoundation/subtensor-localnet:v607
    python examples/local_chain.py          # about two minutes; creates a new subnet each time

Black's history is replayed, so this shows that the machinery works, not that anyone predicted anything. Uses the
well-known development key //Alice, which is worthless outside a local chain.
"""
import json
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import bittensor as bt
from bittensor.wallets import Keypair
from timeline import CLAIMS, TASK, Timeline

from placebo.checker.claim import seal
from placebo.cli import settle_up
from placebo.network.chain import Chain, sign, verifier
from placebo.network.miner import Miner, call
from placebo.network.server import Server
from placebo.scoring.score import tally

SALT, FIRST = b"not a real salt.", CLAIMS[0]
WRONG = {**FIRST, "expected": FIRST["expected"] + "\n"}  # differs from today's output, but is not right
OLD = {**FIRST, "input": "x = 1\n", "expected": "x = 1\n"}  # already works today
ALICE = Keypair.create_from_uri("//Alice")
RUN = f"//{time.time_ns()}"


def wallet(name):
    # The chain burns whatever the subnet owner's own coldkey earns by mining, so each miner has its own coldkey.
    cold = ALICE if name == "owner" else Keypair.create_from_uri(f"//Alice{RUN}//{name}//cold")
    return SimpleNamespace(name=name, coldkey=cold, coldkeypub=cold, hotkey=Keypair.create_from_uri(f"//Alice{RUN}//{name}"))


def must(intent, who, tries=25):
    """Send a transaction. The chain refuses some for a few blocks around each payout, so try again."""
    for left in reversed(range(tries)):
        try:
            result = net.execute(intent, who)
            problem = None if result.success else result.error or result.message
        except bt.BittensorError as e:
            result, problem = None, e
        if not problem:
            return result
        if not left:
            sys.exit(f"{type(intent).__name__}: {problem}")
        time.sleep(1)


def post(path, body, who, to=None, headers=None):
    raw = json.dumps(body).encode()
    return call(url, "POST", path, raw, headers or sign(who, "POST", path, raw, to or owner.hotkey.ss58_address))


def show(who, what, answer):
    code, body = answer
    print(f"  {who:10} {what:48} {code} {body.get('status') or body.get('error')}", flush=True)
    return code


net, owner = bt.Subtensor("local"), wallet("owner")
netuid = must(bt.RegisterSubnet(), owner).data["netuid"]
must(bt.StartCall(netuid=netuid), owner)
# Hidden weights need the Drand service on the internet, so this local run uses open ones.
must(bt.SetHyperparameter(netuid=netuid, name="commit_reveal_weights_enabled", value=0), owner)
miners = {name: wallet(name) for name in ("honest", "slower", "guesser", "sybil1", "sybil2", "copier", "sleeper", "swapper")}
must(bt.Batch(intents=[bt.Transfer(dest_ss58=w.coldkey.ss58_address, amount_tao=20) for w in miners.values()]), owner)
prices = []
for w in miners.values():
    prices.append(net.read("burn", netuid=netuid).tao)
    must(bt.BurnedRegister(netuid=netuid, rate_tolerance=0.5), w)
print(f"subnet {netuid}: {len(miners)} miners registered; the price went from {prices[0]:.2f} to {prices[-1]:.2f} TAO")

chain, bad = Chain(netuid, owner, "local"), []
with tempfile.TemporaryDirectory() as tmp:
    world = Timeline(Path(tmp))
    look, store = lambda: world.watcher.poll("black"), world.store
    look()
    world.move_to(0.003)
    print(f"merged: {len(look())} new tasks, one of them {TASK[:16]}")
    server = Server(("127.0.0.1", 0), world.open_store, verifier(chain.hotkey), chain.registered)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"

    # The honest miner is the real client, working from a folder of claims.
    folder = Path(tmp) / "claims"
    folder.mkdir()
    for i in (1, 2, 3):
        shutil.copy(Path(__file__).parent / "gate1b" / f"m12_{i}.json", folder)
    honest = Miner(folder, miners["honest"].hotkey.ss58_address, lambda *a: sign(miners["honest"], *a))
    here = [(chain.hotkey, url)]
    for name, _, result in honest.step(here):
        print(f"  honest     seals {name:42} {result}")

    print("sealing:")
    claims = {"slower": FIRST, "guesser": WRONG, "sybil1": WRONG, "sybil2": OLD, "sleeper": WRONG, "swapper": OLD}
    world.move_to(0.1)
    seals = {who: seal(c, miners[who].hotkey.ss58_address, SALT) for who, c in claims.items()}
    seals["copier"] = store.one("SELECT seal FROM seals ORDER BY id LIMIT 1")["seal"]
    for who, s in seals.items():
        bad.append(show(who, "copies the honest seal" if who == "copier" else "seals a claim", post("/seal", {"task": TASK, "seal": s}, miners[who])) != 200)
    raw = {"task": TASK, "seal": "0" * 64}
    outsider, h = wallet("outsider"), miners["honest"]
    bad.append(show("outsider", "is not registered", post("/seal", raw, outsider)) != 403)
    forged = {**sign(outsider, "POST", "/seal", json.dumps(raw).encode(), chain.hotkey), "X-Bittensor-Hotkey": h.hotkey.ss58_address}
    bad.append(show("outsider", "signs in the name of the honest miner", post("/seal", raw, None, headers=forged)) != 401)
    bad.append(show("outsider", "passes on a request meant for another validator", post("/seal", raw, h, to=outsider.hotkey.ss58_address)) != 401)
    used = sign(miners["guesser"], "POST", "/seal", json.dumps(raw).encode(), chain.hotkey)
    post("/seal", raw, None, headers=used)
    bad.append(show("outsider", "sends someone's request a second time", post("/seal", raw, None, headers=used)) != 401)
    bad.append(show("copier", "reveals before the window closes", post("/reveal", {"task": TASK, "claim": FIRST, "salt": SALT.hex()}, miners["slower"])) != 409)
    look()
    store.seats(chain.seats())

    world.move_to(0.3)
    print("revealing:")
    bad.append(show("copier", "seals after the window closed", post("/seal", {"task": TASK, "seal": "1" * 64}, miners["copier"])) != 409)
    for name, _, result in honest.step(here):
        print(f"  honest     reveals {name:40} {result}")
    for who in ("slower", "guesser", "sybil1", "sybil2", "swapper"):
        bad.append(show(who, "reveals", post("/reveal", {"task": TASK, "claim": claims[who], "salt": SALT.hex()}, miners[who])) != 200)
    salt = honest.salt(folder / "m12_1.json").hex()
    bad.append(show("copier", "reveals the honest claim with the honest salt", post("/reveal", {"task": TASK, "claim": FIRST, "salt": salt}, miners["copier"])) != 409)
    print("  sleeper    keeps quiet about a bad guess")

    for days in (2, 18, 19.5):
        world.move_to(days)
        store.drop_unrevealed()
        look()
        print(f"day {days}: closed {world.watcher.settle('black') or 'nothing new'}")
    fresh = wallet("fresh")
    must(bt.SwapHotkey(netuid=netuid, new_hotkey_ss58=fresh.hotkey.ss58_address), miners["swapper"])
    print("  swapper    swaps to a fresh hotkey to escape its record")
    names = {w.hotkey.ss58_address: n for n, w in {**miners, "owner": owner, "swapper": fresh}.items()}
    for left in reversed(range(40)):  # the chain limits how often weights can change
        try:
            settle_up(chain, store)
            break
        except (RuntimeError, bt.BittensorError) as e:
            if not left:
                raise
            time.sleep(1)
    before = chain.graph(fresh=True)
    net.wait_for_block(before.block + 2 * before.tempo + 5)
    after = chain.graph(fresh=True)
    print("paid by the chain:")
    earned, record = {}, tally(store.for_scoring(), store.now())[1]
    for n in after.neurons:
        name, statuses = names[n.hotkey], sorted({c["status"] for c in store.for_scoring() if c["hotkey"] == n.hotkey})
        earned[name] = n.incentive
        got = n.total_stake.rao - before.by_hotkey(n.hotkey).total_stake.rao
        print(f"  {name:10} share {n.incentive:7.2%}  {'burned by the chain' if name == 'owner' else f'stake grew by {got / 1e9:.4f}':28} {', '.join(statuses)}")
        bad.append(name not in ("honest", "owner") and (got > 0 or n.incentive > 0))
    followed = record.get(fresh.hotkey.ss58_address, [0, 0])[1] > 0
    print("the swapper's bad record followed it:", followed)
    bad.append(not followed)
    bad.append(earned["honest"] <= 0 or before.by_hotkey(miners["honest"].hotkey.ss58_address).total_stake.rao >= after.by_hotkey(miners["honest"].hotkey.ss58_address).total_stake.rao)
    same = chain.published(chain.hotkey) == store.log_head()
    print("log hash on the chain matches ours:", same, "| audit:", store.audit() or "ok")
    server.shutdown()
print("FAILED" if any(bad) or not same else "PASSED: every cheat earned nothing")
sys.exit(any(bad) or not same)
