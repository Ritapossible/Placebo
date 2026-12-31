"""Every call to the Bittensor SDK. Nothing else in Placebo imports it, so the rest runs and is tested without a chain."""
import time

import bittensor as bt
from bittensor import http_auth

PREFIX = "placebo:"  # marks our commitment, which holds the last hash of the validator's log
REFRESH = 60


class Chain:
    def __init__(self, netuid, wallet=None, network="test"):
        self.netuid, self.wallet, self.net = netuid, wallet, bt.Subtensor(network)
        self._graph, self._at = None, 0.0

    @property
    def hotkey(self):
        return self.wallet.hotkey.ss58_address

    def graph(self, fresh=False):
        if fresh or time.monotonic() - self._at > REFRESH:
            self._graph, self._at = self.net.subnets.metagraph(self.netuid), time.monotonic()
            if self._graph is None:
                raise RuntimeError(f"subnet {self.netuid} does not exist")
        return self._graph

    def registered(self, hotkey):
        return hotkey in self.graph().hotkeys

    def seats(self):
        return [(n.uid, n.hotkey, n.block_at_registration) for n in self.graph(fresh=True).neurons]

    def validators(self):
        """[(hotkey, url)] of everyone allowed to set weights who has announced an address."""
        return [(n.hotkey, f"http://{n.axon}") for n in self.graph().validators if n.axon]

    def _do(self, intent):
        result = self.net.execute(intent, self.wallet)
        if not result.success:
            raise RuntimeError(f"{type(intent).__name__}: {result.error or result.message}")
        return result

    def announce(self, ip, port):
        """Put our address on the chain, unless it is already there."""
        me = self.graph(fresh=True).by_hotkey(self.hotkey)
        if me and me.axon == f"{ip}:{port}":
            return
        self._do(bt.ServeAxon(netuid=self.netuid, ip=ip, port=port))

    def publish(self, log_head):
        """Put the last hash of our log on the chain. After that we cannot rewrite what came before it unnoticed."""
        data = (PREFIX + log_head).encode()
        # The SDK's own SetChannelCommitment needs the coldkey, which must never be on this machine. This call needs only the hotkey.
        call = bt.calls.Commitments.set_commitment(netuid=self.netuid, info={"fields": [[{f"Raw{len(data)}": "0x" + data.hex()}]]})
        result = self.net.submit_call(call, self.wallet, signer="hotkey")
        if not result.success:
            raise RuntimeError(f"log hash not published: {result.error or result.message}")

    def published(self, hotkey):
        n = self.graph(fresh=True).by_hotkey(hotkey)
        text = n.commitment.data if n and n.commitment else ""
        return text.removeprefix(PREFIX) if text.startswith(PREFIX) else None

    def pay(self, shares):
        """Set weights. `shares` is what the scorer gives; whatever is left goes to the subnet owner's hotkey, which the chain burns.

        The chain burns the pay of every hotkey held by the owner's coldkey, so our own miners need a different one to earn.
        """
        graph = self.graph(fresh=True)
        given = allocate(shares, {n.hotkey: n.uid for n in graph.neurons}, graph.owner_hotkey)
        self._do(bt.SetWeights(netuid=self.netuid, weights=given))
        return given


def allocate(shares, uids, owner):
    """{uid: weight} that adds up to 1. Hotkeys no longer on the subnet are not paid; their share is burned."""
    given = {uids[who]: share for who, share in shares.items() if who in uids and who != owner and share > 0}
    given[uids[owner]] = max(0.0, 1 - sum(given.values()))
    return given


def sign(wallet, method, path, body, receiver):
    return http_auth.sign(wallet, method=method, path=path, body=body, receiver_ss58=receiver)


def verifier(self_hotkey):
    """A function that returns the hotkey that signed a request, or raises PermissionError."""
    def who(headers, method, path, body):
        try:
            # Only the default key type. The signature covers the whole request and our own hotkey, and works once.
            return http_auth.verify(headers, body, method=method, path=path, self_hotkey_ss58=self_hotkey,
                                    expected_crypto_type=bt.CRYPTO_SR25519).hotkey_ss58
        except http_auth.AuthError as e:
            raise PermissionError(str(e)) from None
    return who
