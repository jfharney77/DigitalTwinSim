"""The kinetic battery model with series resistance, solved at constant power
(DCI-093). Pure: no FastAPI, no IO; ``math`` only.

KiBaM (Manwell and McGowan) splits a pack's charge into an available well
``y1`` (width ``c``) and a bound well ``y2`` (width ``1 - c``). Current is drawn
from ``y1`` only; charge flows from ``y2`` to ``y1`` at ``k (h2 - h1)``, with
heads ``h1 = y1 / c`` and ``h2 = y2 / (1 - c)``. A fast discharge empties ``y1``
while ``y2`` still holds charge: the rate effect a linear Wh model cannot show.

Per cell, the open-circuit voltage is linear in the available head,
``E = E_empty + (E_full - E_empty) h1 / Q``, and the terminal voltage is
``V = E - R i``. The inverter holds its output, so each cell delivers
``P_cell = P_load / (eta n)`` and ``V i = P_cell`` gives

    R i^2 - E i + P_cell = 0,   i = (E - sqrt(E^2 - 4 R P_cell)) / (2 R)

The smaller root: the larger one is past maximum power transfer, where drawing
more current delivers less power. With no real root (``E^2 < 4 R P_cell``) no
current delivers the power: the pack collapses. Derivation and checks:
``PhysicsRackPower/spec_battery.md``.

Units: charge in Ah, current in A, time in hours inside the well equations
(``k`` is per hour) and seconds at the interface.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

__all__ = [
    "Cell",
    "State",
    "full",
    "kibam_step",
    "constant_power_current",
    "max_power_cell",
    "ocv",
    "runtime_forward",
    "tick",
    "capacity_at_current",
]


@dataclass(frozen=True)
class Cell:
    """One cell's constants. ``q_ah`` is the (faded) total charge."""

    q_ah: float
    c: float
    k_per_h: float
    e_full: float
    e_empty: float
    v_cut: float
    r_ohm: float


@dataclass(frozen=True)
class State:
    y1: float  # available charge, Ah
    y2: float  # bound charge, Ah


def full(cell: Cell, fraction: float = 1.0) -> State:
    """A pack at ``fraction`` of its charge, both wells at the same head."""
    q = cell.q_ah * fraction
    return State(cell.c * q, (1.0 - cell.c) * q)


def kibam_step(cell: Cell, st: State, i_a: float, dt_s: float) -> State:
    """Exact KiBaM update over ``dt_s`` at constant current ``i_a`` (negative
    charges). Manwell and McGowan's closed form, with k' = k / (c (1 - c))."""
    c = cell.c
    kp = cell.k_per_h / (c * (1.0 - c))
    t = dt_s / 3600.0
    y0 = st.y1 + st.y2
    e = math.exp(-kp * t)
    y1 = (st.y1 * e + (y0 * kp * c - i_a) * (1.0 - e) / kp
          - i_a * c * (kp * t - 1.0 + e) / kp)
    y2 = (st.y2 * e + y0 * (1.0 - c) * (1.0 - e)
          - i_a * (1.0 - c) * (kp * t - 1.0 + e) / kp)
    return State(y1, y2)


def ocv(cell: Cell, st: State) -> float:
    h1 = st.y1 / cell.c
    return cell.e_empty + (cell.e_full - cell.e_empty) * h1 / cell.q_ah


def max_power_cell(cell: Cell, st: State) -> float:
    """The most power one cell can deliver now: E^2 / (4 R), at V = E / 2."""
    e = ocv(cell, st)
    return e * e / (4.0 * cell.r_ohm)


def constant_power_current(cell: Cell, st: State, p_cell_w: float) -> float | None:
    """The current that delivers ``p_cell_w`` (the smaller root), or None on
    collapse."""
    if p_cell_w <= 0.0:
        return 0.0
    e = ocv(cell, st)
    disc = e * e - 4.0 * cell.r_ohm * p_cell_w
    if disc < 0.0:
        return None
    # The smaller root, written without cancellation: 2P / (E + sqrt(disc)).
    return 2.0 * p_cell_w / (e + math.sqrt(disc))


def tick(cell: Cell, st: State, p_cell_w: float, dt_s: float) -> tuple[State, float, float, str]:
    """One step at constant power: ``(state after, current, terminal volts,
    end reason or "")``. The current is solved at the start of the step and
    held for it."""
    i = constant_power_current(cell, st, p_cell_w)
    if i is None:
        return st, 0.0, ocv(cell, st) / 2.0, "collapse"
    v = ocv(cell, st) - cell.r_ohm * i
    if v < cell.v_cut:
        return st, i, v, "cutoff"
    nxt = kibam_step(cell, st, i, dt_s)
    if nxt.y1 <= 0.0:
        return State(0.0, nxt.y2), i, v, "empty"
    return nxt, i, v, ""


def runtime_forward(cell: Cell, st: State, p_cell_w: float, dt_s: float = 1.0,
                    limit_s: float = 24 * 3600.0) -> tuple[float, str]:
    """Seconds until the pack stops at constant power, stepping ``dt_s``, and
    why. The step that ends counts as delivered only when the well emptied
    during it (it ran for that step); a cutoff or collapse is seen at the start
    of a step and delivers nothing more."""
    t = 0.0
    while t < limit_s:
        st, _, _, reason = tick(cell, st, p_cell_w, dt_s)
        if reason == "empty":
            return t + dt_s, reason
        if reason:
            return t, reason
        t += dt_s
    return limit_s, ""


def capacity_at_current(cell: Cell, i_a: float) -> float:
    """Hours to empty the available well from full at constant current, by
    bisection on the closed form (no voltage limit): the rate-capacity curve."""
    st = full(cell)
    hi = 1.0
    while kibam_step(cell, st, i_a, hi * 3600.0).y1 > 0.0:
        hi *= 2.0
        if hi > 1e6:
            return math.inf
    lo = 0.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if kibam_step(cell, st, i_a, mid * 3600.0).y1 > 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)
