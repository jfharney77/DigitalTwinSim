"""Illustrative air temperature field for the R760 thermal map (DCI-010).

The engine reports air temperature at three places: the inlet, behind the
drives, and the exhaust. This module spreads the same released watts over
the chassis map so the air between the parts can be painted. It is pure
(no I/O, no clock, no randomness) and it never feeds back into the engine:
component temperatures, fan speed and throttling are the engine's and are
unchanged by anything here.

The model, derived in MODEL.md:

* The map is cut into ``ROWS`` lanes that run front to back and ``COLS``
  columns across them. Each lane carries a share of the engine's mass flow.
  A lane behind a live fan has weight 1; a lane behind a dead fan has
  weight ``air_dead_lane_flow_fraction``. Shares are the weights divided by
  their sum, so the lanes always add up to the engine's total flow.
* Every heat source is a rectangle from the anatomy. Its released watts are
  shared between the cells it covers by area and by how well each lane's
  air can take heat from a surface: a lane's conductance is
  ``m_r * cp * eps_r`` with ``eps_r = 1 - exp(-NTU_r)`` (a surface swept by
  a stream). A slow lane has a higher NTU and so a higher effectiveness,
  but carries less air, so it takes less of the heat and its air rises by
  ``eps_r / eps_live`` times a live lane's rise, never by the full flow
  ratio. That keeps the air behind a dead fan below the surface heating it.
  ``NTU_r = air_heatsink_ntu * w_r ** (heatsink_flow_exponent - 1)``,
  because a fin's hA scales with flow to the engine's own exponent.
* Air marches front to back. Crossing a column, a lane warms by the heat it
  received divided by (lane mass flow x cp). Then neighbouring lanes swap a
  fraction ``air_lateral_mix_fraction`` of the smaller lane's flow, which
  moves heat sideways without creating or destroying any.

Two facts follow by construction and are tested:

* **First column**: every cell is the effective inlet temperature (a cell
  holds the temperature of the air arriving at it).
* **Energy**: at every column, the flow-weighted mean rise over the lanes
  equals the heat released upstream divided by (total mass flow x cp). At
  the last column that mean is the engine's exhaust temperature.

Because every step is linear in (source watts / (mass flow x cp)), the
field is a weighted sum of fixed shapes, one per heat source:

    T[r][c] = inlet + sum over sources s of  rise_s * shape_s[r][c]

where ``rise_s = Q_s / (m_dot * cp)`` is the temperature rise source ``s``
would give fully mixed air, and ``shape_s`` depends only on the geometry
and on which fans are dead. ``sum(rise_s) = exhaust - inlet``. The wire
format sends the shapes once per dead-fan set and the rises per tick, which
is about a hundred times smaller than sending every cell of every tick.
``air_field`` computes the grid directly; ``test_air_field.py`` checks the
two routes agree.
"""

from __future__ import annotations

import math
from typing import NamedTuple

COLS = 40
ROWS = 12

# Heat sources, in wire order. Region ids from anatomy.py, plus two that are
# not single regions: "fans" (the live fan motors, sharing their watts
# equally) and "planar" (the fixed platform power, spread over the board
# between the fan wall and the power supplies).
SOURCES: tuple[str, ...] = (
    "backplane", "fans", "dimm-a", "cpu1", "cpu2", "dimm-b",
    "gpu-riser", "ocp", "planar",
)

Rect = tuple[float, float, float, float]  # x, y, w, h in map units


class AirInputs(NamedTuple):
    """What the engine knows on one tick that the field needs."""

    powered_on: bool
    inlet_c: float           # effective inlet, deg C
    m_dot: float             # total mass flow, kg/s
    dead_fans: tuple[int, ...]
    heat_w: dict[str, float]  # released heat per source id, W


class Geometry(NamedTuple):
    width: float
    height: float
    fans: tuple[Rect, ...]            # by fan index
    rects: dict[str, tuple[Rect, ...]]  # source id -> rectangles (not "fans")


def geometry(regions: list[tuple[str, str, float, float, float, float]],
             width: float, height: float) -> Geometry:
    """Build the field's geometry from anatomy regions given as
    ``(id, kind, x, y, w, h)`` tuples."""
    by_id = {r[0]: (r[2], r[3], r[4], r[5]) for r in regions}
    fans = sorted(
        ((int(r[0].split("-")[1]), (r[2], r[3], r[4], r[5]))
         for r in regions if r[1] == "cooling"),
    )
    fan_rects = tuple(rect for _, rect in fans)
    psus = [by_id[r[0]] for r in regions if r[1] == "power"]
    board_x0 = max(x + w for x, _, w, _ in fan_rects)
    board_x1 = min(x for x, _, _, _ in psus)
    rects: dict[str, tuple[Rect, ...]] = {
        s: (by_id[s],) for s in SOURCES if s in by_id
    }
    rects["planar"] = ((board_x0, 0.0, board_x1 - board_x0, height),)
    return Geometry(width=width, height=height, fans=fan_rects, rects=rects)


def row_fans(geo: Geometry) -> list[int]:
    """The fan each lane sits behind: the fan whose centre is nearest the
    lane's centre line."""
    out = []
    for r in range(ROWS):
        yc = (r + 0.5) * geo.height / ROWS
        out.append(min(
            range(len(geo.fans)),
            key=lambda i: abs(geo.fans[i][1] + geo.fans[i][3] / 2.0 - yc),
        ))
    return out


def flow_shares(geo: Geometry, dead_fans: tuple[int, ...],
                dead_share: float) -> list[float]:
    """Each lane's share of the total mass flow; sums to 1."""
    dead = set(dead_fans)
    weights = [dead_share if f in dead else 1.0 for f in row_fans(geo)]
    total = sum(weights)
    return [w / total for w in weights]


def conductance(geo: Geometry, dead_fans: tuple[int, ...], dead_share: float,
                ntu: float, flow_exponent: float) -> list[float]:
    """Each lane's ability to take heat from a surface it sweeps, relative
    to a live lane: ``g_r = w_r * eps(NTU_r) / eps(NTU_live)``, 1 for every
    lane when no fan is dead. The air in lane ``r`` then rises by
    ``g_r / w_r = eps_r / eps_live`` times a live lane's rise. Limits
    (tested): as ``ntu`` grows every eps tends to 1, so ``g_r -> w_r`` and
    every lane leaves at the surface temperature; as ``ntu -> 0``,
    ``g_r -> w_r ** flow_exponent``, the largest pocket the model can draw.
    The uniform-by-area deposit (``g_r = 1``, rise ``1 / w_r``) is the
    model this replaces: it let the air behind a dead fan run hotter than
    the processor heating it. See MODEL.md."""
    dead = set(dead_fans)
    eps_live = 1.0 - math.exp(-ntu) if ntu > 0 else 0.0
    out = []
    for f in row_fans(geo):
        w = dead_share if f in dead else 1.0
        if w <= 0:
            out.append(0.0)  # a fully blocked lane takes no heat
            continue
        if ntu <= 0:
            out.append(w ** flow_exponent)  # the NTU -> 0 limit
            continue
        eps = 1.0 - math.exp(-ntu * w ** (flow_exponent - 1.0))
        out.append(w * eps / eps_live)
    return out


def _overlap(rect: Rect, r: int, c: int, geo: Geometry) -> float:
    x, y, w, h = rect
    cw = geo.width / COLS
    ch = geo.height / ROWS
    ox = max(0.0, min(x + w, (c + 1) * cw) - max(x, c * cw))
    oy = max(0.0, min(y + h, (r + 1) * ch) - max(y, r * ch))
    return ox * oy


def deposit(geo: Geometry, source: str, dead_fans: tuple[int, ...],
            g: list[float] | None = None) -> list[list[float]]:
    """Fraction of ``source``'s heat that lands in each cell: overlap area
    times the lane's conductance ``g`` (``conductance``; all 1 if omitted),
    normalised. Sums to 1 (0 for the fan source when every fan is dead)."""
    if source == "fans":
        dead = set(dead_fans)
        rects = tuple(f for i, f in enumerate(geo.fans) if i not in dead)
    else:
        rects = geo.rects[source]
    grid = [[0.0] * COLS for _ in range(ROWS)]
    if not rects:
        return grid
    lane = g if g is not None else [1.0] * ROWS
    for rect in rects:
        for r in range(ROWS):
            for c in range(COLS):
                o = _overlap(rect, r, c, geo)
                if o:
                    grid[r][c] += o * lane[r]
    total = sum(map(sum, grid))
    if total <= 0:
        return grid
    return [[v / total for v in row] for row in grid]


def _march(shares: list[float], heat: list[list[float]],
           mix: float) -> list[list[float]]:
    """Advect front to back. ``heat[r][c]`` is the cell's heat already
    divided by (total mass flow x cp), i.e. in kelvin of fully mixed rise.
    Returns the rise above inlet of the air arriving at each cell."""
    out = [[0.0] * COLS for _ in range(ROWS)]
    t = [0.0] * ROWS
    for c in range(COLS):
        for r in range(ROWS):
            out[r][c] = t[r]
        t = [t[r] + heat[r][c] / shares[r] for r in range(ROWS)]
        mixed = list(t)
        for r in range(ROWS - 1):
            # Equal mass swapped both ways, so the energy moved is
            # symmetric and the flow-weighted mean cannot change.
            swap = mix * min(shares[r], shares[r + 1])
            d = t[r] - t[r + 1]
            mixed[r] -= swap * d / shares[r]
            mixed[r + 1] += swap * d / shares[r + 1]
        t = mixed
    return out


def shapes(geo: Geometry, dead_fans: tuple[int, ...], dead_share: float,
           mix: float, *, ntu: float,
           flow_exponent: float) -> dict[str, list[list[float]]]:
    """One unit-rise field per source for this dead-fan set."""
    shares = flow_shares(geo, dead_fans, dead_share)
    g = conductance(geo, dead_fans, dead_share, ntu, flow_exponent)
    return {
        s: _march(shares, deposit(geo, s, dead_fans, g), mix) for s in SOURCES
    }


def rises(inp: AirInputs, cp: float) -> list[float]:
    """Fully mixed temperature rise each source contributes, in K, in
    ``SOURCES`` order. Their sum is exhaust minus inlet."""
    if not inp.powered_on or inp.m_dot <= 0:
        return [0.0] * len(SOURCES)
    return [inp.heat_w.get(s, 0.0) / (inp.m_dot * cp) for s in SOURCES]


def air_field(inp: AirInputs, geo: Geometry, *, cp: float, dead_share: float,
              mix: float, ntu: float,
              flow_exponent: float) -> list[list[float]]:
    """The field for one tick, computed directly: deg C of the air arriving
    at each cell, ``ROWS`` lists of ``COLS``."""
    if not inp.powered_on or inp.m_dot <= 0:
        return [[inp.inlet_c] * COLS for _ in range(ROWS)]
    shares = flow_shares(geo, inp.dead_fans, dead_share)
    g = conductance(geo, inp.dead_fans, dead_share, ntu, flow_exponent)
    heat = [[0.0] * COLS for _ in range(ROWS)]
    for s in SOURCES:
        q = inp.heat_w.get(s, 0.0)
        if not q:
            continue
        dep = deposit(geo, s, inp.dead_fans, g)
        k = q / (inp.m_dot * cp)
        for r in range(ROWS):
            for c in range(COLS):
                if dep[r][c]:
                    heat[r][c] += k * dep[r][c]
    rise = _march(shares, heat, mix)
    return [[inp.inlet_c + v for v in row] for row in rise]


def compose(inlet_c: float, rise_k: list[float],
            shape: dict[str, list[list[float]]]) -> list[list[float]]:
    """Rebuild a tick's field from its rises and the shapes. This is the
    sum the frontend performs; kept here so the tests can compare it with
    ``air_field``."""
    out = [[inlet_c] * COLS for _ in range(ROWS)]
    for k, s in zip(rise_k, SOURCES):
        if not k:
            continue
        sh = shape[s]
        for r in range(ROWS):
            row = out[r]
            src = sh[r]
            for c in range(COLS):
                row[c] += k * src[c]
    return out
