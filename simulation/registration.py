"""Do the chain's registration costs stop throwaway hotkeys? Written after the main result, so there are no pass marks.

Prices follow the chain's rule (checked on a local v607 chain): each registration multiplies the price by 1.26, the
price halves every `burn_half_life` blocks, and it stays between 0.0005 and 100 TAO. A day has 7200 blocks.
"""
from concurrent.futures import ProcessPoolExecutor
from statistics import median

import simulate as sim


def cost(per_day, half_life, days):
    price, spent = 0.0005, 0.0
    for _ in range(per_day * days):
        spent += price
        price = max(0.0005, min(100, price * 1.26) * 0.5 ** (7200 / per_day / half_life))
    return spent


def one(job):
    seed, change, hotkeys = job
    for name, value in change.items(): setattr(sim, name, value)
    sim.BOTS["S3"]["hotkeys"] = hotkeys
    return sim.trial((seed, 50, 2))["S3"]


if __name__ == "__main__":
    print("TAO to register this many new hotkeys, evenly over the day")
    print("half-life in blocks      3 a day, 60 days   64 a day, 1 day   64 a day, 60 days")
    for half_life in (360, 7200):
        name = f"{half_life} ({'default' if half_life == 360 else 'our choice'})"
        print(f"{name:<24} {cost(3, half_life, 60):<18,.2f} {cost(64, half_life, 1):<17,.2f} {cost(64, half_life, 60):,.0f}")
    print("\nWhat guessers who replace every hotkey daily earn, compared to one honest miner")
    print("change                          64 a day   3 a day")
    for label, change in [("as assumed", {}), ("guesses right 1%", {"GUESS": .01}), ("guesses right 2%", {"GUESS": .02}),
                          ("honest finds 15%", {"FIND": .15}), ("3% of changes get a fix", {"FIXED": .03})]:
        r = []
        for hotkeys in (64, 3):
            with ProcessPoolExecutor() as pool:  # new processes, so one change never leaks into the next
                r.append(median(pool.map(one, [(s, change, hotkeys) for s in range(40)], chunksize=5)))
        print(f"{label:<31} {r[0]:<10.1%} {r[1]:.1%}")
