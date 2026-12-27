"""DCI-133: what a clock costs in years. A silicon wear-out ledger over the
thermal run, and a clock planner under a lifetime budget.

Pure like thermal.py: no IO, no clock, no randomness. The lemmas, the
theorem and the tables are in GPU/spec_33_silicon_wear.md; the tables are
re-computed independently by GPU/scripts/gpu_wear_tables.py.

Three mechanisms, each an acceleration factor (AF) against a reference
state R (clock f = 1, voltage V = 1, die temperature T_R = the steady
temperature of a compute-bound kernel at f = 1 at the profile's own inlet):

    electromigration  AF = f^(2n)   exp[(Ea/k)(1/T_R - 1/T)]   J ~ C V f, V ~ f
    TDDB              AF = V^gamma  exp[(Ea/k)(1/T_R - 1/T)]   power-law voltage model
    NBTI              AF = (V^beta exp[(Ea/k)(1/T_R - 1/T)])^(1/m)   Lemma 1

combined by Miner's rule into one damage rate,

    d(f, T) = (1 / L_D) sum_m w_m AF_m(f, T)       (per year)

so the life at a constant state is 1/d and a run's damage is sum d_i dt_i.
V = f is the twin's stated assumption (thermal.py's f^3); every wear
constant is an estimate unless its row's source says otherwise. Lifetimes
are relative ("a 10 % boost costs this share of life under these
assumptions"), never a prediction for a real part.
"""

from __future__ import annotations

import functools
import math

from .models import Power, Thermal, WearInfo, WearLife, WearMechanism
from .thermal import heat_watts, kernel_cycles, steady_die_temp

K_BOLTZMANN_EV = 8.617333262e-5  # eV/K
KELVIN = 273.15

WEAR: dict[str, WearMechanism] = {
    "EM": WearMechanism(
        key="EM", name="electromigration", ea_ev=0.85, volt_exp=0.0, freq_exp=4.0,
        weight=0.35, estimated=True,
        source=(
            "Black's equation, MTTF = A J^-n exp(Ea/kT), n usually 2 (Wikipedia, "
            "Electromigration); for copper n 1-2 and Ea 0.8-1.2 eV (Babu et al., "
            "arXiv:2503.21165, 2025, section III-E). n = 2 and Ea = 0.85 eV sit "
            "inside those ranges; J ~ C V f with V ~ f gives f^4. The weight is "
            "an estimate."
        ),
    ),
    "TDDB": WearMechanism(
        key="TDDB", name="gate-oxide breakdown", ea_ev=0.6, volt_exp=40.0, freq_exp=0.0,
        weight=0.25, estimated=True,
        source=(
            "the power-law voltage (V^N) model is one of the four TDDB models "
            "Babu et al. (arXiv:2503.21165, section III-D) list; gamma = 40 and "
            "Ea = 0.6 eV are estimates (no exponent was read from a source)"
        ),
    ),
    "NBTI": WearMechanism(
        key="NBTI", name="bias temperature instability", ea_ev=0.12, volt_exp=3.5,
        freq_exp=0.0, time_exp=1.0 / 6.0, weight=0.40, estimated=True,
        source=(
            "dVth = A t^n (Wikipedia, Negative-bias temperature instability); "
            "BTI time exponent n = 0.17 (Babu et al., arXiv:2503.21165, section "
            "III-B), taken as 1/6. beta = 3.5 and Ea = 0.12 eV are estimates; "
            "recovery after stress, which the page describes as partial, is "
            "ignored (conservative)"
        ),
    ),
}

# The pages the source strings above were read from (2026-12-10):
WEAR_SOURCES = (
    "https://en.wikipedia.org/wiki/Electromigration",
    "https://arxiv.org/html/2503.21165v1",
    "https://en.wikipedia.org/wiki/Negative-bias_temperature_instability",
)

DESIGN_LIFE_YEARS = 5.0  # estimate: life at R, continuously

# Reference kernels (load cycles, compute cycles, first load, pipelined):
# DCI-133's compute-bound and memory-bound pair. The memory-bound kernel's
# knee is C/L = 0.4: below that clock the loads stop hiding the math.
KERNELS: dict[str, tuple[int, int, int, bool]] = {
    "compute": (40, 100, 0, True),
    "memory": (100, 40, 0, True),
}
CLOCKS_IF = (0.8, 0.9, 1.0)
INLET_STEPS_K = (-10.0, 0.0, 10.0)


# --- the mechanisms ---------------------------------------------------------------

def acceleration(mech: WearMechanism, f: float, t_c: float, t_ref_c: float) -> float:
    """AF of one mechanism at clock f (V = f) and die temperature t_c,
    relative to (f = 1, T_R = t_ref_c). Lemma 1: a power law in time with
    exponent m enters Miner's rule as the rate's AF to the power 1/m."""
    t, tr = t_c + KELVIN, t_ref_c + KELVIN
    log_af = (
        mech.freq_exp * math.log(f)
        + mech.volt_exp * math.log(f)
        + (mech.ea_ev / K_BOLTZMANN_EV) * (1.0 / tr - 1.0 / t)
    )
    return math.exp(log_af / mech.time_exp)


def damage_rate(f: float, t_c: float, t_ref_c: float, life_years: float = DESIGN_LIFE_YEARS,
                mechs=None) -> float:
    """d(f, T): damage per year (1 = end of life)."""
    mechs = WEAR.values() if mechs is None else mechs
    return sum(m.weight * acceleration(m, f, t_c, t_ref_c) for m in mechs) / life_years


def damage_shares(f: float, t_c: float, t_ref_c: float) -> dict[str, float]:
    parts = {m.key: m.weight * acceleration(m, f, t_c, t_ref_c) for m in WEAR.values()}
    total = sum(parts.values())
    return {k: v / total for k, v in parts.items()}


def nbti_shift(k_rates: list[float], durations: list[float], m: float) -> float:
    """Lemma 1's construction done the long way: dVth = K t^m under
    piecewise-constant stress, each interval continuing from the time at the
    new stress that gives the shift already reached (no recovery)."""
    shift = 0.0
    for k, dt in zip(k_rates, durations):
        t_eq = (shift / k) ** (1.0 / m) if shift > 0 else 0.0
        shift = k * (t_eq + dt) ** m
    return shift


# --- steady states -----------------------------------------------------------------

def steady_t(profile, books, f: float, inlet_c: float) -> float | None:
    """The die's steady temperature for a kernel at clock f and an inlet,
    with no governor: Newton on T = T_a + R P(T, f) from the cold side
    (the stable root), checked against thermal.steady_die_temp's bisection
    when Newton does not settle."""
    th = profile.thermal.model_copy(update={"t_ambient": inlet_c})
    return _steady_cached(profile.name, _thermal_key(th), books, round(f, 12), profile.power.idle_w,
                          profile.power.lane_w, profile.power.byte_w, profile.total_cores(),
                          profile.bandwidth.bytes_per_cycle)


def _thermal_key(th) -> tuple:
    return tuple(sorted(th.model_dump().items()))


@functools.lru_cache(maxsize=200_000)
def _steady_cached(name, th_key, books, f, idle_w, lane_w, byte_w, lanes, bpc):
    th = Thermal(**dict(th_key))
    power = Power(idle_w=idle_w, lane_w=lane_w, byte_w=byte_w)
    r = th.r_ds + th.r_sa
    t = th.t_ambient
    for _ in range(50):
        p, dp = heat_watts(power, th, lanes, bpc, books, f, t)
        g = th.t_ambient + r * p - t
        dg = r * dp - 1.0
        if dg >= 0.0:
            break
        step = g / dg
        t -= step
        if abs(step) < 1e-11:
            return t
    return steady_die_temp(power, th, lanes, bpc, books, f)


def reference_t(profile) -> float | None:
    """T_R: the compute-bound reference kernel at f = 1, the profile's inlet."""
    return steady_t(profile, KERNELS["compute"], 1.0, profile.thermal.t_ambient)


def throughput(books, f: float) -> float:
    """Work per unit time relative to full clock: cycles(1) / cycles(f)."""
    load, compute, first, pipelined = books
    return kernel_cycles(load, compute, first, pipelined, 1.0) / kernel_cycles(
        load, compute, first, pipelined, f)


def knee(books) -> float:
    """The clock below which a pipelined kernel's loads stop hiding its
    math: C / (L - first load); above it, more clock buys nothing. Above 1
    for a compute-bound kernel (every clock the planner offers is useful)."""
    load, compute, first, pipelined = books
    if not pipelined or load - first <= 0:
        return 0.0
    return compute / (load - first)


def life_at(profile, books, f: float, inlet_c: float, t_ref: float,
            life_years: float = DESIGN_LIFE_YEARS) -> WearLife:
    t = steady_t(profile, books, f, inlet_c)
    return WearLife(
        clock=f, inlet_c=inlet_c, t_die=t,
        life_years=None if t is None else 1.0 / damage_rate(f, t, t_ref, life_years),
    )


# --- the ledger ----------------------------------------------------------------------

def ledger(profile, books, samples: list[dict], sample_seconds: float, inlet_c: float,
           life_years: float = DESIGN_LIFE_YEARS):
    """Miner's sum over the thermal run's samples (Lemma 2: the die's
    temperature is quasi-static on a lifetime scale, so each second is
    priced at its own (f, T)). Returns the WearInfo fields."""
    t_ref = reference_t(profile)
    rates = [damage_rate(s["clock"], s["t_die"], t_ref, life_years) for s in samples]
    parts = {m.key: 0.0 for m in WEAR.values()}
    for s in samples:
        for m in WEAR.values():
            parts[m.key] += m.weight * acceleration(m, s["clock"], s["t_die"], t_ref)
    total = sum(parts.values())
    seconds = sample_seconds * len(samples)
    damage = sum(r * sample_seconds for r in rates)  # in (seconds x per-year) units
    return WearInfo(
        design_life_years=life_years,
        reference_t_die=t_ref,
        reference_inlet_c=profile.thermal.t_ambient,
        life_years_at_run_rate=seconds / damage,
        damage_by_mechanism={k: v / total for k, v in parts.items()},
        sample_rates=rates,
        life_if_clock=[life_at(profile, books, f, inlet_c, t_ref, life_years) for f in CLOCKS_IF],
        life_if_coolant=[life_at(profile, books, 1.0, inlet_c + dk, t_ref, life_years)
                         for dk in INLET_STEPS_K],
        mechanisms=list(WEAR.values()),
    )


# --- the planner ---------------------------------------------------------------------

GRID_POINTS = 41
REFINEMENTS = 3
LAMBDA_STEPS = 45
LOG_LAMBDA = (-8.0, 8.0)


def _state_fns(profile, state, t_ref: float, life_years: float):
    books = KERNELS[state.kernel]

    def g(f):
        return throughput(books, f)

    def d(f):
        t = steady_t(profile, books, f, state.coolant_c)
        return math.inf if t is None else damage_rate(f, t, t_ref, life_years)

    return g, d


def argmax_clock(g, d, lam: float, f_lo: float, f_hi: float) -> float:
    """argmax over [f_lo, f_hi] of g(f) - lam d(f): a 41-point grid, then
    three 41-point refinements around the best point. Global on the grid;
    no convexity is assumed."""
    lo, hi = f_lo, f_hi
    best = lo
    for _ in range(REFINEMENTS + 1):
        step = (hi - lo) / (GRID_POINTS - 1)
        pts = [lo + i * step for i in range(GRID_POINTS)]
        best = max(pts, key=lambda f: (g(f) - lam * d(f), -f))
        lo, hi = max(f_lo, best - step), min(f_hi, best + step)
    return best


def _policy(fns, lam, f_lo, f_hi):
    return [argmax_clock(g, d, lam, f_lo, f_hi) for g, d in fns]


def _books(states, fns, clocks):
    thr = sum(s.p * g(f) for s, (g, _), f in zip(states, fns, clocks))
    dmg = sum(s.p * d(f) for s, (_, d), f in zip(states, fns, clocks))
    return thr, dmg


def plan(profile, states, target_years: float, life_years: float = DESIGN_LIFE_YEARS,
         f_max: float = 1.1) -> dict:
    """Equal marginal wear per unit of throughput (spec_33's theorem): each
    state runs at argmax g_s - lam D_s, with lam bisected (on log lam) until
    the mix meets the budget sum p_s D_s <= 1 / target. Also the flat clock
    that meets the same budget, and the equal-marginal policy that matches
    the flat policy's throughput (its life is the second comparison)."""
    t_ref = reference_t(profile)
    f_lo = profile.thermal.clock_floor
    total_p = sum(s.p for s in states)
    states = [s.model_copy(update={"p": s.p / total_p}) for s in states]
    fns = [_state_fns(profile, s, t_ref, life_years) for s in states]
    budget = 1.0 / target_years

    # flat: one clock everywhere, by bisection on the budget
    lo, hi = f_lo, f_max
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if _books(states, fns, [mid] * len(states))[1] <= budget:
            lo = mid
        else:
            hi = mid
    flat = lo
    flat_thr, _ = _books(states, fns, [flat] * len(states))

    def solve(meets):
        """Bisect log lam: `meets(clocks)` is monotone in lam (more lam,
        lower clocks). Returns the smallest lam that meets it."""
        a, b = LOG_LAMBDA
        for _ in range(LAMBDA_STEPS):
            mid = 0.5 * (a + b)
            if meets(_policy(fns, 10.0 ** mid, f_lo, f_max)):
                b = mid
            else:
                a = mid
        return 10.0 ** b

    lam = solve(lambda c: _books(states, fns, c)[1] <= budget)
    clocks = _policy(fns, lam, f_lo, f_max)
    thr, _ = _books(states, fns, clocks)

    # same throughput as flat, least wear: the largest lam whose policy
    # still delivers flat_thr (more lam = less throughput)
    a, b = LOG_LAMBDA
    for _ in range(LAMBDA_STEPS):
        mid = 0.5 * (a + b)
        if _books(states, fns, _policy(fns, 10.0 ** mid, f_lo, f_max))[0] >= flat_thr:
            a = mid
        else:
            b = mid
    clocks_thr = _policy(fns, 10.0 ** a, f_lo, f_max)
    _, dmg_thr = _books(states, fns, clocks_thr)

    out_states = []
    for s, f, f2 in zip(states, clocks, clocks_thr):
        out_states.append({
            "p": s.p, "coolant_c": s.coolant_c, "kernel": s.kernel,
            "knee": knee(KERNELS[s.kernel]), "flat_clock": flat, "clock": f,
            "clock_same_throughput": f2,
            "t_die": steady_t(profile, KERNELS[s.kernel], f, s.coolant_c),
        })
    return {
        "profile": profile.name, "target_years": target_years, "reference_t_die": t_ref,
        "flat_clock": flat, "flat_throughput": flat_thr, "throughput": thr,
        "gain": thr / flat_thr - 1.0, "lam": lam,
        "life_same_throughput": 1.0 / dmg_thr,
        "life_gain": (1.0 / dmg_thr) / target_years - 1.0,
        "states": out_states,
        "nonconvex_at": sorted({round(f, 6) for _, d in fns for f in nonconvex_points(d, f_lo, f_max)}),
    }


def nonconvex_points(d, f_lo: float, f_hi: float, points: int = 81) -> list[float]:
    """Where D's second difference on a uniform grid is negative (beyond
    rounding). The theorem's uniqueness needs D convex; the planner does not
    (its argmax is a global grid search), and this check finds where the
    assumption breaks: at a memory-bound kernel's knee, where the lanes go
    from waiting to busy all the time and the heat's slope in f drops."""
    h = (f_hi - f_lo) / (points - 1)
    fs = [f_lo + i * h for i in range(points)]
    vals = [d(f) for f in fs]
    return [fs[i] for i in range(1, points - 1)
            if math.isinf(vals[i])
            or vals[i - 1] - 2 * vals[i] + vals[i + 1] < -1e-12 * max(1.0, vals[i])]
