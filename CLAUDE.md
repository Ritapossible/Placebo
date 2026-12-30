# Working in this repo

Read [PROJECT_MEMORY.md](PROJECT_MEMORY.md) first, then the current phase in [PLAN.md](PLAN.md).

## Rules

1. **Say only what the code does.** Every number in a public document has a row in
   `docs/EVIDENCE.md`. Planned behaviour is labelled as planned.
2. **Do not claim "first", "only" or "fully on-chain".** Judging runs off-chain; only weights are on
   chain. Other subnets also score work against hidden buggy code.
3. **Rules before results.** Fix sampling rules and pass marks in writing and commit them before
   running an experiment. Never change them after seeing data; add a dated amendment.
4. **Miner input is hostile.** Never run a claim outside the sandbox. A new setting goes on the allowlist in
   `placebo/checker/claim.py` only after checking that it cannot load or run code.
5. **Every defence has a test.** Each attack marked "defended" in `docs/THREAT_MODEL.md` names one.
6. **Never contact upstream projects.** We only read public issues and commits. No comments, issues
   or pull requests on projects we sample. Skip anything labelled as a security issue.
7. **Testnet only.** No mainnet transactions. Never commit wallets, keys, mnemonics or `.env` files.
8. **Update `PROJECT_MEMORY.md`** at the end of a work session: status, new decisions, next step.

## Commands

`pytest` runs the tests in a few seconds. `placebo setup` then `placebo check examples/gate1b` replays real history.
Run both after changing anything in `placebo/checker/`. After changing `placebo/tasks/`, also run `python examples/rewind.py`:
three honest claims settle, one cheat closes as `no_mistake` and one expires. On 2026-12-30 the replay gave 15 settled, 27 open and 1 unlinked.

## Bittensor version

Target `bittensor` 11 (11.3.18 on PyPI on 2026-12-30). Version 11 removed `Axon`, `Dendrite` and
`Synapse`, so most tutorials and model answers are out of date. Check the installed package or the
official docs before using any SDK call.

## Commits

Small commits with plain messages, authored by the repository owner, no trailers. AI assistance is
disclosed in the README.
