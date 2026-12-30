# Mechanism

Status: design. Numbers marked *(provisional)* will be set by simulation before Gate 2.

## One round

1. **Open.** The validator sees a new issue on an allowed repository and freezes a snapshot `S0` of
   the default branch.
2. **Ask.** It sends every miner the issue text and the snapshot reference.
3. **Seal.** Within the window, a miner sends a commitment:
   `sha256(task_id | hotkey | bundle_hash | salt)`. The bundle is one pytest file.
4. **Reveal.** After the window closes, miners send the bundle and salt. A mismatch scores zero.
5. **Wait.** The task stays open until a fix is merged, or expires after 14 days *(provisional)*.
   Expired tasks score nobody up or down.
6. **Judge.** When a fix merges, the validator builds the controls and runs every test.
7. **Publish.** It publishes the tests, controls, results and scores, then sets weights.

## Which bugs count

At intake, a task needs:
- an issue on the repository allowlist, not labelled as security
- no linked fix or pull request yet

At settlement, it also needs:
- a merged pull request that closes the issue
- a different author for the issue and the fix
- a fix that changes product code and adds or changes a test, because that test checks our controls
- the maintainers' new test failing before the fix and passing after it, in our sandbox

Tasks that miss any of these are dropped for everyone, and the reason is published.

## The window

The window closes at the earliest of:
- 60 minutes after the issue opened *(provisional)*
- the first public sign of a fix: a linked pull request, or a commit that mentions the issue

If the fix appears first, the task is dropped. In our small sample, 16 of 23 issues had more than an
hour before the first pull request.

## Versions of the code

| Name | How it is made | Test must |
|---|---|---|
| `S0` | Snapshot at intake | fail |
| `before` | Parent of the merged fix | fail |
| `placebo` | `before`, plus edits to the same files that keep behaviour: renamed locals, unused helpers, comments, reordered definitions | fail |
| `wrong_1..k` | The real fix with part of it reverted or altered | fail (graded) |
| `after` | The merged fix | pass |

**Checking the controls (D4).** We run the maintainers' own new test on each control. If it passes
on a placebo or a wrong fix, that control is thrown away. A task needs at least one valid placebo
and one valid wrong fix.

**What counts as a fail.** The test runs and raises an error or a failed assertion. A test that
cannot be collected, times out or gets skipped is invalid, not a fail. Each run is repeated three
times *(provisional)*, and mixed results count as invalid.

## Score for one task

```
gate  = fails on S0 AND before AND every placebo, AND passes on after     (0 or 1)
sharp = wrong fixes rejected / valid wrong fixes                          (0 to 1)
score = gate * sharp^2            (0 if sharp < 0.5)                      (provisional)
```

A test that merely says "the output is not today's output" passes on any wrong fix that changes that
output, so its `sharp` falls.

## From scores to weights

- Each miner keeps a moving average over settled tasks it was asked, tied to its hotkey. No answer
  scores zero for that task.
- Each task has a fixed reward pot, so sending more tests cannot create more reward.
- Near-identical tests share one slot in the pot. The grouping rule is open question Q4.
- Weights use the chain's commit-reveal so other validators cannot copy fresh ones.

## Useful before the proof arrives

A buyer wants the test now, and the proof comes later. The planned answer:
- the test goes out as soon as it is revealed, with checks we can already do: it fails on `S0`,
  gives the same result every time, and touches the code named in the report
- it carries the miner's record: how many of its past tests held up when the fix landed

Such a test is labelled **unproven** until the fix merges.

## Known limits

- Bugs that are never fixed never settle.
- Maintainers can choose behaviour the miner did not expect, and an honest test then loses.
- A merged fix can itself be wrong. We measure agreement with maintainers, not absolute truth.
- No failing test does not mean the report is false.
