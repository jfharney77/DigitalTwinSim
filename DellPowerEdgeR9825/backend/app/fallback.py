"""How long to keep the old row powered after the move (DCI-195).

Pure, like the engine: no IO, no clock, no randomness.

The trace keeps the thirteen empty old servers powered from the end of the
move (step ``migrate``) until the switch-off, and states that soak as a fact of
the plan. This module treats it as a decision. Keeping the row costs ``c_h`` an
hour. A problem that forces a rollback is found at hazard
``(p / theta) * exp(-t / theta)`` after the move, so ``p`` is the chance of
ever needing the old row and ``theta`` the time over which problems surface. A
rollback with the row gone costs ``L``; with the row still powered it is taken
as free. The expected cost of holding for ``T`` hours is::

    J(T) = c_h * T + L * p * exp(-T / theta)

which is convex, with its minimum at ``T* = theta * ln(L p / (theta c_h))``
when ``L p > theta c_h`` and at 0 otherwise. At an interior minimum
``J(T*) = c_h (T* + theta)``.

What is whose. The idle draw is this twin's engine (13 servers at
``OLD_IDLE_W``, itself illustrative) and the trace's hold is read from the
trace. The price of power, the PUE, the rollback costs, the chance, the time
scale, the rack-space cost and the heavy-tail shape are illustrative defaults
for the reader's own numbers. None of them is Dell's.
"""

from __future__ import annotations

import math

from pydantic import Field

from twinkit.models import CamelModel

from .engine import OLD_IDLE_W, OLD_SERVERS, simulate
from .leveling import L

#: Shape of the heavy-tailed alternative (Lomax, also called Pareto II).
TAIL_SHAPE = 1.5
#: Points on the served curve.
CURVE_POINTS = 121


class HoldInputs(CamelModel):
    """Every figure the answer depends on."""

    idle_kw: float = Field(default=OLD_IDLE_W * OLD_SERVERS / 1000, gt=0, le=100)
    price_per_kwh: float = Field(default=0.12, ge=0.01, le=2)
    pue: float = Field(default=1.5, ge=1, le=3)
    rollback_cost: float = Field(default=40_000, ge=0, le=10_000_000)
    p_need: float = Field(default=0.05, ge=0, le=1)
    theta_h: float = Field(default=72, ge=1, le=2000)
    #: A rollback to a row that is racked but switched off.
    cold_rollback_cost: float = Field(default=10_000, ge=0, le=10_000_000)
    #: What the old row's 26 rack units cost, per hour, while they are held.
    space_per_h: float = Field(default=0.50, ge=0.01, le=100)


def hourly_cost(inputs: HoldInputs) -> float:
    """``c_h``: dollars an hour to keep the old row powered."""
    return inputs.idle_kw * inputs.price_per_kwh * inputs.pue


def cost(hours: float, inputs: HoldInputs) -> float:
    """``J(T)``: running cost plus the expected cost of needing a gone row."""
    risk = inputs.rollback_cost * inputs.p_need
    return hourly_cost(inputs) * hours + risk * math.exp(-hours / inputs.theta_h)


def _optimum(avoided: float, rate: float, theta_h: float) -> float:
    """Minimiser of ``rate * T + avoided * exp(-T / theta)`` over ``T >= 0``."""
    if avoided <= theta_h * rate:
        return 0.0
    return theta_h * math.log(avoided / (theta_h * rate))


def best_hold(inputs: HoldInputs) -> tuple[float, float]:
    """``(T*, J(T*))``."""
    t = _optimum(inputs.rollback_cost * inputs.p_need, hourly_cost(inputs), inputs.theta_h)
    return t, cost(t, inputs)


def cold_cost(hot_h: float, racked_h: float, inputs: HoldInputs) -> float:
    """Expected cost of powered until ``hot_h`` and racked until ``racked_h``.

    Power is paid while the row is on, rack space while it is in the rack. A
    rollback found while it is on is free, while it is off costs
    ``cold_rollback_cost``, and after it is pulled costs ``rollback_cost``.
    """
    warm = min(inputs.cold_rollback_cost, inputs.rollback_cost)
    after = lambda t: inputs.p_need * math.exp(-t / inputs.theta_h)  # noqa: E731
    return (
        hourly_cost(inputs) * hot_h
        + inputs.space_per_h * racked_h
        + warm * (after(hot_h) - after(racked_h))
        + inputs.rollback_cost * after(racked_h)
    )


def cold_hold(inputs: HoldInputs) -> tuple[float, float, float]:
    """``(powered until, racked until, expected cost)`` at the minimum.

    The cost splits into one term in each clock, so each is the single-clock
    formula again: the switch-off weighs power against ``cold_rollback_cost``,
    the pull weighs rack space against what a cold row saves,
    ``rollback_cost - cold_rollback_cost``. When that would pull the row before
    switching it off there is no cold stage, and both are the one hold that
    weighs power and space together.
    """
    warm = min(inputs.cold_rollback_cost, inputs.rollback_cost)
    hot = _optimum(inputs.p_need * warm, hourly_cost(inputs), inputs.theta_h)
    racked = _optimum(
        inputs.p_need * (inputs.rollback_cost - warm), inputs.space_per_h, inputs.theta_h
    )
    if racked < hot:
        hot = racked = _optimum(
            inputs.p_need * inputs.rollback_cost,
            hourly_cost(inputs) + inputs.space_per_h,
            inputs.theta_h,
        )
    return hot, racked, cold_cost(hot, racked, inputs)


def tail_scale(inputs: HoldInputs) -> float:
    """The Lomax scale whose median discovery time equals the exponential's."""
    return inputs.theta_h * math.log(2) / (2 ** (1 / TAIL_SHAPE) - 1)


def tail_cost(hours: float, inputs: HoldInputs) -> float:
    risk = inputs.rollback_cost * inputs.p_need
    return hourly_cost(inputs) * hours + risk * (1 + hours / tail_scale(inputs)) ** -TAIL_SHAPE


def tail_best_hold(inputs: HoldInputs) -> tuple[float, float]:
    s, c = tail_scale(inputs), hourly_cost(inputs)
    pull = inputs.rollback_cost * inputs.p_need * TAIL_SHAPE / (c * s)
    t = s * (pull ** (1 / (TAIL_SHAPE + 1)) - 1) if pull > 1 else 0.0
    return t, tail_cost(t, inputs)


def trace_hold_h() -> int:
    """Hours the trace keeps the empty row powered: end of the move to the end
    of the soak."""
    at = {s.phase: s.elapsed_hours for s in simulate()}
    return at["soak"] - at["migrate"]


# --- The answer the panel draws --------------------------------------------


class CurvePoint(CamelModel):
    hours: float
    cost: float
    heavy_tail_cost: float


class FallbackResponse(CamelModel):
    inputs: HoldInputs
    hourly_cost: float
    best_hold_h: float
    best_cost: float
    trace_hold_h: int
    cost_at_trace: float
    cost_retire_now: float
    heavy_tail_hold_h: float
    heavy_tail_cost: float
    tail_shape: float
    tail_scale_h: float
    cold_hot_h: float
    cold_racked_h: float
    cold_cost: float
    curve: list[CurvePoint]
    title: str
    intro: str
    provenance: str
    cold_note: str
    tail_note: str


TITLE = "How long to keep the way back"

INTRO = L(
    novice=(
        "After the move, the thirteen old servers are empty but still switched "
        "on, in case something goes wrong and the programs have to go back. "
        "That spare row costs electricity every hour. Switching it off too soon "
        "risks a much bigger bill if a problem shows up later. Problems are "
        "most likely soon after the move and get rarer with time. So there is a "
        "best moment to stop paying: the point where one more hour of "
        "electricity costs more than the risk it still covers. The curve shows "
        "the expected cost of each choice, and its lowest point is that moment."
    ),
    standard=(
        "The empty old row is insurance. It costs power every hour, and it is "
        "worth that while the expected cost of needing it and not having it is "
        "larger. If problems that force a rollback are found less often as the "
        "weeks pass, the expected total has one lowest point. The curve is the "
        "cost of each length of hold; the markers are the best one and the one "
        "the trace uses."
    ),
    expert=(
        "J(T) = c_h T + L p exp(-T/theta); T* = theta ln(L p / (theta c_h)), "
        "0 if L p <= theta c_h; J(T*) = c_h (T* + theta)."
    ),
)

PROVENANCE = L(
    standard=(
        "Only the idle draw and the trace's hold come from this twin, and its "
        "250 W per idle old server is itself illustrative. The price of power, "
        "the PUE (power used by the whole room per watt of server), the cost of "
        "a failed rollback, the chance of needing one and how fast problems "
        "surface are your project's numbers, shown with illustrative defaults. "
        "The cost of a rollback dominates the answer, and $40,000 is not a "
        "typical figure for anyone."
    ),
    novice=(
        "Only two things here come from the rest of this twin: how much power "
        "the empty row draws, and how long the story keeps it on. Even the "
        "power figure is an example. Everything else is a number you would have "
        "to supply for your own project: the price of electricity, the extra "
        "power the room spends on cooling, what a failed return would cost, how "
        "likely you are to need it, and how quickly problems tend to show up. "
        "The values shown are only examples. The cost of a failed return "
        "changes the answer the most."
    ),
    expert=(
        "idle_kw and the trace hold are the twin's (250 W per host "
        "illustrative). Price, PUE, L, p, theta: illustrative defaults for your "
        "project's numbers. L dominates."
    ),
)

COLD_NOTE = L(
    standard=(
        "A second clock. The trace switches the old row off before it pulls it "
        "out. A row that is off but still racked costs rack space instead of "
        "power, and makes a rollback slower but possible. With its own rollback "
        "cost and space cost, the same formula gives a time to switch off and a "
        "later time to pull."
    ),
    novice=(
        "There is a middle choice. The old servers can be switched off and left "
        "in the rack. Then they use no electricity, only space. Going back is "
        "slower, because they have to be started again, but it can still be "
        "done. So there are two moments to choose: when to switch off, and, "
        "later, when to take the servers out."
    ),
    expert=(
        "Cold hold: T_off = theta ln(p L_cold / (theta c_h)), T_pull = theta "
        "ln(p (L - L_cold) / (theta c_space)); collapses to one clock if "
        "T_pull < T_off."
    ),
)

TAIL_NOTE = L(
    standard=(
        "The dashed line is a second assumption about when problems surface: a "
        "heavy tail (Lomax, shape 1.5), where half of them still show up by the "
        "same time but a few arrive very late. At the default figures it asks "
        "for a longer hold."
    ),
    novice=(
        "The dashed line makes a different guess about when problems appear. "
        "Half of them still show up just as early, but a few turn up very late, "
        "such as something that only runs once a quarter. With the example "
        "figures, that guess says to keep the old servers longer."
    ),
    expert=(
        "Dashed: Lomax alpha 1.5, median matched to the exponential. Longer T* "
        "at the defaults."
    ),
)


def report(inputs: HoldInputs) -> FallbackResponse:
    held = trace_hold_h()
    t, j = best_hold(inputs)
    tt, tj = tail_best_hold(inputs)
    hot, racked, cj = cold_hold(inputs)
    end = max(2 * t, 1.25 * tt, 2.0 * held)
    curve = [
        CurvePoint(
            hours=round(h, 2),
            cost=round(cost(h, inputs), 2),
            heavy_tail_cost=round(tail_cost(h, inputs), 2),
        )
        for h in (end * i / (CURVE_POINTS - 1) for i in range(CURVE_POINTS))
    ]
    return FallbackResponse(
        inputs=inputs,
        hourly_cost=round(hourly_cost(inputs), 4),
        best_hold_h=round(t, 1),
        best_cost=round(j, 1),
        trace_hold_h=held,
        cost_at_trace=round(cost(held, inputs), 1),
        cost_retire_now=round(cost(0, inputs), 1),
        heavy_tail_hold_h=round(tt, 1),
        heavy_tail_cost=round(tj, 1),
        tail_shape=TAIL_SHAPE,
        tail_scale_h=round(tail_scale(inputs), 2),
        cold_hot_h=round(hot, 1),
        cold_racked_h=round(racked, 1),
        cold_cost=round(cj, 1),
        curve=curve,
        title=TITLE,
        intro=INTRO,
        provenance=PROVENANCE,
        cold_note=COLD_NOTE,
        tail_note=TAIL_NOTE,
    )
