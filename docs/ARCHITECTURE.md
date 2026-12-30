# Architecture

Status: design. No component below exists yet.

```
 GitHub (read only)
      |  new issue                                   merged fix
      v                                                  |
 +---------+   snapshot   +------------+                 v
 | Watcher | -----------> | Task store | <-------- +----------+
 +---------+              +------------+           | Resolver |
                             |      ^              +----------+
                        ask  |      | seal, reveal      | before / after
                             v      |                   v
                          +------------+         +-----------------+
                          |   Miners   |         | Control builder |
                          +------------+         +-----------------+
                                                        | placebo, wrong fixes
                                                        v
 +--------+   weights   +--------+    results     +-----------+
 | Chain  | <---------- | Scorer | <------------- |  Sandbox  |
 +--------+             +--------+                +-----------+
                             |
                             v
                      Published rounds  ---> anyone can re-run them
```

## Components

| Component | Job | Notes |
|---|---|---|
| **Watcher** | Finds new issues on allowlisted repositories; records the first public sign of a fix | Polls the GitHub API. Its clock decides the window |
| **Task store** | Tasks, commitments, reveals and results | SQLite; each record signed and linked by hash to the one before |
| **Miner API** | Miner receives a task, returns a commitment, later the bundle | Plain HTTP with requests signed by hotkeys (SDK v11 style) |
| **Resolver** | Matches a merged fix to its task and applies the settlement rules | Records why a task was dropped |
| **Control builder** | Makes placebos and wrong fixes, then checks them with the maintainers' own test | Uses a published seed, so others get the same controls |
| **Sandbox** | Runs one test on one version of the code | Docker; does not know which version it is running |
| **Scorer** | Turns pass/fail tables into scores and weights | Pure function: same input, same output |
| **Publisher** | Writes each settled round as files | Enough to re-run without our server |

## Principles

- **The checker comes first.** `check(test, bug) -> pass/fail table` works as a local command with no
  chain. Gate 1, the validator and the judges' demo all call the same function.
- **Scoring is separate from running.** The scorer never touches Docker or the network, so it is easy
  to test and to re-run.
- **Prepared images.** Each repository has a ready image, so judging a test takes seconds.
- **The chain is a thin edge.** All SDK calls live in one module, because version 11 is new and may
  shift.

## Planned layout

```
placebo/
  checker/     controls.py  sandbox.py  verdict.py
  tasks/       watcher.py   resolver.py store.py
  scoring/     score.py     weights.py
  chain/       client.py
  validator.py
  miner.py
gate1/         sampler, frozen bug list, results
miners/        honest example and the cheating ones used in the demo
rounds/        published results
tests/
```

## Public round record

One folder per settled task: the issue link, commit hashes, seed, controls as patches, every
revealed test, the pass/fail table, scores, and the validator's signature. `placebo verify <round>`
re-runs it and compares.

## Deployment

One small server runs the validator, sandbox and store. Our own miners run elsewhere, on a different
coldkey. They are labelled as ours in public. Mainnet is out of scope for the hackathon.
