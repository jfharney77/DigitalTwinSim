"""A load step on the rack loop, and four ways to run the pumps through it
(DCI-248). Pure: no FastAPI, no IO, no clock.

The bring-up trace shows three loaded steps with the flow already right. This
module asks what happens between them when the load arrives in a second: one
well-mixed lump of hot coolant and cold-plate copper, a pump that takes time
to change speed, and a return sensor a pipe-length downstream of the rack.

    C dx/dt   = Q(t) - c F x          x: rise above supply, K
    tau_p dF/dt = F_cmd - F            F: flow, L/min
    x_m(t)    = x at the instant the fluid now at the sensor left the rack

``spec_transient.md`` beside this component holds the derivation, the tuning
rule and the tables. ``tools/ir7000_step_tables.py`` computes the same
figures with no code from here (forward Euler, a bisected history), and
``tests/test_transient.py`` compares the two.

Read 2026-12-19: the SIMC PI rule and the half rule,
https://folk.ntnu.no/skoge/publications/2003/tuningPID/finalpaper.pdf
pump power as the cube of speed at constant efficiency,
https://en.wikipedia.org/wiki/Affinity_laws
and copper's specific heat,
https://en.wikipedia.org/wiki/Table_of_specific_heat_capacities

Nothing here describes Dell's controller. Dell publishes no loop volume,
sensor position, pump dynamics or control law for the IR7000; every figure
below that is not the twin's own load and flow or the shared coolant table is
an estimate, and is served labelled as one.
"""

from __future__ import annotations

import math
from collections import deque
from typing import NamedTuple, Optional

from .looprise import COOLANT_W_PER_LPM_K_EXACT

# --- The twin's own figures ------------------------------------------------------

#: The engine's three loaded steps, (W, L/min). tests/test_transient.py holds
#: them to the trace.
TWIN_STEPS = ((60_000.0, 90.0), (150_000.0, 225.0), (264_000.0, 395.0))

#: Handbook specific heat of copper near room temperature, J/(kg.K).
COPPER_J_PER_KG_K = 385.0


class LoopConstants(NamedTuple):
    """Everything the model needs beyond the load and flow. ``w_per_lpm_k``
    is the shared coolant table's; the rest are estimates."""

    w_per_lpm_k: float = COOLANT_W_PER_LPM_K_EXACT
    hot_litres: float = 40.0        # coolant in the IT branches and plates
    copper_kg: float = 55.0         # cold-plate copper that warms with it
    capacity_scale: float = 1.0     # sensitivity runs only
    pipe_litres: float = 8.0        # rack outlet to the return sensor
    pump_lag_s: float = 2.0         # first-order pump and drive response
    flow_min_lpm: float = 40.0
    flow_max_lpm: float = 450.0
    set_point_k: float = 10.0
    limit_k: float = 15.0
    settle_band_k: float = 0.5
    ramp_s: float = 1.0             # how long the load takes to step
    step_at_s: float = 10.0
    duration_s: float = 300.0

    @property
    def capacity_j_per_k(self) -> float:
        """Heat capacity of the lump: the hot coolant plus the copper."""
        coolant = self.hot_litres * self.w_per_lpm_k * 60.0
        return self.capacity_scale * (coolant + self.copper_kg * COPPER_J_PER_KG_K)


DEFAULT = LoopConstants()

HOLD = "hold"
PI_LIGHT = "pi-light"
PI_FULL = "pi-full"
FEEDFORWARD = "feedforward"
FULL = "full"
STRATEGIES = (HOLD, PI_LIGHT, PI_FULL, FEEDFORWARD, FULL)

#: The step the panel plays, and the small one that shows the ringing.
CASE_FULL = "full"
CASE_LIGHT = "light"
CASES = {CASE_FULL: TWIN_STEPS[2][0], CASE_LIGHT: 75_000.0}

#: Telemetry delays the panel offers, seconds.
TELEMETRY_DELAYS_S = (0.1, 0.5, 1.0, 2.0, 5.0)
DEFAULT_DELAY_S = 1.0

DT_S = 0.01
SAMPLE_EVERY = 100  # one served sample a second


class Tuning(NamedTuple):
    """The loop linearised around one operating point, and its SIMC PI."""

    q_w: float
    flow_lpm: float
    rise_k: float
    gain_k_per_lpm: float   # magnitude; more flow lowers the rise
    tau_s: float
    pipe_dead_s: float
    dead_s: float           # pipe dead time plus half the pump lag
    tau1_s: float           # tau plus the other half
    kc_lpm_per_k: float
    ti_s: float


def simc(q_w: float, flow_lpm: float, k: LoopConstants = DEFAULT) -> Tuning:
    """Skogestad's SIMC PI rule for a first-order process with dead time,
    with the closed-loop time constant set equal to the dead time and the
    pump lag split by the half rule."""
    c = k.w_per_lpm_k
    gain = q_w / (c * flow_lpm * flow_lpm)
    tau = k.capacity_j_per_k / (c * flow_lpm)
    pipe = 60.0 * k.pipe_litres / flow_lpm
    dead = pipe + k.pump_lag_s / 2.0
    tau1 = tau + k.pump_lag_s / 2.0
    return Tuning(
        q_w=q_w,
        flow_lpm=flow_lpm,
        rise_k=q_w / (c * flow_lpm),
        gain_k_per_lpm=gain,
        tau_s=tau,
        pipe_dead_s=pipe,
        dead_s=dead,
        tau1_s=tau1,
        kc_lpm_per_k=tau1 / (gain * (dead + dead)),
        ti_s=min(tau1, 4.0 * (dead + dead)),
    )


class Sample(NamedTuple):
    t: float
    q_w: float
    flow_lpm: float
    rise_k: float
    measured_rise_k: float


class StepRun(NamedTuple):
    strategy: str
    samples: tuple[Sample, ...]
    peak_rise_k: float
    peak_at_s: float
    seconds_above_limit: float
    #: Seconds from the start of the step until the rise stays within the
    #: band around the set point; None if it is still outside at the end.
    settle_seconds: Optional[float]
    final_rise_k: float
    heads_for_k: float
    flow_before_lpm: float
    flow_after_lpm: float
    #: Pump power before the step as a fraction of full-flow pump power,
    #: by the affinity laws (power as the cube of flow).
    pump_power_ratio_before: float
    #: (heat in - heat out - heat stored) / heat in, over the run.
    energy_residual: float
    kc_lpm_per_k: float
    ti_s: float


def simulate_step(
    strategy: str,
    q0: float = TWIN_STEPS[0][0],
    q1: float = TWIN_STEPS[2][0],
    ramp_s: Optional[float] = None,
    tel_delay_s: float = DEFAULT_DELAY_S,
    k: LoopConstants = DEFAULT,
    trim: bool = True,
) -> StepRun:
    """One load step from ``q0`` to ``q1`` watts under one pump strategy.

    Each 10 ms step holds the pump command and integrates the pump lag and
    the heat balance exactly for it, with the flow at its mean over the step.
    """
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown strategy {strategy!r}")
    c = k.w_per_lpm_k
    cap = k.capacity_j_per_k
    ramp = k.ramp_s if ramp_s is None else ramp_s
    t0 = k.step_at_s
    (qa, fa), _, (qc, fc) = TWIN_STEPS

    def heat(at: float) -> float:
        if at <= t0:
            return q0
        if ramp <= 0 or at >= t0 + ramp:
            return q1
        return q0 + (q1 - q0) * (at - t0) / ramp

    kc = ti = 0.0
    if strategy == HOLD:
        flow = fa
    elif strategy == FULL:
        flow = fc
    else:
        flow = q0 / (c * k.set_point_k)
        tuned = simc(qc, fc, k) if strategy == PI_FULL else simc(qa, fa, k)
        kc, ti = tuned.kc_lpm_per_k, tuned.ti_s
    bias = flow_before = flow
    x = x_before = q0 / (c * flow)

    pump_keep = math.exp(-DT_S / k.pump_lag_s)
    pump_mean = k.pump_lag_s / DT_S * (1.0 - pump_keep)

    parcels: deque[tuple[float, float]] = deque()  # (litres pumped, rise) at the outlet
    vol = 0.0
    integ = 0.0
    peak, peak_at, above = x, 0.0, 0.0
    last_out: Optional[float] = None
    heat_in = heat_out = 0.0
    samples: list[Sample] = []
    steps = int(round(k.duration_s / DT_S))
    seen = x_before
    for i in range(steps + 1):
        now = i * DT_S
        parcels.append((vol, x))
        want = vol - k.pipe_litres
        if want > 0.0:
            while len(parcels) > 1 and parcels[1][0] <= want:
                parcels.popleft()
            (v0, x0) = parcels[0]
            if len(parcels) > 1 and parcels[1][0] > v0:
                (v1, x1) = parcels[1]
                seen = x0 + (x1 - x0) * (want - v0) / (v1 - v0)
            else:
                seen = x0
        if now >= t0:
            if x > peak:
                peak, peak_at = x, now
            if abs(x - k.set_point_k) > k.settle_band_k:
                last_out = now
        if i % SAMPLE_EVERY == 0:
            samples.append(Sample(now, heat(now), flow, x, seen))
        if i == steps:
            break
        if now >= t0 and x > k.limit_k:
            above += DT_S

        if strategy in (HOLD, FULL):
            cmd = bias
        else:
            err = seen - k.set_point_k
            base = bias
            if strategy == FEEDFORWARD:
                base = heat(now - tel_delay_s) / (c * k.set_point_k)
            raw = base
            if trim or strategy != FEEDFORWARD:
                raw += kc * (err + integ / ti)
            cmd = min(k.flow_max_lpm, max(k.flow_min_lpm, raw))
            # Anti-windup: stop integrating while the command is on a stop
            # and the error would push it further.
            pinned = (raw > k.flow_max_lpm and err > 0) or (raw < k.flow_min_lpm and err < 0)
            if not pinned:
                integ += err * DT_S

        flow_mean = cmd + (flow - cmd) * pump_mean
        q_mid = heat(now + DT_S / 2.0)
        target = q_mid / (c * flow_mean)
        x_next = target + (x - target) * math.exp(-c * flow_mean * DT_S / cap)
        heat_in += q_mid * DT_S
        heat_out += c * flow_mean * (x + x_next) / 2.0 * DT_S
        vol += flow_mean / 60.0 * DT_S
        flow = cmd + (flow - cmd) * pump_keep
        x = x_next

    if last_out is None:
        settle: Optional[float] = 0.0
    elif last_out >= k.duration_s - 10.0:
        settle = None
    else:
        settle = last_out + DT_S - t0
    return StepRun(
        strategy=strategy,
        samples=tuple(samples),
        peak_rise_k=peak,
        peak_at_s=peak_at,
        seconds_above_limit=above,
        settle_seconds=settle,
        final_rise_k=x,
        heads_for_k=q1 / (c * flow) if strategy in (HOLD, FULL) else k.set_point_k,
        flow_before_lpm=flow_before,
        flow_after_lpm=flow,
        pump_power_ratio_before=(flow_before / fc) ** 3,
        energy_residual=(heat_in - heat_out - cap * (x - x_before)) / heat_in,
        kc_lpm_per_k=kc,
        ti_s=ti,
    )


# --- Two results that need no simulation ----------------------------------------


def held_flow_rise(t_after_ramp_s: float, k: LoopConstants = DEFAULT) -> float:
    """The rise with the flow held at the pre-step 90 L/min, ``t`` seconds
    after the load has finished stepping, in closed form: an exponential
    approach to Q1/(cF) from where the ramp left it."""
    (qa, fa), _, (qc, _fc) = TWIN_STEPS
    c, cap = k.w_per_lpm_k, k.capacity_j_per_k
    tau = cap / (c * fa)
    start, end = qa / (c * fa), qc / (c * fa)
    r = k.ramp_s
    # During a linear ramp the forced response is a ramp lagging by tau.
    slope = (end - start) / r
    at_ramp_end = start + slope * (r - tau * (1.0 - math.exp(-r / tau)))
    return end + (at_ramp_end - end) * math.exp(-t_after_ramp_s / tau)


def dead_time_growth_k(k: LoopConstants = DEFAULT) -> tuple[float, float]:
    """How far the rise climbs before the return sensor can see anything:
    (straight-line bound, exact). No feedback tuning can act sooner."""
    (qa, fa), _, (qc, _fc) = TWIN_STEPS
    c, cap = k.w_per_lpm_k, k.capacity_j_per_k
    dead = 60.0 * k.pipe_litres / fa
    tau = cap / (c * fa)
    line = (qc - qa) / cap * dead
    exact = (qc - qa) / (c * fa) * (1.0 - math.exp(-dead / tau))
    return line, exact


def feedforward_lag_bound_k(k: LoopConstants = DEFAULT) -> float:
    """Upper bound on the feedforward overshoot with instant telemetry:
    the missing heat removal while the pump catches up, as if the lag were a
    pure delay."""
    return (TWIN_STEPS[2][0] - TWIN_STEPS[0][0]) * k.pump_lag_s / k.capacity_j_per_k
