"""Two answers to "how long will the battery last" (DCI-375). Pure.

The day trace's ``hours_remaining`` is the charge left divided by the draw
right now. That answers "how long at exactly this load" and moves by a factor
of seven when a compile starts. The second estimate here divides the same
charge by an exponentially weighted average of the draw.

The average is exact for a stepwise-constant draw. Over a stretch of ``d``
seconds at a constant ``P`` watts, with averaging time ``tau`` seconds:

    avg <- avg * exp(-d / tau) + P * (1 - exp(-d / tau))

seeded with the first stretch's draw. ``tau = 0`` is the limit with no
memory: the average is the draw itself, and the estimate is the trace's own
``hours_remaining``.

Everything here is an estimate on the twin's illustrative watts. Windows'
own battery figure uses its own averaging, which is not published, and
nothing here claims to match it.
"""

from __future__ import annotations

import math

from .leveling import L

#: The averaging time the twin shows beside the instantaneous figure, minutes.
TYPICAL_TAU_MIN = 30
#: The columns of the comparison table, minutes. 0 is "now".
TABLE_TAUS_MIN = (0, 5, 30, 60)

NOTE = L(
    standard=(
        "Two figures, two questions. \"At this load\" is the charge left "
        "divided by the draw right now: use it to decide the next few "
        "minutes, such as whether to finish a compile on battery. \"Typical\" "
        "divides the same charge by a 30-minute weighted average of the "
        "draw: use it for the rest of the day. It does not panic at a "
        "three-minute burst, and it trails a long quiet stretch by about "
        "half an hour. Both are estimates on illustrative watts, and neither "
        "is the figure Windows shows, whose averaging is not published."
    ),
    novice=(
        "There are two ways to guess how long the battery will last, and "
        "they answer different questions. The first looks only at how much "
        "power the laptop is using this second. It is the right guess if "
        "you keep doing exactly what you are doing now, so use it for the "
        "next few minutes. The second looks back over about the last half "
        "hour and uses the usual amount of power from that time. It is the "
        "better guess for the rest of your day: a few minutes of heavy work "
        "do not make it drop to almost nothing, though it is slow to notice "
        "when you switch to something light. Both are guesses made from "
        "example numbers, and neither is the number Windows shows you, "
        "because Windows does not say how it works its number out."
    ),
    plain=(
        "The laptop can estimate its remaining time two ways. One divides "
        "the charge left by the power being used right now. That is the "
        "figure for the next few minutes, at this exact workload. The other "
        "divides the charge by an average of the power used over roughly "
        "the last 30 minutes. That is the figure for the rest of the day: "
        "it stays calm through a short burst of heavy work, but takes about "
        "half an hour to catch up after things go quiet. Both are estimates "
        "built on example wattages, and neither is the figure Windows "
        "shows; how Windows averages is not published."
    ),
    technical=(
        "\"At this load\" is remaining Wh over instantaneous system watts. "
        "\"Typical\" is remaining Wh over an exponentially weighted average "
        "of system watts with a 30-minute time constant, updated exactly "
        "per stretch (avg <- avg * exp(-d/tau) + P * (1 - exp(-d/tau))). "
        "The first is right for the next task; the second damps a 3-minute "
        "PL2/PL1 burst and lags a quiet stretch by about one time constant. "
        "Estimates on illustrative watts; Windows' averaging is unpublished "
        "and not modelled."
    ),
    expert=(
        "Now: Wh / instantaneous W. Typical: Wh / EWMA(W), tau = 30 min, "
        "exact per step. Burst damped, quiet stretch lagged by about tau. "
        "Estimates; not Windows' estimator."
    ),
)


def ewma(steps: list[tuple[float, float]], tau_s: float) -> list[float]:
    """The averaged draw at the end of each stretch.

    ``steps`` is ``(watts, seconds)`` per stretch. ``tau_s <= 0`` returns the
    draws themselves."""
    out: list[float] = []
    avg: float | None = None
    for watts, seconds in steps:
        if avg is None or tau_s <= 0:
            avg = float(watts)
        else:
            keep = math.exp(-seconds / tau_s)
            avg = avg * keep + watts * (1.0 - keep)
        out.append(avg)
    return out


def hours(remaining_wh: float, draw_w: float) -> float | None:
    """Charge over draw, or ``None`` when nothing is drawn."""
    if draw_w <= 0:
        return None
    return max(remaining_wh, 0.0) / draw_w


def ledger(pack_wh: float, steps: list[tuple[float, float]]) -> list[float]:
    """Charge left at the end of each stretch, unrounded and unclamped: the
    same subtraction, in the same order, as ``engine.simulate``."""
    out: list[float] = []
    remaining = pack_wh
    for watts, seconds in steps:
        remaining -= watts * seconds / 3600.0
        out.append(remaining)
    return out


def table(pack_wh: float, steps: list[tuple[float, float]],
          taus_min: tuple[int, ...] = TABLE_TAUS_MIN) -> list[dict]:
    """One row per stretch: the charge left and, for each averaging time, the
    averaged draw and the hours it gives (rounded as the trace rounds)."""
    left = ledger(pack_wh, steps)
    draws = {t: ewma(steps, t * 60.0) for t in taus_min}
    rows = []
    for i, (watts, seconds) in enumerate(steps):
        columns = []
        for t in taus_min:
            h = hours(left[i], draws[t][i])
            columns.append(dict(
                tau_minutes=t,
                draw_watts=round(draws[t][i], 3),
                hours=None if h is None else round(h, 2),
            ))
        rows.append(dict(
            step=i,
            system_watts=round(watts, 3),
            duration_seconds=int(seconds),
            battery_wh_remaining=round(max(left[i], 0.0), 3),
            columns=columns,
        ))
    return rows


def burst_cost_hours(steps: list[tuple[float, float]], burst: list[int],
                     at_watts: float) -> float:
    """What the burst stretches cost, in hours of runtime at ``at_watts``:
    the energy they spend above that draw, divided by it."""
    extra_wh = sum((steps[i][0] - at_watts) * steps[i][1] / 3600.0 for i in burst)
    return extra_wh / at_watts
