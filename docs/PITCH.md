# Pitch

**Draft, 2027-01-01.** Words marked *(planned)* are not built. Prices and targets are guesses until users confirm them. Numbers
point to rows in [EVIDENCE.md](EVIDENCE.md).

## In one sentence

Placebo pays whoever finds what a just-merged code change got wrong, and the maintainers' own later fix decides who was right.

## The problem

AI writes code faster than people can check it. In a 2026 survey, 70% of engineers said they approve AI-written code they do not fully
understand (E25). So companies buy AI reviewers: one vendor alone reports more than $100 million a year in recurring revenue (E26).

How good are those reviewers? That is hard to know, because the usual tests have three weaknesses:

- **Remembered.** OpenAI stopped using one well-known coding test after every leading model it tried could repeat some of the original fixes from memory (E27).
- **Incomplete.** One vendor re-checked a shared set of 50 pull requests and found many real problems missing from its answer key (E28).
- **Written by an interested party.** Several published comparisons are run by companies that sell a reviewer.

## What we do differently

| | Usual test | Placebo |
|---|---|---|
| When is the answer given? | After the answer exists | Sealed within 6 hours of the merge, before the fix exists |
| Who decides? | A human list or an AI judge | The project's maintainers, when they fix it |
| What is an answer? | A comment that has to be interpreted | An exact input and output that anyone can run |
| How are lucky guesses handled? | Differs | Placebo commits, and wrong claims cut pay |

**What already exists.** Martian's Code Review Bench is independent and follows real pull requests. By its own description, it measures
whether developers *act on* a reviewer's comment (E29). We measure something else: mistakes that got *past* review and were
later fixed. The two fit side by side. Theirs covers far more code than ours. Other Bittensor subnets also score work against code with hidden bugs.

## Who pays

**First customer: companies that build AI code reviewers and coding agents.** They need proof that does not come from themselves, and
fresh examples of what their agent missed.

| Offer *(planned)* | Who | Price to test |
|---|---|---|
| Public scoreboard and every settled mistake | Everyone | Free |
| **Track record:** we run your agent on every new change, under seal, and report what it found, missed and got wrong | Agent and reviewer makers | $2,000 a month per agent |
| **Your project:** add a tool you depend on and get claims at reveal, marked unproven, with each miner's record | Teams that rely on open-source tools | $500 a month per project |

The free scoreboard brings people in. The track record is what we sell first. **Nobody has agreed to pay yet.** We will talk to at least three
possible customers before the final version of this page and report what they said, including a no.

## Why Bittensor

- **Hard to find, cheap to check.** One strong AI agent found 6 of 20 mistakes, even when told each change had one (E9). Checking took 6 and
  9 seconds for two claims we timed (E30).
- **Different finders are better than one.** Any model, tool or person can compete. We do not have to guess which approach wins.
- **Nobody has to trust us.** Any validator can run the same claims against the same public code and get the same verdict.
- **It pays finders before there are customers.** A normal company would have to fund that itself.

## Does it scale?

**Supply is the limit, not computing.** With four tools we estimate about 3 settled mistakes a week, or roughly 150 a year (E31). That is small next to all
software, but useful next to the 50 pull requests in the shared set above. It grows with the number of tools, in this order *(planned)*:

1. More Python tools that turn text into text. The last two took one day to add. Some do not fit: one was refused because its answers can change from day to day.
2. The same kind of tool in JavaScript, Go and Rust: formatters, linters, parsers, compilers.
3. Libraries that take data in and give data out.

Apps with screens, databases or network calls do not fit this design, and we do not promise them.

## Does the money work?

- **Costs are low.** A validator needs a small server with 4 GB of memory and no graphics card.
- **Good work is paid, guesses are not.** In simulation, guessers with 64 hotkeys earned 0.1% of an honest miner. If they replace every hotkey daily it was
  8.9%, and much more under worse assumptions, so our subnet makes new hotkeys expensive (E17, E19).
- **Burning unearned pay does not cost us our share.** In the chain's code, burned miner pay does not lower what the subnet receives (E32).
- **We cannot live on network rewards.** The chain's default settings sharply cut rewards for subnets priced below about the 32nd (E32). A new
  subnet should expect little there, so customers have to come first.
- **Proposed, not decided:** customer income pays for servers first, and part of the rest buys the subnet's token.

## How we launch

| When | What | Worked if |
|---|---|---|
| Now to Jan 19 | Testnet subnet. Talk to three possible customers | Subnet live, three honest answers |
| First 30 days after | Invite miners with the replay kit: 43 old claims to test an agent on before joining. Publish results weekly | 5 miners that are not ours |
| Days 30 to 90 | Public scoreboard. Three reviewer makers try it free | 20 settled mistakes, 1 customer pays |
| After that | Second language, then mainnet | 3 paying customers before we spend on growth |

**How people will find us:** each settled mistake is a short true story: this change looked fine, this sealed claim said otherwise, and here is the
maintainers' fix. We publish those after the fix has landed. We do not open issues or advertise on the projects we follow.

**When we stop or change course:** if 90 days bring fewer than 10 settled mistakes, or no reviewer maker wants even a free trial.

## What is real today

- The checker, watcher, scorer, validator and miner client work on a local Bittensor chain. Six cheating miners earned nothing there (E18).
- Six tools are covered.
- 35 claims on fresh changes are sealed in public. **None has settled yet**, and many may be wrong (E16, E21, E23, E33).
- We dropped our first design after our own test showed it was too easy (E7).

## What could sink it

| Risk | Our answer |
|---|---|
| Too few mistakes settle | Add tools. We set a number at which we stop |
| Proof takes weeks | Customers see claims at reveal, marked unproven, with the miner's record |
| The best miner takes nearly everything | Open question, to settle before testnet has many miners |
| A bigger benchmark copies us | Possible, because the code is open. A dated record of sealed claims cannot be made afterwards |
| Nobody pays | We ask before we build more |
