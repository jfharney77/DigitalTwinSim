"""The ``surge`` scenario (DCI-273): the fitted build's trace with one more
step, a 20 ms card surge during the hours of rendering, read against the
over-power protection ``spikes.py`` models.

Pure (AST-checked like the engine). The default trace is not touched:
``simulate()`` still returns the same ten steps, byte for byte, and
``GET /api/budget`` without ``?scenario=`` serves it. This module copies the
first nine steps, adds the surge as step 9 and closes with its own ``done``
step, because the default ``done`` step says headroom never fell below
560 W, which is not true once the surge is in the trace.

Every figure the surge step quotes is computed by ``spikes.py``: the card at
1.3 times its board power for 20 ms (illustrative), the filter's reading as
the surge ends, and the trip point at 1.2 times the rating (an estimate with
a 1 ms time constant, also an estimate). The protection is this twin's
model, not Dell's specification.
"""

from __future__ import annotations

from .engine import (
    CPUS,
    FITTED_CPU,
    FITTED_GPU,
    FITTED_PSU,
    GPUS,
    PSUS,
    REST_ALLOWANCE_W,
    _BASE,
    _LOADED,
    _state,
    simulate,
)
from .leveling import L
from .models import BudgetState, Scenario
from .spikes import (
    OPP_TAU_MS,
    OPP_THRESHOLD,
    SURGE_MS,
    SURGE_MULTIPLE,
    base_watts,
    filtered_peak,
    trip_multiple,
)

FITTED = "fitted"
SURGE = "surge"

#: When the surge happens: between the sustained step (t+10912 s) and the
#: end of the job (t+10930 s). Illustrative, like every timing in the trace.
SURGE_ELAPSED_S = 10920

_P, _C, _G = PSUS[FITTED_PSU], CPUS[FITTED_CPU], GPUS[FITTED_GPU]
#: The card's watts during the surge: 1.3 x 600 W = 780 W, a whole number.
SURGE_GPU_W = round(SURGE_MULTIPLE * _G.board_w)
BASE_W = int(base_watts(_C.turbo_w, _G.board_w))                    # 940
SURGE_DC_W = _C.turbo_w + SURGE_GPU_W + REST_ALLOWANCE_W             # 1,120
SEEN_W = filtered_peak(BASE_W, _G.board_w, SURGE_MULTIPLE, SURGE_MS)  # 1,120.0
TRIP_W = OPP_THRESHOLD * _P.rating_w                                 # 1,800
#: How far the card could go for the same 20 ms before the modelled
#: protection trips: (1.2 x 1,500 - 940) / 600 + 1 = 2.43 times board power.
ROOM_MULTIPLE = trip_multiple(_P.rating_w, BASE_W, _G.board_w, SURGE_MS)


def _n(v: float) -> str:
    return f"{v:,.0f}"


SCENARIOS: list[Scenario] = [
    Scenario(
        id=FITTED,
        name=L(
            standard="The fitted build, dark to hours of rendering",
            novice="The normal run: power on, render for hours, finish",
            plain="The normal run of the fitted build",
            technical="Default trace: fitted build, off to done",
            expert="Default trace",
        ),
        summary=L(
            standard=(
                "The trace as it always plays: the 1,500 W supply, the 285K "
                "and the RTX PRO 6000 from the power button to hours of "
                "rendering. Over budget is zero on every step."
            ),
            novice=(
                "The machine is switched on, starts a long render, and "
                "finishes it. The supply is big enough the whole way, so the "
                "watts-over-budget counter never leaves zero."
            ),
            plain=(
                "The usual trace: switched on, a long render, back to idle. "
                "The 1,500 W supply covers every step with room to spare, "
                "and over budget reads zero throughout."
            ),
            technical=(
                "Ten steps, off to done, fitted build (1,500 W / 285K / RTX "
                "PRO 6000). Min headroom 560 W at the peak; over 0 on every "
                "step."
            ),
            expert="10 steps, min headroom 560 W, over 0.",
        ),
    ),
    Scenario(
        id=SURGE,
        name=L(
            standard="A 20 ms card surge during the render",
            novice="The card suddenly asks for more, for a split second",
            plain="A short power surge from the graphics card",
            technical="Card surge, 1.3x board power for 20 ms",
            expert="Surge 1.3x / 20 ms",
        ),
        summary=L(
            standard=(
                f"The same run with one more step: three hours in, the card "
                f"draws {SURGE_MULTIPLE} times its board power for "
                f"{SURGE_MS:g} ms. The load reaches {_n(SURGE_DC_W)} W; the "
                f"modelled protection acts at {_n(TRIP_W)} W (an estimate), "
                "so nothing trips."
            ),
            novice=(
                "The same long render, but at one moment the graphics card "
                "pulls a lot more power for a fiftieth of a second. Real "
                "cards do this. The supply has a safety cut-out that would "
                "switch the machine off if it saw too much for too long. Here "
                f"the whole machine reaches {_n(SURGE_DC_W)} W, and the "
                f"cut-out, as this twin guesses it, acts at {_n(TRIP_W)} W, "
                "so the machine keeps running."
            ),
            plain=(
                f"The normal run plus one step: the card holds {SURGE_MULTIPLE} "
                f"times its 600 W rating for {SURGE_MS:g} ms, taking the load "
                f"to {_n(SURGE_DC_W)} W. The supply's over-power protection, "
                f"modelled here as a trip at {_n(TRIP_W)} W behind a 1 ms "
                "filter (both estimates), is not reached."
            ),
            technical=(
                f"Default trace plus step 9: gpu {SURGE_GPU_W} W "
                f"(h = {SURGE_MULTIPLE}, d = {SURGE_MS:g} ms), dc "
                f"{_n(SURGE_DC_W)} W, filter y(d) = {_n(SEEN_W)} W against "
                f"kR = {_n(TRIP_W)} W (k = {OPP_THRESHOLD}, tau = "
                f"{OPP_TAU_MS:g} ms, estimates)."
            ),
            expert=(
                f"+surge: {_n(SURGE_DC_W)} W for {SURGE_MS:g} ms, "
                f"y {_n(SEEN_W)} < kR {_n(TRIP_W)} W."
            ),
        ),
    ),
]
SCENARIO_IDS = [s.id for s in SCENARIOS]


def _surge_step() -> BudgetState:
    room = f"{ROOM_MULTIPLE:.2f}"
    return _state(
        9, "surge", "A 20 ms surge from the card — the margin has a time axis",
        L(
            novice=(
                "Partway through the render, the graphics card suddenly asks "
                f"for more power: {SURGE_GPU_W} watts instead of 600, for "
                f"{SURGE_MS:g} thousandths of a second. Real cards do this as "
                "their work changes from moment to moment. For that instant "
                f"the whole machine draws {_n(SURGE_DC_W)} watts. That is "
                "still under the supply's 1,500 watt rating, so the counter "
                "of watts over budget stays at zero. A supply also has a "
                "safety cut-out that switches the machine off when it sees "
                "too much power for too long. Dell does not publish where "
                "this one acts, so the twin guesses: at "
                f"{_n(TRIP_W)} watts, judged over about a thousandth of a "
                "second. This surge never gets close. The lesson is that a "
                "supply's limit is not one number: a very short burst can be "
                "much bigger than a long one, and the long ones are the "
                "ones that cause trouble."
            ),
            plain=(
                f"Three hours in, the card holds {SURGE_MULTIPLE} times its "
                f"600 W board power ({SURGE_GPU_W} W) for {SURGE_MS:g} ms. "
                f"For those {SURGE_MS:g} ms the DC load is {_n(SURGE_DC_W)} W "
                "and the headroom 380 W; the counters show the instant, not "
                "an average. The supply's over-power protection does not act "
                "on the instant either: it reacts to the load smoothed over "
                f"a short time. Modelled with a {OPP_TAU_MS:g} ms smoothing "
                f"time and a trip at {OPP_THRESHOLD} times the rating, both "
                "estimates, it reads "
                f"{_n(SEEN_W)} W as the surge ends, against {_n(TRIP_W)} W. "
                f"The same model lets the card reach {room} times its board "
                f"power for {SURGE_MS:g} ms. Spikes and the trip curve, "
                "further down, shows how that allowance changes with the "
                "length of the spike and the supply."
            ),
            standard=(
                f"Three hours in, the card holds {SURGE_MULTIPLE}x board "
                f"power ({SURGE_GPU_W} W) for {SURGE_MS:g} ms: "
                f"{_n(BASE_W)} W becomes {_n(SURGE_DC_W)} W, headroom 380 W, "
                "over budget still 0. The over-power protection, modelled as "
                f"a first-order filter (tau {OPP_TAU_MS:g} ms) with a trip at "
                f"{OPP_THRESHOLD} x rating (both estimates, not Dell's "
                f"figures), reads {_n(SEEN_W)} W as the surge ends against "
                f"{_n(TRIP_W)} W, and would let the card reach {room}x for "
                f"{SURGE_MS:g} ms. A 20 ms surge outlasts the filter, so it "
                "counts almost in full; a 100 µs spike would count for a "
                "tenth of its height. The margin has a time axis, and the "
                "long surges are the ones that bind."
            ),
            technical=(
                f"Step 9 (surge, illustrative): gpu {SURGE_GPU_W} W, "
                f"dc {_n(SURGE_DC_W)} W for d = {SURGE_MS:g} ms; headroom 380, "
                f"over 0. OPP model y' = (P - y)/tau, tau = {OPP_TAU_MS:g} ms, "
                f"trip at kR = {OPP_THRESHOLD} x {_n(_P.rating_w)} = "
                f"{_n(TRIP_W)} W (estimates). y(d) = B + (h - 1)G(1 - "
                f"e^(-d/tau)) = {_n(SEEN_W)} W. h*({SURGE_MS:g} ms) = {room}."
            ),
            expert=(
                f"Surge {SURGE_MULTIPLE}x / {SURGE_MS:g} ms: dc "
                f"{_n(SURGE_DC_W)} W, y {_n(SEEN_W)} < kR {_n(TRIP_W)} W "
                f"(est.), h* {room}. Over 0."
            ),
        ),
        list(_LOADED), _C.turbo_w, SURGE_GPU_W, REST_ALLOWANCE_W, SURGE_ELAPSED_S,
    )


def _done_step() -> BudgetState:
    return _state(
        10, "done", "The job ends — back to idle, the ceiling unchanged",
        L(
            novice=(
                "The job finishes and the machine drops back to about 85 "
                "watts. The supply's limit is still 1,500 watts. The closest "
                "the machine came to it was the card's split-second surge, "
                f"when there were 380 watts to spare, and the safety cut-out "
                "never came near acting. Over budget stayed at zero the "
                "whole time."
            ),
            plain=(
                "The render completes and the draw falls back to idle, about "
                "85 W (illustrative). The rating was 1,500 W on every step "
                "and over budget 0 on every step. The lowest headroom was "
                "380 W, for the 20 ms of the surge; for the hours of "
                "rendering it was 560 W."
            ),
            standard=(
                "Back to idle draw, about 85 W (illustrative). With the "
                "surge in the trace the lowest headroom is 380 W, for 20 ms, "
                "against 560 W for the hours of rendering; over budget never "
                "left zero, and the modelled protection was never reached. "
                "Both margins were earned on the order form."
            ),
            technical=(
                "Done: ~85 W DC (illustrative). Trace-wide: rating constant, "
                "over = 0 on all steps; min headroom 380 W (surge, 20 ms), "
                "560 W sustained."
            ),
            expert="Done. Min headroom 380 W (20 ms surge), 560 W sustained; over 0.",
        ),
        _BASE + ["cpu", "ddr5", "gpu", "pcie-slot"], 15, 25, 45, 10930,
    )


def simulate_surge() -> list[BudgetState]:
    """The default trace's first nine steps, the surge, and a done step."""
    return simulate()[:9] + [_surge_step(), _done_step()]
