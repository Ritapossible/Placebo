# Placebo

**Find what a just-merged code change got wrong, before the maintainers do.**

Placebo is a design for a Bittensor subnet. When an open-source project merges a change, miners look for an input the
new code gets wrong. They seal the input and the exact output it should give. If the maintainers later fix that mistake,
their fix proves the miner right.

> **Status (2026-12-30): the checker, merge watcher, claim store, scorer, validator and miner client work on a local chain. There is no testnet
> subnet yet.** The schedule is in [PLAN.md](PLAN.md).

Built for the 2026 Bittensor Global Hackathon, Track 1: Build a Subnet.

## One real example

On 2026-11-12 the formatter Black merged a crash fix (`45f05c9`). This input was then wrong:

```python
try:
    a  # fmt: skip
except E: a; b  # fmt: skip
```

Black added more blank lines each time it ran. Our solver, a coding agent, found this from the change with no bug
report. It was told the change had a mistake somewhere, but not what. Its answer was committed before anyone opened the later
fix, which the maintainers had merged 19 days after the change (`2503de1`).

## How a claim is judged

A claim is data, never code: a tool, its settings, an input and the exact expected output.

| Version of the tool | The claim must be |
|---|---|
| The merged change | wrong |
| Later commits that did not fix it: the **placebos** | still wrong |
| The maintainers' later fix, to the same files | right |
| The last version in a 60-day window | still right |

The fix must also be newer than the claim. If its pull request was already open when the claim was sealed, it does not count.

A miner cannot submit "anything but today's output", because there is nowhere to write it.

## Try it

Needs Linux, git, [uv](https://docs.astral.sh/uv/) and bubblewrap (`sudo apt install bubblewrap`). Work as an ordinary user, not root. If bubblewrap
is refused on Ubuntu 24.04, install the profile in `deploy/bwrap.apparmor`, as `deploy/setup.sh` does.

```sh
uv venv && uv pip install -e '.[dev]'
.venv/bin/pytest                                         # rules and cheats, on a small fake tool
.venv/bin/placebo setup black                            # clone Black and install its dependencies
.venv/bin/placebo check examples/gate1b/m12_1.json       # judge the example above
```

To see a whole round, `.venv/bin/python examples/rewind.py` replays that story: Black is rewound to the merge, honest and
cheating claims are sealed, and time moves on until the real fix lands.

To follow the real projects, `placebo watch` opens a task for every new merge. `placebo status` lists them, `placebo seal`
and `placebo reveal` handle claims, and `placebo audit` checks that the stored history was not changed. These are for local
trials: miners' signatures are not checked yet.

`placebo setup` with no name prepares all six tools. Then `placebo check examples/gate1b` replays all 43 claims, and
`placebo check examples/new_tools` replays 6 known fixes in the two newest tools.
History moves on, so claims that are open today may settle later.

## What we know so far

- The first design, writing tests from bug reports, was too easy. One coding agent solved 19 of 19 usable bugs, so we
  dropped it. [Gate 1](docs/GATE1.md)
- With this harder task the same agent found the mistake in 6 of 20 merged changes. [Gate 1b](docs/GATE1B.md)
- That agent was told each change had a mistake. In real use most do not, so finds will be rarer.
- From 2026-12-30 to 2027-01-01 we sealed our first 25 real claims, on freshly merged changes. The hashes are in [`live/`](live/README.md). None has
  settled yet, and many may turn out wrong.
- On a local Bittensor chain, the honest miner is paid and the cheating miners get nothing. That test replays history.

Every number has a source in [docs/EVIDENCE.md](docs/EVIDENCE.md).

## Documents

| File | What it holds |
|---|---|
| [PLAN.md](PLAN.md) | Schedule, gates, cut list |
| [PROJECT_MEMORY.md](PROJECT_MEMORY.md) | Current status, decisions, open questions. Read first when resuming |
| [docs/MECHANISM.md](docs/MECHANISM.md) | Task rules, settlement, rewards |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Components, what is built, code layout |
| [docs/SERVER.md](docs/SERVER.md) | Set up a server, then a validator, step by step |
| [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md) | Each attack, its defence, and what stays unsolved |
| [docs/SIMULATION.md](docs/SIMULATION.md) | Does the reward rule pay finders and starve cheats? |
| [docs/GATE1.md](docs/GATE1.md), [docs/GATE1B.md](docs/GATE1B.md) | The two go/no-go tests, with rules fixed before they ran |
| [docs/EVIDENCE.md](docs/EVIDENCE.md) | Every number we quote and where it came from |
| [docs/PITCH.md](docs/PITCH.md) | Who would pay, how it grows, how we launch (draft) |
| [docs/SUBMISSION.md](docs/SUBMISSION.md) | Hackathon requirements and checklist |

## Licence

[MIT](LICENSE).

## Disclosure

All work here was made during the hackathon. The first trial was run on 2026-12-29, before this repository existed, as
throwaway scripts. AI coding tools (Claude Code) are used to design and write this project.
