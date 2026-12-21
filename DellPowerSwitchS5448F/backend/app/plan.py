"""DCI-378: which delay-restore, and which hour, for the leaf upgrade.

The trace (``engine.simulate``) holds leaf B's server ports down for Dell's
default 90 s and has no time of day. Both are decisions. This module prices
them and is pure: same rule as the engine, no IO, no clock, no sampling.

Two costs trade against each other.

* While one leaf carries the rack, demand above its 2.4 Tb/s of spine uplinks
  has to wait. That lasts the fixed part of the outage plus the timer ``d``.
* If the ports open before the rejoined leaf's tables are ready (readiness
  time ``T_s`` > ``d``), the half of the traffic the bonds hash to it is
  dropped for ``T_s - d`` seconds.

    C(d) = E * (T_fixed + d) + kappa * 0.5 * D * E[(T_s - d)+]

with ``D`` the hour's mean demand, ``E`` the extra waiting rate the upgrade
causes and ``kappa`` how many waiting bits one dropped bit is worth. C is
convex in d, and its minimum is where

    P(T_s > d*) = 2 E / (kappa D).

Derivation, proofs and the differences from the catalog spec:
``spec_window.md``. ``tools/vlt_window_tables.py`` recomputes every figure by
integrating survival functions and searching the cost numerically; it shares
no code with this file, and ``tests/test_plan.py`` compares the two.

What is Dell's: the port counts and speeds (through ``engine``) and the 90 s
default. Everything else here is an estimate and is served labelled as one.
The default, and Dell's advice to raise it on a scaled setup, were read on
2026-12-18 at
https://www.dell.com/en-us/infohub/articles/dell-emc-smartfabric-os10-virtual-link-trunking-reference-architecture-guide-1
which gives neither a permitted range nor a synchronisation time.
"""

from __future__ import annotations

import math
from statistics import NormalDist
from typing import Literal

from .engine import (
    DELAY_RESTORE_SECONDS,
    LEAF_A,
    LEAVES,
    simulate,
    uplink_gbps,
)
from .leveling import L
from .models import CamelModel

_N = NormalDist()

# --- what the engine already says --------------------------------------------

#: Spine-facing capacity of one leaf, Tb/s: 6 x 400 GbE.
ONE_LEAF_TBPS = uplink_gbps((LEAF_A,)) / 1000
BOTH_LEAVES_TBPS = uplink_gbps(LEAVES) / 1000
DEFAULT_DELAY_S = float(DELAY_RESTORE_SECONDS)


def fixed_single_leaf_seconds() -> float:
    """Seconds the trace spends at half capacity, less the timer itself.

    Read from the trace, not typed: from the reload to the step where
    capacity is whole again, minus the delay-restore. It is the reload, the
    30 s the pair takes to re-form and the 5 s the bonds take to re-add
    their members (all illustrative in the engine)."""
    trace = simulate()
    start = next(s.elapsed_seconds for s in trace if s.phase == "reload")
    end = next(
        s.elapsed_seconds
        for s in trace
        if s.elapsed_seconds > start and s.capacity_percent == 100
    )
    return float(end - start - DELAY_RESTORE_SECONDS)


FIXED_SINGLE_LEAF_S = fixed_single_leaf_seconds()

# --- the estimates -----------------------------------------------------------

#: Estimate. Mean north-south demand of the rack by hour: a daily cosine,
#: peak 3.2 Tb/s at 15:00, trough 0.8 Tb/s at 03:00. No measured profile.
DEMAND_MID_TBPS = 2.0
DEMAND_SWING_TBPS = 1.2
DEMAND_PEAK_HOUR = 15
#: Estimate. Spread of the one-second rate around the hour's mean.
DEMAND_CV = 0.30
#: Estimate. Seconds from rejoin until leaf B's MAC, ARP and route tables are
#: ready: lognormal. Dell publishes no figure (it says to raise the timer on
#: a scaled setup), so this is the crux and is a query parameter.
READINESS_MEDIAN_S = 40.0
READINESS_LOG_SD = 0.6
#: Estimate. One dropped bit is priced as this many waiting bits: a drop
#: costs a retransmission timeout, queueing costs far less.
KAPPA = 20.0
#: Estimate. The shortest and longest timer the operator would set. Dell's
#: permitted range was not read (its command reference returned 403).
DELAY_MIN_S = 5.0
DELAY_MAX_S = 600.0
#: Estimate. Whole hours leaf B runs on the new version before leaf A goes.
SOAK_HOURS = 1
#: The twin's definition: two starts under this many hours apart are one night.
SAME_NIGHT_HOURS = 12

KAPPA_STRIP = (5.0, 10.0, 20.0, 50.0, 100.0)
MEDIAN_STRIP = (20.0, 40.0, 80.0)
HOURS = tuple(range(24))


def demand_tbps(hour: int) -> float:
    return DEMAND_MID_TBPS + DEMAND_SWING_TBPS * math.cos(
        2 * math.pi * (hour - DEMAND_PEAK_HOUR) / 24
    )


DEMAND_HOURS = tuple(demand_tbps(h) for h in HOURS)

# --- the closed forms --------------------------------------------------------


def excess_rate(mean: float, cap: float, cv: float) -> float:
    """E[(R - cap)+] for a lognormal rate R with this mean and CV.

    s^2 = ln(1 + cv^2), mu = ln(mean) - s^2/2, and
    E = mean * Phi(d1) - cap * Phi(d1 - s), d1 = (mu + s^2 - ln cap) / s.
    """
    if cv <= 0:
        return max(0.0, mean - cap)
    s = math.sqrt(math.log(1 + cv * cv))
    mu = math.log(mean) - s * s / 2
    d1 = (mu + s * s - math.log(cap)) / s
    return max(0.0, mean * _N.cdf(d1) - cap * _N.cdf(d1 - s))


def upgrade_excess(mean: float, cv: float = DEMAND_CV) -> float:
    """The waiting rate the upgrade adds: over one leaf's uplinks, less what
    would have waited anyway with both leaves up."""
    return max(
        0.0,
        excess_rate(mean, ONE_LEAF_TBPS, cv) - excess_rate(mean, BOTH_LEAVES_TBPS, cv),
    )


def not_ready_probability(d: float, median: float, log_sd: float) -> float:
    """P(T_s > d): the tables are still not ready when the ports open."""
    if d <= 0:
        return 1.0
    return _N.cdf(-(math.log(d) - math.log(median)) / log_sd)


def blackhole_seconds(d: float, median: float, log_sd: float) -> float:
    """E[(T_s - d)+]: expected seconds of dropped traffic for timer d."""
    mean = math.exp(math.log(median) + log_sd * log_sd / 2)
    if d <= 0:
        return mean
    b1 = (math.log(median) + log_sd * log_sd - math.log(d)) / log_sd
    return max(0.0, mean * _N.cdf(b1) - d * _N.cdf(b1 - log_sd))


def target_probability(excess: float, mean: float, kappa: float) -> float:
    """The right-hand side of the first-order condition, 2E / (kappa D)."""
    return 2 * excess / (kappa * mean)


Clamp = Literal["none", "floor", "ceiling"]


def optimal_delay(
    excess: float,
    mean: float,
    kappa: float,
    median: float,
    log_sd: float,
    d_min: float = DELAY_MIN_S,
    d_max: float = DELAY_MAX_S,
) -> tuple[float, Clamp, float | None]:
    """The timer that minimises the cost, held inside ``[d_min, d_max]``.

    Returns the timer, which bound held it (if any) and the unclamped
    balance point (``None`` when nothing waits, so no finite timer balances).
    C is convex, so the clamped minimum is the nearer bound."""
    p = target_probability(excess, mean, kappa)
    if p <= 0:
        return d_max, "ceiling", None
    if p >= 1:
        return d_min, "floor", 0.0
    free = math.exp(math.log(median) - log_sd * _N.inv_cdf(p))
    if free > d_max:
        return d_max, "ceiling", free
    if free < d_min:
        return d_min, "floor", free
    return free, "none", free


def cost_parts(
    excess: float, mean: float, d: float, median: float, log_sd: float
) -> tuple[float, float]:
    """(Tb that waited, Tb dropped) for one upgrade at timer d."""
    deferred = excess * (FIXED_SINGLE_LEAF_S + d)
    dropped = 0.5 * mean * blackhole_seconds(d, median, log_sd)
    return deferred, dropped


def weighted(deferred: float, dropped: float, kappa: float) -> float:
    return deferred + kappa * dropped


def default_optimal_kappa(excess: float, mean: float, median: float, log_sd: float) -> float | None:
    """The weight at which Dell's default timer is the balance point."""
    if excess <= 0:
        return None
    return 2 * excess / (mean * not_ready_probability(DEFAULT_DELAY_S, median, log_sd))


# --- what is served ----------------------------------------------------------


class DemandCurve(CamelModel):
    hours: list[float]  # 24 values, Tb/s, an estimate
    cv: float
    source: str


class Readiness(CamelModel):
    median_s: float
    log_sd: float
    mean_s: float
    source: str


class PlanConstant(CamelModel):
    id: str
    label: str
    value: str
    basis: Literal["engine", "dell", "estimate"]
    why: str


class UpgradePlan(CamelModel):
    hour: int
    demand_tbps: float
    excess_gbps: float  # the waiting rate the upgrade adds on one leaf
    target_p: float  # 2E / (kappa D)
    delay_restore_s: float  # d*, inside the bounds
    clamp: Clamp
    balance_s: float | None  # d* with no bounds; None when nothing waits
    p_blackhole: float  # P(T_s > d*)
    deferred_tb: float
    blackholed_tb: float
    weighted_cost: float
    default_deferred_tb: float  # the same hour at Dell's 90 s
    default_blackholed_tb: float
    default_cost: float
    saving_percent: float


class LeafPair(CamelModel):
    hour_b: int
    hour_a: int
    hours_apart: int
    weighted_cost: float


class KappaRow(CamelModel):
    kappa: float
    peak_delay_s: float
    peak_clamp: Clamp
    peak_cost: float
    best_hour: int
    best_cost: float


class MedianRow(CamelModel):
    median_s: float
    default_p_blackhole: float
    default_blackhole_s: float
    peak_delay_s: float
    peak_clamp: Clamp


class PlanResponse(CamelModel):
    title: str
    note: str
    constants: list[PlanConstant]
    demand: DemandCurve
    readiness: Readiness
    kappa: float
    one_leaf_tbps: float
    fixed_single_leaf_s: float
    default_delay_s: float
    delay_min_s: float
    delay_max_s: float
    default_p_blackhole: float
    default_blackhole_s: float
    rows: list[UpgradePlan]
    best_hour: int
    peak_hour: int
    peak_over_best: float  # weighted cost, each hour at its own d*
    peak_over_best_at_default: float  # the same ratio with 90 s at both
    default_optimal_kappa_at_peak: float | None
    soak_hours: int
    same_night: LeafPair
    next_day: LeafPair
    kappa_strip: list[KappaRow]
    median_strip: list[MedianRow]


def _r(x: float, places: int = 6) -> float:
    return round(x, places)


def _p(x: float) -> float:
    return float(f"{x:.6g}")


def plan_hour(hour: int, kappa: float, median: float, log_sd: float) -> UpgradePlan:
    mean = DEMAND_HOURS[hour]
    excess = upgrade_excess(mean)
    d, clamp, free = optimal_delay(excess, mean, kappa, median, log_sd)
    deferred, dropped = cost_parts(excess, mean, d, median, log_sd)
    d_def, x_def = cost_parts(excess, mean, DEFAULT_DELAY_S, median, log_sd)
    best = weighted(deferred, dropped, kappa)
    at_default = weighted(d_def, x_def, kappa)
    return UpgradePlan(
        hour=hour,
        demand_tbps=_r(mean),
        excess_gbps=_r(excess * 1000),
        target_p=_p(target_probability(excess, mean, kappa)),
        delay_restore_s=_r(d, 3),
        clamp=clamp,
        balance_s=None if free is None else _r(free, 3),
        p_blackhole=_p(not_ready_probability(d, median, log_sd)),
        deferred_tb=_r(deferred),
        blackholed_tb=_r(dropped),
        weighted_cost=_r(best),
        default_deferred_tb=_r(d_def),
        default_blackholed_tb=_r(x_def),
        default_cost=_r(at_default),
        saving_percent=_r(100 * (1 - best / at_default), 3) if at_default > 0 else 0.0,
    )


def plan(
    kappa: float = KAPPA,
    median: float = READINESS_MEDIAN_S,
    log_sd: float = READINESS_LOG_SD,
    allowed_hours: tuple[int, ...] = HOURS,
) -> tuple[list[UpgradePlan], int]:
    """Every hour's best timer and cost, and the cheapest allowed hour
    (the earliest, on a tie)."""
    rows = [plan_hour(h, kappa, median, log_sd) for h in HOURS]
    best = min(allowed_hours, key=lambda h: (rows[h].weighted_cost, h))
    return rows, best


def plan_pair(rows: list[UpgradePlan], soak_hours: int = SOAK_HOURS) -> tuple[LeafPair, LeafPair]:
    """Leaf A after leaf B, by the same rule.

    Leaf A may start no sooner than ``soak_hours`` whole hours after the
    hour leaf B was restored in, so the gap is at least ``soak_hours + 1``.
    ``same_night`` is the cheapest pair under ``SAME_NIGHT_HOURS`` apart;
    ``next_day`` is the cheapest hour used twice, which no pair can beat."""
    cost = [r.weighted_cost for r in rows]
    options = [
        (cost[b] + cost[(b + gap) % 24], gap, b)
        for b in HOURS
        for gap in range(soak_hours + 1, SAME_NIGHT_HOURS)
    ]
    total, gap, b = min(options)
    same = LeafPair(hour_b=b, hour_a=(b + gap) % 24, hours_apart=gap, weighted_cost=_r(total))
    best = min(HOURS, key=lambda h: (cost[h], h))
    twice = LeafPair(hour_b=best, hour_a=best, hours_apart=24, weighted_cost=_r(2 * cost[best]))
    return same, twice


NOTE = L(
    standard=(
        "The trace holds leaf B's server ports down for Dell's default 90 "
        "seconds and has no time of day. Both are choices. Open the ports "
        "before leaf B's tables are ready and the half of the traffic that "
        "hashes to it is dropped until they are. Hold them longer and the "
        "rack stays on leaf A's uplinks, where demand above 2.4 Tb/s waits. "
        "The cheapest timer is the one where the chance the tables are still "
        "not ready has fallen to twice the waiting traffic, divided by the "
        "weight on a dropped bit times the demand. At a quiet hour nothing "
        "waits, so a long timer costs nothing. Only the 90 seconds and the "
        "port speeds are Dell's. The demand curve, the readiness time and "
        "the weight are estimates."
    ),
    novice=(
        "When leaf B comes back from its upgrade it has forgotten where "
        "every server is, and it needs time to copy that from leaf A. Until "
        "then it keeps its server cables switched off, on a timer. Dell sets "
        "the timer to 90 seconds unless someone changes it. If the timer is "
        "too short, the cables open while leaf B is still copying, and the "
        "half of the data sent to it is thrown away. If the timer is too "
        "long, the whole rack keeps running through leaf A alone, and at a "
        "busy hour leaf A cannot carry everything, so some data waits. The "
        "best timer balances those two harms. The hour matters as well: in "
        "the middle of the night leaf A can carry it all, so waiting longer "
        "hurts nobody. The 90 seconds and the port speeds come from Dell. "
        "The traffic by hour, the time leaf B needs and how bad lost data is "
        "next to delayed data are this twin's guesses, and each is shown "
        "beside the result it leads to."
    ),
    plain=(
        "After its upgrade leaf B needs time to learn the addresses again, "
        "and a timer keeps its server ports off meanwhile. Dell's default is "
        "90 seconds. A timer that is too short drops the half of the traffic "
        "sent to leaf B until it is ready. A timer that is too long leaves "
        "the rack on leaf A alone, and at a busy hour some traffic has to "
        "wait. The best timer balances the two, and a quiet hour lets it run "
        "long at no cost. The 90 seconds and the port speeds are Dell's; the "
        "traffic by hour, the readiness time and the price of a drop are "
        "estimates."
    ),
    technical=(
        "Cost of one upgrade at timer d: E(T + d) + kappa D/2 E[(Ts - d)+], "
        "with D the hour's mean north-south demand, E the excess over one "
        "leaf's 2.4 Tb/s net of the excess over both, T the fixed "
        "half-capacity time from the trace, Ts the lognormal readiness time "
        "and kappa the weight on a blackholed bit. It is convex in d, and "
        "the minimum is where P(Ts > d) = 2E/(kappa D). With E near zero the "
        "balance point runs past the operator's ceiling. Dell's: the 90 s "
        "default and the port speeds. Estimates: D by hour, its CV, Ts and "
        "kappa."
    ),
    expert=(
        "C(d) = E(T + d) + kappa D/2 E[(Ts - d)+], convex; "
        "d* = F^-1(1 - 2E/(kappa D)), clamped. Dell's: 90 s default, port "
        "speeds. Estimates: D(h), CV, Ts, kappa."
    ),
)

TITLE = "When to upgrade, and how long to hold the ports"


def _constants(kappa: float, median: float, log_sd: float) -> list[PlanConstant]:
    return [
        PlanConstant(
            id="one-leaf",
            label="One leaf's spine uplinks",
            value=f"{ONE_LEAF_TBPS:g} Tb/s",
            basis="engine",
            why="Six 400 GbE ports; the split of eight ports into six and two is the twin's.",
        ),
        PlanConstant(
            id="default-delay",
            label="Delay-restore default",
            value=f"{DELAY_RESTORE_SECONDS} s",
            basis="dell",
            why="Dell's OS10 VLT reference architecture, read 2026-12-18.",
        ),
        PlanConstant(
            id="fixed",
            label="Half-capacity time besides the timer",
            value=f"{FIXED_SINGLE_LEAF_S:g} s",
            basis="engine",
            why="Read from the trace: reload, re-forming the pair and re-adding bond members. Illustrative there.",
        ),
        PlanConstant(
            id="demand",
            label="Demand by hour",
            value=(
                f"{DEMAND_MID_TBPS - DEMAND_SWING_TBPS:g} to "
                f"{DEMAND_MID_TBPS + DEMAND_SWING_TBPS:g} Tb/s, peak at {DEMAND_PEAK_HOUR}:00"
            ),
            basis="estimate",
            why="A daily cosine. No measured profile for this rack exists.",
        ),
        PlanConstant(
            id="cv",
            label="Second-to-second spread of demand",
            value=f"{DEMAND_CV:g} of the mean",
            basis="estimate",
            why="Lognormal one-second rate. It sets how often a quiet hour still overflows one leaf.",
        ),
        PlanConstant(
            id="readiness",
            label="Time for leaf B's tables to be ready",
            value=f"median {median:g} s, log-sd {log_sd:g}",
            basis="estimate",
            why="Dell publishes no figure; it says to raise the timer on a scaled setup.",
        ),
        PlanConstant(
            id="kappa",
            label="Weight on a dropped bit",
            value=f"{kappa:g} waiting bits",
            basis="estimate",
            why="A drop costs a retransmission timeout; queueing costs far less.",
        ),
        PlanConstant(
            id="bounds",
            label="Timer bounds",
            value=f"{DELAY_MIN_S:g} to {DELAY_MAX_S:g} s",
            basis="estimate",
            why="An operator's choice. Dell's permitted range was not read.",
        ),
        PlanConstant(
            id="soak",
            label="Soak before leaf A",
            value=f"{SOAK_HOURS} h",
            basis="estimate",
            why="Time on the new version before the second leaf goes.",
        ),
    ]


def answer(
    kappa: float = KAPPA,
    median: float = READINESS_MEDIAN_S,
    log_sd: float = READINESS_LOG_SD,
) -> PlanResponse:
    rows, best = plan(kappa, median, log_sd)
    peak = max(HOURS, key=lambda h: (DEMAND_HOURS[h], -h))
    same, twice = plan_pair(rows)
    peak_mean = DEMAND_HOURS[peak]
    peak_excess = upgrade_excess(peak_mean)

    strip = []
    for k in KAPPA_STRIP:
        k_rows, k_best = plan(k, median, log_sd)
        strip.append(
            KappaRow(
                kappa=k,
                peak_delay_s=k_rows[peak].delay_restore_s,
                peak_clamp=k_rows[peak].clamp,
                peak_cost=k_rows[peak].weighted_cost,
                best_hour=k_best,
                best_cost=k_rows[k_best].weighted_cost,
            )
        )
    medians = []
    for m in MEDIAN_STRIP:
        d, clamp, _ = optimal_delay(peak_excess, peak_mean, kappa, m, log_sd)
        medians.append(
            MedianRow(
                median_s=m,
                default_p_blackhole=_p(not_ready_probability(DEFAULT_DELAY_S, m, log_sd)),
                default_blackhole_s=_r(blackhole_seconds(DEFAULT_DELAY_S, m, log_sd)),
                peak_delay_s=_r(d, 3),
                peak_clamp=clamp,
            )
        )
    k90 = default_optimal_kappa(peak_excess, peak_mean, median, log_sd)
    return PlanResponse(
        title=TITLE,
        note=NOTE,
        constants=_constants(kappa, median, log_sd),
        demand=DemandCurve(
            hours=[_r(d) for d in DEMAND_HOURS], cv=DEMAND_CV, source="estimate"
        ),
        readiness=Readiness(
            median_s=median,
            log_sd=log_sd,
            mean_s=_r(math.exp(math.log(median) + log_sd * log_sd / 2)),
            source="estimate",
        ),
        kappa=kappa,
        one_leaf_tbps=ONE_LEAF_TBPS,
        fixed_single_leaf_s=FIXED_SINGLE_LEAF_S,
        default_delay_s=DEFAULT_DELAY_S,
        delay_min_s=DELAY_MIN_S,
        delay_max_s=DELAY_MAX_S,
        default_p_blackhole=_p(not_ready_probability(DEFAULT_DELAY_S, median, log_sd)),
        default_blackhole_s=_r(blackhole_seconds(DEFAULT_DELAY_S, median, log_sd)),
        rows=rows,
        best_hour=best,
        peak_hour=peak,
        peak_over_best=_r(rows[peak].weighted_cost / rows[best].weighted_cost, 1)
        if rows[best].weighted_cost > 0
        else 0.0,
        peak_over_best_at_default=_r(rows[peak].default_cost / rows[best].default_cost, 3),
        default_optimal_kappa_at_peak=None if k90 is None else _r(k90, 3),
        soak_hours=SOAK_HOURS,
        same_night=same,
        next_day=twice,
        kappa_strip=strip,
        median_strip=medians,
    )
