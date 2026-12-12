"""The closet: one air-plus-walls node, warming after its cooling stops.

    C dT/dt = P - UA (T - T_building)

Every constant here is **illustrative**, and the UI says so: Dell publishes
no measured draw for the R360, and nobody measured this closet. The constants
are the DCI-102 spec's worked example: a 3 x 3 x 2.7 m room whose air holds
29.3 kJ/K and whose gypsum walls add an effective 218 kJ/K, 15 W/K of leakage
to a 24 °C building, and 500 W of IT in the room (the server and whatever
shares the closet with it). The lesson does not depend on them: for any load,
a higher ceiling is crossed later, and the closed form says by how much.

Closed form, with the closet starting at the building's temperature ``T0``:

    T(t) = T_b + (P/UA) (1 - exp(-t / tau)),   tau = C / UA
    t(T_lim) = -tau ln(1 - (T_lim - T0) / (P/UA))

``simulate_room`` steps the same equation forward (explicit Euler at
``TICK_S``) so the trace is a simulation and the closed form is its check:
each crossing lands within one tick of the formula (``tests/test_room.py``).

Pure: no I/O, no clock, no randomness.
"""

from __future__ import annotations

import math
from typing import NamedTuple

# --- Illustrative constants (DCI-102's worked example; not Dell's) ---------
AIR_J_PER_K = 29_300.0      # 3 x 3 x 2.7 m of air
WALLS_J_PER_K = 218_000.0   # an effective layer of gypsum
C_J_PER_K = AIR_J_PER_K + WALLS_J_PER_K
UA_W_PER_K = 15.0           # leakage to the building
IT_WATTS = 500.0            # everything in the closet, server included
BUILDING_C = 24.0
START_C = 24.0              # the closet was held at the building's temperature
TICK_S = 300                # five minutes
HORIZON_S = 8 * 3600


class Room(NamedTuple):
    c_j_per_k: float = C_J_PER_K
    ua_w_per_k: float = UA_W_PER_K
    it_watts: float = IT_WATTS
    building_c: float = BUILDING_C
    start_c: float = START_C

    @property
    def tau_s(self) -> float:
        return self.c_j_per_k / self.ua_w_per_k

    @property
    def settles_c(self) -> float:
        """Where the closet would end up: T_b + P/UA."""
        return self.building_c + self.it_watts / self.ua_w_per_k

    @property
    def initial_gradient_c_per_h(self) -> float:
        """dT/dt at the moment cooling stops, with T0 = T_b: P / C."""
        return (self.it_watts - self.ua_w_per_k * (self.start_c - self.building_c)) / self.c_j_per_k * 3600


ROOM = Room()


def temp_at(t_s: float, room: Room = ROOM) -> float:
    """The closed form."""
    return room.settles_c + (room.start_c - room.settles_c) * math.exp(-t_s / room.tau_s)


def crossing_s(limit_c: float, room: Room = ROOM) -> float | None:
    """When the closet reaches ``limit_c``; 0 if it starts there or above,
    None if it never gets there."""
    if limit_c <= room.start_c:
        return 0.0
    if limit_c >= room.settles_c:
        return None
    return -room.tau_s * math.log(1 - (limit_c - room.start_c) / (room.settles_c - room.start_c))


def gradient_over_c(window_s: float, room: Room = ROOM) -> float:
    """The largest rise in any window of ``window_s`` seconds: the first one,
    because the closet warms fastest at the start."""
    return temp_at(window_s, room) - temp_at(0.0, room)


def simulate_room(room: Room = ROOM, tick_s: int = TICK_S, horizon_s: int = HORIZON_S) -> list[float]:
    """The closet temperature at every tick from 0 to ``horizon_s``, stepped
    with explicit Euler."""
    temps = [room.start_c]
    t = room.start_c
    for _ in range(horizon_s // tick_s):
        t += (room.it_watts - room.ua_w_per_k * (t - room.building_c)) / room.c_j_per_k * tick_s
        temps.append(t)
    return temps


def simulated_crossing_s(limit_c: float, room: Room = ROOM, tick_s: int = TICK_S,
                         horizon_s: int = HORIZON_S) -> int | None:
    """The first tick at which the simulated closet is at or above the limit."""
    for i, t in enumerate(simulate_room(room, tick_s, horizon_s)):
        if t >= limit_c:
            return i * tick_s
    return None
