"""DCI-001: a die thermal network with leakage and a throttling governor.

Pure like engine.py: no IO, no clock, no randomness; same inputs, same run.

The network (two lumped nodes; derivation and every constant's reasoning in
the README section "Die temperature (DCI-001)"):

    C_d dT_d/dt = P(T_d, f) - (T_d - T_s) / R_ds          die (+ package)
    C_s dT_s/dt = (T_d - T_s) / R_ds - (T_s - T_a) / R_sa  heatsink or cold plate

with heat input

    P(T, f) = idle_w (1 - leak_fraction)                     dynamic idle
            + leak_fraction idle_w 2^((T - t_ref) / doubling)  leakage
            + lane_w L u_c(f) f^3                            arithmetic
            + byte_w B u_m(f)                                memory traffic

L lanes, B bytes per cycle (spec_25's constants). u_c and u_m are the
fractions of a kernel's time the lanes compute and the memory streams, from
the die-level books analyze() already keeps (load and compute cycles); the
lanes' cycles stretch by 1/f at clock factor f and their power scales as
f V^2 with the voltage tracking the clock (an estimate: f^3). The memory
clock is not throttled.

Time. One kernel lasts microseconds in reality and its power swings within
it, but the die's thermal time constant (R_ds C_d) is seconds: the die only
sees the kernel's average power, so the run is the same kernel back to back,
sampled once per declared second (`SAMPLE_SECONDS`), integrated in substeps
of `SUBSTEP_SECONDS` with backward Euler (A-stable for the linear part; the
leakage term is Newton-linearised inside each step). Nothing is compressed:
the seconds on the strip are thermal seconds. The drawn trace stays one
kernel, whose temperature would change by well under a millikelvin.

The governor acts every substep: above t_throttle it multiplies the clock by
CLOCK_DOWN (to the floor at most), below t_throttle - hysteresis it adds
CLOCK_UP (to 1), and in the band it holds.
"""

from __future__ import annotations

import math

from .engine import _load_bytes, effective_tile_size, resolve_dims
from .models import DTYPE_BITS, GpuProfile, Summary, ThermalInfo, ThermalSample, Workload

SAMPLE_SECONDS = 1.0
SUBSTEP_SECONDS = 0.05
NEWTON_ITERATIONS = 4
CLOCK_DOWN = 0.9  # per substep above the limit (estimate: a fast governor)
CLOCK_UP = 0.02  # per substep below the band (estimate: a cautious recovery)


def leak_watts(thermal, idle_w: float, t: float) -> float:
    return thermal.leak_fraction * idle_w * 2.0 ** ((t - thermal.t_ref) / thermal.leak_doubling_k)


def leak_slope(thermal, idle_w: float, t: float) -> float:
    return leak_watts(thermal, idle_w, t) * math.log(2.0) / thermal.leak_doubling_k


def kernel_cycles(load: int, compute: int, first_load: int, pipelined: bool, f: float) -> float:
    """One kernel's cycles at clock factor f: serial is L + C/f; double
    buffering overlaps all but the first load (engine.analyze's form)."""
    c = compute / f
    if pipelined:
        return first_load + max(c, load - first_load)
    return load + c


def duty(load: int, compute: int, first_load: int, pipelined: bool, f: float) -> tuple[float, float]:
    """(u_c, u_m): the fractions of a kernel's time the lanes compute and the
    memory streams, at clock factor f."""
    total = kernel_cycles(load, compute, first_load, pipelined, f)
    return (compute / f) / total, load / total


def heat_watts(power, thermal, lanes: int, bpc: int, books, f: float, t_die: float) -> tuple[float, float]:
    """(P at t_die, dP/dT) for the kernel running back to back at clock f."""
    load, compute, first_load, pipelined = books
    u_c, u_m = duty(load, compute, first_load, pipelined, f)
    fixed = (
        power.idle_w * (1.0 - thermal.leak_fraction)
        + power.lane_w * lanes * u_c * f**3
        + power.byte_w * bpc * u_m
    )
    return fixed + leak_watts(thermal, power.idle_w, t_die), leak_slope(thermal, power.idle_w, t_die)


def step(thermal, t_d0: float, t_s0: float, dt: float, heat) -> tuple[float, float, float]:
    """One backward-Euler step of the two-node network. `heat(T)` returns
    (P, dP/dT). Returns (T_d, T_s, P booked): the booked P is the
    linearisation actually solved, so the step's energy books close exactly:
    P dt = C_d dT_d + C_s dT_s + (T_s - T_a) / R_sa dt."""
    g1, g2 = 1.0 / thermal.r_ds, 1.0 / thermal.r_sa
    cd, cs = thermal.c_die / dt, thermal.c_sink / dt
    ta = thermal.t_ambient
    t_star = t_d0
    t_d, t_s, booked = t_d0, t_s0, 0.0
    for _ in range(NEWTON_ITERATIONS):
        p, dp = heat(t_star)
        a11, a12 = cd + g1 - dp, -g1
        a21, a22 = -g1, cs + g1 + g2
        b1 = cd * t_d0 + p - dp * t_star
        b2 = cs * t_s0 + g2 * ta
        det = a11 * a22 - a12 * a21
        t_d = (b1 * a22 - a12 * b2) / det
        t_s = (a11 * b2 - a21 * b1) / det
        booked = p + dp * (t_d - t_star)
        t_star = t_d
    return t_d, t_s, booked


def run(power, thermal, lanes: int, bpc: int, books, seconds: int, governor: bool = True):
    """The kernel back to back for `seconds`, from ambient. Returns one dict
    per sample plus the run's books."""
    t_d = t_s = thermal.t_ambient
    f = 1.0
    t_full = kernel_cycles(*books[:3], books[3], 1.0)
    samples = []
    e_in = e_out = e_leak = 0.0
    throttled_time = 0.0
    above_streak = worst_streak = 0
    peak = t_d
    n_sub = round(SAMPLE_SECONDS / SUBSTEP_SECONDS)
    t_d_start, t_s_start = t_d, t_s
    for i in range(seconds):
        work = 0.0
        for _ in range(n_sub):
            def heat(t, f=f):
                return heat_watts(power, thermal, lanes, bpc, books, f, t)
            t_d, t_s, p_in = step(thermal, t_d, t_s, SUBSTEP_SECONDS, heat)
            e_in += p_in * SUBSTEP_SECONDS
            e_out += (t_s - thermal.t_ambient) / thermal.r_sa * SUBSTEP_SECONDS
            e_leak += leak_watts(thermal, power.idle_w, t_d) * SUBSTEP_SECONDS
            work += t_full / kernel_cycles(*books[:3], books[3], f)
            if f < 1.0:
                throttled_time += SUBSTEP_SECONDS
            peak = max(peak, t_d)
            above = t_d > thermal.t_throttle + thermal.hysteresis
            above_streak = above_streak + 1 if above else 0
            worst_streak = max(worst_streak, above_streak)
            if governor:
                if t_d > thermal.t_throttle:
                    f = max(thermal.clock_floor, f * CLOCK_DOWN)
                elif t_d < thermal.t_throttle - thermal.hysteresis:
                    f = min(1.0, f + CLOCK_UP)
        p_now, _ = heat_watts(power, thermal, lanes, bpc, books, f, t_d)
        samples.append({
            "t": (i + 1) * SAMPLE_SECONDS,
            "t_die": t_d,
            "t_sink": t_s,
            "power_w": p_now,
            "leak_w": leak_watts(thermal, power.idle_w, t_d),
            "clock": f,
            "throughput": work / n_sub,  # mean over the substeps
        })
    stored = thermal.c_die * (t_d - t_d_start) + thermal.c_sink * (t_s - t_s_start)
    return samples, {
        "energy_in": e_in, "energy_out": e_out, "stored": stored,
        "leak_energy": e_leak, "throttled_time": throttled_time,
        "peak": peak, "worst_streak": worst_streak,
    }


def steady_die_temp(power, thermal, lanes: int, bpc: int, books, f: float = 1.0) -> float | None:
    """The fixed point T = T_a + (R_ds + R_sa) P(T, f) with no governor, by
    bisection; None if leakage outruns the cooler (thermal runaway: no fixed
    point below 200 C)."""
    r = thermal.r_ds + thermal.r_sa

    def g(t):
        return thermal.t_ambient + r * heat_watts(power, thermal, lanes, bpc, books, f, t)[0] - t

    # The first crossing above ambient is the stable fixed point; leakage's
    # exponential makes a second, unstable one further up.
    lo = thermal.t_ambient
    while g(lo + 1.0) > 0:
        lo += 1.0
        if lo > 200.0:
            return None
    hi = lo + 1.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if g(mid) > 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def books_for(profile: GpuProfile, workload: Workload, summary: Summary):
    """(load, compute, first_load, pipelined) for one kernel, from the
    die-level books analyze() keeps. The load side includes bank-conflict
    replays; the first load is the first tile pair's bytes (the prologue
    double buffering cannot hide)."""
    m_dim, k_dim, n = resolve_dims(workload)
    t = effective_tile_size(max(m_dim, k_dim, n), workload.tile_size)
    first = _load_bytes(0, min(t, m_dim), 0, min(t, n), 0, min(t, k_dim),
                        DTYPE_BITS[workload.dtype])
    first_load = max(1, math.ceil(first / profile.bandwidth.bytes_per_cycle))
    load = summary.serial_cycles - summary.compute_cycles_total
    return load, summary.compute_cycles_total, min(first_load, load), workload.double_buffer


def analyze_thermal(profile: GpuProfile, workload: Workload, summary: Summary) -> ThermalInfo:
    thermal = profile.thermal
    if workload.ambient_c is not None:
        thermal = thermal.model_copy(update={"t_ambient": workload.ambient_c})
    lanes = profile.total_cores()
    bpc = profile.bandwidth.bytes_per_cycle
    books = books_for(profile, workload, summary)
    samples, b = run(profile.power, thermal, lanes, bpc, books, workload.thermal_seconds)
    quarter = samples[-max(1, len(samples) // 4):]
    u_c, u_m = duty(*books[:3], books[3], 1.0)
    wear = None
    if workload.wear:
        # DCI-133: the silicon wear ledger over this run's own samples. A
        # local import: wearout builds on this module's heat model.
        from .wearout import ledger

        wear = ledger(profile, books, samples, SAMPLE_SECONDS, thermal.t_ambient,
                      workload.design_life_years)
    return ThermalInfo(
        wear=wear,
        cooling=thermal.cooling,
        seconds=workload.thermal_seconds,
        sample_seconds=SAMPLE_SECONDS,
        substep_seconds=SUBSTEP_SECONDS,
        t_ambient=thermal.t_ambient,
        t_throttle=thermal.t_throttle,
        hysteresis=thermal.hysteresis,
        clock_floor=thermal.clock_floor,
        r_total=thermal.r_ds + thermal.r_sa,
        tau_die_s=thermal.r_ds * thermal.c_die,
        tau_sink_s=thermal.r_sa * thermal.c_sink,
        duty_compute=u_c,
        duty_memory=u_m,
        steady_t_die=steady_die_temp(profile.power, thermal, lanes, bpc, books),
        peak_t_die=b["peak"],
        throttled_fraction=b["throttled_time"] / workload.thermal_seconds,
        leak_energy_joules=b["leak_energy"],
        energy_in_joules=b["energy_in"],
        energy_out_joules=b["energy_out"],
        stored_joules=b["stored"],
        balance_error=(b["energy_in"] - b["energy_out"] - b["stored"]) / b["energy_in"],
        sustained_vs_burst=sum(x["throughput"] for x in quarter) / len(quarter),
        samples=[ThermalSample(**{k: round(v, 4) for k, v in x.items()}) for x in samples],
    )
