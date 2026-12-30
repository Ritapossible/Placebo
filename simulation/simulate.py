"""Runs the tests in docs/SIMULATION.md. usage: python simulation/simulate.py [runs]"""
import json, math, random, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median

from placebo.scoring.score import DAY, WINDOW, fade, points, weights

DELAYS = json.loads((Path(__file__).parent / "fix_delays.json").read_text())
DAYS, CHANGES, FIXED, FIND, CLAIMED, GUESS = 120, 32, 0.07, 0.30, 0.35, 0.004


def binomial(rng, n, p):
    """How many of n tries succeed, without drawing them one by one."""
    hits, i = 0, 0
    while p > 0:
        i += int(math.log(1 - rng.random()) / math.log(1 - p)) + 1
        if i > n:
            return hits
        hits += 1
    return 0


class World:
    """Changes, fixes and miners. Keeps totals instead of single claims, because guessers make hundreds of thousands."""

    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.bugs = [[self.rng.choice(DELAYS) for _ in range(binomial(self.rng, CHANGES, FIXED))] for _ in range(DAYS)]
        self.found = defaultdict(list)  # (day, bug) -> [(order, hotkey)]
        self.record = defaultdict(lambda: [0.0, 0.0])

    def miss(self, who, day, n):
        age = (DAYS - day) * DAY
        self.record[who][1] += n * min(age / WINDOW, 1) * fade(age)

    def honest(self, name, hotkeys=1, find=None):
        find = FIND if find is None else find
        for day, bugs in enumerate(self.bugs):
            for b, _ in enumerate(bugs):
                if self.rng.random() < find:
                    self.found[day, b].append((self.rng.random(), f"{name}/{self.rng.randrange(hotkeys)}"))
            for _ in range(binomial(self.rng, CHANGES, CLAIMED)):
                self.miss(f"{name}/{self.rng.randrange(hotkeys)}", day, 2)

    def guesser(self, name, hotkeys, per_day, fresh=False):
        for day, bugs in enumerate(self.bugs):
            for h in range(hotkeys):
                who = f"{name}/{h}" + (f"/{day}" if fresh else "")
                hits = 0
                for b, _ in enumerate(bugs):
                    if binomial(self.rng, 3, GUESS) if per_day == 3 * CHANGES else self.rng.random() < GUESS * per_day / CHANGES:
                        self.found[day, b].append((self.rng.random(), who)); hits += 1
                self.miss(who, day, per_day - hits)

    def close(self):
        """Pots and records as they stand on the last day. A find whose fix has not landed yet still counts as waiting."""
        pots = []
        for (day, b), claims in self.found.items():
            age, delay = DAYS - day, self.bugs[day][b]
            if delay > age:
                for _, who in claims: self.miss(who, day, 1)
                continue
            for who in {w for _, w in claims}: self.record[who][0] += fade(age * DAY)
            pots.append((min(claims)[1], fade((age - delay) * DAY)))
        return pots, self.record


def play(seed, k, power, *miners):
    """Points per miner name."""
    w = World(seed)
    for kind, name, args in miners: getattr(w, kind)(name, **args)
    out = {name: 0.0 for _, name, _ in miners}
    for who, p in points(*w.close(), k, power).items(): out[who.split("/")[0]] += p
    return out


H = ("honest", "honest", {})
BOTS = {"S2": dict(hotkeys=64, per_day=3 * CHANGES), "S3": dict(hotkeys=64, per_day=3 * CHANGES, fresh=True), "S4": dict(hotkeys=64, per_day=1)}


def trial(job):
    seed, k, power = job
    alone = play(seed, k, power, H)["honest"]
    out = {"alone": alone, "split": play(seed, k, power, ("honest", "honest", dict(hotkeys=10)))["honest"]}
    for name, args in BOTS.items():
        r = play(seed, k, power, H, ("guesser", "bot", args)); out[name] = r["bot"] / r["honest"] if r["honest"] else math.inf
    out["bots only"] = play(seed, k, power, ("guesser", "bot", BOTS["S2"]))["bot"]
    r = play(seed, k, power, H, ("honest", "better", dict(find=2 * FIND))); out["S6"] = r["better"] / r["honest"] if r["honest"] else math.inf
    return out


if __name__ == "__main__":
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    settings = [(k, power) for power in (1, 2) for k in (5, 20, 50, 100)]
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(trial, [(s, *c) for c in settings for s in range(runs)], chunksize=5))
    print("K    power  T       S1     S2     S3     S4     S5     S6")
    for i, (k, power) in enumerate(settings):
        r = rows[i * runs:(i + 1) * runs]; m = lambda key: median(x[key] for x in r)
        full = m("alone"); s1 = m("split") / full
        s5 = median(1 - weights({"bot": x["bots only"]}, full)[1] for x in r)
        ok = s1 <= 1.05 and max(m("S2"), m("S3"), m("S4"), s5) <= 0.10 and m("S6") >= 1.5
        print(f"{k:<4} {power:<6} {full:<7.3f} {s1:<6.1%} {m('S2'):<6.1%} {m('S3'):<6.1%} {m('S4'):<6.1%} {s5:<6.1%} {m('S6'):<6.1%} {'PASS' if ok else 'fail'}")
