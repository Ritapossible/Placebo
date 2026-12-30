# Architecture

**Built:** the checker, the merge watcher, the task store, the scorer and their command line. **Planned:** everything else.

```
 GitHub (read only)
      | merged change                      later commits
      v                                          |
 +---------+   task    +------------+            |
 | Watcher | --------> | Task store |            |
 +---------+           +------------+            |
                         |       ^               |
                    ask  |       | seal, reveal  |
                         v       |               v
                      +------------+     +----------------+     +---------+
                      |   Miners   |     |    Checker     | --> | Sandbox |
                      +------------+     |    (built)     | <-- | (built) |
                                         +----------------+     +---------+
 +--------+   weights   +--------+  verdicts     |
 | Chain  | <---------- | Scorer | <-------------+
 +--------+             +--------+
                             |
                             v
                      Published rounds  ---> anyone can re-run them
```

## Components

| Component | Job | State |
|---|---|---|
| **Claim format** | Refuses anything outside the allowed fields and settings; makes seals | Built: `checker/claim.py` |
| **Workspace** | Clones each tool, installs its dependencies, unpacks one commit at a time without git data | Built: `checker/workspace.py` |
| **Sandbox** | Runs one claim on one version. No network, limits on time and memory | Built: `checker/sandbox.py`. Container still to do |
| **Adapter** | Runs inside the tool's environment and returns its output | Built: `checker/adapter.py` |
| **Verdict** | Finds the fix, checks the placebos, applies the settlement rules | Built: `checker/verdict.py` |
| **Watcher** | Finds newly merged changes, notes what was public after each seal, settles open claims | Built: `tasks/watcher.py`. Uses git only, no API key |
| **Task store** | Tasks, seals, reveals and verdicts in SQLite, built from a log where each entry includes the hash of the one before | Built: `tasks/store.py` |
| **Miner API** | Plain HTTP with requests signed by hotkeys (SDK 11 style) | Planned |
| **Scorer** | Turns verdicts into weights. Same input, same output, no network | Built: `scoring/score.py` |
| **Chain** | All SDK calls in one module, because version 11 is new and may shift | Planned |

## Principles

- **The checker stands alone.** The tests, the replay, the validator and the judges' demo all call the same
  `Checker.judge(claim)`. It needs no chain, no server and no Python packages beyond the standard library.
- **Errors in our setup never decide a claim.** If a tool returns an error, we first check that this version can handle a
  trivial input. If not, the claim is `unjudged`.
- **No language model decides anything.** Anyone can re-run a verdict.

- **The log gives nothing away.** It holds seals, not open claims, so it can be published at any time. `placebo audit` rebuilds
  the tables from the log and compares. An operator could still rewrite the whole log, so its last hash must be published
  regularly. That is planned.

## Finding the fix cheaply

Running a claim on every later commit would be slow. The checker first tries the last version in the window. If that is still wrong, the claim is
open after two versions. Otherwise it searches by halving. Each version runs twice, in fresh processes. Replaying 43 claims took 66 seconds on a
4-core machine, including unpacking the versions.

## Layout

```
placebo/
  cli.py                 placebo setup | check | watch | seal | reveal | status | weights | audit
  checker/               judges one claim
  tasks/                 watcher and store
  scoring/               rewards
  tools/                 pinned dependencies for each tool
live/                    seals of our real claims
simulation/              reward simulation
examples/rewind.py       one real story from merge to settlement
examples/gate1b/         43 claims frozen before their fixes were opened
gate1/  gate1b/          the two go/no-go tests: scripts and raw results
tests/                   rules, cheats and sandbox, on a small fake tool
```

Still to come: `chain/`, `validator.py`, `miner.py`, `miners/` and `rounds/`.

## Deployment

One small server runs the validator, checker and store. The wallet stays off the machine or account that runs the tools. Our own
miners run elsewhere on a different coldkey and are labelled as ours in public. Mainnet is out of scope for the hackathon.
