# Plan

Deadline: **2027-01-19 23:59 UTC+8** (15:59 UTC). Our target is **2027-01-17**, leaving two spare days.
All dates below are UTC+8.

## Schedule

| Dates | Phase | Done when |
|---|---|---|
| Dec 30–31 | **Gate 1**: 20 real bugs | Result written in `docs/GATE1.md`: go or stop |
| Jan 1–2 | Sandbox and checker | One command judges a test against all versions of one bug |
| Jan 3–4 | Control builder | Placebos and wrong fixes are generated and self-checked |
| Jan 5–6 | Validator and miner on a local chain | Honest miner earns, three cheating miners get zero weight |
| Jan 7–8 | Testnet | Subnet ID live, first weights set |
| Jan 9–12 | Live bugs | First live task settled by a real merged fix; one outside miner invited |
| Jan 13–14 | Attack it ourselves | Every row in the threat model has a test or an honest "not solved" |
| by Jan 15 | Checkpoint 3 post on X | Link sent through the organisers' form before 23:59 |
| Jan 15–16 | Judge page, video, pitch | A fresh reader can reproduce the main claim in five minutes |
| Jan 17 | Submit | Checklist in `docs/SUBMISSION.md` complete |
| Jan 18–19 | Spare | Fixes only |

After submission, keep the validator and miners running at least until winners are announced
(listed as Jan 23).

## Gates

- **Gate 1, Dec 31.** Pass marks are in `docs/GATE1.md`. If it fails, we stop or change the idea.
  **Result, Dec 30: stop.** Gate 1b, same day: go for a harder task. The dates above need redoing.
- **Gate 2, Jan 6.** If cheating miners still earn on the local chain, fix that before testnet.
- **Gate 3, Jan 12.** If no live task has settled, narrow to the two or three busiest repos and say
  so plainly in the submission.

## Runs in parallel, started early

- [ ] Confirm the checkpoint rules with the organisers
- [ ] Get about 2 testnet TAO (no public faucet, as far as we know)
- [ ] Register the testnet subnet as soon as we have TAO; registration slots are shared network-wide
- [ ] Find a small always-on server for the validator

## Cut list, first to go first

1. Dashboard (keep a static results page)
2. Second validator run by us
3. Miner confidence scores
4. More than one kind of wrong fix per bug
5. More than five repos

**Never cut:** sealed answers, the sandbox, at least one placebo and one wrong fix per bug, cheating
miners in the demo, a live testnet subnet.

## Demo moment

A cheating test passes the usual before/after check. The placebo runs. Its reward drops to zero, and
the subnet's weights show it.
