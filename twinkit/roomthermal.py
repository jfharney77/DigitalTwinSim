"""A room that has lost its cooling, as five lumps of heat capacity (DCI-283).

An air-cooled room is a heat source (the servers) and a plant that removes
exactly that heat. When the plant stops, the heat goes into whatever is the
same temperature as the air, and the order those buffers fill in is the whole
answer to "how long until the inlets cross the limit":

* ``air``   — the room's air, capacity ``Ca = ρ·cp·V``. Almost nothing.
* ``metal`` — server chassis and rack steel, capacity ``Cs``, coupled to the
  air by ``Gs`` (the server fans keep that coupling high).
* ``coil``  — the water standing in the cooling units' coils, capacity
  ``Cc``, coupled to the air by the coil's ``Gw`` **only while the cooling
  units' fans run**.
* ``loop``  — the rest of the chilled-water loop, capacity ``Cl``, coupled
  to the coil by the pumps' ``Gp = ṁ·cp`` **only while the pumps run**. The
  chiller takes heat out of this node.
* the envelope (slab, walls, ceiling) behind a convective film: nothing, a
  fixed sink (optimistic past a few minutes: the wall never warms), or a
  conducting slab cut into cells (the surface warms and the flux falls as
  1/√t, the semi-infinite solid's behaviour until the heat reaches the back).

Temperatures are absolute, in °C::

    Ca dTa/dt = P − Gs(Ta − Ts) − [fans] Gw(Ta − Tc) − q_env
    Cs dTs/dt = Gs(Ta − Ts)
    Cc dTc/dt = [fans] Gw(Ta − Tc) − [pumps] Gp(Tc − Tl)
    Cl dTl/dt = [pumps] Gp(Tc − Tl) − Q_chiller

Before the event the chiller removes exactly ``P`` and nothing moves:
``Tc = Ta − P/Gw`` and ``Tl = Tc − P/Gp`` (:func:`steady`). The water is
colder than the air to begin with, and it is the *rise* of each node that
matters, so stopping the chiller with the fans and pumps running is a step of
``+P`` on the loop node, not on the air.

Three ways to the same number, so each can check the others:

* :func:`step` — explicit Euler, the form an engine ticks. Stable while the
  step is under the fastest time constant (tens of seconds for a real room).
* :func:`linear_response` — the exact solution for a constant plant and a
  fixed-sink or absent envelope: the node equations are linear, so the
  symmetrised system is diagonalised (Jacobi rotations, four nodes at most)
  and each mode is an exponential. :func:`time_to` bisects it.
* :func:`surface_rise_constant_flux` and :func:`surface_fraction_convective`
  — the two textbook solutions for a semi-infinite solid, which the slab
  must reproduce until the heat reaches its back face.

Pure: no I/O, no clock, no randomness; imports ``math`` and ``typing``.
"""

from __future__ import annotations

import math
from typing import Callable, NamedTuple

__all__ = [
    "Envelope", "Room", "Plant", "State", "NO_ENVELOPE",
    "steady", "step", "envelope_flux_w", "stored_j", "march", "chiller_hold_w",
    "linear_response", "time_to", "final_rise_k",
    "surface_rise_constant_flux", "surface_fraction_convective", "slab_stable",
]

#: The unit of every number this module takes or returns.
UNITS = {
    "*_j_per_k": "J/K", "*_w_per_k": "W/K", "*_c": "°C", "*_k": "K",
    "p_w": "W", "dt": "s", "area_m2": "m^2", "film_w_m2k": "W/(m^2·K)",
    "k_w_mk": "W/(m·K)", "rho_kg_m3": "kg/m^3", "c_j_kgk": "J/(kg·K)",
    "thickness_m": "m",
}


class Envelope(NamedTuple):
    """What stands behind the room's surfaces.

    ``kind`` is ``"none"``, ``"fixed"`` (a sink that stays at its first
    temperature) or ``"slab"`` (``cells`` equal layers of a solid
    ``thickness_m`` deep with an adiabatic back face)."""

    kind: str = "none"
    area_m2: float = 0.0
    film_w_m2k: float = 0.0
    k_w_mk: float = 0.0
    rho_kg_m3: float = 0.0
    c_j_kgk: float = 0.0
    thickness_m: float = 0.0
    cells: int = 0


NO_ENVELOPE = Envelope()


class Room(NamedTuple):
    air_j_per_k: float
    metal_j_per_k: float = 0.0
    metal_w_per_k: float = 0.0
    coil_j_per_k: float = 0.0
    loop_j_per_k: float = 0.0
    coil_w_per_k: float = 0.0
    pump_w_per_k: float = 0.0
    envelope: Envelope = NO_ENVELOPE


class Plant(NamedTuple):
    """What is running. ``chiller_w`` is the heat the chiller takes out of
    the loop node this step (0 when it is stopped)."""

    fans: bool = True
    pumps: bool = True
    chiller_w: float = 0.0


class State(NamedTuple):
    air_c: float
    metal_c: float
    coil_c: float
    loop_c: float
    #: Fixed sink: one value, the sink's temperature. Slab: one per cell,
    #: surface first. No envelope: empty.
    wall_c: tuple[float, ...] = ()


def _check(room: Room) -> None:
    if room.air_j_per_k <= 0:
        raise ValueError("the room's air must have a heat capacity")
    env = room.envelope
    if env.kind not in ("none", "fixed", "slab"):
        raise ValueError(f"unknown envelope kind {env.kind!r}")
    if env.kind == "slab" and (env.cells < 1 or env.thickness_m <= 0
                               or env.k_w_mk <= 0 or env.rho_kg_m3 <= 0
                               or env.c_j_kgk <= 0):
        raise ValueError("a slab needs cells, a thickness and k, ρ and c")


def steady(room: Room, air_c: float, p_w: float) -> State:
    """The state before the event: the plant removes ``p_w``, every solid is
    at the air's temperature, and the water is as far below the air as it
    has to be to carry ``p_w`` through the coil and the pumps."""
    _check(room)
    coil = air_c - (p_w / room.coil_w_per_k if room.coil_w_per_k > 0 else 0.0)
    loop = coil - (p_w / room.pump_w_per_k if room.pump_w_per_k > 0 else 0.0)
    env = room.envelope
    if env.kind == "fixed":
        wall: tuple[float, ...] = (air_c,)
    elif env.kind == "slab":
        wall = (air_c,) * env.cells
    else:
        wall = ()
    return State(air_c, air_c, coil, loop, wall)


def _slab_surface_u(env: Envelope) -> float:
    """Film in series with half of the first cell, W/(m²·K)."""
    dx = env.thickness_m / env.cells
    return 1.0 / (1.0 / env.film_w_m2k + dx / (2.0 * env.k_w_mk))


def envelope_flux_w(room: Room, state: State) -> float:
    """Heat leaving the air into the envelope, W."""
    env = room.envelope
    if env.kind == "none" or env.area_m2 <= 0 or env.film_w_m2k <= 0:
        return 0.0
    if env.kind == "fixed":
        return env.film_w_m2k * env.area_m2 * (state.air_c - state.wall_c[0])
    return _slab_surface_u(env) * env.area_m2 * (state.air_c - state.wall_c[0])


def slab_stable(env: Envelope, dt: float) -> bool:
    """Explicit stepping of the slab is stable at this ``dt``."""
    if env.kind != "slab":
        return True
    dx = env.thickness_m / env.cells
    cap = env.rho_kg_m3 * env.c_j_kgk * dx
    worst = _slab_surface_u(env) + env.k_w_mk / dx
    if env.cells > 1:
        worst = max(worst, 2.0 * env.k_w_mk / dx)
    return dt * worst / cap <= 1.0


def step(state: State, p_w: float, plant: Plant, room: Room, dt: float) -> State:
    """One explicit-Euler step of ``dt`` seconds."""
    # A node with no heat capacity is not there: it must not act as a sink
    # held at its first temperature.
    has_metal = room.metal_j_per_k > 0
    has_coil = plant.fans and room.coil_j_per_k > 0
    has_loop = has_coil and plant.pumps and room.loop_j_per_k > 0
    q_metal = room.metal_w_per_k * (state.air_c - state.metal_c) if has_metal else 0.0
    q_coil = room.coil_w_per_k * (state.air_c - state.coil_c) if has_coil else 0.0
    q_pump = room.pump_w_per_k * (state.coil_c - state.loop_c) if has_loop else 0.0
    q_env = envelope_flux_w(room, state)

    air = state.air_c + dt * (p_w - q_metal - q_coil - q_env) / room.air_j_per_k
    metal = state.metal_c
    if room.metal_j_per_k > 0:
        metal += dt * q_metal / room.metal_j_per_k
    coil = state.coil_c
    if room.coil_j_per_k > 0:
        coil += dt * (q_coil - q_pump) / room.coil_j_per_k
    loop = state.loop_c
    if room.loop_j_per_k > 0:
        loop += dt * (q_pump - plant.chiller_w) / room.loop_j_per_k

    env = room.envelope
    wall = state.wall_c
    if env.kind == "slab" and env.area_m2 > 0:
        dx = env.thickness_m / env.cells
        cap = env.rho_kg_m3 * env.c_j_kgk * dx       # J/(m²·K) per cell
        g = env.k_w_mk / dx                           # W/(m²·K) between cells
        flux_in = q_env / env.area_m2                 # W/m² into the first cell
        new = []
        for i, t in enumerate(wall):
            flux_out = g * (t - wall[i + 1]) if i + 1 < len(wall) else 0.0
            new.append(t + dt * (flux_in - flux_out) / cap)
            flux_in = flux_out
        wall = tuple(new)
    return State(air, metal, coil, loop, wall)


def stored_j(room: Room, state: State, start: State) -> float:
    """Heat every node has taken up since ``start``, J. With no fixed sink
    this equals the heat put in less the heat the chiller took out: the
    model's energy balance."""
    total = (room.air_j_per_k * (state.air_c - start.air_c)
             + room.metal_j_per_k * (state.metal_c - start.metal_c)
             + room.coil_j_per_k * (state.coil_c - start.coil_c)
             + room.loop_j_per_k * (state.loop_c - start.loop_c))
    env = room.envelope
    if env.kind == "slab":
        cap = env.rho_kg_m3 * env.c_j_kgk * env.thickness_m / env.cells * env.area_m2
        total += cap * sum(a - b for a, b in zip(state.wall_c, start.wall_c))
    return total


def chiller_hold_w(state: State, room: Room, pumps: bool, loop_set_c: float,
                   available_w: float, dt: float) -> float:
    """What a chiller holding the loop at ``loop_set_c`` removes this step:
    the heat the pumps bring plus whatever the loop is above its set point,
    up to ``available_w``, and never less than nothing."""
    if room.loop_j_per_k <= 0:
        return 0.0
    q_pump = room.pump_w_per_k * (state.coil_c - state.loop_c) if pumps else 0.0
    want = q_pump + room.loop_j_per_k * (state.loop_c - loop_set_c) / dt
    return max(0.0, min(available_w, want))


def march(room: Room, state: State, p_w: float, plant: Plant, dt: float,
          until_air_c: float, max_s: float) -> float | None:
    """Step a constant plant until the air first reaches ``until_air_c``;
    the crossing time, interpolated inside the step, or ``None`` if it has
    not crossed by ``max_s``."""
    t = 0.0
    if state.air_c >= until_air_c:
        return 0.0
    while t < max_s:
        nxt = step(state, p_w, plant, room, dt)
        if nxt.air_c >= until_air_c:
            return t + dt * (until_air_c - state.air_c) / (nxt.air_c - state.air_c)
        state = nxt
        t += dt
    return None


# --- The exact solution for a constant plant and no slab ---------------------

def _jacobi(a: list[list[float]]) -> tuple[list[float], list[list[float]]]:
    """Eigenvalues and eigenvectors (columns of ``v``) of a small symmetric
    matrix by cyclic Jacobi rotations."""
    n = len(a)
    a = [row[:] for row in a]
    v = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for _ in range(100):
        off = sum(a[i][j] ** 2 for i in range(n) for j in range(n) if i != j)
        scale = sum(a[i][i] ** 2 for i in range(n)) or 1.0
        if off <= 1e-30 * scale:
            break
        for p in range(n - 1):
            for q in range(p + 1, n):
                if a[p][q] == 0.0:
                    continue
                theta = (a[q][q] - a[p][p]) / (2.0 * a[p][q])
                t = (1.0 if theta >= 0 else -1.0) / (abs(theta) + math.sqrt(theta * theta + 1.0))
                c = 1.0 / math.sqrt(t * t + 1.0)
                s = t * c
                for k in range(n):
                    akp, akq = a[k][p], a[k][q]
                    a[k][p], a[k][q] = c * akp - s * akq, s * akp + c * akq
                for k in range(n):
                    apk, aqk = a[p][k], a[q][k]
                    a[p][k], a[q][k] = c * apk - s * aqk, s * apk + c * aqk
                for k in range(n):
                    vkp, vkq = v[k][p], v[k][q]
                    v[k][p], v[k][q] = c * vkp - s * vkq, s * vkp + c * vkq
    return [a[i][i] for i in range(n)], v


def _modes(room: Room, plant: Plant, p_w: float):
    """The linear system in rises above the pre-event steady state: node
    capacities, and per mode its rate λ, its forcing and its weight on the
    air node."""
    env = room.envelope
    if env.kind == "slab":
        raise ValueError("the exact solution covers a fixed sink or no envelope; "
                         "step() a slab")
    _check(room)
    nodes = ["air"]
    caps = [room.air_j_per_k]
    if room.metal_j_per_k > 0 and room.metal_w_per_k > 0:
        nodes.append("metal")
        caps.append(room.metal_j_per_k)
    coil = plant.fans and room.coil_j_per_k > 0 and room.coil_w_per_k > 0
    if coil:
        nodes.append("coil")
        caps.append(room.coil_j_per_k)
    loop = coil and plant.pumps and room.loop_j_per_k > 0 and room.pump_w_per_k > 0
    if loop:
        nodes.append("loop")
        caps.append(room.loop_j_per_k)
    n = len(nodes)
    k = [[0.0] * n for _ in range(n)]

    def link(a: str, b: str, g: float) -> None:
        i, j = nodes.index(a), nodes.index(b)
        k[i][i] += g
        k[j][j] += g
        k[i][j] -= g
        k[j][i] -= g

    if "metal" in nodes:
        link("air", "metal", room.metal_w_per_k)
    if coil:
        link("air", "coil", room.coil_w_per_k)
    if loop:
        link("coil", "loop", room.pump_w_per_k)
    if env.kind == "fixed":
        k[0][0] += env.film_w_m2k * env.area_m2

    # What the stopped plant no longer carries away, at the node it was
    # being carried away from.
    r = [0.0] * n
    if loop:
        r[nodes.index("loop")] = p_w - plant.chiller_w
    elif coil:
        r[nodes.index("coil")] = p_w
    else:
        r[0] = p_w

    root = [math.sqrt(c) for c in caps]
    s = [[k[i][j] / (root[i] * root[j]) for j in range(n)] for i in range(n)]
    lam, v = _jacobi(s)
    forcing = [sum(v[i][m] * r[i] / root[i] for i in range(n)) for m in range(n)]
    weight = [v[0][m] / root[0] for m in range(n)]
    return lam, forcing, weight, max(abs(x) for x in lam) or 1.0


def linear_response(room: Room, plant: Plant, p_w: float) -> Callable[[float], float]:
    """The air's rise above its pre-event temperature, K, as an exact
    function of time since the plant changed to ``plant`` and stayed there.
    The room must have been at :func:`steady` for ``p_w``. Fixed-sink or no
    envelope only."""
    lam, forcing, weight, top = _modes(room, plant, p_w)

    def rise(t: float) -> float:
        total = 0.0
        for l, g, w in zip(lam, forcing, weight):
            if l <= 1e-12 * top:
                total += w * g * t
            else:
                total += w * g * -math.expm1(-l * t) / l
        return total

    return rise


def final_rise_k(room: Room, plant: Plant, p_w: float) -> float | None:
    """Where the air ends up, K above its start; ``None`` if nothing ever
    carries the heat away and it rises without limit."""
    lam, forcing, weight, top = _modes(room, plant, p_w)
    total = 0.0
    for l, g, w in zip(lam, forcing, weight):
        if l <= 1e-12 * top:
            if abs(w * g) > 1e-9:
                return None
        else:
            total += w * g / l
    return total


def time_to(rise_k: float, room: Room, plant: Plant, p_w: float,
            max_s: float = 7 * 86400.0) -> float | None:
    """Seconds until the air is ``rise_k`` above its start, from the exact
    solution; ``None`` if it never gets there within ``max_s``."""
    if rise_k <= 0:
        return 0.0
    rise = linear_response(room, plant, p_w)
    hi = 1.0
    while rise(hi) < rise_k:
        hi *= 2.0
        if hi > max_s:
            return None
    lo = 0.0 if hi == 1.0 else hi / 2.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if rise(mid) < rise_k:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# --- A semi-infinite solid, for checking the slab ----------------------------

def surface_rise_constant_flux(flux_w_m2: float, t_s: float, k_w_mk: float,
                               rho_kg_m3: float, c_j_kgk: float) -> float:
    """Surface rise of a semi-infinite solid under a constant surface flux:
    ``2 q √(t/π) / √(kρc)`` (Carslaw and Jaeger §2.9)."""
    return 2.0 * flux_w_m2 * math.sqrt(t_s / math.pi) / math.sqrt(k_w_mk * rho_kg_m3 * c_j_kgk)


def surface_fraction_convective(t_s: float, film_w_m2k: float, k_w_mk: float,
                                rho_kg_m3: float, c_j_kgk: float) -> float:
    """Fraction of a step in fluid temperature the surface of a semi-infinite
    solid has followed after ``t_s``: ``1 − exp(β²) erfc(β)`` with
    ``β = h √(αt) / k`` (Carslaw and Jaeger §2.7)."""
    alpha = k_w_mk / (rho_kg_m3 * c_j_kgk)
    beta = film_w_m2k * math.sqrt(alpha * t_s) / k_w_mk
    if beta > 20.0:
        # exp(β²)·erfc(β) → 1/(β√π)(1 − 1/(2β²)); exp would overflow.
        return 1.0 - (1.0 - 0.5 / (beta * beta)) / (beta * math.sqrt(math.pi))
    return 1.0 - math.exp(beta * beta) * math.erfc(beta)
