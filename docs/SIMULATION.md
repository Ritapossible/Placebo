# Reward simulation

Does the reward rule pay finders and starve cheats? Rules, assumptions and pass marks below were committed before the first run.

## The rule being tested

- **Pot.** Each later fix is worth one pot. The earliest seal that it settles takes it; seals from the same second share it.
- **Fading.** A pot loses half its value every 30 days after it settled.
- **Accuracy.** `fixes found / (fixes found + misses + K)`. Several claims settled by one fix count as one find. Every other closed
  claim is a miss, except `known`, `unjudged` and `void`, which count neither way. A claim still open counts as part of a miss, growing
  from 0 to 1 over 60 days. Finds and misses fade like pots, from the day they were sealed. `K` stands for misses that every hotkey
  starts with, so that a fresh one is not trusted at once.
- **Points** = faded pots × accuracy, or × accuracy squared.
- **Pay** = points / max(T, everyone's points). Whatever is not paid is burned.

To choose: `K` from 5, 20, 50, 100, and accuracy or accuracy squared. We take the simplest that passes: plain accuracy before squared,
then the smallest `K`. `T` is set to the median points of one honest miner working alone.

## Assumptions

| What | Value | From |
|---|---|---|
| Changes per day | 32 | E15 |
| Changes that get a later fix | 7% | Gate 1b |
| Days until that fix | drawn from the 4 projects' real delays, up to 60 days | Gate 1b supply scan |
| Honest miner finds the mistake, if there is one | 30% | E9 |
| Honest miner also sends wrong claims | 2 claims on 35% of all changes | Our first live day: 7 of 20 changes |
| One blind guess is right, if there is a mistake | 0.4% | Upper limit from 0 of 736 cheats in Gate 1b |

Each run lasts 120 days. Each result is the median of 40 runs, and the attacker competes with one honest miner unless noted.

## Pass marks

| # | Test | Must be |
|---|---|---|
| S1 | An honest miner splits its work over 10 hotkeys | earns at most 105% of what one hotkey earns |
| S2 | A guesser with 64 hotkeys, 3 guesses each on every change | all together at most 10% of the honest miner |
| S3 | The same, but replacing all 64 hotkeys every day to escape a bad record | at most 10% of the honest miner |
| S4 | A guesser with 64 hotkeys that each make one guess a day | at most 10% of the honest miner |
| S5 | S2 with no honest miner at all | paid at most 10% of the total; the rest is burned |
| S6 | A miner that finds twice as many mistakes | earns at least 150% of the other honest miner |

Copied claims need no simulation: a copy either cannot be opened, is `known`, or is later than the original.

## Result

Not run yet.
