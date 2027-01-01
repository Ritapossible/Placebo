# Plan

Deadline: **2027-01-19 23:59 UTC+8** (15:59 UTC). Our target is **2027-01-17**, leaving two spare days.
All dates below are UTC+8.

## Schedule

| Dates | Phase | Done when |
|---|---|---|
| Dec 30 | **Gate 1 and 1b** | Done. First design stopped, harder task passed |
| Dec 30–31 | **Checker** | Done Dec 30: one command judges a claim against a tool's real history |
| Jan 1–2 | Watcher and store | Done Dec 30: new merges are found, seals and reveals are stored, fixes that were already public are refused |
| Dec 30 on | Start real claims early | Started Dec 30 with 17 claims. Claims on fresh changes are sealed daily, because proof takes weeks |
| Jan 3–4 | Scorer and simulation | Done Dec 30 (`docs/SIMULATION.md`). Reward numbers chosen; many-hotkey and guessing miners do not come out ahead |
| Jan 5–6 | Validator and miner on a local chain | Done Dec 30: the honest miner earns, six cheating miners get nothing (`examples/local_chain.py`) |
| Jan 7–8 | Testnet, and the container sandbox | Subnet ID live, first weights set. Sandbox done Dec 31: tools cannot read the validator's files |
| Jan 9–12 | More projects, one outside miner | Two more tools done Jan 1: docformatter and Python-Markdown. Still open: one miner that is not ours |
| Jan 13–14 | Attack it ourselves | Every row in the threat model has a test or an honest "not solved" |
| by Jan 15 | Checkpoint 3 post on X | Link sent through the organisers' form before 23:59 |
| Jan 15–16 | Judge page, video, pitch | A fresh reader can reproduce the main claim in five minutes |
| Jan 17 | Submit | Checklist in `docs/SUBMISSION.md` complete |
| Jan 18–19 | Spare | Fixes only |

After submission, keep the validator and miners running at least until winners are announced
(listed as Jan 23).

## Gates

- **Gate 1 and 1b, Dec 30.** Done. See `docs/GATE1.md` and `docs/GATE1B.md`.
- **Gate 2, Jan 6.** Passed Dec 30, except hidden weights, which need testnet. The rule was: if cheating miners still earn on the local chain, fix that before testnet.
- **Gate 3, Jan 12.** If no live claim has settled, the demo leads with replayed history and shows live claims as sealed
  and waiting. The submission says so plainly.

## Runs in parallel, started early

- [ ] Confirm the checkpoint rules with the organisers
- [ ] Get 2 testnet TAO. Read from the testnet on 2026-12-31: a subnet costs 1 TAO, and later miner registrations cost far less. We know of no
  public faucet
- [ ] Register the testnet subnet as soon as we have TAO. 829 of 1024 places were taken on 2026-12-31
- [ ] Find a small always-on server for the validator. Its setup is ready: `docs/SERVER.md`

## Cut list, first to go first

1. Dashboard (keep a static results page)
2. Second validator run by us
3. More than six tools
4. An outside miner

**Never cut:** sealed claims, the sandbox, placebos, cheating miners in the demo, a live testnet subnet.

## Demo moment

A change to a real tool was merged and looked fine. A miner's sealed claim says it is wrong. Later commits go by, the placebos,
and the claim stays wrong. Then the maintainers' own fix lands and the claim turns right. The cheating miners get nothing, and the
subnet's weights show it.
