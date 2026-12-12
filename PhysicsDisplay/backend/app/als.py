"""The ambient-light-sensor law (DCI-132). Pure module.

With Auto Brightness on, a monitor with an ambient light sensor sets its own
backlight from the room's light. Dell names the feature and its three range
levels (Low, Mid, High) but publishes no curve, so every point below is this
twin's estimate, served as such by ``GET /api/als`` and badged in the UI.

Mid is a monotone piecewise-linear table in lux; Low and High are the same
table shifted down and up by ``als_range_shift_pct`` points and clamped to
0..100, which keeps Low ≤ Mid ≤ High at every lux.
"""

from __future__ import annotations

# (lux, brightness %) — estimate, Dell publishes no Auto Brightness curve.
MID_CURVE: tuple[tuple[float, float], ...] = (
    (0.0, 20.0),
    (100.0, 35.0),
    (300.0, 55.0),
    (500.0, 70.0),
    (1000.0, 100.0),
)

RANGE_SIGN = {"low": -1.0, "mid": 0.0, "high": 1.0}


def mid_brightness(lux: float) -> float:
    """Mid-range brightness, %, for a room at ``lux``."""
    if lux <= MID_CURVE[0][0]:
        return MID_CURVE[0][1]
    for (x0, y0), (x1, y1) in zip(MID_CURVE, MID_CURVE[1:]):
        if lux <= x1:
            return y0 + (y1 - y0) * (lux - x0) / (x1 - x0)
    return MID_CURVE[-1][1]


def als_brightness(lux: float, als_range: str, shift_pct: float) -> float:
    """Brightness, %, the sensor asks for at ``lux`` on one range level."""
    target = mid_brightness(lux) + RANGE_SIGN[als_range] * shift_pct
    # The brightness slider is a plain percentage throughout the engine, so
    # the sensor hands back a plain number too.
    return max(0.0, min(100.0, float(target)))


def lag_weight(dt_s: float, tau_s: float) -> float:
    """Backward-Euler weight of a first-order lag: each step closes
    dt / (tau + dt) of the gap to the target. Seconds over seconds, returned
    as a plain number."""
    return float(dt_s / (tau_s + dt_s))
