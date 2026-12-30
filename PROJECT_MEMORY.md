# Project memory

Current state and decisions. Update at the end of every work session.
This repository is public: no secrets, personal details or private messages here.

## Now

- **Phase:** the checker is built and tested (`placebo/checker/`). No watcher, scorer, miner, validator or subnet yet.
- **Next step:** the watcher and store. Seal real claims on fresh merges as soon as possible, because proof takes weeks.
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
| D9 | 2026-12-30 | Do not build Placebo as designed | Gate 1: one model call solved 19 of 19 usable bugs, and the wrong-fix check paid 6 cheats and refused 4 honest tests |
| D10 | 2026-12-30 | Keep Placebo, change the task: a miner submits an input and exact expected output that a just-merged change gets wrong | Owner's choice to keep it; same agent fell from 19 of 19 to 6 of 20 |
| D11 | 2026-12-30 | Submissions are data, not code; text-in, text-out tools only. Replaces D3 | "Not today's output" cannot be written as data |
| D12 | 2026-12-30 | Any later fix to a shared file can settle a claim, within 60 days. Refines D2 | Gate 1b: waiting for one chosen fix missed two right answers |
| D13 | 2026-12-30 | Placebos are real later commits, not ones we make. Replaces D4 | Made-up controls paid cheats and refused honest work in Gate 1 |
| D14 | 2026-12-30 | One pot per fix, earliest seal takes it (provisional) | Sharing the pot would reward running many hotkeys |
| D15 | 2026-12-30 | Settings are an allowlist; SQLFluff's Jinja templates are off | Some tool settings load and run code |
| D16 | 2026-12-30 | A tool version that fails a trivial input makes a claim unjudged | Our setup problems must not pay or punish anyone |

Changing a decision: add a new row that names the one it replaces. Do not edit old rows.

## Open questions

| # | Question | Settled by |
|---|---|---|
| Q1 | Can a strong model already solve most of these in one try? | Answered: yes, 19 of 19 usable bugs |
| Q2 | How many real bugs can be built and run automatically? | Answered: 19 of 20 |
| Q3 | How often does an honest test lose because maintainers chose different behaviour? | Not seen in 19 bugs; 4 honest tests lost to our own wrong fixes instead |
| Q4 | How do we split a reward when many miners find the same mistake? | Provisional answer in D14; simulate before Gate 2 |
| Q5 | How do checkpoints affect prize eligibility? | Organisers |
| Q7 | Would anyone pay for this? | Talk to at least three possible users before the pitch |
| Q8 | How often does a solver find a mistake when it is not told there is one? | Live claims from Jan 1 |
| Q9 | Which kinds of change are most likely to be wrong, so we ask about those first? | Look at the 105 pairs behind Gate 1b |
| Q10 | Does "unearned share is burned" work in SDK 11? | Local chain, before Gate 2 |

## Facts worth not re-learning

- HackQuest shows schedule times in UTC. The 15:59 deadline there equals 23:59 UTC+8.
- Checkpoints are sent through Typeform links in the hackathon schedule, not through the project page.
- `bittensor` 11 dropped `Axon`, `Dendrite` and `Synapse`.
- The name "placebo" is taken on PyPI by an unrelated package. Publish under another name if needed.

## Log

- **2026-12-30:** Repository started with design documents.
- **2026-12-30:** Gate 1 stopped the first design. Gate 1b passed a harder task. Checker built, design documents rewritten.
