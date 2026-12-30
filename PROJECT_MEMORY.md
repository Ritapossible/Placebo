# Project memory

Current state and decisions. Update at the end of every work session.
This repository is public: no secrets, personal details or private messages here.

## Now

- **Phase:** Gate 1, not started.
- **Next step:** build the sampler in `docs/GATE1.md`, freeze the 20-bug list, run it.
- **Blocked on others:** testnet TAO; organisers' answer on checkpoint rules.

## Decisions

| # | Date | Decision | Why |
|---|---|---|---|
| D1 | 2026-12-30 | Track 1, one subnet, Python projects only | Largest prize pool; best tooling for tests |
| D2 | 2026-12-30 | The answer key is the maintainers' later merged fix | Nobody on the subnet writes it |
| D3 | 2026-12-30 | Placebo is a hard pass/fail; wrong fixes are graded | An honest test can miss one side effect of a wrong fix; no honest test passes on unchanged behaviour |
| D4 | 2026-12-30 | A control is used only if the maintainers' own new test also rejects it | Stops us punishing miners for our bad controls |
| D5 | 2026-12-30 | Answers count only if sealed before the first public sign of a fix | A fix, and often its test, is public once its pull request opens |
| D6 | 2026-12-30 | Old bugs are for testing only and never earn on-chain weight | Their fixes can be looked up |
| D7 | 2026-12-30 | No language model in the scoring path | Judges and miners can re-run every score |
| D8 | 2026-12-30 | MIT licence | Chosen by the repository owner; the rules require open source |

Changing a decision: add a new row that names the one it replaces. Do not edit old rows.

## Open questions

| # | Question | Settled by |
|---|---|---|
| Q1 | Can a strong model already solve most of these in one try? | Gate 1 |
| Q2 | How many real bugs can be built and run automatically? | Gate 1 |
| Q3 | How often does an honest test lose because maintainers chose different behaviour? | Gate 1, then live data |
| Q4 | How do we split a reward when many miners send near-identical tests? | Simulation before Gate 2 |
| Q5 | How do checkpoints affect prize eligibility? | Organisers |
| Q7 | Would anyone pay for this? | Talk to at least three possible users before the pitch |

## Facts worth not re-learning

- HackQuest shows schedule times in UTC. The 15:59 deadline there equals 23:59 UTC+8.
- Checkpoints are sent through Typeform links in the hackathon schedule, not through the project page.
- `bittensor` 11 dropped `Axon`, `Dendrite` and `Synapse`.
- The name "placebo" is taken on PyPI by an unrelated package. Publish under another name if needed.

## Log

- **2026-12-30:** Repository started with design documents.
