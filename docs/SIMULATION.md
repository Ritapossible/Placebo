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

**Passed on 2026-12-30 with accuracy squared, `K = 50` and `T = 0.043`.** Plain accuracy failed S3 at every `K`. Run it again with
`python simulation/simulate.py`.

```
K    power  T       S1     S2     S3     S4     S5     S6
5    1      1.172   107.7% 3.2%   113.6% 0.3%   2.5%   452.3% fail
20   1      1.138   86.9%  3.3%   65.1%  0.2%   2.6%   452.9% fail
50   1      1.074   64.2%  3.4%   38.2%  0.1%   2.7%   455.2% fail
100  1      0.982   46.7%  3.7%   24.0%  0.1%   2.9%   458.5% fail
5    2      0.052   127.1% 0.1%   101.7% 0.1%   0.0%   907.0% fail
20   2      0.049   82.9%  0.1%   28.7%  0.0%   0.0%   910.4% fail
50   2      0.043   44.9%  0.1%   8.9%   0.0%   0.1%   916.5% PASS
100  2      0.036   23.8%  0.1%   3.4%   0.0%   0.1%   925.5% PASS
```

S3 is the weak spot. It passes with 8.9% against a limit of 10%.

## How fragile is it?

Added after seeing the result, so there are no pass marks. Each row changes one assumption and keeps the chosen rule
(`simulation/sensitivity.py`).

```
change                          S2      S3      S6
as assumed                      0.1%    8.9%    916.5% 
guesses right 0.2%              0.0%    4.2%    916.5% 
guesses right 1%                0.7%    24.7%   916.5% 
guesses right 2%                4.6%    56.8%   916.5% 
honest finds 15%                0.5%    73.1%   872.0% 
honest claims on 15% of changes 0.0%    2.5%    842.8% 
3% of changes get a fix         0.2%    45.8%   1006.8%
```

- **Guessing from hotkeys with a record does not pay** in any row (S2).
- **Throwaway hotkeys can pay** (S3) if honest miners are weaker than we assume, mistakes are rarer, or guesses are luckier. The
  formula alone does not stop this. See the next section.
- **The better miner takes nearly everything** (S6): finding twice as much earns about nine times as much. That may discourage newcomers.
- **A newcomer earns almost nothing at first.** One find and no misses gives about 1% of full pay.

## Making throwaway hotkeys expensive

Also added afterwards, without pass marks (`simulation/registration.py`). On the chain, each registration multiplies the price by
1.26, and the price halves every `burn_half_life` blocks. The subnet owner sets that number. We checked both on a local chain.

```
TAO to register this many new hotkeys, evenly over the day
half-life in blocks      3 a day, 60 days   64 a day, 1 day   64 a day, 60 days
360 (default)            0.09               0.05              248,158
7200 (our choice)        0.09               1,253.37          374,786

What guessers who replace every hotkey daily earn, compared to one honest miner
change                          64 a day   3 a day
as assumed                      8.9%       0.4%
guesses right 1%                24.7%      0.8%
guesses right 2%                56.8%      2.5%
honest finds 15%                73.1%      2.8%
3% of changes get a fix         45.8%      1.1%
```

At the default setting, 64 new hotkeys cost almost nothing on the first day. With a half-life of one day (7200 blocks), about three registrations a day
stay cheap, and an attacker who keeps to three earned at most 2.8% in the cases we tried. **Our subnet will use 7200.** The
price of this is that honest newcomers share those three cheap places a day. Real TAO prices and pay are not in the model.

The simulation shows how the rule behaves under these assumptions. It is not evidence about real miners.
