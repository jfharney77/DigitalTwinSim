"""Which snapshot to restore, as a probability (DCI-153).

The baseline trace names snapshot 3 by fiat (``CLEAN_SNAPSHOTS`` in the
anatomy). This module shows how a content scanner's per-file judgements can
become a verdict about a snapshot, and what "the last clean copy" can mean
when the scanner is right 99.99 % of the time and the attacker encrypts
slowly on purpose. Pure arithmetic: no IO, no clock, nothing random (the
seeded comparison carries its own generator).

**What this is a model of.** Neither Dell nor Index Engines publishes how
CyberSense turns its 200-plus content statistics into a verdict about a
copy: whether every file is read or a sample, or whether the decision is per
file or per snapshot. Index Engines calls 99.99 % an "accuracy SLA" without
defining it. So the count model below is an illustration of the base-rate
problem any per-file accuracy claim runs into, not a description of the
product. Every parameter is an estimate:

* ``N_FILES`` = 10^6 files per snapshot;
* ``ALPHA`` = 10^-4, reading 99.99 % as per-file specificity;
* ``BETA`` = 0.99, per-file detection of a ruined file;
* the slow ramp: 20, 200, 2,000 and 20,000 ruined files in snapshots 4 to 7;
* the prior on the onset (0.02 for each of snapshots 1 to 3, 0.2325 for each
  of 4 to 7, 0.01 for no attack).

**Model.** Snapshot k's flag count is Poisson with mean
lambda(f_k) = N (alpha (1 - f_k) + beta f_k), f_k the ruined fraction. The
onset tau is a change point: f_k = 0 before it and f_k > 0 from it on. The
fractions are unknown, with a log-uniform prior on [10^-6, 1] evaluated on a
601-point grid in log f. Two versions: ``independent`` draws each f_k on its
own; ``monotone`` requires f_tau <= ... <= f_K (files stay ruined), computed
by a forward recursion with a running sum over the grid. The posterior on
the onset is

    P(tau = j | x) ~ pi_j * prod_{k<j} Pois(x_k; lambda_0) * L_j(x_j..x_K)

and P(snapshot r is dirty | x) = sum_{j <= r} P(tau = j | x).

**Decision.** Restoring snapshot r costs w * age_r of lost work plus
R * P(r dirty), R the cost of restoring the attack, both in hours of work.
The rule is only sensible when R exceeds the spread of ages (otherwise it
would rather restore a copy it believes dirty), so ``restore_advice``
refuses R below that floor.
"""

from __future__ import annotations

from math import ceil, exp, lgamma, log, log2, sqrt, cos, pi

N_FILES = 1_000_000
ALPHA = 1e-4
BETA = 0.99
ESTIMATE = "estimate"

#: Ruined files in snapshots 4 to 7 on the slow ramp (the slow-start scenario).
SLOW_RAMP_FILES = (20, 200, 2_000, 20_000)
#: Hours of work lost by restoring each snapshot at t+134 (the twin's clock:
#: one snapshot every 30 hours, snapshot 3 at t+0).
AGES_AT_RESTORE_H = (194, 164, 134, 104, 74, 44, 14)
K = len(AGES_AT_RESTORE_H)
#: The first snapshot that can hold the attack in the twin's story.
FIRST_DIRTY = 4

EARLY_PRIOR = 0.02
NONE_PRIOR = 0.01

#: The family false-alarm rate the count threshold is set for.
FAMILY_FALSE_ALARM = 1e-3

GRID_POINTS = 601
LOG10_F_MIN = -6.0


def prior(early: float = EARLY_PRIOR, none: float = NONE_PRIOR, k: int = K, first_dirty: int = FIRST_DIRTY) -> list[float]:
    """P(onset = 1..K, none). Snapshots before ``first_dirty`` get ``early``
    each; the rest share what is left after ``none``."""
    n_early = first_dirty - 1
    late = (1 - none - early * n_early) / (k - n_early)
    if late < 0:
        raise ValueError("early-onset prior too large")
    return [early] * n_early + [late] * (k - n_early) + [none]


# --- counts ------------------------------------------------------------------


def flag_mean(f: float, n: int = N_FILES, alpha: float = ALPHA, beta: float = BETA) -> float:
    """Expected flagged files in a snapshot whose ruined fraction is f."""
    return n * (alpha * (1 - f) + beta * f)


CLEAN_MEAN = flag_mean(0.0)


def log_pois(x: int, lam: float) -> float:
    return x * log(lam) - lam - lgamma(x + 1)


def pois_tail(c: int, lam: float) -> float:
    """P(X >= c) for X ~ Poisson(lam), summed exactly from the mode outward."""
    if c <= 0:
        return 1.0
    total = 0.0
    x = c
    term = exp(log_pois(x, lam))
    while True:
        total += term
        x += 1
        term *= lam / x
        if term < 1e-18 * max(total, 1e-300) and x > lam:
            break
    return total


def count_threshold(family: float = FAMILY_FALSE_ALARM, k: int = K, lam0: float = CLEAN_MEAN) -> int:
    """Smallest flag count c with P(X >= c | clean) under the per-copy share
    of the family false-alarm rate (Sidak over k copies)."""
    per_copy = 1 - (1 - family) ** (1 / k)
    c = int(lam0)
    while pois_tail(c, lam0) > per_copy:
        c += 1
    return c


def power(files: int, threshold: int | None = None) -> float:
    """P(a snapshot with this many ruined files reaches the threshold)."""
    c = count_threshold() if threshold is None else threshold
    return pois_tail(c, flag_mean(files / N_FILES))


def min_fraction_for_power(target: float = 0.9) -> float:
    """The smallest ruined fraction the count test sees with this power."""
    c = count_threshold()
    lo, hi = 1e-7, 1e-2
    for _ in range(100):
        mid = sqrt(lo * hi)
        if pois_tail(c, flag_mean(mid)) >= target:
            hi = mid
        else:
            lo = mid
    return hi


# --- the fraction grid and the marginal likelihood ------------------------------


def _grid() -> tuple[list[float], list[float]]:
    """Fractions on a log grid and log-uniform prior weights (trapezoid)."""
    n = GRID_POINTS
    step = -LOG10_F_MIN / (n - 1)
    f = [10 ** (LOG10_F_MIN + i * step) for i in range(n)]
    w = [1.0] * n
    w[0] = w[-1] = 0.5
    total = sum(w)
    return f, [x / total for x in w]


_F, _W = _grid()
_LOG_W = [log(x) for x in _W]
_LAMBDAS = [flag_mean(f) for f in _F]


def _logsumexp(values: list[float]) -> float:
    m = max(values)
    return m + log(sum(exp(v - m) for v in values))


_MARGINAL_CACHE: dict[int, float] = {}


def log_marginal_dirty(x: int) -> float:
    """log of m(x) = integral of Pois(x; lambda(f)) p(f) df, f log-uniform."""
    hit = _MARGINAL_CACHE.get(x)
    if hit is None:
        hit = _logsumexp([lw + log_pois(x, lam) for lw, lam in zip(_LOG_W, _LAMBDAS)])
        if len(_MARGINAL_CACHE) < 100_000:
            _MARGINAL_CACHE[x] = hit
    return hit


def log10_bayes_factor(x: int) -> float:
    """log10 of dirty : clean, for one snapshot's flag count (large counts
    overflow the factor itself)."""
    return (log_marginal_dirty(x) - log_pois(x, CLEAN_MEAN)) / log(10)


def bayes_factor(x: int) -> float:
    """Dirty : clean, for one snapshot's flag count."""
    return 10 ** log10_bayes_factor(x)


def _log_monotone(xs: list[int]) -> float:
    """log of the integral over ordered fractions f_1 <= ... <= f_n of
    prod p(f_k) Pois(x_k; lambda(f_k)), times n! (the ordered region holds
    1/n! of the iid prior). A forward recursion with a running sum."""
    n = len(xs)
    if n == 0:
        return 0.0
    # Work in a scaled linear domain per step to avoid underflow.
    logs = [lw + log_pois(xs[0], lam) for lw, lam in zip(_LOG_W, _LAMBDAS)]
    shift = max(logs)
    acc = [exp(v - shift) for v in logs]
    total_shift = shift
    for x in xs[1:]:
        running = 0.0
        nxt = []
        terms = [lw + log_pois(x, lam) for lw, lam in zip(_LOG_W, _LAMBDAS)]
        s = max(terms)
        for a, t in zip(acc, terms):
            running += a
            nxt.append(running * exp(t - s))
        m = max(nxt)
        acc = [v / m for v in nxt]
        total_shift += s + log(m)
    return total_shift + log(sum(acc)) + lgamma(n + 1)


# --- the posterior ---------------------------------------------------------------


def onset_posterior(counts: list[int], pri: list[float] | None = None, version: str = "independent") -> list[float]:
    """P(onset = 1..K, none | counts)."""
    k = len(counts)
    pri = prior(k=k) if pri is None else pri
    clean = [log_pois(x, CLEAN_MEAN) for x in counts]
    logs = []
    for j in range(1, k + 1):
        if pri[j - 1] == 0:
            logs.append(float("-inf"))
            continue
        before = sum(clean[: j - 1])
        if version == "independent":
            after = sum(log_marginal_dirty(x) for x in counts[j - 1:])
        elif version == "monotone":
            after = _log_monotone(counts[j - 1:])
        else:
            raise ValueError(version)
        logs.append(log(pri[j - 1]) + before + after)
    logs.append(log(pri[k]) + sum(clean) if pri[k] > 0 else float("-inf"))
    finite = [v for v in logs if v != float("-inf")]
    z = _logsumexp(finite)
    return [exp(v - z) if v != float("-inf") else 0.0 for v in logs]


def p_dirty(posterior: list[float]) -> list[float]:
    """P(snapshot r is dirty) for r = 1..K: the onset is at or before r."""
    out, running = [], 0.0
    for p in posterior[:-1]:
        running += p
        out.append(min(1.0, running))
    return out


# --- the decision -------------------------------------------------------------


def r_floor(ages: tuple[int, ...] = AGES_AT_RESTORE_H, w: float = 1.0) -> float:
    """Below this the rule would rather restore a copy it believes dirty."""
    return (max(ages) - min(ages)) * w


def restore_costs(pd: list[float], r_cost: float, ages: tuple[int, ...] = AGES_AT_RESTORE_H, w: float = 1.0) -> list[float]:
    return [w * a + r_cost * p for a, p in zip(ages, pd)]


def naive_choice(counts: list[int], threshold: int | None = None) -> int:
    """The newest snapshot whose count is under the threshold (1-based); 0
    if none is."""
    c = count_threshold() if threshold is None else threshold
    under = [i + 1 for i, x in enumerate(counts) if x < c]
    return under[-1] if under else 0


def restore_advice(
    pd: list[float],
    r_cost: float,
    counts: list[int] | None = None,
    ages: tuple[int, ...] = AGES_AT_RESTORE_H,
    w: float = 1.0,
) -> dict:
    """The cheapest snapshot to restore at this R, its expected cost, the
    naive choice, and the R at which the next newer copy would win."""
    if r_cost < r_floor(ages, w):
        raise ValueError(
            f"R = {r_cost} h is below the floor of {r_floor(ages, w)} h: the rule "
            "would prefer a copy it believes dirty"
        )
    costs = restore_costs(pd, r_cost, ages, w)
    best = min(range(len(costs)), key=lambda i: (costs[i], -i))
    newer = best + 1
    break_even = None
    if newer < len(pd) and pd[newer] > pd[best]:
        break_even = (ages[best] - ages[newer]) * w / (pd[newer] - pd[best])
    return {
        "snapshot": best + 1,
        "expected_cost_hours": costs[best],
        "naive_snapshot": naive_choice(counts) if counts is not None else None,
        "break_even_r": break_even,
    }


def bisect_order(k: int = K) -> dict:
    """Scanning by bisection: the first copy scanned and the most full scans
    needed when every count is decisive, against scanning every copy."""
    return {"first": (k + 1) // 2, "max_scans": ceil(log2(k + 1)), "scan_all": k}


def bisect_scans(onset: int | None, k: int = K) -> list[int]:
    """The copies a decisive bisection scans for a given onset (None: no
    attack). Searches for the first dirty copy among 1..k."""
    lo, hi = 1, k + 1  # first dirty is in [lo, hi]; k + 1 means none
    scans = []
    while lo < hi:
        mid = (lo + hi) // 2
        scans.append(mid)
        dirty = onset is not None and mid >= onset
        if dirty:
            hi = mid
        else:
            lo = mid + 1
    return scans


# --- worked cases --------------------------------------------------------------


def ramp_counts(first_night: int = SLOW_RAMP_FILES[0], onset: int = FIRST_DIRTY, k: int = K) -> list[int]:
    """Expected counts (rounded) for an attack ruining ``first_night`` files
    in the onset copy and ten times more in each later one."""
    out = []
    for i in range(1, k + 1):
        if i < onset:
            out.append(round(CLEAN_MEAN))
        else:
            files = min(N_FILES, first_night * 10 ** (i - onset))
            out.append(round(flag_mean(files / N_FILES)))
    return out


SLOW_START_COUNTS = ramp_counts()


class _SplitMix64:
    MASK = (1 << 64) - 1

    def __init__(self, seed: int) -> None:
        self.state = seed & self.MASK

    def uniform(self) -> float:
        self.state = (self.state + 0x9E3779B97F4A7C15) & self.MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & self.MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & self.MASK
        z ^= z >> 31
        return ((z >> 11) + 0.5) * (1.0 / (1 << 53))

    def normal(self) -> float:
        return sqrt(-2 * log(self.uniform())) * cos(2 * pi * self.uniform())


def compare_rules(n: int = 4_000, seed: int = 7, r_cost: float = 1_000.0, first_night: int = SLOW_RAMP_FILES[0]) -> dict:
    """Seeded incidents: onset uniform over snapshots 4 to 7, ``first_night``
    files ruined and ten times more each copy after, counts drawn by a
    normal approximation to the Poisson. Both rules see the same counts."""
    rng = _SplitMix64(seed)
    naive_dirty = post_dirty = 0
    naive_age = post_age = 0.0
    naive_none = 0
    for _ in range(n):
        onset = FIRST_DIRTY + int(rng.uniform() * (K - FIRST_DIRTY + 1))
        means = []
        for i in range(1, K + 1):
            files = 0 if i < onset else min(N_FILES, first_night * 10 ** (i - onset))
            means.append(flag_mean(files / N_FILES))
        counts = [max(0, round(m + sqrt(m) * rng.normal())) for m in means]
        nv = naive_choice(counts)
        if nv == 0:
            naive_none += 1
            nv = 1
        naive_dirty += nv >= onset
        naive_age += AGES_AT_RESTORE_H[nv - 1]
        adv = restore_advice(p_dirty(onset_posterior(counts)), r_cost)
        post_dirty += adv["snapshot"] >= onset
        post_age += AGES_AT_RESTORE_H[adv["snapshot"] - 1]
    return {
        "incidents": n,
        "seed": seed,
        "r_cost": r_cost,
        "naive_dirty_share": naive_dirty / n,
        "naive_mean_age_h": naive_age / n,
        "posterior_dirty_share": post_dirty / n,
        "posterior_mean_age_h": post_age / n,
    }
