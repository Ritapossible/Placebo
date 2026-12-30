"""Rewards. Pure functions: the same claims always give the same weights. The rule is explained in docs/SIMULATION.md."""
from collections import defaultdict

DAY = 86400
HALF_LIFE, WINDOW = 30 * DAY, 60 * DAY
NEUTRAL = {"known", "unjudged", "void"}  # may not be the miner's fault, and never pay
K, POWER, FULL_PAY = 50, 2, 0.043  # chosen in docs/SIMULATION.md


def fade(age):
    return 0.5 ** (max(age, 0) / HALF_LIFE)


def tally(claims, now):
    """Turn claims into pots [(hotkey, value)] and records {hotkey: [finds, misses]}.

    A claim is {hotkey, sealed, status, tool, fix, closed}; `fix` and `closed` only matter for settled claims.
    """
    pots, record, finds, first = [], defaultdict(lambda: [0.0, 0.0]), {}, {}
    for c in claims:
        who, status = c["hotkey"], c["status"]
        if status == "settled":
            fix = (c["tool"], c["fix"])
            finds[who, fix] = min(c["sealed"], finds.get((who, fix), c["sealed"]))
            start, _ = first.get(fix, (None, None))
            if start is None or c["sealed"] < start:
                first[fix] = (c["sealed"], {who: c["closed"]})
            elif c["sealed"] == start:
                first[fix][1].setdefault(who, c["closed"])
        elif status not in NEUTRAL:
            waiting = status in ("sealed", "open")
            part = min(max(now - c["sealed"], 0) / WINDOW, 1) if waiting else 1
            record[who][1] += part * fade(now - c["sealed"])
    for (who, _), sealed in finds.items():
        record[who][0] += fade(now - sealed)
    for _, winners in first.values():
        pots += [(who, fade(now - closed) / len(winners)) for who, closed in winners.items()]
    return pots, dict(record)


def points(pots, record, k=K, power=POWER):
    earned = defaultdict(float)
    for who, value in pots:
        finds, misses = record[who]
        earned[who] += value * (finds / (finds + misses + k)) ** power
    return dict(earned)


def weights(earned, full_pay=FULL_PAY):
    """Shares of the reward, and the share to burn. Together they make 1."""
    total = max(full_pay, sum(earned.values()))
    shares = {who: p / total for who, p in sorted(earned.items()) if p > 0}
    return shares, max(0.0, 1 - sum(shares.values()))
