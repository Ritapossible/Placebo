# Run Placebo on a server

What runs there can start before there is a subnet. Part 1 follows the projects and settles claims. Part 2 turns the same server
into a validator.

**You need:** a server with Ubuntu 24.04, 4 GB of memory, 20 GB of disk and a public IPv4 address, and an SSH login that can use `sudo`.

**Three keys, three places**

| Key | Where it lives | If it is stolen |
|---|---|---|
| Coldkey: holds the TAO, owns the subnet | **Your own computer only. Never copy it to the server** | Everything is lost |
| Its recovery words | On paper | Everything is lost |
| Hotkey: signs weights | Your computer and the server | The thief can set false weights until you swap it. They cannot move your TAO |

## Part 1: follow the projects

On the server:

```sh
sudo apt update && sudo apt install -y git
sudo git clone https://github.com/Ritapossible/Placebo /opt/placebo
sudo sh /opt/placebo/deploy/setup.sh
```

This takes a few minutes and must end with `ready`. The line before it is a real claim, judged in the sandbox.

**Only if you already have a claim store**, put it in place before the first start. Copy it from your computer with
`scp store.sqlite YOU@SERVER:`, then on the server:

```sh
sudo install -o placebo -g placebo -m 600 store.sqlite /var/lib/placebo/store.sqlite && rm store.sqlite
```

From then on, only the server may use that store. Two copies in use would drift apart.

Start it, now and after every reboot:

```sh
sudo systemctl enable --now placebo-watch
```

Check it:

```sh
sudo placebo status      # open tasks, and claims by result
sudo placebo audit       # must say ok
```

New merges appear within five minutes. A quiet day can have none.

## Part 2: become a validator

### On your own computer

`btcli` comes with `pip install bittensor`. The wallet `placebo` must hold about 2 testnet TAO.

```sh
btcli wallet balance placebo -n test
btcli wallet new-hotkey -w placebo -H validator            # write its words on paper too
btcli subnets create -n test -w placebo -H validator       # costs 1 testnet TAO; prints the subnet's number, the netuid
btcli hparams start --netuid NETUID -n test -w placebo
btcli hparams set --netuid NETUID --name burn_half_life --value 7200 -n test -w placebo
```

**Check that every command says `test`.** Without `-n test`, btcli uses the main network and real money.

The last command makes it expensive to register many hotkeys at once (`docs/SIMULATION.md`). The chain refuses it for about two
minutes in every 72. If it says `AdminActionProhibitedDuringWeightsWindow`, wait three minutes and repeat it.

Copy the hotkey, and nothing else, to the server:

```sh
scp ~/.bittensor/wallets/placebo/hotkeys/validator YOU@SERVER:
```

### On the server

```sh
sudo install -D -o placebo -g placebo -m 600 validator /var/lib/placebo/.bittensor/wallets/placebo/hotkeys/validator && shred -u validator
sudo nano /etc/placebo.env                                 # fill in NETUID and PUBLIC_IP, the server's address
```

Open the two ports, in this order, so that you do not lock yourself out:

```sh
sudo ufw allow OpenSSH
sudo ufw allow 8091/tcp
sudo ufw enable
```

Many hosting companies have a firewall of their own, on their website. Open TCP port 8091 there too.

Switch from watching to validating. Both use the same store, so they never run together:

```sh
sudo systemctl disable --now placebo-watch
sudo systemctl enable --now placebo-validator
sudo journalctl -u placebo-validator -f                    # Ctrl+C to leave
```

Within a few minutes it says `listens on` and `weights set`. From your own computer, `http://SERVER:8091/tasks` must show a page that
starts with `{"now":`.

## Look after it

| Task | Command |
|---|---|
| Is it running? | `systemctl status placebo-watch placebo-validator` |
| What did it do? | `sudo journalctl -u placebo-validator -n 50` |
| Update Placebo | `sudo git -C /opt/placebo pull && sudo sh /opt/placebo/deploy/setup.sh` |
| Update Ubuntu | `sudo apt update && sudo apt upgrade -y`, then `sudo reboot` when it asks. It starts again by itself |

The store is copied every day to `/var/lib/placebo/backup`, and seven days are kept. Those copies are lost if the server is lost, so once a
week take one home. On the server, then on your computer:

```sh
sudo sh -c 'cp "$(ls -t /var/lib/placebo/backup/*.sqlite | head -1)" backup.sqlite && chown "$SUDO_USER" backup.sqlite'
scp YOU@SERVER:backup.sqlite .
```

It can hold claims that are not public yet. Keep it private.

## When something is wrong

| Message | What to do |
|---|---|
| `bubblewrap does not work on this machine` | Run `setup.sh` again. If it stays, the kernel or the hosting company blocks sandboxes, which is common on servers sold as "container" or "OpenVZ". Use a full virtual machine (KVM) |
| `is not registered on subnet` | `NETUID` in `/etc/placebo.env` is wrong, or the hotkey on the server is not the one that created the subnet |
| `address not announced, will try again` | The chain limits how often an address can be sent. It tries again by itself. If it never works, check `PUBLIC_IP` |
| `weights not set, will try again` | Normal now and then: the chain limits how often weights change |
| `the stored history was changed` | The store was damaged or edited. Do not delete it. Put back the last daily copy that passes `placebo audit` |

## What was tested

On 2026-12-31, on a clean Ubuntu 24.04 with systemd in a container, against a local Bittensor chain: the installer, both services, creating and
starting a subnet with the commands above, a validator with only the hotkey file, a killed process, installing twice, and moving in
an existing store.

Not tested yet: a rented server, testnet, a reboot, the firewall steps, and Ubuntu's AppArmor rule for bubblewrap (its syntax was checked, but the
test machine has no AppArmor).
