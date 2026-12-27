"""The "Load step" page: what ``app/transient.py`` computes, shaped for the
wire, and the page's own prose at five reading levels (DCI-248). Pure.

Two answers:

* ``transient_response(strategy, delay, case)``: one run, a sample a second.
* ``loadstep_response()``: the constants with where each came from, the
  tuning table, every strategy's summary, the telemetry-delay sweep, the
  small-step check, the sensitivity runs and the hand checks.

Served numbers are rounded here so a digest of the answer does not depend on
the last bit of an exponential.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal, Optional

from twinkit.models import CamelModel

from . import transient as T
from .leveling import L
from .looprise import COOLANT_DESIGN_TEMP_C

Origin = Literal["twin", "table", "handbook", "estimate"]


class TransientSample(CamelModel):
    t: float
    heat_watts: float
    flow_lpm: float
    rise_k: float
    measured_rise_k: float


class StepSummary(CamelModel):
    strategy: str
    peak_rise_k: float
    peak_at_s: float
    seconds_above_limit: float
    # None: still outside the band when the run ends.
    settle_seconds: Optional[float]
    final_rise_k: float
    heads_for_k: float
    flow_before_lpm: float
    flow_after_lpm: float
    # Full-flow pump power is this many times the pump power before the step.
    pump_power_one_in: float


class TransientResponse(CamelModel):
    strategy: str
    case: str
    telemetry_delay_s: float
    from_watts: float
    to_watts: float
    set_point_k: float
    limit_k: float
    samples: list[TransientSample]
    summary: StepSummary


class LoopConstant(CamelModel):
    id: str
    label: str
    value: float
    unit: str
    origin: Origin
    note: str


class TuningRow(CamelModel):
    load_watts: float
    flow_lpm: float
    gain_k_per_lpm: float
    tau_s: float
    pipe_dead_s: float
    dead_s: float
    lag_plus_tau_s: float
    kc_lpm_per_k: float
    ti_s: float


class DelayRow(CamelModel):
    delay_s: float
    summary: StepSummary


class SensitivityRow(CamelModel):
    id: str
    label: str
    capacity_kj_per_k: float
    feedback: StepSummary
    feedback_full: StepSummary
    feedforward: StepSummary


class HandChecks(CamelModel):
    held_flow_heads_for_k: float
    pipe_dead_s: float
    dead_time_growth_line_k: float
    dead_time_growth_exact_k: float
    feedforward_lag_bound_k: float
    feedforward_no_delay_no_trim_overshoot_k: float


class StrategyCopy(CamelModel):
    id: str
    name: str
    note: str


class CaseCopy(CamelModel):
    id: str
    name: str
    from_watts: float
    to_watts: float


class LoadStepCopy(CamelModel):
    intro: str
    caveat: str
    strategies: list[StrategyCopy]


class LoadStepResponse(CamelModel):
    page_copy: LoadStepCopy
    cases: list[CaseCopy]
    delays_s: list[float]
    default_delay_s: float
    set_point_k: float
    limit_k: float
    constants: list[LoopConstant]
    tuning: list[TuningRow]
    comparison: list[StepSummary]
    delay_sweep: list[DelayRow]
    light_load: list[StepSummary]
    sensitivity: list[SensitivityRow]
    feedback_crossings: int
    feedback_full_crossings: int
    feedforward_crossings: int
    checks: HandChecks


def summary(run: T.StepRun) -> StepSummary:
    return StepSummary(
        strategy=run.strategy,
        peak_rise_k=round(run.peak_rise_k, 2),
        peak_at_s=round(run.peak_at_s, 1),
        seconds_above_limit=round(run.seconds_above_limit, 1),
        settle_seconds=None if run.settle_seconds is None else round(run.settle_seconds, 1),
        final_rise_k=round(run.final_rise_k, 2),
        heads_for_k=round(run.heads_for_k, 2),
        flow_before_lpm=round(run.flow_before_lpm, 1),
        flow_after_lpm=round(run.flow_after_lpm, 1),
        pump_power_one_in=round(1.0 / run.pump_power_ratio_before, 1),
    )


@lru_cache(maxsize=None)
def transient_response(strategy: str, delay_s: float, case: str) -> TransientResponse:
    q0 = T.TWIN_STEPS[0][0]
    q1 = T.CASES[case]
    run = T.simulate_step(strategy, q0=q0, q1=q1, tel_delay_s=delay_s)
    return TransientResponse(
        strategy=strategy,
        case=case,
        telemetry_delay_s=delay_s,
        from_watts=q0,
        to_watts=q1,
        set_point_k=T.DEFAULT.set_point_k,
        limit_k=T.DEFAULT.limit_k,
        samples=[
            TransientSample(
                t=round(s.t, 2),
                heat_watts=round(s.q_w, 1),
                flow_lpm=round(s.flow_lpm, 2),
                rise_k=round(s.rise_k, 3),
                measured_rise_k=round(s.measured_rise_k, 3),
            )
            for s in run.samples
        ],
        summary=summary(run),
    )


#: The sensitivity runs: one estimate moved at a time, half and double.
SENSITIVITY = (
    ("capacity-half", "Heat capacity halved", {"capacity_scale": 0.5}),
    ("capacity-double", "Heat capacity doubled", {"capacity_scale": 2.0}),
    ("pipe-4", "Pipe to the sensor 4 L", {"pipe_litres": 4.0}),
    ("pipe-16", "Pipe to the sensor 16 L", {"pipe_litres": 16.0}),
    ("lag-short", "Pump lag 0.5 s", {"pump_lag_s": 0.5}),
    ("lag-long", "Pump lag 5 s", {"pump_lag_s": 5.0}),
)

_K = T.DEFAULT

CONSTANTS = [
    LoopConstant(
        id="coolant", label="Heat carried per L/min per kelvin",
        value=round(_K.w_per_lpm_k, 2), unit="W", origin="table",
        note=(
            "Dow's table for 30 % propylene glycol by volume at "
            f"{COOLANT_DESIGN_TEMP_C:g} °C, from the shared coolant table. "
            "It stands in for PG25."
        ),
    ),
    LoopConstant(
        id="load-before", label="Load before the step", value=T.TWIN_STEPS[0][0],
        unit="W", origin="twin", note="The bring-up trace's first loaded step.",
    ),
    LoopConstant(
        id="load-after", label="Load after the step", value=T.TWIN_STEPS[2][0],
        unit="W", origin="twin", note="The bring-up trace's steady step.",
    ),
    LoopConstant(
        id="flow-before", label="Flow at the first loaded step", value=T.TWIN_STEPS[0][1],
        unit="L/min", origin="twin", note="The bring-up trace.",
    ),
    LoopConstant(
        id="flow-full", label="Flow at full load", value=T.TWIN_STEPS[2][1],
        unit="L/min", origin="twin", note="The bring-up trace.",
    ),
    LoopConstant(
        id="hot-volume", label="Coolant in the IT branches and plates", value=_K.hot_litres,
        unit="L", origin="estimate", note="Dell publishes no loop volume.",
    ),
    LoopConstant(
        id="copper", label="Cold-plate copper that warms with it", value=_K.copper_kg,
        unit="kg", origin="estimate", note="Dell publishes no plate mass.",
    ),
    LoopConstant(
        id="copper-cp", label="Specific heat of copper", value=T.COPPER_J_PER_KG_K,
        unit="J/(kg·K)", origin="handbook", note="The usual room-temperature figure.",
    ),
    LoopConstant(
        id="capacity", label="Heat capacity of the hot lump", value=round(_K.capacity_j_per_k / 1000, 2),
        unit="kJ/K", origin="estimate", note="The coolant volume and the copper above, added.",
    ),
    LoopConstant(
        id="pipe", label="Pipe from the rack outlet to the return sensor", value=_K.pipe_litres,
        unit="L", origin="estimate", note="Dell publishes no sensor position.",
    ),
    LoopConstant(
        id="pump-lag", label="Pump response, first-order lag", value=_K.pump_lag_s,
        unit="s", origin="estimate", note="Dell publishes no pump dynamics.",
    ),
    LoopConstant(
        id="flow-min", label="Lowest flow the controller may ask for", value=_K.flow_min_lpm,
        unit="L/min", origin="estimate", note="",
    ),
    LoopConstant(
        id="flow-max", label="Highest flow the controller may ask for", value=_K.flow_max_lpm,
        unit="L/min", origin="estimate", note="",
    ),
    LoopConstant(
        id="set-point", label="Rise the controller holds", value=_K.set_point_k,
        unit="K", origin="estimate", note="The bring-up trace's flows give about this rise.",
    ),
    LoopConstant(
        id="limit", label="Rise treated as the limit", value=_K.limit_k,
        unit="K", origin="estimate", note="A line to measure against, not a Dell figure.",
    ),
    LoopConstant(
        id="ramp", label="Time the load takes to step", value=_K.ramp_s,
        unit="s", origin="estimate", note="",
    ),
]

STRATEGY_NAMES = {
    T.HOLD: "Flow held",
    T.PI_LIGHT: "Feedback, tuned at 60 kW",
    T.PI_FULL: "Feedback, tuned at 264 kW",
    T.FEEDFORWARD: "Feedforward plus trim",
    T.FULL: "Full flow always",
}

COPY = LoadStepCopy(
    intro=L(
        novice=(
            "The bring-up page shows the rack at three loads, and each time the "
            "pumps are already moving the right amount of liquid. Real work does "
            "not arrive that politely. A training job can take a rack from a "
            "quarter of its power, or less, to all of it in about a second. This page "
            "plays that one second and the minutes after it, five times, with "
            "five different rules for the pumps. The line to watch is how much "
            "warmer the liquid comes back than it went in. Ten degrees is the "
            "target and fifteen is the line it should not cross. Pick a rule and "
            "see whether it does."
        ),
        plain=(
            "On the bring-up page the flow is right at each of the three loads. "
            "This page is about getting from one to the next. The load jumps "
            "from 60 to 264 kW in one second, as it can when a training job "
            "starts, and five pump rules are played through the same jump. The "
            "curve is the rise: how much warmer the coolant returns than it was "
            "supplied. The rules aim for 10 K and are judged against a 15 K "
            "line. Pick one and compare."
        ),
        standard=(
            "The bring-up trace has the flow right at every loaded step. This "
            "page plays the step between them: 60 to 264 kW in one second, the "
            "way a training job can start, under five ways of running the "
            "pumps. The curve is the coolant's rise from supply to return, held "
            "to a 10 K set point and judged against a 15 K limit."
        ),
        technical=(
            "A 60 to 264 kW step in 1 s on a one-lump model of the rack loop: "
            "first-order pump lag, plug-flow transport delay to the return "
            "sensor, set point 10 K, limit 15 K. Five pump strategies, same "
            "disturbance; the PI settings are SIMC with the half rule."
        ),
        expert=(
            "60 to 264 kW in 1 s; one lump, pump lag, transport delay; SIMC PI "
            "against feedforward. Set point 10 K, limit 15 K."
        ),
    ),
    caveat=L(
        novice=(
            "Read the shape, not the decimals. Dell does not publish how much "
            "liquid is in this loop, where its sensors sit, how fast its pumps "
            "respond or what rule its controller uses, so those numbers are the "
            "twin's own estimates, listed on this page with the word estimate beside "
            "each. Nothing here says what Dell's controller does. What holds up "
            "when the estimates are halved and doubled is the order of the five "
            "rules."
        ),
        plain=(
            "The loop volume, the sensor position, the pump response and the "
            "limit are the twin's estimates, not Dell figures, and each is "
            "marked on this page. Dell does not publish its control rule and this page "
            "does not describe it. The exact peaks move when the estimates "
            "move; the order of the five rules does not."
        ),
        standard=(
            "Every figure here except the loads, the flows and the coolant "
            "table is an estimate, listed on this page. Nothing describes Dell's "
            "controller. The ranking survives halving and doubling the "
            "estimates; the exact peaks do not."
        ),
        technical=(
            "Loads and flows are the trace's, the coolant figure is the shared "
            "table's; capacity, pipe volume, pump lag, flow range and the 15 K "
            "limit are estimates. One lump hides the spread along a branch and "
            "the supply temperature is held fixed. Not Dell's control law."
        ),
        expert=(
            "Estimates except load, flow and coolant. One lump, fixed supply. "
            "Not Dell's controller."
        ),
    ),
    strategies=[
        StrategyCopy(
            id=T.HOLD,
            name=STRATEGY_NAMES[T.HOLD],
            note=L(
                novice=(
                    "Nobody touches the pumps. The liquid keeps moving at the "
                    "old, slow rate while more than four times the heat pours "
                    "in, so it comes back hotter and hotter and never stops "
                    "climbing until it is about 44 degrees warmer than it went "
                    "in. This is what the other four rules are there to prevent."
                ),
                plain=(
                    "The pumps stay at the pre-step 90 L/min. With 264 kW going "
                    "into that flow the rise climbs towards about 44 K and "
                    "passes the 15 K line a few seconds after the step. It is "
                    "the baseline, not a proposal."
                ),
                standard=(
                    "Flow stays at the pre-step 90 L/min, so the rise heads "
                    "for 264 kW over that flow, about 44 K, with a time "
                    "constant of about 30 s."
                ),
                technical=(
                    "Open loop at 90 L/min: first-order approach to Q/(cF), "
                    "about 44 K, tau = C/(cF), about 30 s."
                ),
                expert="Open loop. Heads for about 44 K, tau about 30 s.",
            ),
        ),
        StrategyCopy(
            id=T.PI_LIGHT,
            name=STRATEGY_NAMES[T.PI_LIGHT],
            note=L(
                novice=(
                    "The pumps watch one thermometer on the pipe coming back "
                    "from the rack and speed up when it reads warm. The trouble "
                    "is the wait. The hotter liquid has to travel down the pipe "
                    "before the thermometer feels it, and in those seconds the "
                    "rack has already warmed by several degrees. The pumps then "
                    "catch up, but the liquid has crossed the line and stays "
                    "over it for a while."
                ),
                plain=(
                    "A controller watches the return temperature and raises the "
                    "flow when it is high. It cannot act until warm coolant "
                    "reaches the sensor, about 5 seconds at this flow, and by "
                    "then the rise has already reached 15 K. These settings suit "
                    "the light load the rack started at, so they are also slow "
                    "to finish the job."
                ),
                standard=(
                    "A PI controller on the measured return rise, tuned for "
                    "the 60 kW operating point. The sensor sees nothing for the "
                    "pipe's dead time, about 5 s at 90 L/min, and the rise "
                    "reaches 15 K in that time; the cautious light-load gain "
                    "then takes minutes to settle at full load."
                ),
                technical=(
                    "SIMC PI at the 60 kW point (gain and integral time sized "
                    "for a 30 s lag and 6 s of dead time). Dead time alone "
                    "carries the rise to the limit; the low gain is then "
                    "sluggish at 395 L/min, where the process is four times "
                    "faster."
                ),
                expert=(
                    "SIMC PI at 60 kW. Dead time alone reaches the limit; sluggish "
                    "at full flow."
                ),
            ),
        ),
        StrategyCopy(
            id=T.PI_FULL,
            name=STRATEGY_NAMES[T.PI_FULL],
            note=L(
                novice=(
                    "The same thermometer, but the pumps are told to react "
                    "about three times harder. That helps on the big jump: the "
                    "liquid still crosses the line, but for a shorter time. The "
                    "cost shows on a small jump. At low flow the loop responds "
                    "slowly, the hard reaction overshoots, and the pumps swing "
                    "up and down without settling. Choose the small step above "
                    "to see it."
                ),
                plain=(
                    "The same return-temperature controller with stronger "
                    "settings, right for full load. It recovers from the big "
                    "step sooner, though it still crosses 15 K here, because "
                    "the rise is already there when warm coolant reaches the "
                    "sensor. With half the pipe or twice the heat capacity it "
                    "would stay just under. At light load the same settings are too strong "
                    "and the flow rings: try the 60 to 75 kW step."
                ),
                standard=(
                    "The same PI tuned for the 264 kW point: about three times "
                    "the gain and a quarter of the integral time. It settles "
                    "the big step faster and still breaches the limit, because "
                    "the dead time is not a tuning matter. Half the pipe or "
                    "twice the heat capacity would keep it just under. On a 60 to 75 kW "
                    "step it rings, since at low flow the loop is slower and "
                    "its gain four times higher."
                ),
                technical=(
                    "SIMC PI at the 264 kW point. Faster on the large step, "
                    "limit still breached: the rise is at 15 K before the "
                    "sensor moves (4 L of pipe or double C keeps it under). Loop gain "
                    "scales as Q/F² and the lag as 1/F, so the same settings "
                    "are oscillatory at 90 L/min. One fixed tuning cannot fit; "
                    "schedule on flow or feed forward."
                ),
                expert=(
                    "SIMC PI at 264 kW. Still breaches; rings at light load. "
                    "Needs gain scheduling."
                ),
            ),
        ),
        StrategyCopy(
            id=T.FEEDFORWARD,
            name=STRATEGY_NAMES[T.FEEDFORWARD],
            note=L(
                novice=(
                    "Here the pumps do not wait for the thermometer. The rack "
                    "already reports how much electricity it is drawing, and "
                    "every watt drawn becomes a watt of heat. So the pumps are "
                    "told the new power as soon as it is measured and go "
                    "straight to the flow that power needs. The thermometer "
                    "only makes small corrections afterwards. The liquid stays "
                    "under the line, as long as the power reading arrives "
                    "within a couple of seconds."
                ),
                plain=(
                    "The pump command is worked out from the rack's measured "
                    "power: the flow that power needs for a 10 K rise. The "
                    "return-temperature controller only trims the result. The "
                    "pumps start moving before any warm coolant reaches the "
                    "sensor, so the rise stays under 15 K, unless the power "
                    "reading is several seconds late. Move the delay to see "
                    "where that happens."
                ),
                standard=(
                    "The flow command is the measured rack power divided by "
                    "what a litre a minute carries at 10 K, with the light-load "
                    "PI as trim. The pumps move on the telemetry, not on the "
                    "return temperature, so what is left is the pump's own lag "
                    "and the telemetry delay. It holds the limit up to a delay "
                    "of a few seconds."
                ),
                technical=(
                    "Static feedforward F = Q_tel/(c x_set) plus the 60 kW PI "
                    "as trim. Overshoot is bounded by pump lag and telemetry "
                    "delay, not by transport delay; the limit holds for delays "
                    "up to a few seconds and fails at 5 s."
                ),
                expert=(
                    "F = Q_tel/(c x_set) plus PI trim. Overshoot set by pump "
                    "lag and telemetry delay."
                ),
            ),
        ),
        StrategyCopy(
            id=T.FULL,
            name=STRATEGY_NAMES[T.FULL],
            note=L(
                novice=(
                    "The pumps run flat out all the time, whatever the rack is "
                    "doing. Nothing can go wrong when the load jumps, because "
                    "the flow for full power is already there. The price is "
                    "paid the rest of the time. Pump power grows with the cube "
                    "of flow, so at the light load this uses more than 80 times the "
                    "pumping power the other rules use."
                ),
                plain=(
                    "The pumps always deliver the full-load 395 L/min. The step "
                    "cannot hurt, because the flow it needs is already there. "
                    "But pump power goes with the cube of flow, so before the "
                    "step this spends more than 80 times the pump power of the "
                    "rules that follow the load."
                ),
                standard=(
                    "A constant 395 L/min. The rise starts near 2 K and climbs "
                    "to the steady 10 K with no overshoot. By the affinity "
                    "laws it spends more than 80 times the pump power at 60 kW "
                    "that a load-following flow does."
                ),
                technical=(
                    "Constant 395 L/min: no overshoot, about 2 K rise at 60 "
                    "kW. Affinity-law pump power at light load is (395/90)³, "
                    "84.5 times that of the trace's 90 L/min."
                ),
                expert="Constant 395 L/min. No overshoot; 84.5 times the pump power at 90 L/min.",
            ),
        ),
    ],
)

CASE_COPY = [
    CaseCopy(id=T.CASE_FULL, name="60 to 264 kW", from_watts=T.TWIN_STEPS[0][0],
             to_watts=T.CASES[T.CASE_FULL]),
    CaseCopy(id=T.CASE_LIGHT, name="60 to 75 kW", from_watts=T.TWIN_STEPS[0][0],
             to_watts=T.CASES[T.CASE_LIGHT]),
]


def _tuning_row(t: T.Tuning) -> TuningRow:
    return TuningRow(
        load_watts=t.q_w,
        flow_lpm=t.flow_lpm,
        gain_k_per_lpm=round(-t.gain_k_per_lpm, 4),
        tau_s=round(t.tau_s, 2),
        pipe_dead_s=round(t.pipe_dead_s, 2),
        dead_s=round(t.dead_s, 2),
        lag_plus_tau_s=round(t.tau1_s, 2),
        kc_lpm_per_k=round(t.kc_lpm_per_k, 1),
        ti_s=round(t.ti_s, 2),
    )


@lru_cache(maxsize=None)
def loadstep_response() -> LoadStepResponse:
    k = T.DEFAULT
    line, exact = T.dead_time_growth_k()
    sens = []
    for sid, label, change in SENSITIVITY:
        kk = k._replace(**change)
        sens.append(
            SensitivityRow(
                id=sid,
                label=label,
                capacity_kj_per_k=round(kk.capacity_j_per_k / 1000, 1),
                feedback=summary(T.simulate_step(T.PI_LIGHT, k=kk)),
                feedback_full=summary(T.simulate_step(T.PI_FULL, k=kk)),
                feedforward=summary(T.simulate_step(T.FEEDFORWARD, k=kk)),
            )
        )
    no_trim = T.simulate_step(T.FEEDFORWARD, tel_delay_s=0.0, trim=False)
    return LoadStepResponse(
        page_copy=COPY,
        cases=CASE_COPY,
        delays_s=list(T.TELEMETRY_DELAYS_S),
        default_delay_s=T.DEFAULT_DELAY_S,
        set_point_k=k.set_point_k,
        limit_k=k.limit_k,
        constants=CONSTANTS,
        tuning=[_tuning_row(T.simc(q, f)) for q, f in T.TWIN_STEPS],
        comparison=[summary(T.simulate_step(s)) for s in T.STRATEGIES],
        delay_sweep=[
            DelayRow(delay_s=d, summary=summary(T.simulate_step(T.FEEDFORWARD, tel_delay_s=d)))
            for d in T.TELEMETRY_DELAYS_S
        ],
        light_load=[
            summary(T.simulate_step(s, q1=T.CASES[T.CASE_LIGHT]))
            for s in (T.PI_LIGHT, T.PI_FULL, T.FEEDFORWARD)
        ],
        sensitivity=sens,
        feedback_crossings=sum(r.feedback.seconds_above_limit > 0 for r in sens),
        feedback_full_crossings=sum(r.feedback_full.seconds_above_limit > 0 for r in sens),
        feedforward_crossings=sum(r.feedforward.seconds_above_limit > 0 for r in sens),
        checks=HandChecks(
            held_flow_heads_for_k=round(T.TWIN_STEPS[2][0] / (k.w_per_lpm_k * T.TWIN_STEPS[0][1]), 2),
            pipe_dead_s=round(60.0 * k.pipe_litres / T.TWIN_STEPS[0][1], 2),
            dead_time_growth_line_k=round(line, 2),
            dead_time_growth_exact_k=round(exact, 2),
            feedforward_lag_bound_k=round(T.feedforward_lag_bound_k(), 2),
            feedforward_no_delay_no_trim_overshoot_k=round(no_trim.peak_rise_k - k.set_point_k, 2),
        ),
    )
