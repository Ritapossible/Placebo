# Project memory

Current state and decisions. Update at the end of every work session.
This repository is public: no secrets, personal details or private messages here.

## Now

- **Phase:** checker, merge watcher, claim store, scorer, validator and miner client are built and run on a local chain. 35 real claims were sealed from 2026-12-30 to 2027-01-02 (`live/`).
  No testnet subnet yet.
- **Live claims:** 35 sealed. The first 25 are revealed to our store and open; the last 10 must be revealed by 2027-01-03 13:10 UTC. The claims and salts are private; the owner
  holds the backup. Never commit them before they settle or expire.
- **Next step:** testnet subnet. On testnet set `burn_half_life` to 7200 and check hidden weights.
- **SDK notes:** the chain repository is now RaoFoundation/subtensor; use an image that matches the SDK. Owner settings are refused near each
  payout, so retry. Miners must not share the owner's coldkey, or their pay is burned.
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
| D17 | 2026-12-30 | A fix is new if its pull request number is higher than any seen just after the seal. Refines D5 | Needs git only; numbers cannot be backdated, dates can |
| D18 | 2026-12-30 | When we cannot tell whether the fix or the seal came first, the claim does not pay | A small unfairness to miners beats paying for copied fixes |
| D19 | 2026-12-30 | The log stores seals, never open claims | It can be published live without giving answers away |
| D20 | 2026-12-30 | Pay = faded pots × accuracy squared, with a handicap of 50 misses per hotkey. Settles D14 | The simplest setting that passed `docs/SIMULATION.md` |
| D21 | 2026-12-30 | `burn_half_life` = 7200 blocks on our subnet | Makes throwaway hotkeys expensive. Newcomers share about three cheap places a day |
| D22 | 2026-12-30 | A miner's record follows a hotkey swap | A swap costs 0.001 TAO and would wipe a bad record |
| D23 | 2026-12-30 | Miners send to validators; validators announce their address on the chain | Miners need no open port |
| D24 | 2026-12-31 | Bubblewrap instead of a Docker container for each run | Same separation for files, network and processes, needs no root service, and starts fast. Both share the kernel |
| D25 | 2027-01-01 | Added docformatter and Python-Markdown. Left out cfn-lint, isort and SymPy | cfn-lint downloads its AWS rules when it runs, so the same version can answer differently on another day, and without network it silently skips checks. isort had just moved its code to another folder. SymPy inputs are code |

Changing a decision: add a new row that names the one it replaces. Do not edit old rows.

## Open questions

| # | Question | Settled by |
|---|---|---|
| Q1 | Can a strong model already solve most of these in one try? | Answered: yes, 19 of 19 usable bugs |
| Q2 | How many real bugs can be built and run automatically? | Answered: 19 of 20 |
| Q3 | How often does an honest test lose because maintainers chose different behaviour? | Not seen in 19 bugs; 4 honest tests lost to our own wrong fixes instead |
| Q4 | How do we split a reward when many miners find the same mistake? | Answered: D14, simulated in S1 |
| Q5 | How do checkpoints affect prize eligibility? | Organisers |
| Q7 | Would anyone pay for this? | Talk to at least three possible users before the pitch |
| Q8 | How often does a solver find a mistake when it is not told there is one? | Live claims from Jan 1 |
| Q9 | Which kinds of change are most likely to be wrong, so we ask about those first? | Look at the 105 pairs behind Gate 1b |
| Q10 | Does "unearned share is burned" work in SDK 11? | Answered: yes, by weight to the owner's hotkey |
| Q11 | About 30 changes a day are far more than miners can study well. Which should be asked about? | With Q9, before testnet |
| Q12 | Do the chain's registration limits make throwaway hotkeys too slow or expensive? | Answered: not by default, yes with D21 |
| Q13 | Is a reward where the best miner takes nearly everything good for newcomers? | Before testnet |
| Q14 | A full subnet removes miners with no pay after at most 9 days, but proof takes weeks. Is that a problem for newcomers? | Before testnet has many miners |

## Facts worth not re-learning

- HackQuest shows schedule times in UTC. The 15:59 deadline there equals 23:59 UTC+8.
- Checkpoints are sent through Typeform links in the hackathon schedule, not through the project page.
- `bittensor` 11 dropped `Axon`, `Dendrite` and `Synapse`.
- The name "placebo" is taken on PyPI by an unrelated package. Publish under another name if needed.

## Log

- **2026-12-30:** Repository started with design documents.
- **2026-12-30:** Gate 1 stopped the first design. Gate 1b passed a harder task. Checker built, design documents rewritten.
- **2026-12-30:** Merge watcher and claim store built. A real Black story replays from merge to settlement (`examples/rewind.py`).
- **2026-12-30:** First 17 live claims sealed. Scorer built; simulation passed narrowly.
- **2026-12-30:** Validator and miner run on a local chain. Gate 2 passed, except hidden weights.
- **2026-12-31:** Live claims revealed on time. Sandbox rebuilt: a tool sees only itself. Dependencies pinned by hash.
- **2026-12-31:** Server installer and guide written and tried on a clean Ubuntu (`docs/SERVER.md`). Tool versions not used for two days are now deleted.
- **2027-01-01:** Two more tools. 5 more claims sealed.
- **2027-01-01:** Pitch drafted. No possible customer has been asked yet (Q7).
- **2027-01-01:** The last 5 claims revealed on time. All 25 open.
- **2027-01-02:** 10 more claims sealed on 6 changes.
