#!/usr/bin/env python3
"""Recompute every number in DellCloudIQ/spec_capacity.md (DCI-183).

    python3 tools/cloudiq_capacity_tables.py              # every table
    python3 tools/cloudiq_capacity_tables.py --montecarlo # the 200,000-path check too

Independent of the twin: nothing is imported from ``DellCloudIQ``. Where the
app integrates over the unknown slope with 20-point Gauss-Hermite quadrature,
this script uses a plain trapezoid over plus and minus six standard errors, so
agreement is a check on both. The policy simulations share one thing with the
app on purpose, the random stream (splitmix64 seeded 181, Box-Muller, one
normal per simulated day), so that they walk the same paths. Standard library
only.
"""

from __future__ import annotations

import argparse
import math
import random
from statistics import median

CAPACITY = 500.0
START = 300.0
MU = 0.5
SIGMA = 1.5
LEAD = 45
SEED = 181
PATHS = 600


def phi(z: float) -> float:
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


def log_phi(z: float) -> float:
    if z > -20.0:
        return math.log(phi(z))
    z2 = z * z
    return -0.5 * z2 - math.log(-z * math.sqrt(2 * math.pi)) + math.log1p(-1 / z2 + 3 / z2**2)


def first_passage(d: float, mu: float, sigma: float, t: float) -> float:
    """P(T <= t) for drifted Brownian motion reaching level d, any sign of mu."""
    if d <= 0:
        return 1.0
    if t <= 0:
        return 0.0
    s = sigma * math.sqrt(t)
    tail = math.exp(2 * mu * d / sigma**2 + log_phi((-d - mu * t) / s))
    return min(1.0, phi((mu * t - d) / s) + tail)


def normal_stream(seed: int):
    """splitmix64 uniforms through Box-Muller, written out again here."""
    mask, state = (1 << 64) - 1, seed

    def uniform() -> float:
        nonlocal state
        state = (state + 0x9E3779B97F4A7C15) & mask
        z = state
        for shift, mult in ((30, 0xBF58476D1CE4E5B9), (27, 0x94D049BB133111EB)):
            z = ((z ^ (z >> shift)) * mult) & mask
        return (((z ^ (z >> 31)) >> 11) + 1) / 2.0**53

    def draw(mu: float, sigma: float) -> float:
        radius = math.sqrt(-2.0 * math.log(uniform()))
        return mu + sigma * radius * math.cos(math.tau * uniform())

    return draw


def trapezoid_nodes(points: int, span: float = 6.0) -> list[tuple[float, float]]:
    """(z, weight) pairs for an expectation over a standard normal."""
    step = 2 * span / (points - 1)
    raw = [(-span + i * step, math.exp(-0.5 * (-span + i * step) ** 2)) for i in range(points)]
    total = sum(w for _, w in raw)
    return [(z, w / total) for z, w in raw]


FINE = trapezoid_nodes(801, 8.0)
COARSE = trapezoid_nodes(41)


def predictive(d, mu_hat, sigma, se, t, nodes=FINE) -> float:
    return sum(w * first_passage(d, mu_hat + se * z, sigma, t) for z, w in nodes)


def one_day_table() -> list[tuple]:
    rows = []
    for d in (20.0, 35.0, 50.0, 75.0):
        rows.append(
            (d, d / MU, first_passage(d, MU, SIGMA, LEAD))
            + tuple(predictive(d, MU, SIGMA, SIGMA / math.sqrt(n), LEAD) for n in (365, 90, 30))
        )
    return rows


# --- policy simulations --------------------------------------------------------

def make_paths(window: int, paths: int, step_day: int | None, mu_after: float, seed: int = SEED):
    """Each path is (increments, fill_day). ``increments[:window]`` is history
    ending on day 0 at START; the rest are days 1, 2, ... until the array fills."""
    draw = normal_stream(seed)
    out = []
    for _ in range(paths):
        inc = [draw(MU, SIGMA) for _ in range(window)]
        used, day = START, 0
        while used < CAPACITY:
            day += 1
            mu = mu_after if step_day is not None and day > step_day else MU
            delta = draw(mu, SIGMA)
            inc.append(delta)
            used += delta
        out.append((inc, day))
    return out


def stats_of(values: list[float]) -> tuple[float, float]:
    n = len(values)
    mean = sum(values) / n
    return mean, math.sqrt(sum((v - mean) ** 2 for v in values) / (n - 1))


def daily_estimates(inc, window: int, last_day: int, cusum: bool, k=1 / 3, h=5.0, restart=19):
    """For day 0, 1, ...: (mu_hat, sigma_hat, n). With ``cusum`` the window
    restarts from the last ``restart`` increments when the statistic passes h.
    The baseline is the current stretch's first ``window`` increments."""
    start, s = 0, 0.0
    for day in range(last_day + 1):
        end = window + day  # increments[:end] are known on this day
        if cusum and day > 0:
            base = inc[start : min(end - 1, start + window)]
            mu0, sd0 = stats_of(base)
            s = max(0.0, s + (inc[end - 1] - mu0) / sd0 - k)
            if s > h:
                start, s = end - restart, 0.0
        lo = max(start, end - window)
        mu_hat, sigma_hat = stats_of(inc[lo:end])
        yield mu_hat, sigma_hat, end - lo


def order_day(path, window: int, rule: str, level: float, lead: int, cusum: bool):
    """First day this rule orders, or None if the array fills first."""
    inc, fill = path
    used = START
    for day, (mu_hat, sigma_hat, n) in enumerate(daily_estimates(inc, window, fill - 1, cusum)):
        if day > 0:
            used += inc[window + day - 1]
        d = CAPACITY - used
        if rule == "naive":
            if mu_hat > 0 and d / mu_hat <= level * lead:
                return day
            continue
        se = sigma_hat / math.sqrt(n)
        # Far from full the probability is far below the smallest alpha.
        if d > max(mu_hat + 4 * se, 0.0) * lead + 4 * sigma_hat * math.sqrt(lead):
            continue
        if predictive(d, mu_hat, sigma_hat, se, lead, COARSE) >= level:
            return day
    return None


def policy_row(paths, window, rule, level, lead=LEAD, cusum=False) -> tuple[float, float, float]:
    """(share that run out, median spare days, median order day)."""
    outs, spare, orders = 0, [], []
    for path in paths:
        day = order_day(path, window, rule, level, lead, cusum)
        fill = path[1]
        if day is None:
            outs += 1
            spare.append(-lead)
            continue
        orders.append(day)
        spare.append(fill - (day + lead))
        outs += fill < day + lead
    return outs / len(paths), median(spare), median(orders) if orders else float("nan")


POLICY_ROWS = [
    ("predictive 0.01", "predictive", 0.01, 90),
    ("predictive 0.05", "predictive", 0.05, 90),
    ("predictive 0.10", "predictive", 0.10, 90),
    ("predictive 0.25", "predictive", 0.25, 90),
    ("predictive 0.50", "predictive", 0.50, 90),
    ("days to full <= L", "naive", 1, 90),
    ("days to full <= 2L", "naive", 2, 90),
    ("predictive 0.05", "predictive", 0.05, 30),
    ("days to full <= L", "naive", 1, 30),
]


def policy_table(paths: int = PATHS) -> list[tuple]:
    made = {w: make_paths(w, paths, None, MU) for w in (90, 30)}
    return [(name, w) + policy_row(made[w], w, rule, level) for name, rule, level, w in POLICY_ROWS]


def step_table(paths: int = 400, cusum_alpha: float = 0.05) -> list[tuple]:
    made = make_paths(90, paths, 200, 1.5)
    return [
        ("days to full <= L, rolling 90",) + policy_row(made, 90, "naive", 1),
        ("predictive 0.05, rolling 90",) + policy_row(made, 90, "predictive", cusum_alpha),
        ("predictive 0.05 + CUSUM restart",) + policy_row(made, 90, "predictive", cusum_alpha, cusum=True),
    ]


def cusum_delay(k=1 / 3, h=5.0, delta=1.0, paths=40_000) -> tuple[float, float, float]:
    """Mean days to alarm after a step, known baseline, statistic starting at 0;
    then the two approximations."""
    rng = random.Random(SEED)
    shift = delta / SIGMA
    total = 0
    for _ in range(paths):
        s, t = 0.0, 0
        while s <= h:
            t += 1
            s = max(0.0, s + rng.gauss(shift, 1.0) - k)
        total += t
    drift, b = shift - k, h + 1.166
    siegmund = (math.exp(-2 * drift * b) + 2 * drift * b - 1) / (2 * drift**2)
    return total / paths, siegmund, b / drift


def cusum_false_alarm(k=1 / 3, h=5.0) -> float:
    """Siegmund's mean days between false alarms with a known baseline."""
    b = h + 1.166
    return (math.exp(2 * k * b) - 2 * k * b - 1) / (2 * k * k)


def false_alarm_share(paths: int = PATHS) -> float:
    """Share of steady arrays with at least one (false) alarm before filling."""
    made = make_paths(90, paths, None, MU)
    hits = 0
    for inc, fill in made:
        previous = 90
        for _, _, n in daily_estimates(inc, 90, fill - 1, True):
            if n < previous:
                hits += 1
                break
            previous = n
    return hits / len(made)


def montecarlo(paths: int = 200_000, t: float = LEAD, d: float = 35.0, steps: int = 15):
    """Simulated P(T <= t) against the formula. A plain Euler walk misses the
    crossings between grid points; the Brownian bridge between two points below
    d crosses with probability exp(-2(d-a)(d-b)/(sigma^2 dt)), which makes the
    estimate exact for constant drift."""
    out = []
    for mu in (-0.2, 0.0, 0.5):
        rng = random.Random(SEED)
        dt = t / steps
        sd = SIGMA * math.sqrt(dt)
        hit = plain = 0.0
        for _ in range(paths):
            x, survive, crossed = 0.0, 1.0, False
            for _ in range(steps):
                y = x + mu * dt + sd * rng.gauss(0.0, 1.0)
                if y >= d:
                    survive, crossed = 0.0, True
                    break
                survive *= 1.0 - math.exp(-2 * (d - x) * (d - y) / (SIGMA**2 * dt))
                x = y
            hit += 1.0 - survive
            plain += crossed
        out.append((mu, first_passage(d, mu, SIGMA, t), hit / paths, plain / paths))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--montecarlo", action="store_true", help="run the 200,000-path check (slow)")
    args = ap.parse_args()

    print("One day, mu 0.5, sigma 1.5, L 45")
    print("  d    d/mu  mu known  n=365   n=90    n=30")
    for d, naive, known, n365, n90, n30 in one_day_table():
        print(f"  {d:<4.0f} {naive:<5.0f} {known:.4f}    {n365:.4f}  {n90:.4f}  {n30:.4f}")
    print(f"\nPolicies, {PATHS} paths, seed {SEED}")
    for name, w, out, spare, day in policy_table():
        print(f"  {name:<34} window {w}: run out {out:.3f}  spare {spare:g}  order day {day:g}")
    print("\nGrowth 0.5 -> 1.5 TB/day on day 200, 400 paths")
    for name, out, spare, day in step_table():
        print(f"  {name:<34} run out {out:.3f}  spare {spare:g}  order day {day:g}")
    print(f"\nSteady arrays with at least one false alarm before filling: {false_alarm_share():.3f}")
    sim, full, simple = cusum_delay()
    print(f"\nCUSUM delay: simulated {sim:.1f} d, Siegmund {full:.1f} d, first-order term {simple:.1f} d")
    print(f"CUSUM false alarms: one in about {cusum_false_alarm():.0f} days with a known baseline")
    if args.montecarlo:
        print("\nP(T <= 45), d = 35: formula, bridge-corrected simulation, plain Euler")
        for mu, exact, bridged, plain in montecarlo():
            print(f"  mu {mu:+.1f}: {exact:.4f}  {bridged:.4f}  {plain:.4f}")


if __name__ == "__main__":
    main()
