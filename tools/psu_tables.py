#!/usr/bin/env python3
"""Recompute the desktop-supply tables without twinkit (DCI-333).

    python3 tools/psu_tables.py           # the tables, as text
    python3 tools/psu_tables.py --json    # the same, as JSON

This file imports nothing from ``twinkit`` or from any backend and shares no
code with ``twinkit/psu.py``. Where that module uses a midpoint rule in
``ln tau`` and an event-driven simulator that advances the filter in closed
form, this file gets the same figures other ways:

1. **Trip rate by Simpson's rule in the standard normal variable** ``z`` of
   the spike duration (``tau = median * exp(sigma * z)``), over +-8, with the
   upper tail from ``math.erfc``. A different quadrature in a different
   variable from the module's.
2. **A per-spike Monte Carlo** (``random.Random``, seeded): draw a peak ratio
   and a duration, apply the single-spike trip condition, count. It checks
   the integral, not the overlap assumption.
3. **A fixed-step Euler simulation of the filter** on one case, which makes
   no single-spike assumption: spikes overlap and the filter carries memory
   from one to the next. It checks the closed form's validity limit.
4. **Hold-up by stepping the capacitor voltage** down under a constant-power
   load (``C V dV/dt = -P / eta``), against the energy formula.
5. **The minimum trip point by a scan** in steps of 0.001 of rated power,
   where the module bisects.
6. **Intel's excursion test by stepping the filter through the test's square
   wave** until it settles, where the module uses the settled peak in closed
   form; and the test's lower power level against the four wattages Intel
   prints for a 1,000 W supply.
7. **The PCI-SIG ceiling** on a card's excursions, typed again from Intel's
   guide, applied inside the Simpson integrand.

Every parameter is typed in again here from ``DellAlienwareArea51/spec_psu.md``.
The spike statistics, the trip point, the filter time constant and the bulk
capacitor are estimates: no maker publishes them for these supplies.
"""

from __future__ import annotations

import json
import math
import random
import sys

# --- parameters, typed again from spec_psu.md (estimates unless noted) ----

WORKING = dict(rate_hz=20.0, a_median=1.4, a_sigma=0.15, tau_median_s=0.0005, tau_sigma=1.0)
PESSIMISTIC = dict(rate_hz=20.0, a_median=1.8, a_sigma=0.25, tau_median_s=0.0005, tau_sigma=1.0)

BULK_UF, V_BULK, V_MIN, DC_EFF = 390.0, 390.0, 300.0, 0.95

# 80 PLUS at 115 V, percent at 20 / 50 / 100 % load (the programme's table).
TIERS = {
    "gold": (87.0, 90.0, 87.0),
    "platinum": (90.0, 92.0, 89.0),
    "titanium": (92.0, 94.0, 90.0),
}

# Intel ATX12VO design guide 2.0, Table 3-3, supplies over 450 W with a
# 12VHPWR connector: percent of rated power, how long, duty cycle.
ATX_EXCURSIONS = (
    (200.0, 0.0001, 0.10),
    (180.0, 0.001, 0.20),
    (160.0, 0.010, 0.25),
    (120.0, 0.100, 0.50),
)
# The same guide's Table 3-4, for a 1,000 W supply: watts at the excursion
# level and at the lower level, per duty cycle.
INTEL_1000W_EXAMPLE = {0.10: (2000, 817), 0.20: (1800, 663), 0.25: (1600, 693), 0.50: (1200, 749)}


def cem_limit(seconds: float) -> float:
    """PCI Express CEM 5.0 as Intel's Table 3-1 gives it: 3 up to 100 us,
    4 - 0.2171 ln(T in us) up to a second, 1 beyond."""
    us = seconds * 1e6
    if us <= 100.0:
        return 3.0
    if us >= 1e6:
        return 1.0
    return 4.0 - 0.2171 * math.log(us)


def rest_level(percent: float, duty: float) -> float:
    """The lower level of the test cycle, as a share of rated power, that
    makes the cycle's RMS equal the rating."""
    e = percent / 100.0
    return math.sqrt((1.0 - duty * e * e) / (1.0 - duty))


def stepped_test_peak(percent: float, seconds: float, duty: float, tau_opp: float) -> float:
    """Run a first-order filter through the test's square wave in small
    steps until two successive cycle peaks agree; the peak as a share of
    rated power."""
    high = percent / 100.0
    low = rest_level(percent, duty)
    period = seconds / duty
    dt = min(seconds, tau_opp) / 400.0
    alpha = 1.0 - math.exp(-dt / tau_opp)
    n_high = round(seconds / dt)
    n_period = round(period / dt)
    y = low
    last = -1.0
    for _ in range(100000):
        top = y
        for i in range(n_period):
            y += ((high if i < n_high else low) - y) * alpha
            if y > top:
                top = y
        if abs(top - last) < 1e-9:
            return top
        last = top
    raise RuntimeError("the test cycle did not settle")


def min_compliant_ratio(tau_opp: float) -> float:
    return max(stepped_test_peak(pct, secs, duty, tau_opp) for pct, secs, duty in ATX_EXCURSIONS)


def upper_tail(x: float) -> float:
    return 0.5 * math.erfc(x / math.sqrt(2.0))


def a_star(tau: float, rated: float, k: float, tau_opp: float, base: float, tgp: float) -> float:
    """The peak ratio above which one spike of length tau trips."""
    return 1.0 + (k * rated - base) / (tgp * (1.0 - math.exp(-tau / tau_opp)))


def p_trip(spikes: dict, rated: float, k: float, tau_opp: float, base: float, tgp: float,
           panels: int = 4000, clip: bool = False) -> float:
    """Simpson's rule over z in [-8, 8] of phi(z) * P(a > A*(tau(z))).
    With ``clip`` a spike is no larger than PCI-SIG allows for its length,
    so it can trip only where A* is under that ceiling. The integrand then
    has a step in it and Simpson's rule is only first-order accurate there,
    which is why 4,000 panels are used."""
    if k * rated <= base:
        return 1.0
    lo, hi = -8.0, 8.0
    h = (hi - lo) / panels
    mu_a = math.log(spikes["a_median"])

    def f(z: float) -> float:
        tau = spikes["tau_median_s"] * math.exp(spikes["tau_sigma"] * z)
        need = a_star(tau, rated, k, tau_opp, base, tgp)
        if clip and need >= cem_limit(tau):
            return 0.0
        phi = math.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi)
        return phi * upper_tail((math.log(need) - mu_a) / spikes["a_sigma"])

    total = f(lo) + f(hi)
    for i in range(1, panels):
        total += (4.0 if i % 2 else 2.0) * f(lo + i * h)
    return total * h / 3.0


def trips_per_hour(spikes: dict, rated: float, k: float, tau_opp: float, base: float, tgp: float,
                   clip: bool = False) -> float:
    return spikes["rate_hz"] * 3600.0 * p_trip(spikes, rated, k, tau_opp, base, tgp, clip=clip)


def monte_carlo_per_spike(spikes: dict, rated: float, k: float, tau_opp: float, base: float,
                          tgp: float, draws: int, seed: int) -> tuple[float, float]:
    """(share of spikes that trip, its standard error)."""
    rng = random.Random(seed)
    mu_a = math.log(spikes["a_median"])
    mu_t = math.log(spikes["tau_median_s"])
    hits = 0
    for _ in range(draws):
        a = math.exp(rng.gauss(mu_a, spikes["a_sigma"]))
        tau = math.exp(rng.gauss(mu_t, spikes["tau_sigma"]))
        peak = base + tgp * (a - 1.0) * (1.0 - math.exp(-tau / tau_opp))
        if peak > k * rated:
            hits += 1
    p = hits / draws
    return p, math.sqrt(max(p * (1.0 - p), 1e-300) / draws)


def euler_trip_rate(spikes: dict, rated: float, k: float, tau_opp: float, base: float, tgp: float,
                    seconds: float, dt: float, seed: int) -> tuple[int, float]:
    """Fixed-step filter with overlapping spikes. After a trip the filter is
    put back at the base load (the PC restarts) and the run goes on.
    Returns (trips, trips per hour)."""
    rng = random.Random(seed)
    mu_a = math.log(spikes["a_median"])
    mu_t = math.log(spikes["tau_median_s"])
    alpha = 1.0 - math.exp(-dt / tau_opp)
    active: list[tuple[float, float]] = []   # (end time, extra watts)
    next_start = rng.expovariate(spikes["rate_hz"])
    pf = base
    trips = 0
    steps = int(seconds / dt)
    limit = k * rated
    for i in range(steps):
        t = i * dt
        while next_start <= t:
            a = math.exp(rng.gauss(mu_a, spikes["a_sigma"]))
            tau = math.exp(rng.gauss(mu_t, spikes["tau_sigma"]))
            active.append((next_start + tau, tgp * (a - 1.0)))
            next_start += rng.expovariate(spikes["rate_hz"])
        if active:
            active = [s for s in active if s[0] > t]
        p_out = base + sum(extra for _, extra in active)
        pf += (p_out - pf) * alpha
        if pf > limit:
            trips += 1
            pf = base
            active = []
    return trips, trips / seconds * 3600.0


def min_opp_ratio_scan(spikes: dict, rated: float, tau_opp: float, base: float, tgp: float,
                       target_per_h: float) -> float:
    k = max(1.0, base / rated) + 0.001
    while trips_per_hour(spikes, rated, k, tau_opp, base, tgp) > target_per_h:
        k += 0.001
    return round(k, 3)


def envelope(tau: float, rated: float, k: float, tau_opp: float) -> float:
    """Total power, as a share of rated, that a rectangular excursion of
    length tau may reach before the filter crosses k, starting from a base
    of rated power. E = 1 + (k - 1) / (1 - exp(-tau / tau_opp))."""
    return 1.0 + (k - 1.0) / (1.0 - math.exp(-tau / tau_opp))


def bulk_joules() -> float:
    return 0.5 * BULK_UF * 1e-6 * (V_BULK ** 2 - V_MIN ** 2)


def hold_up_ms(dc_w: float) -> float:
    return bulk_joules() * DC_EFF / dc_w * 1000.0


def hold_up_ms_stepped(dc_w: float, dt: float = 1e-7) -> float:
    """Step C V dV/dt = -P / eta down from V_BULK to V_MIN."""
    c = BULK_UF * 1e-6
    v, t = V_BULK, 0.0
    drain = dc_w / DC_EFF
    while v > V_MIN:
        v -= drain / (c * v) * dt
        t += dt
    return t * 1000.0


def efficiency(tier: str, load_fraction: float) -> float:
    """Percent, straight lines through the 20 / 50 / 100 % points, flat below 20 %."""
    e20, e50, e100 = TIERS[tier]
    x = load_fraction
    if x <= 0.2:
        return e20
    if x <= 0.5:
        return e20 + (e50 - e20) * (x - 0.2) / 0.3
    if x <= 1.0:
        return e50 + (e100 - e50) * (x - 0.5) / 0.5
    return e100


def wall_and_heat(tier: str, rated: float, dc_w: float) -> tuple[float, float]:
    wall = dc_w / (efficiency(tier, dc_w / rated) / 100.0)
    return wall, wall - dc_w


# --- the cases ------------------------------------------------------------

# The spec's worked build: a 500 W Platinum supply and a 180 W card.
SPEC_RATED, SPEC_TGP = 500.0, 180.0
SPEC_GAMING, SPEC_LIMITS = 320.0, 422.0

# Area-51 as the twin plays it: Ryzen 7 9850X3D + GeForce RTX 5090.
A51_TGP = 575.0
A51_GAMING = 120.0 + 575.0 + 75.0     # the trace's peak step, 770 W
A51_LIMITS = 162.0 + 575.0 + 75.0     # socket limit and card limit together, 812 W
A51_SUPPLIES = {
    "gold-850": (850.0, "gold"),
    "reference-1000": (1000.0, "gold"),      # NVIDIA's required system power; not a Dell option
    "platinum-1500": (1500.0, "platinum"),
}
A51_FILTER_MS = (1.0, 2.0, 5.0, 10.0, 20.0)


def bulk_uf_for(rated: float, ms: float) -> float:
    """Smallest capacitor holding the full rating for ms."""
    return 2.0 * rated * ms / 1000.0 / (DC_EFF * (V_BULK ** 2 - V_MIN ** 2)) * 1e6


def tables() -> dict:
    out: dict = {}
    spec = {}
    spec["gaming_k125_5ms"] = trips_per_hour(WORKING, SPEC_RATED, 1.25, 0.005, SPEC_GAMING, SPEC_TGP)
    spec["gaming_k140_5ms"] = trips_per_hour(WORKING, SPEC_RATED, 1.40, 0.005, SPEC_GAMING, SPEC_TGP)
    spec["gaming_k150_5ms"] = trips_per_hour(WORKING, SPEC_RATED, 1.50, 0.005, SPEC_GAMING, SPEC_TGP)
    spec["limits_k125_5ms"] = trips_per_hour(WORKING, SPEC_RATED, 1.25, 0.005, SPEC_LIMITS, SPEC_TGP)
    spec["limits_k140_5ms"] = trips_per_hour(WORKING, SPEC_RATED, 1.40, 0.005, SPEC_LIMITS, SPEC_TGP)
    spec["limits_k150_5ms"] = trips_per_hour(WORKING, SPEC_RATED, 1.50, 0.005, SPEC_LIMITS, SPEC_TGP)
    for ms in (1, 2, 10, 20):
        spec[f"limits_k125_{ms}ms"] = trips_per_hour(
            WORKING, SPEC_RATED, 1.25, ms / 1000.0, SPEC_LIMITS, SPEC_TGP)
    spec["min_k_limits_5ms_1e-4"] = min_opp_ratio_scan(
        WORKING, SPEC_RATED, 0.005, SPEC_LIMITS, SPEC_TGP, 1e-4)
    spec["pessimistic_gaming_k125_5ms"] = trips_per_hour(
        PESSIMISTIC, SPEC_RATED, 1.25, 0.005, SPEC_GAMING, SPEC_TGP)
    # RTX 5080 (360 W) at both limits on a hypothetical 850 W supply. The
    # catalog item does not say what base load it used; 602 W is the 422 W
    # build with the 180 W card swapped for a 360 W one, and reproduces it.
    for base in (602.0, 650.0, 700.0):
        spec[f"rtx5080_850w_base{int(base)}_k125_5ms"] = trips_per_hour(
            WORKING, 850.0, 1.25, 0.005, base, 360.0)
    # The spec's scratch check.
    spec["scratch_closed_form"] = p_trip(PESSIMISTIC, SPEC_RATED, 1.10, 0.005, SPEC_LIMITS, SPEC_TGP)
    mc, se = monte_carlo_per_spike(PESSIMISTIC, SPEC_RATED, 1.10, 0.005, SPEC_LIMITS, SPEC_TGP,
                                   200_000, 333)
    spec["scratch_monte_carlo"] = mc
    spec["scratch_monte_carlo_se"] = se
    out["spec"] = spec

    a51 = {}
    floors = {ms: min_compliant_ratio(ms / 1000.0) for ms in A51_FILTER_MS}
    out["min_compliant_ratio"] = {str(ms): k for ms, k in floors.items()}
    for name, (rated, tier) in A51_SUPPLIES.items():
        rows = {}
        uf = bulk_uf_for(rated, 17.0)
        for label, base in (("session-peak", A51_GAMING), ("both-limits", A51_LIMITS)):
            rows[label] = {
                "dc_w": base,
                "load_percent": base / rated * 100.0,
                # At the lowest trip point passing Intel's test, per filter,
                # spikes clipped at the PCI-SIG ceiling.
                "frontier_trips_per_h": {
                    str(ms): trips_per_hour(WORKING, rated, floors[ms], ms / 1000.0, base, A51_TGP, clip=True)
                    for ms in A51_FILTER_MS
                },
                "frontier_pessimistic_per_h": {
                    str(ms): trips_per_hour(PESSIMISTIC, rated, floors[ms], ms / 1000.0, base, A51_TGP, clip=True)
                    for ms in A51_FILTER_MS
                },
                "bulk_uf": uf,
                "hold_up_ms": 0.5 * uf * 1e-6 * (V_BULK ** 2 - V_MIN ** 2) * DC_EFF / base * 1000.0,
                "wall_w": wall_and_heat(tier, rated, base)[0],
                "heat_w": wall_and_heat(tier, rated, base)[1],
            }
        a51[name] = rows
    out["area51"] = a51

    out["hold_up"] = {
        "bulk_joules": bulk_joules(),
        "ms": {str(int(w)): hold_up_ms(w) for w in (320.0, 422.0, 500.0, 770.0, 812.0)},
        "stepped_ms_422": hold_up_ms_stepped(422.0),
    }
    out["efficiency"] = {
        "spec_gaming": wall_and_heat("platinum", 500.0, 320.0),
        "spec_limits": wall_and_heat("platinum", 500.0, 422.0),
    }
    out["intel_test"] = [
        {
            "percent": pct, "seconds": secs, "duty": duty,
            "rest_w_at_1000w": rest_level(pct, duty) * 1000.0,
            "intel_prints_w": INTEL_1000W_EXAMPLE[duty][1],
            "single_spike_envelope_percent_k125_5ms": envelope(secs, 1.0, 1.25, 0.005) * 100.0,
            "settled_peak_percent_5ms": stepped_test_peak(pct, secs, duty, 0.005) * 100.0,
        }
        for pct, secs, duty in ATX_EXCURSIONS
    ]
    trips, rate = euler_trip_rate(WORKING, SPEC_RATED, 1.25, 0.001, SPEC_LIMITS, SPEC_TGP,
                                  seconds=7200.0, dt=2e-5, seed=333)
    out["overlap_check"] = {
        "case": "422 W, k 1.25, 1 ms filter, 2 simulated hours, 20 us steps",
        "euler_trips": trips,
        "euler_per_h": rate,
        "closed_form_per_h": spec["limits_k125_1ms"],
    }
    return out


def main(argv: list[str]) -> int:
    data = tables()
    if "--json" in argv:
        print(json.dumps(data, indent=2))
        return 0

    def show(d: dict, indent: int = 0) -> None:
        for key, value in d.items():
            pad = " " * indent
            if isinstance(value, dict):
                print(f"{pad}{key}:")
                show(value, indent + 2)
            elif isinstance(value, float):
                print(f"{pad}{key}: {value:.4g}")
            else:
                print(f"{pad}{key}: {value}")

    for section, body in data.items():
        print(f"== {section} ==")
        if isinstance(body, list):
            for row in body:
                print("  " + ", ".join(
                    f"{k}={v:.4g}" if isinstance(v, float) else f"{k}={v}" for k, v in row.items()))
        else:
            show(body, 2)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
