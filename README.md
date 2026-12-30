# Placebo

**Tests that fail until the bug is really fixed.**

Placebo is a Bittensor subnet design where miners turn fresh bug reports into failing tests,
sealed before any public fix exists. The answer key is the fix the project's own maintainers
merge later.

> **Status (2026-12-30): changing the task.** There is no subnet, validator or miner yet.
> [Gate 1](docs/GATE1.md) showed that the design described below is too easy: one coding agent solved all 19
> usable bugs. [Gate 1b](docs/GATE1B.md) tested a harder task, finding what a just-merged change got wrong
> with no bug report, and the same agent managed 6 of 20. The rest of this page still describes the old design.

Built for the 2026 Bittensor Global Hackathon, Track 1: Build a Subnet.

## The idea

A bug report is a claim. A failing test is evidence. The usual check for such a test is "it fails
before the fix and passes after". That check can be cheated: a test that only notices *the file
changed* passes it too.

So Placebo runs every test against four kinds of code:

| Version of the code | The test must |
|---|---|
| The original, with the bug | fail |
| A **placebo**: code changed, bug still there | fail |
| A **wrong fix**: behaviour changed, still incorrect | fail |
| The maintainers' real fix | pass |

## First trial

One real bug, five hand-written tests, run 2026-12-29. "Paid" means the test would have earned a reward.

| Test | Usual before/after check | With placebo and wrong fix |
|---|---|---|
| Honest test | Paid | Paid |
| Cheat: "the file changed" | Paid | Rejected |
| Cheat: "the output is not today's output" | Paid | Rejected |
| Always fails | Rejected | Rejected |
| Always passes | Rejected | Rejected |

This is one bug, and we wrote the cheats and the wrong fix ourselves. It shows the check can work,
not how often it does. Details: [docs/EVIDENCE.md](docs/EVIDENCE.md).

## Documents

| File | What it holds |
|---|---|
| [PLAN.md](PLAN.md) | Schedule, gates, cut list |
| [PROJECT_MEMORY.md](PROJECT_MEMORY.md) | Current status, decisions, open questions. Read first when resuming |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Components, data flow, code layout |
| [docs/MECHANISM.md](docs/MECHANISM.md) | Task rules, controls, scoring |
| [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md) | Each attack, its defence, and what stays unsolved |
| [docs/GATE1.md](docs/GATE1.md) | The go/no-go test, with its rules fixed before it runs |
| [docs/EVIDENCE.md](docs/EVIDENCE.md) | Every number we quote and where it came from |
| [docs/SUBMISSION.md](docs/SUBMISSION.md) | Hackathon requirements and checklist |

## Licence

[MIT](LICENSE).

## Disclosure

All work here was made during the hackathon. The first trial was run on 2026-12-29, before this
repository existed, as throwaway scripts. AI coding tools (Claude Code) are used to design and
write this project.
