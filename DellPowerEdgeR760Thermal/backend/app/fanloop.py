"""Why the fans hunt (DCI-098): one scenario under each fan controller, and
what the integral loop's equations predict about its ringing.

Pure, like the engine: it runs the engine and does arithmetic on the
traces. ``POST /api/fanloop`` serves it; ``/api/simulate`` is untouched.
"""

from __future__ import annotations

from twinkit.fancontrol import (
    count_reversals,
    margins,
    real_pole_gain_bound,
    ring,
    ring_period,
    scheduled_gain,
)

from .constants import value as C
from .engine import DT, fan_loop, simulate, simulate_loop
from .leveling import L
from .models import (
    FanLoopPrediction,
    FanLoopRun,
    LoopMargin,
    Scenario,
)

CONTROLLERS = ("integral", "pi", "pi-fixed")

# The illustrative lags the margins are shown with: a 2 s sensor filter and
# a 3 s fan spin-up. Neither is a measured iDRAC figure.
SHOWN_LAGS = (2.0, 3.0)

#: A swing must exceed this (points of rpm) to count as a change of direction.
REVERSAL_THRESHOLD = 0.05
#: Fan speed within this many points of its final value counts as settled.
SETTLED_BAND = 1.0

NOTE = L(
    novice=(
        "The same run three times, with three ways of deciding the fan "
        "speed. The first is the one this simulator has always used: every "
        "second it adds the temperature error to the fan speed. That keeps "
        "adding even after the processor has started to cool, so the fans "
        "overshoot, then undershoot, and swing for minutes. The other two "
        "also react to how fast the error is changing, so they stop pushing "
        "in time. None of the three is Dell's real fan firmware, which is "
        "not published."
    ),
    standard=(
        "One scenario under three fan laws. The default adds kp × error to "
        "the speed every second: an integral controller, whose ringing "
        "decays by √(1 − DT/τ) per second whatever kp is. The PI adds a "
        "term on the change in error; its scheduled form picks its gain "
        "from the engine's own plant at the speed where the loop will "
        "settle, the fixed form uses one gain. The margins assume an "
        "illustrative 2 s sensor lag and 3 s fan lag. These are controllers "
        "for this model's plant, not a description of iDRAC firmware."
    ),
    expert=(
        "Integral (u += kp·e), scheduled PI (Kc = λ/ĝ(u*), Ti = τ) and fixed "
        "PI on one scenario. |λ| = √(1 − DT/τ) for the integral loop at any "
        "kp. Margins continuous-time, illustrative 2 s + 3 s lags. Not "
        "iDRAC's algorithm."
    ),
)


def _with_controller(scenario: Scenario, mode: str) -> Scenario:
    cfg = scenario.config.model_copy(update={"fan_controller": mode})
    return scenario.model_copy(update={"config": cfg})


def _run(trace, summary, mode: str) -> FanLoopRun:
    rpm = [s.fan_rpm_pct for s in trace]
    final = rpm[-1]
    settled = 0
    for s in trace:
        if abs(s.fan_rpm_pct - final) > SETTLED_BAND:
            settled = s.t
    return FanLoopRun(
        controller=mode,
        fan_rpm_pct=rpm,
        cpu_temp_c=[s.cpu_temp_c for s in trace],
        reversals=count_reversals(rpm, REVERSAL_THRESHOLD),
        fan_energy_kj=round(sum(s.fan_power_w for s in trace) * DT / 1000.0, 2),
        peak_cpu_c=max(s.cpu_temp_c for s in trace),
        throttle_s=summary.throttle_seconds,
        shutdown=summary.shutdown,
        settled_at_s=settled,
    )


def _margin(mode: str, gain: float, g: float, tau: float, lags: tuple[float, float]) -> LoopMargin:
    m = margins(mode, gain, g, tau, sensor_lag_s=lags[0], fan_lag_s=lags[1], dt=DT)
    gm = m["gain_margin_db"]
    return LoopMargin(
        controller=mode,
        lags="none" if lags == (0.0, 0.0) else f"{lags[0]:g} s + {lags[1]:g} s",
        gain=round(gain, 3),
        crossover_rad_s=round(m["crossover_rad_s"], 4),
        phase_margin_deg=round(m["phase_margin_deg"], 1),
        gain_margin_db=None if gm is None else round(gm, 1),
        stable=m["phase_margin_deg"] > 0 and (gm is None or gm > 0),
    )


def compare(scenario: Scenario) -> tuple[list[FanLoopRun], FanLoopPrediction]:
    """The scenario under each controller (its lags kept), and the integral
    loop's predicted ring at the integral run's last powered tick."""
    runs: list[FanLoopRun] = []
    loop_ticks = []
    integral_trace = []
    for mode in CONTROLLERS:
        sc = _with_controller(scenario, mode)
        if mode == "integral":
            trace, summary, loop_ticks = simulate_loop(sc)
            integral_trace = trace
        else:
            trace, _, summary = simulate(sc)
        runs.append(_run(trace, summary, mode))

    tick = loop_ticks[-1]
    tau = C("gpu_tau") if tick.owner == "gpu" else C("cpu_tau")
    kp = C("fan_kp")
    g = tick.g_here
    r = ring(kp, g, tau, DT)
    # Measured: from the last event (or the start) for as long as the
    # predicted envelope takes to fall to 2 %.
    start = max((e.at_s for e in scenario.events), default=0)
    end = start + r["settle_2pct_s"]
    window = [s for s in integral_trace if start <= s.t <= end]
    measured = ring_period([s.t for s in window], [s.fan_rpm_pct for s in window],
                           integral_trace[-1].fan_rpm_pct)
    loop = fan_loop(scenario.config.model_copy(update={"fan_controller": "pi"}))
    fixed = fan_loop(scenario.config.model_copy(update={"fan_controller": "pi-fixed"}))
    rows: list[LoopMargin] = []
    for lags in ((0.0, 0.0), SHOWN_LAGS):
        rows.append(_margin("integral", kp, g, tau, lags))
        rows.append(_margin("pi", scheduled_gain(loop, g), g, tau, lags))
        rows.append(_margin("pi-fixed", scheduled_gain(fixed, g), g, tau, lags))
    prediction = FanLoopPrediction(
        at_s=tick.t,
        fan_rpm_pct=integral_trace[-1].fan_rpm_pct,
        plant_gain_k_per_pct=round(g, 4),
        kp=kp,
        tau_s=tau,
        pole_modulus=round(r["modulus"], 4),
        period_s=None if r["period_s"] is None else round(r["period_s"], 2),
        damping_ratio=round(r["zeta"], 4),
        envelope_settle_s=round(r["settle_2pct_s"], 1),
        real_pole_gain_bound=round(real_pole_gain_bound(tau, DT), 5),
        measured_period_s=None if measured is None else round(measured, 2),
        margins=rows,
    )
    return runs, prediction
