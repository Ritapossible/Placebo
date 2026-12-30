"""How far can the assumptions move before the chosen rule fails? Added after the main result; it has no pass marks."""
from concurrent.futures import ProcessPoolExecutor
from statistics import median

import simulate as sim


def one(job):
    seed, change = job
    for name, value in change.items(): setattr(sim, name, value)
    r = sim.trial((seed, 50, 2))
    return r["S2"], r["S3"], r["S6"]


if __name__ == "__main__":
    print("change                          S2      S3      S6")
    for label, change in [("as assumed", {}), ("guesses right 0.2%", {"GUESS": .002}), ("guesses right 1%", {"GUESS": .01}), ("guesses right 2%", {"GUESS": .02}),
                          ("honest finds 15%", {"FIND": .15}), ("honest claims on 15% of changes", {"CLAIMED": .15}), ("3% of changes get a fix", {"FIXED": .03})]:
        with ProcessPoolExecutor() as pool:  # new processes, so one change never leaks into the next
            r = list(pool.map(one, [(s, change) for s in range(40)], chunksize=5))
        print(f"{label:<31} " + " ".join(f"{median(x[i] for x in r):<7.1%}" for i in range(3)))
