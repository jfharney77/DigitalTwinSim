"""DCI-118: voltage droop on the die's power-delivery network (PDN).

Pure like engine.py and thermal.py: no IO, no clock, no randomness, no numpy.
The derivations behind every function are in GPU/spec_32_voltage_droop.md.

The circuit is a ladder of LC stages, regulator first and die last. Stage k
has a series inductance L_k with resistance R_k, feeding a node whose shunt
capacitor C_k has series resistance r_k (ESR). The die draws a current u(t)
from the last node. With inductor currents i_k and capacitor voltages c_k as
state (deviations from the operating point), node voltages

    v_k = c_k + r_k (i_k - out_k),   out_k = i_{k+1}, or u for the die node

and

    L_k di_k/dt = v_{k-1} - R_k i_k - v_k     (v_{-1} = 0: the set point)
    C_k dc_k/dt = i_k - out_k

a linear time-invariant system. Linearity is the whole trick: the die
voltage's response to a current step of 1 A, computed once per ladder,
gives every edge of every trace by scaling, and its running integral S(t)
gives any linear ramp by superposition:

    v_ramp(t) = (S(t) - S(t - t_r)) / t_r     (per amp, S = 0 before 0)

Integration is exact, not approximate: the state is advanced by the matrix
exponential of the augmented system (state, the integral z = S, and the
constant input u), computed in plain Python by scaling and squaring a
Taylor series (`expm`). Between grid points the only approximation is
where a peak falls, and the grid is fine where the response rings.

The clock stretcher is nonlinear (a detector switches the current), so it
runs separately (`stretch_run`): the detector decides once per clock period,
which makes the system piecewise LTI with constant input between decisions,
and each decision interval is again advanced exactly.
"""

from __future__ import annotations

import bisect
import functools
import math

from .models import PdnEdge, PdnInfo, PdnView, StretchInfo
from .models import PdnRampRow as RampRow
from .models import PdnStageInfo as StageInfo
from .models import PdnWavePoint as WavePoint

# --- small dense linear algebra (lists of lists) ---------------------------

Matrix = list[list[float]]


def mat_mul(a: Matrix, b: Matrix) -> Matrix:
    n, m, p = len(a), len(b), len(b[0])
    bt = [[b[k][j] for k in range(m)] for j in range(p)]
    return [[sum(x * y for x, y in zip(a[i], bt[j])) for j in range(p)] for i in range(n)]


def mat_vec(a: Matrix, x: list[float]) -> list[float]:
    return [sum(p * q for p, q in zip(row, x)) for row in a]


def identity(n: int) -> Matrix:
    return [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]


def norm1(a: Matrix) -> float:
    return max(sum(abs(a[i][j]) for i in range(len(a))) for j in range(len(a[0])))


TAYLOR_TERMS = 24


def balance(a: Matrix) -> tuple[Matrix, list[float]]:
    """Parlett-Reinsch balancing by powers of two (exact in floating point):
    returns (D^-1 a D, d). The ladder mixes 1/L ~ 1e12 with 1/C ~ 1e2, and
    squaring such a matrix loses digits; exp(D^-1 a D) = D^-1 exp(a) D."""
    n = len(a)
    b = [row[:] for row in a]
    d = [1.0] * n
    converged = False
    while not converged:
        converged = True
        for i in range(n):
            c = sum(abs(b[j][i]) for j in range(n) if j != i)
            r = sum(abs(b[i][j]) for j in range(n) if j != i)
            if c == 0.0 or r == 0.0:
                continue
            f, s = 1.0, c + r
            while c < r / 2.0:
                c, r, f = c * 2.0, r / 2.0, f * 2.0
            while c >= r * 2.0:
                c, r, f = c / 2.0, r * 2.0, f / 2.0
            if c + r < 0.95 * s:
                converged = False
                d[i] *= f
                for j in range(n):
                    b[i][j] /= f
                    b[j][i] *= f
    return b, d


def expm(a: Matrix) -> Matrix:
    """exp(a) by balancing, then scaling and squaring: scale until the
    1-norm is at most 1/2, sum the Taylor series to TAYLOR_TERMS terms
    (truncation below 0.5^25/25!, far under double precision), square back,
    undo the balance. Tested against closed forms in tests/test_pdn.py."""
    b, d = balance(a)
    e = _expm(b)
    n = len(a)
    return [[e[i][j] * d[i] / d[j] for j in range(n)] for i in range(n)]


def _expm(a: Matrix) -> Matrix:
    n = len(a)
    nrm = norm1(a)
    s = max(0, math.ceil(math.log2(nrm / 0.5))) if nrm > 0.5 else 0
    scale = 2.0 ** -s
    x = [[v * scale for v in row] for row in a]
    result = identity(n)
    term = identity(n)
    for k in range(1, TAYLOR_TERMS + 1):
        term = mat_mul(term, x)
        term = [[v / k for v in row] for row in term]
        result = [[r + t for r, t in zip(rr, tr)] for rr, tr in zip(result, term)]
    for _ in range(s):
        result = mat_mul(result, result)
    return result


# --- the ladder --------------------------------------------------------------


def stage_numbers(st) -> dict[str, float]:
    """Characteristic impedance, resonance and damping of one stage on its
    own: Z = sqrt(L/C), f = 1/(2 pi sqrt(LC)), zeta ~ r/(2Z) (the ESR's
    share; the series R adds a little more and is left out, as spec_32
    defines it)."""
    z = math.sqrt(st.l_h / st.c_f)
    f = 1.0 / (2.0 * math.pi * math.sqrt(st.l_h * st.c_f))
    return {"z_ohm": z, "f_hz": f, "zeta": st.esr_ohm / (2.0 * z)}


def r_total(stages) -> float:
    """The static load line: at rest after a step of 1 A the die sits
    R_1 + R_2 + R_3 volts low (the capacitors carry no current)."""
    return sum(st.r_ohm for st in stages)


def augmented(stages) -> Matrix:
    """The ladder as an autonomous system on y = [i_0, c_0, ..., i_n-1,
    c_n-1, z, u]: z' = v_die (so z is the running integral S), u' = 0 (the
    die current, held constant over an interval). Rows in SI units."""
    n = len(stages)
    size = 2 * n + 2
    zi, ui = 2 * n, 2 * n + 1

    def v_node(k: int) -> list[float]:
        """Coefficients of v_k over y."""
        row = [0.0] * size
        st = stages[k]
        row[2 * k + 1] += 1.0  # c_k
        row[2 * k] += st.esr_ohm  # + r_k i_k
        out = 2 * (k + 1) if k + 1 < n else ui
        row[out] -= st.esr_ohm  # - r_k out_k
        return row

    a = [[0.0] * size for _ in range(size)]
    for k, st in enumerate(stages):
        vk = v_node(k)
        vprev = v_node(k - 1) if k > 0 else [0.0] * size
        # L_k di_k/dt = v_{k-1} - R_k i_k - v_k
        row = [(p - q) / st.l_h for p, q in zip(vprev, vk)]
        row[2 * k] -= st.r_ohm / st.l_h
        a[2 * k] = row
        # C_k dc_k/dt = i_k - out_k
        row = [0.0] * size
        row[2 * k] = 1.0 / st.c_f
        out = 2 * (k + 1) if k + 1 < n else ui
        row[out] -= 1.0 / st.c_f
        a[2 * k + 1] = row
    a[zi] = v_node(n - 1)  # z' = v_die
    return a  # row ui stays zero: u' = 0


def die_voltage(stages, y: list[float]) -> float:
    n = len(stages)
    st = stages[-1]
    return y[2 * n - 1] + st.esr_ohm * (y[2 * n - 2] - y[2 * n + 1])


# The response grid: fine where stage 1 rings (around 100 MHz, a 10 ns
# period), coarser as the slower droops take over. (step seconds, end).
GRID = (
    (0.05e-9, 300e-9),
    (0.5e-9, 6e-6),
    (10e-9, 120e-6),
    (250e-9, 600e-6),
)


@functools.lru_cache(maxsize=32)
def _step_cached(key: tuple) -> tuple[tuple[float, ...], tuple[float, ...], tuple[float, ...]]:
    stages = [_Stage(*row) for row in key]
    a = augmented(stages)
    size = len(a)
    y = [0.0] * size
    y[-1] = 1.0  # a 1 A step at t = 0
    ts, vs, ss = [0.0], [die_voltage(stages, y)], [0.0]
    t = 0.0
    for dt, end in GRID:
        phi = expm([[v * dt for v in row] for row in a])
        steps = round((end - t) / dt)
        for _ in range(steps):
            y = mat_vec(phi, y)
            t += dt
            ts.append(t)
            vs.append(die_voltage(stages, y))
            ss.append(y[2 * len(stages)])
    return tuple(ts), tuple(vs), tuple(ss)


class _Stage:
    """A hashable stand-in so the cache can key on plain tuples."""

    __slots__ = ("l_h", "r_ohm", "c_f", "esr_ohm")

    def __init__(self, l_h, r_ohm, c_f, esr_ohm):
        self.l_h, self.r_ohm, self.c_f, self.esr_ohm = l_h, r_ohm, c_f, esr_ohm


def ladder_key(stages) -> tuple:
    return tuple((s.l_h, s.r_ohm, s.c_f, s.esr_ohm) for s in stages)


def step_response(stages):
    """(times, v per amp, S per amp) of the die voltage after a 1 A step at
    t = 0, on GRID. v is negative: a sag."""
    return _step_cached(ladder_key(stages))


def _hermite(ts, vs, ss, t: float) -> float:
    """S(t) between grid points by cubic Hermite (S' = v is known exactly at
    every grid point), 0 before the step."""
    if t <= 0.0:
        return 0.0
    if t >= ts[-1]:
        return ss[-1] + vs[-1] * (t - ts[-1])
    j = bisect.bisect_right(ts, t) - 1
    h = ts[j + 1] - ts[j]
    x = (t - ts[j]) / h
    h00 = 2 * x**3 - 3 * x**2 + 1
    h10 = x**3 - 2 * x**2 + x
    h01 = -2 * x**3 + 3 * x**2
    h11 = x**3 - x**2
    return h00 * ss[j] + h10 * h * vs[j] + h01 * ss[j + 1] + h11 * h * vs[j + 1]


def ramp_wave(stages, ramp_s: float, times=None) -> tuple[list[float], list[float]]:
    """(times, v per amp) for the current rising linearly from 0 to 1 A over
    ramp_s. A ramp of 0 is the step. Evaluated at the grid points and at
    the grid points shifted by the ramp (where the ramp's end rings)."""
    ts, vs, ss = step_response(stages)
    if ramp_s <= 0.0:
        return list(ts), list(vs)
    if times is None:
        fine_end = GRID[0][1]
        extra = [t + ramp_s for t in ts if t <= fine_end and t + ramp_s < ts[-1]]
        times = sorted(set(ts) | set(extra))
    out = []
    for t in times:
        if t <= ramp_s:
            out.append(_hermite(ts, vs, ss, t) / ramp_s)
        else:
            out.append((_hermite(ts, vs, ss, t) - _hermite(ts, vs, ss, t - ramp_s)) / ramp_s)
    return list(times), out


@functools.lru_cache(maxsize=512)
def _peak_cached(key: tuple, ramp_s: float) -> float:
    stages = [_Stage(*row) for row in key]
    _, v = ramp_wave(stages, ramp_s)
    return -min(v)


def peak_sag_per_amp(stages, ramp_s: float = 0.0) -> float:
    """The worst sag (volts per amp of edge, positive) for a step or a
    linear ramp of ramp_s seconds, load line included."""
    return _peak_cached(ladder_key(stages), round(ramp_s, 15))


def beyond_loadline_per_amp(stages, ramp_s: float = 0.0) -> float:
    return peak_sag_per_amp(stages, ramp_s) - r_total(stages)


def single_stage_bound(st, ramp_s: float) -> float:
    """min(Z, 2 L / t_r) volts per amp: the lossless stage's sag beyond its
    load line for a step (Z) or a ramp (2 L / t_r). See spec_32."""
    z = math.sqrt(st.l_h / st.c_f)
    if ramp_s <= 0.0:
        return z
    return min(z, 2.0 * st.l_h / ramp_s)


def min_safe_ramp(stages, budget_per_amp: float, hi_s: float | None = None) -> float | None:
    """The shortest linear ramp whose sag beyond the load line stays within
    budget_per_amp (volts per amp), by bisection to 0.01 ns. 0 if a step
    already fits; None if no ramp up to hi_s does (or the budget is not
    positive). The upper end defaults to the largest single-stage bound
    (2 L / budget for the slowest stage), which the coupled, damped ladder
    never needs more than; the result is checked, not assumed."""
    if budget_per_amp <= 0.0:
        return None
    if beyond_loadline_per_amp(stages, 0.0) <= budget_per_amp:
        return 0.0
    if hi_s is None:
        hi_s = max(2.0 * st.l_h / budget_per_amp for st in stages)
    if beyond_loadline_per_amp(stages, hi_s) > budget_per_amp:
        return None
    lo = 0.0
    while hi_s - lo > 0.01e-9:
        mid = 0.5 * (lo + hi_s)
        if beyond_loadline_per_amp(stages, mid) <= budget_per_amp:
            hi_s = mid
        else:
            lo = mid
    return hi_s


def guardband_power_cost(guardband_v: float, vdd_v: float) -> float:
    """Dynamic power goes with V^2: holding the rail g volts higher at all
    times costs (1 + g/V)^2 - 1 of the dynamic power."""
    return (1.0 + guardband_v / vdd_v) ** 2 - 1.0


def ramp_work_cost(ramp_s: float, edges_per_second: float) -> float:
    """A linear wake ramp brings the lanes up evenly, so each edge loses half
    the ramp of full-die time: t_r / 2 per edge."""
    return ramp_s / 2.0 * edges_per_second


# --- the clock stretcher (nonlinear, sampled at the clock) ------------------

CLOCK_PERIOD_S = 0.5e-9  # illustrative: the detector decides every 0.5 ns (2 GHz)
STRETCH_TRIP_V = 0.020  # trip when the die is 20 mV below the demanded load line
STRETCH_HYST_V = 0.010  # hysteresis: start releasing only 10 mV above the trip
STRETCH_SPAN_S = 40e-6  # the regulator stage settles in about 20 us
STRETCH_FACTOR = 0.5  # a tripped detector halves the clock, and so the current


@functools.lru_cache(maxsize=16)
def _period_phi(key: tuple) -> tuple:
    stages = [_Stage(*row) for row in key]
    a = augmented(stages)
    return tuple(tuple(r) for r in expm([[v * CLOCK_PERIOD_S for v in row] for row in a]))


def stretch_run(stages, amps: float, mode: str, release_s: float = 0.0,
                span_s: float = STRETCH_SPAN_S) -> dict:
    """The die's demand steps from 0 to `amps` at t = 0 with a droop
    detector on the clock. Once per CLOCK_PERIOD_S the detector compares the
    die voltage with the load line of the demanded current (R_tot x amps):
    more than STRETCH_TRIP_V below it, the clock drops to STRETCH_FACTOR,
    and the die draws that fraction of the demand until the next decision.

    - "naive" restores the full clock at the first decision the voltage is
      back above the trip point;
    - "hysteresis" starts to restore only above trip + STRETCH_HYST_V, and
      then raises the clock in equal steps over release_s, holding while
      the voltage sits between the two thresholds and dropping straight
      back to STRETCH_FACTOR on a new trip.

    Between decisions the current is constant, so each period is advanced
    exactly by exp(A dt): the switching rule acts on the true voltage at the
    decision instants, not on an integration grid's estimate of it.

    Returns the worst sag beyond the demanded load line (volts), the number
    of trips, the time of the last change of clock (when it settled), the
    work lost (seconds of full clock), the share of the span the clock was
    below full, and (t, volts, clock) samples once per period."""
    if mode not in ("naive", "hysteresis"):
        raise ValueError(mode)
    phi = [list(r) for r in _period_phi(ladder_key(stages))]
    rt = r_total(stages)
    trip = -(rt * amps + STRETCH_TRIP_V)
    release_at = trip + (STRETCH_HYST_V if mode == "hysteresis" else 0.0)
    rise = (1.0 - STRETCH_FACTOR) / max(1, round(release_s / CLOCK_PERIOD_S))
    n = len(stages)
    y = [0.0] * (2 * n + 2)
    clock, tripped = 1.0, False
    t, worst, trips, last_change, lost, below = 0.0, 0.0, 0, 0.0, 0.0, 0.0
    samples: list[tuple[float, float, float]] = []
    steps = round(span_s / CLOCK_PERIOD_S)
    for k in range(steps):
        y[-1] = amps * clock
        v = die_voltage(stages, y)
        worst = max(worst, -v - rt * amps)
        before = clock
        if v < trip:
            if not tripped:
                trips += 1
            tripped = True
            clock = STRETCH_FACTOR
        elif clock < 1.0 and v > release_at:
            tripped = False
            clock = 1.0 if mode == "naive" else min(1.0, clock + rise)
        if clock != before:
            last_change = t
        samples.append((t, v, clock))
        y[-1] = amps * clock
        # the voltage right after the switch (the ESR passes a current step
        # straight to the die node) is part of the record too
        worst = max(worst, -die_voltage(stages, y) - rt * amps)
        lost += CLOCK_PERIOD_S * (1.0 - clock)
        if clock < 1.0:
            below += CLOCK_PERIOD_S
        y = mat_vec(phi, y)
        t = (k + 1) * CLOCK_PERIOD_S
    return {
        "worst_beyond_v": worst,
        "trips": trips,
        "settled_s": last_change,
        "lost_s": lost,
        "stretched_fraction": below / span_s,
        "samples": samples,
    }


# --- read-outs ------------------------------------------------------------------

EDGES_PER_SECOND = 1000.0  # illustrative: the rate a ramp's work cost is quoted at
TABLE_RAMPS_NS = (0.0, 10.0, 30.0, 100.0, 300.0, 1000.0, 3000.0, 10000.0)
WAVE_POINTS = 240
WAVE_SPAN_S = (0.1e-9, 100e-6)


def stage_infos(stages) -> list[StageInfo]:
    out = []
    for st in stages:
        nums = stage_numbers(st)
        out.append(StageInfo(name=st.name, l_h=st.l_h, r_ohm=st.r_ohm, c_f=st.c_f,
                             esr_ohm=st.esr_ohm, **nums))
    return out


def bound_per_amp(stages, ramp_s: float) -> float:
    """R_tot + max_k min(Z_k, 2 L_k / t_r): the load line plus the worst
    single-stage bound. A consistency check on the coupled ladder (its sag
    sits below it on every tested row), not a proof that it must."""
    return r_total(stages) + max(single_stage_bound(st, ramp_s) for st in stages)


def ramp_row(stages, vdd: float, tolerance: float, amps: float, ramp_ns: float) -> RampRow:
    ramp_s = ramp_ns * 1e-9
    peak = peak_sag_per_amp(stages, ramp_s) * amps
    beyond = peak - r_total(stages) * amps
    budget = tolerance * vdd - r_total(stages) * amps
    guard = max(0.0, beyond - budget)
    return RampRow(
        ramp_ns=ramp_ns,
        peak_sag_mv=peak * 1e3,
        beyond_loadline_mv=beyond * 1e3,
        bound_mv=bound_per_amp(stages, ramp_s) * amps * 1e3,
        guardband_mv=guard * 1e3,
        guardband_power_cost=guardband_power_cost(guard, vdd),
        ramp_work_cost=ramp_work_cost(ramp_s, EDGES_PER_SECOND),
    )


def wave_at(stages, ramp_s: float, times: list[float]) -> list[float]:
    """The die voltage per amp at the given times (step: the grid's exact
    samples, linearly interpolated; ramp: the superposition of S)."""
    ts, vs, ss = step_response(stages)
    if ramp_s > 0.0:
        return ramp_wave(stages, ramp_s, times)[1]
    out = []
    for t in times:
        j = min(len(ts) - 2, max(0, bisect.bisect_right(ts, t) - 1))
        x = (t - ts[j]) / (ts[j + 1] - ts[j])
        out.append(vs[j] + x * (vs[j + 1] - vs[j]))
    return out


def log_times() -> list[float]:
    lo, hi = WAVE_SPAN_S
    return [0.0] + [lo * (hi / lo) ** (i / (WAVE_POINTS - 1)) for i in range(WAVE_POINTS)]


def die_stage_release(stages, amps: float, vdd: float, tolerance: float) -> float:
    """The ramped release hysteresis mode uses: the die stage's own
    single-stage bound 2 L dI / budget (about 109 ns on the H100 ladder),
    so a restore never re-creates the edge it protects against."""
    budget = tolerance * vdd - r_total(stages) * amps
    if budget <= 0:
        return 0.0
    return 2.0 * stages[-1].l_h * amps / budget


@functools.lru_cache(maxsize=64)
def _stretch_cached(key: tuple, amps: float, mode: str, release_s: float) -> tuple:
    stages = [_Stage(*row) for row in key]
    r = stretch_run(stages, amps, mode, release_s)
    tail = [c for t, v, c in r["samples"] if t >= STRETCH_SPAN_S - 1e-6]
    settled = r["settled_s"]
    still = any(c != tail[0] for c in tail) or (tail and tail[-1] < 1.0)
    return (r["worst_beyond_v"], r["trips"], None if still else settled, r["lost_s"],
            r["stretched_fraction"], sum(tail) / len(tail))


def stretch_info(stages, amps: float, mode: str, release_s: float) -> StretchInfo:
    worst, trips, settled, lost, frac, tail = _stretch_cached(
        ladder_key(stages), round(amps, 9), mode, round(release_s, 15))
    return StretchInfo(
        mode=mode, release_ns=release_s * 1e9 if mode == "hysteresis" else 0.0,
        worst_beyond_loadline_mv=worst * 1e3, trips=trips,
        settled_ns=None if settled is None else settled * 1e9,
        span_ns=STRETCH_SPAN_S * 1e9, lost_ns=lost * 1e9,
        stretched_fraction=frac, mean_clock_last_us=tail,
    )


def analyze_pdn(pdn, trace, ramp_ns: float = 0.0, stretch: str = "off") -> PdnInfo:
    """Every power edge of a trace, priced from rest on the ladder (the
    trace's states are illustrative cycles, not nanoseconds, so each edge is
    taken as the first after a settled stretch). Linearity: one cached
    response per ramp scales to every edge."""
    stages, vdd, eps = pdn.stages, pdn.vdd_v, pdn.tolerance
    rt = r_total(stages)
    per_amp = peak_sag_per_amp(stages, ramp_ns * 1e-9)
    edges: list[PdnEdge] = []
    for i in range(1, len(trace)):
        dw = trace[i].power_watts - trace[i - 1].power_watts
        if dw == 0.0:
            continue
        amps = dw / vdd
        droop = per_amp * abs(amps)
        edges.append(PdnEdge(
            state=i, delta_w=dw, edge_amps=amps, droop_mv=droop * 1e3,
            droop_beyond_loadline_mv=(droop - rt * abs(amps)) * 1e3,
            guardband_needed_mv=max(0.0, droop - eps * vdd) * 1e3 if amps > 0 else 0.0,
        ))
    rises = [e for e in edges if e.edge_amps > 0]
    worst = max(rises, key=lambda e: (e.droop_mv, -e.state), default=None)
    amps = worst.edge_amps if worst else 0.0
    budget = eps * vdd - rt * amps
    safe = None
    if worst is not None:
        s = min_safe_ramp(stages, budget / amps)
        safe = None if s is None else s * 1e9
    guard = worst.guardband_needed_mv / 1e3 if worst else 0.0
    info = PdnInfo(
        vdd_v=vdd, tolerance=eps, r_total_ohm=rt, ramp_ns=ramp_ns,
        edges_per_second=EDGES_PER_SECOND, stages=stage_infos(stages), edges=edges,
        worst_state=worst.state if worst else None, worst_edge_amps=amps,
        worst_droop_mv=worst.droop_mv if worst else 0.0,
        worst_beyond_loadline_mv=worst.droop_beyond_loadline_mv if worst else 0.0,
        budget_mv=budget * 1e3, min_safe_ramp_ns=safe,
        guardband_needed_mv=guard * 1e3,
        guardband_power_cost=guardband_power_cost(guard, vdd),
        ramp_work_cost=ramp_work_cost(ramp_ns * 1e-9, EDGES_PER_SECOND),
    )
    if stretch != "off" and worst is not None:
        release = die_stage_release(stages, amps, vdd, eps) if stretch == "hysteresis" else 0.0
        info = info.model_copy(update={"stretch": stretch_info(stages, amps, stretch, release)})
    return info


def pdn_view(name: str, profile, pdn, ramp_ns: float, source: str) -> PdnView:
    """What if every lane woke at once: the full-die edge (lane_w x lanes)
    on the ladder, as a step and as a ramp of ramp_ns, with the table and
    both stretchers. A labelled what-if: no trace in the twin does this."""
    stages, vdd, eps = pdn.stages, pdn.vdd_v, pdn.tolerance
    rt = r_total(stages)
    watts = profile.power.lane_w * profile.total_cores()
    amps = watts / vdd
    budget = eps * vdd - rt * amps
    safe_s = min_safe_ramp(stages, budget / amps) if budget > 0 else None
    safe = None if safe_s is None else safe_s * 1e9
    ramps = sorted(set(TABLE_RAMPS_NS) | {round(ramp_ns, 3)} | ({round(safe, 3)} if safe else set()))
    times = log_times()
    v0 = [vdd + amps * v for v in wave_at(stages, ramp_ns * 1e-9, times)]
    vs = [vdd + amps * v for v in wave_at(stages, 0.0, times)]
    release = die_stage_release(stages, amps, vdd, eps)
    return PdnView(
        profile=name, vdd_v=vdd, tolerance=eps, v_min=vdd * (1 - eps), r_total_ohm=rt,
        target_impedance_ohm=eps * vdd / amps, full_die_watts=watts, edge_amps=amps,
        loadline_mv=rt * amps * 1e3, budget_mv=budget * 1e3, stages=stage_infos(stages),
        stage_bounds_ns=[2.0 * st.l_h * amps / budget * 1e9 if budget > 0 else 0.0 for st in stages],
        min_safe_ramp_ns=safe, ramp_ns=ramp_ns,
        wave=[WavePoint(t_ns=t * 1e9, v=v) for t, v in zip(times, v0)],
        step_wave=[WavePoint(t_ns=t * 1e9, v=v) for t, v in zip(times, vs)],
        table=[ramp_row(stages, vdd, eps, amps, r) for r in ramps],
        edges_per_second=EDGES_PER_SECOND,
        stretch=[stretch_info(stages, amps, "naive", 0.0),
                 stretch_info(stages, amps, "hysteresis", release)],
        source=source,
    )
